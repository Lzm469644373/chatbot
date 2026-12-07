# 聊天机器人后端（FastAPI + SQLite）

> 本目录是仓库的 `backend/`，**以下命令都要在 `backend/` 目录下执行**
> （`chat.db` 与 `static/` 都相对本目录解析）。

把命令行聊天机器人改造成 **FastAPI HTTP 服务**：调用方通过 `session_id`
发起连续对话，会话与消息保存在 **SQLite** 中，重启服务后历史仍然存在，
并提供会话列表 / 消息记录 / 清空接口。
原有的命令行入口 `chat.py` 仍然可用，两者共用同一套配置与模型调用封装。

## 功能

- **HTTP 对话**：`POST /chat`，同一 `session_id` 自动带上历史，不同会话互不串话。
- **流式输出**：`POST /chat/stream`，调用模型时 `stream=True`，用 `StreamingResponse`
  边生成边返回；结束后把完整回复写进历史。
- **SQLite 持久化**：会话与消息存在 `chat.db`（`sessions` + `messages` 两张表），
  服务重启后通过 API 查到的结果和重启前一致。
- **SQLAlchemy ORM**：`ChatSession` / `ChatMessage` 两个声明式模型映射两张表，
  存储层不再手写 SQL；旧 `chat.db` 可直接打开，无需迁移。
- **会话管理**：`GET /sessions`、`GET /sessions/{id}/messages`、`DELETE /sessions/{id}`。
- **网页界面**：优先托管 Vue 构建产物 `../frontend/dist`（Router + Pinia），
  没有构建产物时退回旧版 `static/index.html`；SPA 深链刷新由后端 fallback。
- **学习功能**：`POST /study/word`，输入英文单词返回词性、释义和例句。
- **Agent 模式**：`POST /agent`，模型可调用 `search_web` 工具联网搜索，
  返回 `reply` + `steps`（搜索过程）+ `sources`（去重后的来源链接）。
- **配置集中管理**：`config.py` + `pydantic-settings`，`.env` 覆盖，业务代码无硬编码；
  `api_key` 用 `SecretStr` 包装，接口响应里不会出现密钥。
- **错误处理**：空消息 422、不存在的会话 404、没配 Key 503、模型服务异常 502。
- **离线测试**：pytest + FastAPI `TestClient`，模型客户端用假对象注入，不联网。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 准备配置
cp .env.example .env          # Windows: copy .env.example .env
# 编辑 .env，至少填写 CHATBOT_API_KEY

# 3. 启动服务（监听地址与端口来自 config.py）
python -m app
# 或：uvicorn app.main:app --reload
```

启动后：

- 打开 <http://127.0.0.1:8000> 就是聊天页面（前端由后端托管）
- 打开 <http://127.0.0.1:8000/docs> 是自动生成的接口文档（Swagger UI）

Windows 也可以直接双击 `run_server.bat`。

首次启动会自动创建 `chat.db` 并建表（文件不存在时由 SQLite 创建）；
数据库文件已在 `.gitignore` 里，不会被提交。

命令行版本仍然可以运行：

```bash
python chat.py
```

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/chat` | 普通对话，一次性返回完整回复 |
| `POST` | `/chat/stream` | 流式对话，逐块返回纯文本 |
| `GET` | `/sessions` | 查看所有会话 ID |
| `GET` | `/sessions/{session_id}/messages` | 查看某个会话的消息记录（可选 `keyword` 过滤） |
| `DELETE` | `/sessions/{session_id}` | 清空某个会话 |
| `POST` | `/study/word` | 学习功能：单词讲解 |
| `POST` | `/agent` | Agent 对话：可调用搜索工具，返回步骤与来源 |
| `GET` | `/health` | 健康检查（不调用模型） |

### 对话

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"u1","message":"你好，我叫小明"}'
```

```json
{"session_id": "u1", "reply": "你好，小明！有什么可以帮你的吗？"}
```

再问一轮，历史会自动带上：

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id":"u1","message":"我叫什么名字？"}'
```

### 会话管理

```bash
curl http://127.0.0.1:8000/sessions
# {"sessions": ["u1"]}

curl http://127.0.0.1:8000/sessions/u1/messages
# {"session_id":"u1","messages":[{"role":"user","content":"你好，我叫小明"},
#                               {"role":"assistant","content":"你好，小明！..."}]}

curl -X DELETE http://127.0.0.1:8000/sessions/u1
# 204 No Content；之后再查该会话返回 404
```

