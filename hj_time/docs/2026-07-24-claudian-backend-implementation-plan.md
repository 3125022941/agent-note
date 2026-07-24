# Claudian 后端实现计划

**日期**：2026-07-24
**状态**：阶段 1 进行中
**关联设计**：`2026-07-23-claudian-langgraph-agent-design.md`

---

## 总览

4 个阶段，每阶段独立可验证。每阶段完成后跑测试 + git 提交。

| 阶段 | 产出 | 验证 |
|---|---|---|
| 1. Python 后端基础 | FastAPI + SQLModel + REST CRUD | `uv run pytest` 全绿，curl 能增删改查 |
| 2. LangGraph Agent + 对话持久化 | Agent 可多步调 tool，对话落库 | mock LLM 测试通过，历史可读 |
| 3. SSE 流式 + 飞书推送 | `/chat` SSE，飞书 webhook 推送 | SSE 事件流可见，飞书收到卡片 |
| 4. Flutter 端改造 | UI 接 API，废弃 Dart 三层 | 端到端跑通，旧测试改 mock API |

---

## 阶段 1：Python 后端基础（MVP）

### 1.1 项目初始化

- [ ] `cd hj_time && uv init backend --python 3.12`
- [ ] `cd backend && uv add fastapi uvicorn[standard] sqlmodel httpx pydantic-settings`
- [ ] `uv add --dev pytest pytest-asyncio respx`
- [ ] 写 `.python-version`（3.12）、`.env.example`、`.gitignore`
- [ ] `app/main.py`：FastAPI 入口 + CORS + lifespan 建表
- [ ] `app/config.py`：pydantic-settings 读 env（DATABASE_URL、DEEPSEEK_API_KEY、FEISHU_WEBHOOK_URL）
- [ ] `app/db.py`：SQLModel engine + session

### 1.2 数据模型 + repository

字段对齐 Flutter 端 `domain/`（item.dart / farm.dart / operation.dart），保证迁移无丢失。

- [ ] `models/item.py`：`Item`（含 externalEventId、lastImportedAt，与 Dart 一致）+ ItemType/ItemStatus/ItemSource 枚举
- [ ] `models/farm.py`：`FarmState`（单例 id=1，nutrients/growth_stage/is_visible）
- [ ] `models/operation.py`：`OperationLog`（kind + before/after JSON，对齐 Dart 的 OperationRecord）
- [ ] `models/conversation.py`：`Conversation` + `ConversationMessage`
- [ ] `models/config.py`：`AppConfig`（key/value）
- [ ] `repositories/`：item_repo / farm_repo / operation_repo / conversation_repo / config_repo，每个提供 async 方法
- [ ] `schemas/api.py`：Pydantic 请求/响应（ItemCreate/ItemUpdate/ItemOut/FarmOut/ConfigOut 等）

### 1.3 REST 端点

- [ ] `routes/items.py`：`GET /items`（filter status/type/date）、`POST /items`、`PATCH /items/{id}`、`DELETE /items/{id}`
- [ ] `routes/farm.py`：`GET /farm`、`PATCH /farm`
- [ ] `routes/config.py`：`GET /config`、`PUT /config`
- [ ] `routes/conversations.py`：`GET /conversations`、`GET /conversations/{id}`
- [ ] `main.py` 注册路由 + `GET /health`

### 1.4 测试

- [ ] `tests/conftest.py`：临时 SQLite + client fixture
- [ ] `tests/test_items.py`：CRUD + 过滤 + 只读保护
- [ ] `tests/test_farm.py`：单例读写 + 奖励逻辑
- [ ] `tests/test_config.py`：读写
- [ ] `tests/test_conversations.py`：列表 + 详情

### 1.5 验收

- `uv run pytest` 全绿
- `uv run uvicorn app.main:app --reload` 启动后，curl `/health` 返回 ok，curl `/items` 返回 `[]`

---

## 阶段 2：LangGraph Agent + 对话持久化

### 2.1 LLM provider
- [ ] `services/llm_factory.py`：`build_llm()`，DeepSeek 默认（langchain-deepseek）
- [ ] `uv add langchain langgraph langchain-deepseek`

### 2.2 Agent
- [ ] `agent/state.py`：AgentState TypedDict
- [ ] `agent/prompts.py`：system prompt（时间规则、tool 列表）
- [ ] `agent/nodes.py`：understand/plan/execute/respond
- [ ] `agent/graph.py`：StateGraph + conditional edges + recursion_limit
- [ ] `tools/`：create_item / update_item / delete_item / query_items / import_calendar / undo_last，绑定 repository

### 2.3 对话持久化
- [ ] `respond` 节点收尾：写 Conversation + ConversationMessage（user + assistant，含 tool_events）
- [ ] agent 启动注入：取最近 10 条历史拼到 messages
- [ ] `POST /chat`（非流式版，阶段 3 改 SSE）接收 conversation_id

### 2.4 测试
- [ ] `tests/test_tools.py`：每个 tool CRUD + 撤销
- [ ] `tests/test_agent.py`：mock LLM，单轮 + 多步场景
- [ ] `tests/test_conversation.py`：落库 + 上下文注入

---

## 阶段 3：SSE 流式 + 飞书推送

### 3.1 SSE
- [ ] `routes/chat.py`：`POST /chat` 改为 `text/event-stream`
- [ ] 事件类型：thinking / tool_call / tool_result / message / done / error
- [ ] LangGraph `astream` 驱动事件产出
- [ ] `tests/test_routes.py`：SSE 解析

### 3.2 飞书推送
- [ ] `services/feishu_notifier.py`：FeishuNotifier.send(title, content)，读 config webhook
- [ ] `services/reminder_scheduler.py`：APScheduler 每分钟扫描待提醒 item
- [ ] `uv add apscheduler`
- [ ] `main.py` lifespan 启动 scheduler
- [ ] `tests/test_feishu_notifier.py`：mock httpx

---

## 阶段 4：Flutter 端改造

### 4.1 API 层
- [ ] `lib/api/http_client.dart`、`lib/api/sse_client.dart`、`lib/api/dtos.dart`、`lib/api/planner_api_client.dart`

### 4.2 Controller + 页面
- [ ] `PlannerController` 改为消费 API + AgentEvent 流
- [ ] 对话页渲染 AgentEvent + 历史会话列表
- [ ] 设置页接 `/config`（provider、api key、飞书 webhook）

### 4.3 迁移 + 清理
- [ ] `bin/export_data.dart`：导出加密存储为 JSON
- [ ] `scripts/migrate_from_flutter.py`：导入到 SQLite
- [ ] 删除 `lib/domain/`、`lib/application/`、`lib/data/`、`lib/calendar/`
- [ ] 改造旧测试为 mock API

### 4.4 验收
- 端到端：发消息 → SSE 流式 → 数据写入 → UI 刷新 → 飞书收到提醒
- `flutter test` 全绿
