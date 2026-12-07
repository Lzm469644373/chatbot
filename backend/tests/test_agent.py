"""Agent 循环的离线测试：mock 模型脚本 + mock 搜索，不联网。

覆盖：
- 模型先返回 tool_calls、再返回最终回答 → 工具被调用、回复/steps/sources 正确；
- 搜索抛异常 → 降级为错误结果回传给模型，请求仍成功；
- 模型直接回答（无 tool_calls）→ 不调用搜索；
- 模型失败 → 502，且不留下半轮历史；
- 达到最大轮数 → 强制无工具收口；
- search_web 自身失败时返回 error 对象而不是抛异常。
"""

from __future__ import annotations

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import agent as agent_module
from app import search as search_module
from app.main import create_app


def make_message(content: str | None = None, tool_calls: list[dict] | None = None):
    calls = None
    if tool_calls:
        calls = [
            SimpleNamespace(
                id=item["id"],
                function=SimpleNamespace(
                    name=item["name"],
                    arguments=json.dumps(item.get("arguments") or {}, ensure_ascii=False),
                ),
            )
            for item in tool_calls
        ]
    return SimpleNamespace(content=content, tool_calls=calls)


class ScriptedCompletions:
    def __init__(self, messages: list):
        self._messages = list(messages)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if not self._messages:
            raise AssertionError("脚本里的模型响应已经用完了")
        return SimpleNamespace(choices=[SimpleNamespace(message=self._messages.pop(0))])


class ScriptedClient:
    def __init__(self, messages: list):
        self.chat = SimpleNamespace(completions=ScriptedCompletions(messages))

    @property
    def calls(self) -> list[dict]:
        return self.chat.completions.calls


def build_client(settings, scripted: ScriptedClient) -> TestClient:
    return TestClient(create_app(settings=settings, client=scripted))


def test_agent_calls_search_and_returns_sources(settings, monkeypatch):
    scripted = ScriptedClient(
        [
            make_message(
                tool_calls=[
                    {
                        "id": "call_1",
                        "name": "search_web",
                        "arguments": {"query": "DeepSeek 新模型"},
                    }
                ]
            ),
            make_message(content="根据搜索结果，DeepSeek 最近发布了新模型。"),
        ]
    )
    searched: list[tuple[str, int | None]] = []

    def fake_search(query: str, count: int | None = None):
        searched.append((query, count))
        return [
            {"title": "新闻 A", "url": "https://a.example/news", "summary": "A"},
            {"title": "重复链接", "url": "https://a.example/news", "summary": "dup"},
            {"title": "新闻 B", "url": "https://b.example/news", "summary": "B"},
        ]

    monkeypatch.setattr(agent_module, "search_web", fake_search)

    with build_client(settings, scripted) as client:
        response = client.post(
            "/agent",
            json={"session_id": "u1", "message": "最近 DeepSeek 有什么新模型？"},
        )
        assert response.status_code == 200
        data = response.json()

        assert data["reply"] == "根据搜索结果，DeepSeek 最近发布了新模型。"
        assert data["steps"] == [
            {"type": "search", "query": "DeepSeek 新模型", "count": 3}
        ]
        assert data["sources"] == [
            {"title": "新闻 A", "url": "https://a.example/news"},
            {"title": "新闻 B", "url": "https://b.example/news"},
        ]
        assert searched == [("DeepSeek 新模型", 3)]

        # 第一次请求带了工具定义，第二次请求里包含 tool 结果
        first_call = scripted.calls[0]
        assert first_call["tools"][0]["function"]["name"] == "search_web"
        assert first_call["tool_choice"] == "auto"
        second_messages = scripted.calls[1]["messages"]
        tool_messages = [m for m in second_messages if m["role"] == "tool"]
        assert tool_messages[0]["tool_call_id"] == "call_1"
        assert "a.example" in tool_messages[0]["content"]

        # 一轮对话写入历史
        history = client.get("/sessions/u1/messages").json()["messages"]
        assert history == [
            {"role": "user", "content": "最近 DeepSeek 有什么新模型？"},
            {"role": "assistant", "content": "根据搜索结果，DeepSeek 最近发布了新模型。"},
        ]