### 关键词查找历史消息

`GET /sessions/{session_id}/messages` 支持可选的 `keyword` 参数：

```bash
# 完整历史
curl http://127.0.0.1:8000/sessions/u1/messages

# 只返回当前会话中内容包含「Python」的消息，顺序与原历史一致
curl "http://127.0.0.1:8000/sessions/u1/messages?keyword=Python"
```

- 关键词只在该 `session_id` 内查找，不会串到别的会话；
- 不传（或传空白）返回完整历史；
- 没有匹配时返回 `{"session_id": "...", "messages": []}`，会话不存在仍然是 404。

### 流式对话

请求体与 `/chat` 完全一样，响应是**逐块返回的纯文本**（不是 JSON），适合边收边显示：

```bash
curl -N -X POST http://127.0.0.1:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"session_id":"u1","message":"用三句话介绍 Python"}'
```

```text
Python 是一种简洁易读的编程语言。它常用于数据分析、Web 和人工智能。它的社区和第三方库非常丰富。
```

> 客户端断开时，已经生成的部分也会被保存到历史里。

### 学习功能：单词讲解

```bash
curl -X POST http://127.0.0.1:8000/study/word \
  -H "Content-Type: application/json" \
  -d '{"word":"resilient"}'
```

```json
{
  "word": "resilient",
  "explanation": "resilient：形容词，有韧性的、能迅速恢复的。例句：She stayed resilient after the setback. 她在挫折之后依然坚韧。"
}
```

这个接口独立于会话，不写入任何 `session_id` 的历史；提示词由
`CHATBOT_STUDY_SYSTEM_PROMPT` 配置，想换成「英语纠错」「学习小测」只要改提示词和请求字段。

## Agent 模式（工具调用）

`POST /agent` 的请求体与 `/chat` 相同，但模型可以调用 `search_web` 查最新信息：

```bash
curl -X POST http://127.0.0.1:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"session_id":"u1","message":"最近 DeepSeek 有什么新模型？"}'
```

```json
{
  "session_id": "u1",
  "reply": "根据搜索结果，……",
  "steps": [{"type": "search", "query": "DeepSeek 新模型", "count": 3}],
  "sources": [{"title": "…", "url": "https://…"}]
}
```

循环逻辑（`app/agent.py`）：

1. 会话历史 + 本轮问题 + `search_web` 工具定义发给模型；
2. 模型返回 `tool_calls` 时执行搜索，把结果作为 `role: "tool"` 追加；
3. 再次请求模型，直到没有新的 `tool_calls`；
4. 最多 `CHATBOT_AGENT_MAX_STEPS`（默认 5）轮，超出后强制模型无工具直接回答。

- 搜索失败不会 500：错误作为工具结果回传，模型降级回答；
- 同一 URL 去重，`summary` 截断到 `CHATBOT_SEARCH_SUMMARY_LIMIT`；
- 只有成功拿到最终回答才写入历史，失败不会留下半轮对话；
- 模型超时 / 空回复返回 502，提示语可读。

## 网页界面

前端是 `frontend/` 里的 Vue 3 单页应用（Vue Router + Pinia），先构建再由后端托管：

```bash
cd ../frontend
npm install
npm run build          # 产物在 frontend/dist
# 然后回到 backend 启动服务
python -m app          # 打开 http://127.0.0.1:8000
```

- 有 `frontend/dist` 时：`/assets` 挂载静态资源，其余路径 fallback 到 `index.html`，
  刷新 `/chat/u1` 不会 404；
- 没有构建产物时：退回 `static/index.html`（旧版单页），保证 `GET /` 仍可用；
- `/chat`、`/sessions`、`/docs` 等 API 路由先注册，不会被 fallback 吞掉。

前端开发时用 Vite 的 5173 端口 + `/api` 代理，不需要每次 build（见仓库根 README）。

### 错误约定

| 情况 | 状态码 |
| --- | --- |
| `message` 为空 / 全空白，或缺少字段 | `422` |
| `session_id` 为空 / 全空白 | `422` |
| `word` 为空 / 全空白 | `422` |
| 查询或删除不存在的会话 | `404` |
| 没有配置 `CHATBOT_API_KEY` | `503` |
| 模型服务连接失败 / 返回错误 | `502` |

## 数据库设计

会话数据存放在 SQLite 文件（默认 `chat.db`）里，由 `app/db.py` 在启动时自动建表。
拆成两张表，消息通过外键指向会话——没有把整轮对话序列化成 JSON 塞进单个字段。

