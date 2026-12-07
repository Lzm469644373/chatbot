# Agent 聊天助手（Vue 3 + FastAPI）

一个可以从网页使用的 Agent 聊天应用：后端是 FastAPI + SQLAlchemy ORM + SQLite，
模型可以调用 `search_web` 工具联网搜索；前端是 Vue 3 单页应用，用 Vue Router 管理页面、
Pinia 管理会话 / 消息 / Agent 状态，构建后由 FastAPI 在 8000 端口同源托管。

```
chatbot/
├── backend/     # FastAPI + SQLAlchemy + SQLite + Agent 循环
├── frontend/    # Vue 3 + Vite + Vue Router + Pinia
└── docs/        # 软件设计说明书 + 界面截图
```

## 快速开始

### 1. 后端（必须进入 backend/ 目录）

```bash
cd backend
pip install -r requirements.txt
copy .env.example .env        # Windows；Linux/macOS 用 cp
# 编辑 .env，填写 CHATBOT_API_KEY
python -m app                 # http://127.0.0.1:8000
```

### 2. 前端开发模式（可选，改前端时用）

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

开发时 Vite 会把 `/api` 代理到 `http://127.0.0.1:8000`，改代码有热更新。

### 3. 生产模式：由后端托管前端

```bash
cd frontend
npm install
npm run build                 # 产物在 frontend/dist（已 gitignore）

cd ../backend
python -m app                 # 浏览器打开 http://127.0.0.1:8000
```

`app/main.py` 会优先托管 `frontend/dist`，并对 `/chat/u1` 这类前端路由做 SPA fallback；
没有构建产物时退回旧版 `backend/static/index.html`，所以只跑后端也不会白屏。

## 功能

- **普通对话 / 流式对话**：`POST /chat`、`POST /chat/stream`（`stream=True`，逐块返回）
- **会话管理**：`GET /sessions`、`GET /sessions/{id}/messages`（支持 `?keyword=`）、`DELETE`
- **Agent 模式**：`POST /agent`，模型调用 `search_web`，返回 `reply` + `steps` + `sources`
- **持久化**：SQLite + SQLAlchemy ORM，重启后历史仍在；旧 `chat.db` 直接兼容
- **前端**：
  - 路由：`/chat/:sessionId?`、`/about`（会话管理）、404
  - 会话列表 / 新建 / 切换 / 删除，切换时加载历史
  - 普通聊天走流式渲染；Agent 模式展示搜索步骤与来源链接
  - 发送中禁用、可停止、自动滚动、窄屏自适应
- **安全**：Key 只在后端读取，页面与接口响应里都不出现

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/chat` | 普通对话 |
| POST | `/chat/stream` | 流式对话（纯文本分块） |
| POST | `/agent` | Agent 对话（工具调用 + steps + sources） |
| GET | `/sessions` | 会话 ID 列表 |
| GET | `/sessions/{id}/messages` | 历史消息，可选 `keyword` |
| DELETE | `/sessions/{id}` | 删除会话 |
| POST | `/study/word` | 学习功能：单词讲解 |
| GET | `/health` | 健康检查 |

接口文档：<http://127.0.0.1:8000/docs>

## 测试

```bash
cd backend
pytest -v
# 48 passed（离线，mock 模型与搜索，不需要真实 Key）
```

## 文档

- 软件设计说明书：[`docs/软件设计说明书.md`](docs/软件设计说明书.md)
- 界面截图：[`docs/images/`](docs/images/)

## 仓库卫生

`.gitignore` 已忽略 `.env`、`*.db`、`node_modules/`、`dist/`、`__pycache__/` 等，
仓库里不会提交依赖目录、构建产物、密钥或数据库文件。

## 开发流程

`main` 分支受保护，功能改动走「功能分支 → PR」，提交信息遵循
[Conventional Commits](https://www.conventionalcommits.org/)。