def test_agent_degrades_when_search_raises(settings, monkeypatch):
    scripted = ScriptedClient(
        [
            make_message(
                tool_calls=[
                    {"id": "call_1", "name": "search_web", "arguments": {"query": "天气"}}
                ]
            ),
            make_message(content="搜索暂时不可用，我直接回答：今天适合出门。"),
        ]
    )

    def failing_search(query: str, count: int | None = None):
        raise RuntimeError("search down")

    monkeypatch.setattr(agent_module, "search_web", failing_search)

    with build_client(settings, scripted) as client:
        response = client.post(
            "/agent", json={"session_id": "u1", "message": "今天天气怎么样？"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["reply"].startswith("搜索暂时不可用")
        assert data["steps"][0]["count"] == 0
        assert "search down" in data["steps"][0]["error"]
        assert data["sources"] == []

        tool_message = [
            m for m in scripted.calls[1]["messages"] if m["role"] == "tool"
        ][0]
        assert "search down" in tool_message["content"]

        history = client.get("/sessions/u1/messages").json()["messages"]
        assert len(history) == 2


def test_agent_direct_answer_without_tools(settings, monkeypatch):
    scripted = ScriptedClient([make_message(content="你好，我是助手。")])
    called = []
    monkeypatch.setattr(
        agent_module, "search_web", lambda *a, **k: called.append(1) or []
    )

    with build_client(settings, scripted) as client:
        response = client.post("/agent", json={"session_id": "u1", "message": "你好"})

        assert response.status_code == 200
        assert response.json()["sources"] == []
        assert called == []
        assert len(scripted.calls) == 1


def test_agent_failure_leaves_no_half_turn(settings):
    class BrokenClient:
        def __init__(self):
            self.chat = SimpleNamespace(completions=self)

        def create(self, **kwargs):
            raise RuntimeError("model down")

    with build_client(settings, BrokenClient()) as client:
        response = client.post("/agent", json={"session_id": "u1", "message": "你好"})

        assert response.status_code == 502
        assert "Agent 调用失败" in response.json()["detail"]
        assert client.get("/sessions/u1/messages").status_code == 404
        assert client.get("/sessions").json() == {"sessions": []}


def test_agent_stops_at_max_steps_and_forces_answer(settings, monkeypatch):
    settings.agent_max_steps = 2
    scripted = ScriptedClient(
        [
            make_message(
                tool_calls=[
                    {"id": "call_1", "name": "search_web", "arguments": {"query": "一"}}
                ]
            ),
            make_message(
                tool_calls=[
                    {"id": "call_2", "name": "search_web", "arguments": {"query": "二"}}
                ]
            ),
            make_message(content="基于已有结果：这就是最终回答。"),
        ]
    )
    monkeypatch.setattr(
        agent_module,
        "search_web",
        lambda query, count=None: [
            {"title": query, "url": f"https://{query}.example", "summary": "s"}
        ],
    )

    with build_client(settings, scripted) as client:
        response = client.post("/agent", json={"session_id": "u1", "message": "查一下"})

        assert response.status_code == 200
        assert response.json()["steps"] == [
            {"type": "search", "query": "一", "count": 1},
            {"type": "search", "query": "二", "count": 1},
        ]
        # 第 3 次调用是强制收口，不应该再带 tools
        assert "tools" not in scripted.calls[-1]


def test_search_web_returns_error_instead_of_raising(settings, monkeypatch):
    def broken_urlopen(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(search_module.urllib.request, "urlopen", broken_urlopen)

    result = search_module.search_web("任意关键词")

    assert len(result) == 1
    assert "error" in result[0]
    assert "timed out" in result[0]["error"]