```mermaid
erDiagram
    SESSIONS {
        TEXT id PK "会话 ID，由调用方提供"
        TEXT created_at "创建时间，默认 datetime('now')"
    }
    MESSAGES {
        INTEGER id PK "自增主键"
        TEXT session_id FK "所属会话，ON DELETE CASCADE"
        TEXT role "user 或 assistant"
        TEXT content "消息正文"
        TEXT created_at "写入时间，默认 datetime('now')"
    }
    SESSIONS ||--o{ MESSAGES : "包含"
```

对应的建表语句（与上图字段、类型、主外键一致）：

```sql
CREATE TABLE sessions (
    id         TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role       TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

- 删除会话时，`messages` 里的记录通过 `ON DELETE CASCADE` 一起删除。
- 读写全部集中在 `app/store.py`，路由层只调用 `append / append_turn / get / list_ids / delete`，
  以后换成 MySQL / PostgreSQL 不需要改路由。
- `*.db` 已写入 `.gitignore`，仓库里不保存数据库文件；测试用临时目录里的库。

## ORM 模型（SQLAlchemy 2.x）

表结构没有变，只是把 `sqlite3` 手写 SQL 换成 SQLAlchemy 2.x 声明式模型，
所以第四次作业留下的 `chat.db` 可以直接打开，不需要迁移。

| ORM 类 | 对应表 | 字段与关系 |
| --- | --- | --- |
| `ChatSession`（`app/models.py`） | `sessions` | `id`（主键）、`created_at`；`messages` 一对多 |
| `ChatMessage`（`app/models.py`） | `messages` | `id`（主键，自增）、`session_id`（外键 → `sessions.id`）、`role`、`content`、`created_at`；`session` 多对一 |

- 关系用 `relationship(back_populates=...)` 双向绑定；`ChatSession.messages` 设了
  `cascade="all, delete-orphan"`，数据库层还有 `ON DELETE CASCADE` 兜底。
- **不会清空旧数据**：启动时 `Base.metadata.create_all()` 只补建缺失的表，不 `DROP`、不清空。
  `tests/test_db.py::test_reads_legacy_database_created_by_previous_version` 用第四次作业的
  建表 SQL 造了一个旧库，验证 ORM 能直接读出记录。
- **事务**：`SessionStore.append_turn()` 在同一个 Session 里提交「用户消息 + 助手回复」，
  任何一条失败都会整体回滚；`test_failed_turn_rolls_back_and_keeps_old_history` 覆盖了这个场景。
- 每次数据库操作都 `with self._session_factory() as db:` 开一个短生命周期 Session，用完自动关闭。

### 一条 ORM 查询与对应的 SQL

关键词查询（`app/store.py` 的 `SessionStore.get`）：

```python
stmt = (
    select(ChatMessage)
    .where(ChatMessage.session_id == session_id)
    .where(ChatMessage.content.contains(keyword, autoescape=True))
    .order_by(ChatMessage.id)
)
messages = db.scalars(stmt).all()
```

SQLAlchemy 把它编译成下面这条 SQL（参数是绑定的，不是字符串拼接）：

```sql
SELECT messages.id, messages.session_id, messages.role, messages.content, messages.created_at
FROM messages
WHERE messages.session_id = :session_id_1
  AND (messages.content LIKE '%' || :content_1 || '%' ESCAPE '/')
