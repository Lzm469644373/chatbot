"""FastAPI 应用入口。

本地启动：``python -m app``（读取 config.py 里的 host / port），
或用 uvicorn 直接跑：``uvicorn app.main:app --reload``。
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import APIError

from app.routers import agent, chat, sessions, study
from app.store import SessionStore
from config import ConfigError, Settings, load_settings

# 旧版单文件聊天页（没有构建 Vue 前端时的兜底）
LEGACY_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
# Vue 构建产物默认位置：仓库根目录的 frontend/dist
DEFAULT_FRONTEND_DIST = (
    Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
)


def _resolve_frontend_dir(settings: Settings) -> Path:
    if settings.frontend_dist.strip():
        return Path(settings.frontend_dist).expanduser().resolve()
    return DEFAULT_FRONTEND_DIST


def create_app(
    *,
    settings: Settings | None = None,
    store: SessionStore | None = None,
    client: object | None = None,
) -> FastAPI:
    """构造应用。

    ``settings`` / ``store`` / ``client`` 都可以注入，测试时传入假对象，
    就能在完全离线、没有真实 Key、也不碰真实数据库的情况下跑通所有接口。
    """
    app_settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # 启动时按配置打开 SQLite 并自动建表；不传 store 时在这里创建，
        # 这样 import app.main 本身不会产生数据库文件。
        store_instance = app.state.store
        if store_instance is None:
            store_instance = SessionStore(app_settings.db_path)
            app.state.store = store_instance
        yield
        store_instance.close()

    app = FastAPI(
        title="聊天机器人 API",
        version="3.0.0",
        description=(
            "聊天机器人 HTTP 服务：连续对话、SQLite 会话持久化、"
            "流式输出、Agent 工具调用，以及由后端托管的 Vue 前端。"
        ),
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.store = store
    app.state.client = client

    @app.exception_handler(ConfigError)
    async def handle_config_error(_request, exc: ConfigError) -> JSONResponse:
        # 没配 Key / 配置越界时给出可读提示，而不是 500 栈
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @app.exception_handler(APIError)
    async def handle_upstream_error(_request, exc: APIError) -> JSONResponse:
        return JSONResponse(
            status_code=502, content={"detail": f"模型服务调用失败：{exc}"}
        )

    app.include_router(chat.router)
    app.include_router(sessions.router)
    app.include_router(study.router)
    app.include_router(agent.router)

    @app.get("/health", tags=["运维"], summary="健康检查（不调用模型）")
    def health() -> dict[str, str]:
        return {"status": "ok", "model": app_settings.model}

    # 前端托管：优先用 Vue 构建产物（frontend/dist），并做 SPA fallback；
    # 没有构建产物时退回旧版单文件页面。必须在所有 API 路由之后注册，
    # 否则 /chat、/sessions 会被兜底路由吞掉。
    frontend_dir = _resolve_frontend_dir(app_settings)
    if frontend_dir.is_dir():
        assets_dir = frontend_dir / "assets"
        if assets_dir.is_dir():
            app.mount(
                "/assets", StaticFiles(directory=str(assets_dir)), name="assets"
            )

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str) -> FileResponse:
            # 静态文件（favicon、图片等）直接返回；其余路径交给前端路由
            candidate = (frontend_dir / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and candidate.is_relative_to(frontend_dir)
            ):
                return FileResponse(candidate)
            return FileResponse(frontend_dir / "index.html")

    elif LEGACY_STATIC_DIR.is_dir():
        app.mount(
            "/",
            StaticFiles(directory=str(LEGACY_STATIC_DIR), html=True),
            name="static",
        )

    return app


app = create_app()
