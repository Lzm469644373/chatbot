"""集中式配置：所有可变参数都在这里，业务代码禁止硬编码。

优先级（pydantic-settings 约定）：init 参数 > 环境变量 > .env 文件 > 字段默认值。
因此只需在 .env 里覆盖，无需改动代码。
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """聊天机器人配置。

    所有字段都可以通过环境变量覆盖，环境变量统一带 ``CHATBOT_`` 前缀，
    例如 ``api_key`` 对应 ``CHATBOT_API_KEY``。
    """

    model_config = SettingsConfigDict(
        env_prefix="CHATBOT_",
        env_file=".env",
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    # ---- 连接信息 ----
    api_key: SecretStr | None = Field(
        default=None,
        description="大模型服务的 API Key；用 SecretStr 包装，打印时不会泄露明文",
    )
    base_url: str = Field(
        default="https://api.deepseek.com",
        description="OpenAI 兼容的接口地址",
    )
    model: str = Field(default="deepseek-chat", description="模型名称")

    # ---- 生成参数 ----
    temperature: float = Field(
        default=0.7, ge=0, le=2, description="采样温度，必须在 0~2 之间"
    )
    max_tokens: int | None = Field(
        default=None, gt=0, description="单次回复的最大 token 数；None 表示用服务端默认值"
    )

    # ---- 对话行为 ----
    system_prompt: str = Field(
        default="你是一个乐于助人的中文助手，回答简洁准确。",
        description="系统提示词，决定助手的角色设定",
    )
    study_system_prompt: str = Field(
        default=(
            "你是一位耐心的英语老师。用户给你一个英语单词，请用中文讲解："
            "先给词性和中文释义，再给一个地道例句并附中文翻译。"
            "回答控制在 150 字以内，不要使用 Markdown 标题。"
        ),
        description="学习功能（单词讲解）的系统提示词",
    )
    max_history_messages: int = Field(
        default=20,
        ge=2,
        le=200,
        description="发送给模型的最大消息条数（含 system），超出时裁剪最早的历史",
    )
    stream: bool = Field(default=True, description="是否启用流式输出")

    # ---- Agent 与搜索 ----
    agent_max_steps: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Agent 最多执行几轮工具调用，超过后强制模型直接回答",
    )
    agent_system_prompt: str = Field(
        default=(
            "你是一个可以联网搜索的助手。凡是涉及最新信息、新闻、版本发布、"
            "事实核查，或用户明确要求搜索的问题，必须先调用 search_web 工具再回答；"
            "其他闲聊可以直接回答。拿到搜索结果后用中文简洁回答，并说明信息来自搜索。"
            "不要编造来源，也不要在没有依据时假装搜索过。"
            "回答使用纯文本，不要使用 Markdown 的加粗、标题等标记。"
        ),
        description="Agent 模式的系统提示词",
    )
    search_url: str = Field(
        default="https://api.deepseek.com/v1/tools/search",
        description="搜索工具接口地址（DeepSeek 搜索或兼容服务）",
    )
    search_count: int = Field(default=3, ge=1, le=10, description="默认返回的搜索结果条数")
    search_timeout: float = Field(default=30.0, gt=0, description="搜索请求超时（秒）")
    search_summary_limit: int = Field(
        default=500,
        ge=50,
        le=2000,
        description="单条搜索结果摘要的最大字符数，避免上下文过长",
    )

    # ---- 网络 ----
    request_timeout: float = Field(
        default=60.0, gt=0, description="单次请求超时时间（秒）"
    )

    # ---- 存储 ----
    db_path: str = Field(
        default="chat.db",
        description="SQLite 数据库文件路径；测试里指向临时文件或 :memory:",
    )

    # ---- HTTP 服务 ----
    server_host: str = Field(default="127.0.0.1", description="FastAPI 监听地址")
    server_port: int = Field(
        default=8000, ge=1, le=65535, description="FastAPI 监听端口"
    )
    frontend_dist: str = Field(
        default="",
        description="Vue 构建产物目录；空表示自动定位仓库根目录的 frontend/dist",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """返回全局唯一的配置实例。

    使用 ``lru_cache`` 而不是模块级单例，测试时可以用
    ``get_settings.cache_clear()`` 清空缓存后重新读取环境变量。
    """
    return Settings()


class ConfigError(RuntimeError):
    """配置不合法（例如环境变量取值越界）。"""


def load_settings() -> Settings:
    """读取配置；校验失败时转成可直接展示给用户的中文提示。"""
    try:
        return get_settings()
    except ValidationError as exc:  # 例如 CHATBOT_TEMPERATURE=5
        lines = ["配置有误，请检查 .env 或环境变量："]
        for err in exc.errors():
            field = ".".join(str(p) for p in err["loc"]) or "(整体)"
            lines.append(f"  - {field}: {err['msg']}")
        raise ConfigError("\n".join(lines)) from exc


def require_api_key(settings: Settings) -> str:
    """取出明文 API Key；缺失时抛出带操作指引的异常。"""
    if settings.api_key is None or not settings.api_key.get_secret_value().strip():
        raise ConfigError(
            "未检测到 API Key。\n"
            "请把 .env.example 复制为 .env，并填入：\n"
            "  CHATBOT_API_KEY=sk-你的密钥\n"
            "也可以直接设置环境变量 CHATBOT_API_KEY。"
        )
    return settings.api_key.get_secret_value()