ORDER BY messages.id;
```

两者的关系：ORM 表达式是「用 Python 对象描述 SQL」——`select(ChatMessage)` 对应 `SELECT 列`，
`.where()` 对应 `WHERE`，`contains()` 对应 `LIKE '%...%'`，`order_by()` 对应 `ORDER BY`。
`autoescape=True` 会把关键词里的 `%`、`_` 转义并加上 `ESCAPE '/'`，避免用户输入被当成通配符；
SQLAlchemy 负责生成列名和绑定参数，所以既保留了 SQL 的表达能力，又不用手写易错的字符串 SQL。

## 配置项

全部配置位于 `config.py` 的 `Settings`，环境变量统一带 `CHATBOT_` 前缀。

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `CHATBOT_API_KEY` | 无（必填） | API Key，`SecretStr` 存储 |
| `CHATBOT_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容接口地址 |
| `CHATBOT_MODEL` | `deepseek-chat` | 模型名称 |
| `CHATBOT_TEMPERATURE` | `0.7` | 采样温度，必须在 0~2 之间 |
| `CHATBOT_MAX_TOKENS` | 空 | 单次回复上限，空表示用服务端默认 |
| `CHATBOT_SYSTEM_PROMPT` | 内置提示词 | 助手人设 |
| `CHATBOT_STUDY_SYSTEM_PROMPT` | 内置提示词 | 学习功能（单词讲解）的提示词 |
| `CHATBOT_MAX_HISTORY_MESSAGES` | `20` | 发送给模型的最大条数（含 system） |
| `CHATBOT_STREAM` | `true` | 命令行模式是否流式输出 |
| `CHATBOT_REQUEST_TIMEOUT` | `60` | 请求超时（秒） |
| `CHATBOT_AGENT_MAX_STEPS` | `5` | Agent 最多工具调用轮数 |
| `CHATBOT_AGENT_SYSTEM_PROMPT` | 内置提示词 | Agent 模式系统提示词 |
| `CHATBOT_SEARCH_URL` | `https://api.deepseek.com/v1/tools/search` | 搜索接口地址 |
| `CHATBOT_SEARCH_COUNT` | `3` | 默认搜索结果条数 |
| `CHATBOT_SEARCH_TIMEOUT` | `30` | 搜索超时（秒） |
| `CHATBOT_SEARCH_SUMMARY_LIMIT` | `500` | 单条摘要最大字符数 |
| `CHATBOT_DB_PATH` | `chat.db` | SQLite 数据库文件路径 |
| `CHATBOT_SERVER_HOST` | `127.0.0.1` | HTTP 服务监听地址 |
| `CHATBOT_SERVER_PORT` | `8000` | HTTP 服务监听端口 |

优先级：环境变量 > `.env` > 字段默认值。

## 项目结构

```
backend/
├── app/                    # FastAPI 服务
│   ├── main.py             # create_app()：路由、异常处理、/health、静态页面挂载
│   ├── deps.py             # 依赖注入：配置 / 会话存储 / 模型客户端
│   ├── schemas.py          # 请求与响应模型（空消息在这里被拒绝）
│   ├── models.py           # SQLAlchemy ORM：ChatSession / ChatMessage
│   ├── db.py               # Engine、Session 工厂、create_all（不删旧表）
│   ├── store.py            # ORM 会话存储（路由只调用这里）
│   ├── service.py          # 业务逻辑：取历史 → 调模型 → 写历史
│   ├── agent.py            # Agent 循环：工具定义、tool_calls、强制收口
│   ├── search.py           # search_web：DeepSeek 联网搜索（失败降级）
│   ├── routers/
│   │   ├── chat.py         # POST /chat、POST /chat/stream
│   │   ├── sessions.py     # 会话管理接口
│   │   ├── study.py        # POST /study/word
│   │   └── agent.py        # POST /agent
│   └── __main__.py         # python -m app
├── config.py               # 配置模型 + get_settings()（lru_cache）
├── conversation.py         # system 消息、历史裁剪（CLI 与 API 共用）
├── llm.py                  # 构造客户端 / 发起请求 / 解析响应
├── chat.py                 # 命令行主循环
├── tests/
│   ├── conftest.py         # 隔离环境变量 + 假客户端与 app 夹具
│   ├── test_config.py      # 配置解析、越界校验、SecretStr 掩码
│   ├── test_llm.py         # mock client，断言传参
│   ├── test_api_chat.py    # 连续对话、会话隔离、空消息、单词讲解
│   ├── test_api_sessions.py# 会话列表、消息记录、清空、404
│   ├── test_api_stream.py  # stream=True、流式内容、流式后写入历史
│   ├── test_agent.py       # Agent 工具调用、搜索降级、失败不留历史、最大轮数
│   └── test_db.py          # 建表、历史连续、隔离、级联删除、重开库仍在
├── static/
│   └── index.html          # 聊天页面（由后端挂载到 /）
├── docs/                   # 运行与测试证据
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── run.bat                 # 一键启动命令行版
└── run_server.bat          # 一键启动 API 服务
```

## 测试

测试完全离线，不需要真实 API Key，也不会发起网络请求：

```bash
pytest
```

