"""Agent 接口：带工具调用循环的对话。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from openai import APIConnectionError, APIError, APITimeoutError

from app import agent as agent_module
from app.deps import ClientDep, SettingsDep, StoreDep
from app.schemas import AgentReply, AgentRequest

router = APIRouter(tags=["Agent"])


@router.post(
    "/agent",
    response_model=AgentReply,
    response_model_exclude_none=True,
    summary="Agent 对话（模型可调用 search_web 查询最新信息）",
)
def agent(
    payload: AgentRequest,
    settings: SettingsDep,
    store: StoreDep,
    client: ClientDep,
) -> AgentReply:
    history = store.get(payload.session_id) or []

    try:
        result = agent_module.run_agent(
            client,
            settings,
            history,
            payload.message,
            search_fn=agent_module.search_web,
        )
    except APITimeoutError as exc:
        raise HTTPException(status_code=502, detail="模型请求超时，请稍后重试") from exc
    except APIConnectionError as exc:
        raise HTTPException(status_code=502, detail="无法连接模型服务，请检查网络") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail="模型服务调用失败") from exc
    except agent_module.AgentError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:  # 兜底：不让未知异常变成 500 栈
        raise HTTPException(
            status_code=502, detail=f"Agent 调用失败：{type(exc).__name__}"
        ) from exc

    reply = result.reply.strip()
    if not reply:
        raise HTTPException(status_code=502, detail="模型没有返回内容")

    # 只有成功拿到最终回答才写入历史，失败不会留下半轮对话
    store.append_turn(payload.session_id, payload.message, reply)

    return AgentReply(
        session_id=payload.session_id,
        reply=reply,
        steps=result.steps,
        sources=result.sources,
    )
