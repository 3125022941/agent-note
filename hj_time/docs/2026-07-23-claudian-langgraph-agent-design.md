# Claudian LangGraph Agent 架构重构设计

**日期**：2026-07-23
**状态**：设计已与用户确认方向，待写实现计划
**关联文档**：`2026-07-23-claudian-ui-soft-purple-design.md`（UI 保留）、`2026-07-23-claudian-deepseek-provider-design.md`（provider 迁移到 Python 端）
**前提**：用户确认放弃离线约束，引入 Python + LangGraph 后端，Flutter 只做 UI。完全自主 Agent，SSE 流式反馈。

---

## 1. 背景与目标

### 1.1 现状
当前 Flutter/Dart 单体应用，DeepSeek 已接入为默认 provider，但仅做单轮意图理解 + 用户确认写入。无多步推理、无自动 tool calling、无 RAG 能力。

### 1.2 目标
重构为 **Python + LangGraph 后端 + Flutter UI** 架构：
1. Python 后端用 LangGraph 构建完全自主 Agent，可多步推理、自动调 tool（创建/修改/删除/查询）、支持 RAG
2. SSE 流式实时返回 agent 执行过程，用户看到每一步
3. Flutter 端废弃 domain/application/data 三层，只做展示层，通过 REST + SSE 调 Python 后端
4. 数据层归 Python 端，SQLite 本地存储，为后续上云预留 PostgreSQL 切换路径
5. 保留刚完成的"柔和紫语" UI

### 1.3 非目标
- 不做云部署（本期本地 localhost，上云留后续）
- 不做多用户 / 认证体系（本期 localhost 无认证）
- 不做移动端原生推送（推送逻辑暂留 Flutter 端）
- 不做数据训练 / 个性化模型微调

---

## 2. 架构总览

```
┌─────────────────────────┐      SSE + REST       ┌──────────────────────────┐
│      Flutter UI         │  ←──────────────────→  │     Python Backend       │
│    (presentation)       │                        │                          │
│                         │                        │  FastAPI                 │
│  - 看板页 (board)       │                        │    ├─ /chat (SSE)        │
│  - 对话页 (chat)        │                        │    ├─ /items (REST)      │
│  - 农场页 (farm)        │                        │    ├─ /farm (REST)       │
│  - 设置页 (settings)    │                        │    └─ /config (REST)     │
│                         │                        │                          │
│  lib/api/               │                        │  LangGraph StateGraph    │
│   ├─ http_client.dart   │                        │    ├─ understand         │
│   ├─ sse_client.dart    │                        │    ├─ plan               │
│   └─ dtos.dart          │                        │    ├─ execute (tools)    │
│                         │                        │    └─ respond            │
│  lib/presentation/      │                        │                          │
│   (保留 + 改数据源)     │                        │  SQLite (SQLModel)       │
│                         │                        │    ├─ items              │
│                         │                        │    ├─ farm_state         │
│                         │                        │    └─ operation_log      │
│                         │                        │                          │
│                         │                        │  Tools                   │
│                         │                        │    ├─ create_item        │
│                         │                        │    ├─ update_item        │
│                         │                        │    ├─ delete_item        │
│                         │                        │    ├─ query_items        │
│                         │                        │    ├─ import_calendar    │
│                         │                        │    └─ undo_last          │
│                         │                        │                          │
│                         │                        │  LLM Provider            │
│                         │                        │    └─ DeepSeek (default) │
└─────────────────────────┘                        └──────────────────────────┘
```

### 2.1 通信协议
- **SSE**：`POST /chat` 流式返回 agent 执行步骤（`thinking` / `tool_call` / `tool_result` / `message` / `done` / `error` 事件）
- **REST**：`GET /items`、`POST /items`、`PATCH /items/{id}`、`DELETE /items/{id}`、`GET /farm`、`GET /config`、`PUT /config`
- 本地 `http://localhost:8000`，无认证；上云时加 Bearer token 中间件

---

## 3. Python 后端设计

### 3.1 项目结构

