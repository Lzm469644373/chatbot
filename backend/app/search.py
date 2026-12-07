"""搜索工具：调用 DeepSeek 的联网搜索接口。

对外只暴露 ``search_web(query, count)`` 一个函数，Agent 循环不关心搜索实现；
如果账号没有开通该接口，只要保持签名不变，换成 Tavily / Bing / Serper 即可。

出错时不抛异常，而是返回 ``[{"error": ...}]``，交给模型决定怎么回答，
这样一次搜索失败不会让整个 /agent 请求 500。
"""

from __future__ import annotations

import json
import urllib.request

from config import get_settings, require_api_key


def search_web(query: str, count: int | None = None) -> list[dict]:
    """搜索并返回 ``[{title, url, summary}]``；失败返回 ``[{"error": ...}]``。"""
    settings = get_settings()
    limit = settings.search_count if count is None else count
    payload = {"query": query, "count": limit, "need_content": False}

    try:
        request = urllib.request.Request(
            settings.search_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            method="POST",
        )
        request.add_header("Authorization", f"Bearer {require_api_key(settings)}")
        request.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(request, timeout=settings.search_timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # 网络错误、超时、HTTP 错误、JSON 解析错误都降级
        return [{"error": f"{type(exc).__name__}: {exc}"}]

    items = []
    for item in data.get("results") or []:
        items.append(
            {
                "title": item.get("title") or "",
                "url": item.get("url") or "",
                "summary": (item.get("summary") or "")[: settings.search_summary_limit],
            }
        )
    return items
