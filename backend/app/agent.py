"""Agent 循环：让模型可以调用 ``search_web`` 工具，再基于结果回答。

流程：
1. 会话历史 + 本轮问题 + 工具定义发给模型；
2. 模型返回 ``tool_calls`` 时执行搜索，把结果作为 ``role: "tool"`` 追加；
3. 再次请求模型，直到没有新的 ``tool_calls``；
4. 最多 ``agent_max_steps`` 轮，超过后强制模型「基于已有结果直接回答」。

搜索失败不会中断请求：错误会作为工具结果回传给模型，由模型决定怎么解释。
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.search import search_web
from config import Settings
from conversation import trim_history
from llm import create_completion

# 工具定义（OpenAI function calling 格式）
TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "当需要最新信息、事实核查或用户要求联网搜索时，搜索互联网。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "count": {
                        "type": "integer",
                        "description": "返回结果数量，默认 3",
                    },
                },
                "required": ["query"],
            },
        },
    }
]

SearchFn = Callable[..., list[dict]]


class AgentError(RuntimeError):
    """Agent 执行失败（模型空回复、工具循环异常等）。"""


@dataclass
class AgentResult:
    reply: str
    steps: list[dict[str, Any]]
    sources: list[dict[str, str]]


def _assistant_message(message: Any) -> dict[str, Any]:
    """把 SDK 的 assistant message 转成可回传给接口的 dict（含 tool_calls）。"""
    data: dict[str, Any] = {
        "role": "assistant",
        "content": getattr(message, "content", None) or "",
    }
    calls = getattr(message, "tool_calls", None) or []
    if calls:
        data["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments or "{}",
                },
            }
            for call in calls
        ]
    return data


def _parse_arguments(raw: str | None) -> dict[str, Any]:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def run_agent(
    client: Any,
    settings: Settings,
    history: list[dict[str, str]],
    question: str,
    search_fn: SearchFn = search_web,
) -> AgentResult:
    """执行一次 Agent 对话，返回最终回复、搜索步骤与来源。"""
    messages: list[dict[str, Any]] = trim_history(
        [
            {"role": "system", "content": settings.agent_system_prompt},
            *history,
            {"role": "user", "content": question},
        ],
        settings.max_history_messages,
    )

    steps: list[dict[str, Any]] = []
    sources: dict[str, dict[str, str]] = {}

    for _ in range(settings.agent_max_steps):
        response = create_completion(
            client,
            settings,
            messages,
            stream=False,
            tools=TOOLS,
            tool_choice="auto",
        )
        message = response.choices[0].message
        messages.append(_assistant_message(message))

        tool_calls = getattr(message, "tool_calls", None) or []
        if not tool_calls:
            reply = (getattr(message, "content", None) or "").strip()
            if not reply:
                raise AgentError("模型没有返回内容")
            return AgentResult(reply=reply, steps=steps, sources=list(sources.values()))

        for call in tool_calls:
            name = call.function.name
            arguments = _parse_arguments(call.function.arguments)

            if name == "search_web":
                query = str(arguments.get("query") or "").strip()
                count = arguments.get("count") or settings.search_count
                step: dict[str, Any] = {
                    "type": "search",
                    "query": query,
                    "count": 0,
                }
                try:
                    results = search_fn(query, count=count)
                except Exception as exc:  # 工具异常也降级成错误结果
                    results = [{"error": f"{type(exc).__name__}: {exc}"}]
                    step["error"] = str(exc)[:200]

                usable = [item for item in results if item.get("url")]
                step["count"] = len(usable)
                steps.append(step)
                for item in usable:
                    sources.setdefault(
                        item["url"],
                        {"title": item.get("title") or "", "url": item["url"]},
                    )
                tool_content = json.dumps(results, ensure_ascii=False)
            else:
                tool_content = json.dumps(
                    {"error": f"未知工具：{name}"}, ensure_ascii=False
                )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": tool_content,
                }
            )

    # 达到最大轮数：不再给工具，强制收口
    messages.append(
        {
            "role": "user",
            "content": "请基于已有搜索结果直接回答，不要再调用工具。",
        }
    )
    final = create_completion(client, settings, messages, stream=False)
    reply = (getattr(final.choices[0].message, "content", None) or "").strip()
    if not reply:
        raise AgentError("模型没有返回内容")
    return AgentResult(reply=reply, steps=steps, sources=list(sources.values()))