```
hj_time/backend/
├── pyproject.toml          # uv / poetry 依赖管理
├── .env.example            # DEEPSEEK_API_KEY=...
├── alembic/                # 数据库迁移
├── app/
│   ├── main.py             # FastAPI 入口
│   ├── config.py           # 配置（env + 文件）
│   ├── db.py               # SQLModel 引擎
│   ├── models/
│   │   ├── item.py         # PlannerItem ORM
│   │   ├── farm.py         # FarmState ORM
│   │   └── operation.py    # OperationLog（撤销用）
│   ├── schemas/
│   │   └── api.py          # Pydantic 请求/响应 schema
│   ├── repositories/
│   │   ├── item_repo.py
│   │   ├── farm_repo.py
│   │   └── operation_repo.py
│   ├── tools/
│   │   ├── create_item.py
│   │   ├── update_item.py
│   │   ├── delete_item.py
│   │   ├── query_items.py
│   │   ├── import_calendar.py
│   │   └── undo_last.py
│   ├── agent/
│   │   ├── graph.py        # LangGraph StateGraph 定义
│   │   ├── state.py        # AgentState TypedDict
│   │   ├── nodes.py        # understand/plan/execute/respond 节点
│   │   └── prompts.py      # system prompt
│   ├── routes/
│   │   ├── chat.py         # SSE 流式
│   │   ├── items.py        # REST CRUD
│   │   ├── farm.py
│   │   └── config.py
│   └── services/
│       ├── calendar_import.py  # 从 Flutter 迁移的日历导入逻辑
│       └── llm_factory.py      # provider 工厂（DeepSeek 默认）
├── tests/
│   ├── test_agent.py
│   ├── test_tools.py
│   ├── test_routes.py
│   └── test_migration.py
└── scripts/
    └── migrate_from_flutter.py  # 一次性数据迁移
```

### 3.2 数据模型（SQLModel）

```python
# models/item.py
class Item(SQLModel, table=True):
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid4()))
    type: ItemType           # calendar / todo / memo
    title: str
    scheduled_at: datetime | None
    duration_minutes: int | None
    time_zone: str
    priority: int | None
    recurrence: str | None
    status: ItemStatus       # open / completed
    tags: str                # JSON-encoded list
    source: ItemSource       # user / external_calendar / agent
    external_source_id: str | None
    external_removed_at: datetime | None
    is_read_only: bool = False
    created_at: datetime
    updated_at: datetime
    source_conversation_id: str | None

# models/farm.py
class FarmState(SQLModel, table=True):
    id: int = Field(primary_key=True, default=1)  # 单例
    nutrients: int
    growth_stage: int
    is_visible: bool

# models/operation.py
class OperationLog(SQLModel, table=True):
    id: str = Field(primary_key=True)
    operation_type: str       # create / update / delete / import
    item_id: str
    inverse_payload: str      # JSON，记录如何撤销
    created_at: datetime
```

### 3.3 LangGraph Agent

#### State 定义

```python
# agent/state.py
class AgentState(TypedDict):
    messages: list[BaseMessage]      # 完整对话历史
    user_input: str                  # 当前用户输入
    now: datetime                    # 当前时间（注入）
    time_zone: str
    planned_actions: list[ToolCall]  # LLM 规划的 tool calls
    executed_results: list[ToolResult]
    final_response: str | None
    error: str | None
```

#### Graph 拓扑

```python
# agent/graph.py
graph = StateGraph(AgentState)

graph.add_node("understand", understand_node)
graph.add_node("plan", plan_node)
graph.add_node("execute", execute_node)
graph.add_node("respond", respond_node)

graph.set_entry_point("understand")
graph.add_edge("understand", "plan")
graph.add_edge("plan", "execute")
graph.add_conditional_edges(
    "execute",
    lambda s: "plan" if s["needs_more_steps"] else "respond",
)
graph.add_edge("respond", END)
```

#### 节点职责

- **understand**：LLM 理解用户意图，判断需要哪些 tool
- **plan**：LLM 输出 tool calls（结构化 JSON，bind_tools）
- **execute**：并行执行 tool calls，结果写回 state
- **respond**：LLM 基于 tool 结果生成面向用户的回复；若需多步则回到 plan