| 文件 | 测什么 |
| --- | --- |
| `tests/test_config.py` | 默认值正确、环境变量覆盖、`CHATBOT_TEMPERATURE=5` 抛 `ValidationError`、`SecretStr` 不泄露明文 |
| `tests/test_llm.py` | mock client 后断言 `model` / `temperature` / `messages` / `stream=True` |
| `tests/test_api_chat.py` | 同一会话能连续对话、不同会话历史互不混用、空消息被拒绝、学习功能可调用 |
| `tests/test_api_sessions.py` | 能查看会话列表与消息记录、清空后不再返回、不存在的会话 404 |
| `tests/test_api_stream.py` | 模型收到 `stream=True`、流式内容正确返回、结束后完整写入历史 |
| `tests/test_db.py` | 建表成功、同一会话历史连续、不同会话隔离、删除会话后消息级联消失、重新打开数据库数据仍在、旧库兼容、事务回滚 |
| `tests/test_api_web.py` | `GET /` 返回 index.html、页面不含 Key、挂载静态目录后 `/chat` 与 `/docs` 仍正常 |
| `tests/test_api_search.py` | 不传关键词返回完整历史、传入后只返回当前会话的匹配消息且顺序不变、无匹配返回空列表、未知会话 404 |
| `tests/test_agent.py` | 工具调用与来源去重、搜索失败降级、无工具直接回答、失败不留半轮历史、最大轮数强制收口 |

## 设计说明

1. **为什么存储单独成 `app/store.py`**：路由层只调用存储接口，第三次作业把内存字典换成
   SQLite 时只改了这个文件；以后换 MySQL / PostgreSQL 同样不用动路由。
2. **为什么用 `create_app()` 工厂 + 依赖注入**：测试里传入假的 `Settings`、`SessionStore`、
   假客户端即可，完全不碰网络和真实 `.env`。
3. **为什么先调模型再写历史**：调用失败时不会在会话里留下「有提问没回答」的半截记录。
4. **为什么同步路由**：模型 SDK 是同步的，FastAPI 会把 `def` 路由放进线程池，不阻塞事件循环；
   数据库层用「每次操作一个短生命周期 Session」保证线程安全，不共享连接。
5. **为什么用 ORM**：表结构写进模型，查询用 `select()` 表达式而不是字符串 SQL，字段改名时
   更容易发现问题；`create_all` 只补建缺失的表，第四次作业的旧库可以直接用。
6. **为什么启动时才建表**：建表放进 lifespan 而不是 import 阶段，`import app.main` 不会凭空
   生成 `chat.db`，测试也能用临时目录里的库。
7. **为什么流式接口先建流、再返回响应**：`create_completion` 放在 `StreamingResponse`
   之前调用，连接失败 / Key 无效还能返回正常的 502/503；放进生成器里，响应头已经发出，
   就只能断开连接了。
8. **流式为什么也能保存历史**：生成器用 `finally` 把已收到的分片拼起来写入，
   正常结束、模型报错、客户端断开三种情况都不会漏存。
9. **学习功能为什么不进会话**：`/study/word` 是独立的一问一答，写入会话反而会污染聊天上下文；
   需要多轮追问时，调用方可以改用 `/chat` 并自己拼提示词。
10. **为什么静态目录最后挂载**：Starlette 按注册顺序匹配，`app.mount("/")` 会兜住所有未命中的
    路径；放在路由之后，`/chat`、`/sessions` 先匹配，页面只在没有接口命中时兜底。
11. **为什么事务放在 `append_turn`**：用户消息和助手回复必须同生共死；两条记录在同一个 Session
    里 commit，失败时 rollback，不会留下「只有提问没有回复」的半轮对话。
12. **Agent 为什么要限制轮数**：模型可能反复调用工具；`CHATBOT_AGENT_MAX_STEPS` 兜底，
    超出后追加一条「不要再调用工具」的指令再请求，保证请求一定会结束。

## 开发流程

仓库采用功能分支 + PR 的方式迭代，`main` 分支受保护：

- `feat/fastapi-chat-sessions`：FastAPI 骨架、对话接口、会话管理
- `feat/fastapi-stream-study`：流式输出、学习功能、流式测试
- `feat/db-persistence`：会话存储改为 SQLite + 数据库测试
- `feat/web-frontend`：聊天页面 + 静态托管 + 前端测试
- `feat/orm-store`：SQLAlchemy ORM 模型与存储模块重构
- `feat/message-search`：历史消息关键词查询、测试与文档
- `feat/agent-loop`：Agent 工具调用循环 + 搜索工具 + 测试
- `main`：只通过 PR 合并

提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/)：

```
feat: 新增 FastAPI 对话接口
test: 新增会话管理离线测试
docs: 补充接口调用说明
```
