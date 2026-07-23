# Claudian Planner 对话体验 v1：设计规格

**日期：** 2026-07-23  
**状态：** 已获用户确认，待用户审阅  
**所属项目：** Claudian Planner  
**应用路径：** `hj_time/apps/claudian_planner`  
**目标：** 把当前“规则命令 + 确认卡”的最小 MVP 升级为可感知的聊天体验，让用户发送后能看到自己的消息、Agent 回复、确认卡、保存结果和错误提示。

## 1. 背景

当前 MVP 已支持本地加密存储、看板、确认卡、撤销、本地提醒、轻量农场和 `.ics` 只读导入。但对话页体验很弱：发送消息后没有用户气泡，也没有聊天历史；解析器只支持少量固定格式；异常主要通过终端暴露。用户会感觉“消息没有发送出去”，也会误以为系统已经接入大模型。

本阶段目标不是立即接入大模型，而是先把本地对话闭环做好：用户输入、系统反馈、确认、保存、失败提示都要在聊天界面中可见。

## 2. 首版范围

### 包含

- 聊天记录：用户消息和 Agent 回复以气泡形式展示。
- 确认卡嵌入聊天流，而不是替换整个对话区域。
- 发送后立即显示用户消息，避免“没发送出去”的感觉。
- 保存中状态：确认按钮显示“保存中...”，并禁用重复点击。
- 保存成功回复：“已加入你的计划。”
- 保存失败回复：重复事项、保存异常、解析失败都转为 Agent 文本反馈。
- 更宽松的中文本地解析。
- 预留解释器接口，未来接入大模型时不重写聊天 UI。

### 不包含

- 本阶段不接 OpenAI API 或其他大模型 API。
- 不做联网模型调用、API Key 设置、模型计费提示。
- 不做长期会话记忆或多轮任务规划。
- 不做自动写入；所有新增、修改、删除仍必须确认。
- 不做复杂自然语言日期系统；仅覆盖高频中文表达。

## 3. 用户体验

### 发送消息

用户在输入框中输入后，按 Enter 或点击“发送”，消息立即作为右侧用户气泡出现。输入框清空。Agent 随后追加左侧回复。

示例：

```text
用户：明天下午三点买药
Agent：我理解为：明天下午 3:00 买药。请确认。
[确认卡]
```

### 确认卡

确认卡显示：

- 类型：日程 / 待办 / 备忘
- 标题
- 时间和时区（如果有）
- 确认按钮
- 取消按钮

用户点击确认后：

```text
Agent：已加入你的计划。
```

如果用户重复确认或该 draft 已经存在：

```text
Agent：这条计划已经存在，我没有重复创建。
```

如果取消：

```text
Agent：已取消，没有写入计划。
```

### 解析失败或信息不足

如果表达不完整，Agent 用聊天气泡追问，而不是只替换页面内容。

```text
用户：提醒我交房租
Agent：我还需要具体时间，比如“明天 9 点提醒我交房租”。
```

## 4. 本地中文解析增强

新增高频表达支持：

- `明天上午开会`：时间不明确，追问具体几点。
- `明天下午三点买药`：解析为明天 15:00。
- `今晚 8 点健身`：解析为今天 20:00。
- `下午三点提醒我买药`：解析为今天 15:00；如果当前时间已过，追问或提示需要日期。
- `下周一 10 点开会`：解析为下一个周一 10:00。
- `帮我记一下护照在抽屉里`：解析为备忘。
- `提醒我明天交房租`：缺具体时间，追问。
- `买菜`：默认解析为待办。

解析原则：

- 能确定标题但不能确定时间时，不创建日程，改为追问。
- 普通短句默认作为待办，降低挫败感。
- 涉及写入的结果仍必须走确认卡。
- 解析后的相对时间必须展示具体时间和设备时区。

## 5. 架构

新增对话层概念：

```text
ChatPage
  ↓
PlannerController
  ↓
ConversationInterpreter
  ├─ LocalRuleInterpreter（本阶段实现）
  └─ FutureModelInterpreter（未来扩展）
  ↓
DraftParser / PlannerService / PlannerRepository
```

### 组件职责

- `ConversationMessage`：聊天消息模型，包含 id、role、text、timestamp、optional draft。
- `ConversationRole`：`user | assistant | system`。
- `ConversationInterpreter`：把用户输入转换为 Agent 回复和可确认草案。
- `LocalRuleInterpreter`：本阶段本地规则解释器，封装现有 `DraftParser` 和新增中文规则。
- `PlannerController`：维护消息列表、待确认 draft、发送状态、保存状态和错误反馈。
- `ChatPage`：只负责渲染消息气泡、确认卡和输入框，不直接操作存储。

## 6. 数据流

1. 用户发送文本。
2. Controller 立即追加用户消息。
3. Controller 调用 `ConversationInterpreter.interpret()`。
4. Interpreter 返回 Agent 回复，可能包含 `DraftReady`。
5. Controller 追加 Agent 消息；如果有 draft，则在该消息下展示确认卡。
6. 用户确认。
7. Controller 调用 `PlannerService.create()`。
8. 成功后追加“已加入你的计划。”，清除待确认状态，刷新看板快照。
9. 失败时追加错误说明，不让异常冒泡到 Flutter runtime。

## 7. 错误处理

- 空消息：不发送，不追加气泡。
- 重复 draft：追加“这条计划已经存在，我没有重复创建。”。
- 保存失败：追加“保存失败，请稍后再试。”。
- 解析失败：追加可操作追问示例。
- 确认中重复点击：按钮禁用，Controller 防重入。
- 取消确认：追加“已取消，没有写入计划。”。

## 8. 测试策略

- Controller 单元测试：发送消息会追加用户气泡和 Agent 回复。
- Controller 单元测试：确认成功会追加保存成功消息。
- Controller 单元测试：重复 draft 不抛异常，并追加不重复创建提示。
- Parser/Interpreter 单元测试：覆盖新增中文表达。
- Widget 测试：ChatPage 显示用户气泡、Agent 气泡和嵌入确认卡。
- Widget 测试：确认中按钮显示“保存中...”且不可重复点击。
- 回归测试：现有看板、农场、CLI、日历导入不受影响。

## 9. 验收标准

1. 用户发送消息后，聊天区立即显示用户消息。
2. Agent 必须以气泡形式回复解析结果、追问、成功或失败。
3. 确认卡嵌入聊天流，不再替换整个对话区域。
4. 重复确认或重复 draft 不会抛 Flutter runtime 未处理异常。
5. 高频中文表达能被解析，普通短句默认作为待办。
6. 信息不足时 Agent 追问，而不是静默失败。
7. 所有写入仍必须确认。
8. 全量测试、静态分析和 Linux debug 构建通过。

## 10. 后续扩展

完成本地对话体验后，再设计大模型接入：

- API Key 设置与本地保存。
- 模型结构化输出 schema。
- 模型不可用时回退到 `LocalRuleInterpreter`。
- 隐私提示：用户明确开启前不把计划内容发送到远端。
## 11. Implementation Note

Conversation v1 is implemented with `LocalRuleInterpreter`; it provides visible chat feedback and broader deterministic Chinese parsing, but it does not call a remote model. Future model support should implement the same `ConversationInterpreter` interface and preserve confirmation-before-write behavior.