#### Tools（LangGraph `@tool`）

每个 tool 返回结构化结果，供 SSE 推送：

```python
@tool
def create_item(title: str, type: str, scheduled_at: str | None, ...) -> dict:
    """创建一个计划项。scheduled_at 格式 ISO 8601。"""
    item = item_repo.create(...)
    operation_repo.log_create(item)
    farm_repo.award_for_completion_if_applicable(...)
    return {"status": "created", "item": item.dict()}

@tool
def query_items(status: str | None, type: str | None, date_range: ...) -> dict:
    """查询计划项。"""
    items = item_repo.query(...)
    return {"items": [i.dict() for i in items]}

@tool
def update_item(item_id: str, ...) -> dict: ...
@tool
def delete_item(item_id: str) -> dict: ...
@tool
def import_calendar() -> dict: ...
@tool
def undo_last() -> dict: ...
```

#### System Prompt 要点

```
你是 Claudian，用户的个人计划助手。当前时间 {now}，时区 {tz}。
你可以调用以下工具管理用户的计划：create_item / update_item / delete_item / query_items / import_calendar / undo_last。

规则：
- 时间含糊必须追问，不编造小时
- 相对时间（明天/下周）必须转换为绝对时间后调用 tool
- 创建/修改前可调用 query_items 检查冲突
- 复杂操作（批量删除/改期）执行后告知用户，可用 undo_last 撤销
- 回复简洁，用中文
```

### 3.4 SSE 流式协议

`POST /chat` 请求体：
```json
{"message": "帮我把明天的会议都改到下午", "conversation_id": "xxx"}
```

SSE 响应（`text/event-stream`）：
```
event: thinking
data: {"text": "用户要改期明天的会议..."}

event: tool_call
data: {"tool": "query_items", "args": {"date": "2026-07-24"}}

event: tool_result
data: {"tool": "query_items", "result": {"items": [...]}}

event: tool_call
data: {"tool": "update_item", "args": {"item_id": "abc", "scheduled_at": "..."}}

event: tool_result
data: {"tool": "update_item", "result": {"status": "updated"}}

event: message
data: {"text": "已把明天 2 个会议改到下午 14:00 和 15:00。"}

event: done
data: {}
```

每个事件对应 agent 执行的一个节点状态变化，由 LangGraph 的 `stream` 模式驱动。

### 3.5 LLM Provider

```python
# services/llm_factory.py
def build_llm(provider: str = "deepseek") -> BaseChatModel:
    if provider == "deepseek":
        return ChatDeepSeek(
            model="deepseek-v4-flash",
            api_key=os.getenv("DEEPSEEK_API_KEY"),
        )
    elif provider == "openai":
        return ChatOpenAI(model="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY"))
    raise ValueError(f"Unknown provider: {provider}")
```

`provider` 配置存 SQLite 的 `config` 表，设置页通过 `/config` API 读写。

### 3.6 数据库与迁移

- **SQLite**（本地）：`~/.claudian/claudian.db`
- **Alembic** 管理 schema 迁移
- **上云切换**：改 `DATABASE_URL` 环境变量为 PostgreSQL，Alembic 同样适用
- **一次性迁移脚本** `scripts/migrate_from_flutter.py`：
  1. 读 Flutter 的 `EncryptedFileRepository` 加密存储（需 Flutter 端导出 JSON 命令）
  2. 解密 → JSON
  3. 写入 SQLite

---

## 4. Flutter 端改造

### 4.1 代码清理

**废弃**（删除整个目录）：
- `lib/domain/`
- `lib/application/`
- `lib/data/`
- `lib/calendar/`
- `bin/claudian.dart`（CLI 改为调 API 的 Python CLI，或废弃）

**保留**：
- `lib/presentation/theme.dart`（柔和紫语主题）
- `lib/presentation/board_page.dart` / `chat_page.dart` / `farm_page.dart` / `planner_shell.dart` / `settings_page.dart`
- `lib/main.dart`（改造启动逻辑）

**新增**：
- `lib/api/http_client.dart`：REST 调用封装
- `lib/api/sse_client.dart`：SSE 流式监听
- `lib/api/dtos.dart`：Pydantic schema 对应的 Dart DTO
- `lib/api/planner_api_client.dart`：统一 API client

### 4.2 API Client 设计

```dart
// lib/api/planner_api_client.dart
class PlannerApiClient {
  PlannerApiClient({required this.baseUrl});
  final String baseUrl;

  // REST
  Future<List<ItemDto>> getItems({String? status, String? type});
  Future<ItemDto> createItem(CreateItemRequest req);
  Future<ItemDto> updateItem(String id, UpdateItemRequest req);
  Future<void> deleteItem(String id);
  Future<FarmStateDto> getFarmState();
  Future<ConfigDto> getConfig();
  Future<void> updateConfig(UpdateConfigRequest req);

  // SSE
  Stream<AgentEvent> chat(String message, {String? conversationId});
}
```

`AgentEvent` 是 sealed class，对应 SSE 事件类型：

```dart
sealed class AgentEvent {}
class ThinkingEvent extends AgentEvent { final String text; }
class ToolCallEvent extends AgentEvent { final String tool; final Map<String, dynamic> args; }
class ToolResultEvent extends AgentEvent { final String tool; final Map<String, dynamic> result; }
class MessageEvent extends AgentEvent { final String text; }
class DoneEvent extends AgentEvent {}
class ErrorEvent extends AgentEvent { final String message; }
```

### 4.3 Controller 改造

`PlannerController` 从 ChangeNotifier 保留，但内部数据源全部改为 API：

```dart
class PlannerController extends ChangeNotifier {
  PlannerApiClient api;
  List<ItemDto> items = [];
  FarmStateDto? farm;
  List<AgentEvent> currentAgentEvents = [];  // 当前对话的流式事件
  bool isAgentRunning = false;

  Future<void> refresh() async {
    items = await api.getItems();
    farm = await api.getFarmState();
    notifyListeners();
  }

  Future<void> sendMessage(String text) async {
    isAgentRunning = true;
    currentAgentEvents.clear();
    notifyListeners();
    try {
      await for (final event in api.chat(text)) {
        currentAgentEvents.add(event);
        notifyListeners();  // 每个事件都刷新 UI
      }
      // agent 完成后刷新数据
      await refresh();
    } finally {
      isAgentRunning = false;
      notifyListeners();
    }
  }

  Future<void> completeItem(String id) async {
    await api.updateItem(id, UpdateItemRequest(status: 'completed'));
    await refresh();
  }
}
```

### 4.4 对话页改造

对话页消息列表改为展示 `currentAgentEvents`：

- `ThinkingEvent` → 灰色小字 `💭 {text}`
- `ToolCallEvent` → 紫色 chip `🔧 调用 {tool}`
- `ToolResultEvent` → 灰色小字 `✓ {tool} 完成`
- `MessageEvent` → AI 气泡（最终回复）
- `DoneEvent` → 隐藏 loading

流式过程中显示 loading 指示器，完成后 `MessageEvent` 作为最终 AI 消息插入历史。

### 4.5 设置页改造

设置页通过 `/config` API 读写配置：

- Provider 选择：DeepSeek / OpenAI / 仅本地
- API Key 输入：调 `PUT /config` 写入后端
- 当前状态：显示 agent 是否可用、上次错误信息

### 4.6 降级提示

后端在 LLM 不可用时返回 `ErrorEvent`，前端显示错误提示条：
- `⚠️ 模型不可用：{error.message}`
- 用户可继续输入，但 agent 无法执行

---

## 5. 数据迁移

### 5.1 Flutter 端导出

在 Flutter 端临时加一个 `bin/export_data.dart` 命令：
- 读 `EncryptedFileRepository`
- 解密
- 输出 JSON 到 stdout 或文件

```json
{
  "items": [...],
  "farm_state": {...}
}
```

### 5.2 Python 端导入

`scripts/migrate_from_flutter.py`：
- 读导出的 JSON
- 映射字段到 SQLModel
- 写入 SQLite
- 验证数量一致

### 5.3 现有测试数据

Flutter 端测试用的 mock 数据（如 `board_filter_test.dart` 里的 items）改为用 Python 端的测试 fixtures。

---

## 6. 测试策略

### 6.1 Python 端
| 测试 | 内容 |
|---|---|
| `test_tools.py` | 每个 tool 的 CRUD + 撤销 |
| `test_agent.py` | LangGraph 单轮 + 多步场景（mock LLM） |
| `test_routes.py` | REST + SSE 端点（httpx + pytest-asyncio） |
| `test_migration.py` | 迁移脚本正确性 |

### 6.2 Flutter 端
| 测试 | 内容 |
|---|---|
| `test/api/planner_api_client_test.dart` | REST + SSE 解析（mock http） |
| `test/presentation/chat_page_test.dart` | AgentEvent 渲染（已改） |
| 现有 board/farm/settings 测试 | 数据源改 mock API |

### 6.3 端到端
- 启动 Python 后端 + Flutter app
- 发送消息 → 验证 SSE 流式 → 验证数据写入 → 验证 UI 刷新

---

## 7. 约束与兼容

### 7.1 保留的行为约束
- **时间含糊必须追问**：system prompt 强制
- **相对时间转绝对时间**：LLM 在 plan 节点完成转换
- **撤销可用**：`operation_log` 表 + `undo_last` tool
- **农场奖励**：完成事项后 `farm_repo.award_for_completion_if_applicable` 触发
- **外部日历只读**：`is_read_only` 标记的 item，update/delete tool 拒绝执行

### 7.2 放弃的约束
- **离线可用**：不再支持，需 Python 后端运行
- **本地优先**：不再适用，数据在后端
- **静默降级**：改为显式错误提示

### 7.3 Key 安全
- DeepSeek key 只在 Python 端，从环境变量或配置文件读
- Flutter 端不接触 key，通过 `/config` API 读写（后端存储时加密）
- 不写 key 到代码 / 日志 / 提交

---

## 8. 实现顺序（高层）

分 4 个阶段，每阶段独立可验证：

### 阶段 1：Python 后端基础（MVP）
1. 项目初始化（pyproject.toml + FastAPI + SQLModel + SQLite）
2. 数据模型 + repository
3. REST CRUD 端点
4. 基础测试

### 阶段 2：LangGraph Agent
5. LangGraph StateGraph + 节点
6. Tools 实现（绑定 repository）
7. LLM provider 接入（DeepSeek）
8. Agent 测试（mock LLM）

### 阶段 3：SSE 流式
9. SSE 端点 + 事件协议
10. LangGraph stream 模式接入
11. SSE 测试

### 阶段 4：Flutter 端改造
12. API client + DTOs
13. Controller 改造为 API 消费层
14. 对话页渲染 AgentEvent
15. 设置页接 `/config` API
16. 数据迁移脚本 + 端到端验证
17. 清理废弃 Dart 代码

---

## 9. 风险与缓解

| 风险 | 缓解 |
|---|---|
| LangGraph 多步执行可能死循环 | 设 `recursion_limit`（默认 10 步） |
| LLM 输出不合规 tool call | `respond` 节点兜底，异常转错误事件 |
| SSE 连接中断 | Flutter 端自动重连 + 显示断连提示 |
| 数据迁移丢失 | 迁移前后校验数量 + 保留原始加密文件备份 |
| Python 端未启动 | Flutter 启动时 health check，失败显示引导 |
| 上云后延迟 | 本期 localhost 不考虑，上云时加缓存 + 重试 |

---

## 10. 待定问题（实现阶段决定）

- SQLite 单例 FarmState 的并发更新（本期单用户无并发，暂不处理）
- conversation_id 的持久化（是否存历史对话，本期暂不存）
- 推送通知（Flutter 端保留还是迁到后端，本期暂留 Flutter）
- Python 进程如何随 Flutter app 启动（本期手动启动，后续考虑打包）
