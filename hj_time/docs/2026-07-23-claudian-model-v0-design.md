# Claudian Planner 模型 v0 设计

## 目标

尽早把大模型加入对话计划体验，让用户可以用自然中文描述日程、备忘和待办，而不是被本地固定格式限制。模型 v0 只负责“理解与结构化”，不直接写入数据；所有写入仍必须经过用户确认。

## 范围

本次做两件事：

1. 修复当前对话交互问题：旧确认卡不应继续可操作；新对话应更像连续聊天；“明天下午我要浇花”这类无具体小时的表达不应被机械丢弃。
2. 接入 OpenAI Responses API 的模型解释器：优先使用模型解析，失败时回退到本地规则。

不做复杂 Agent、不做云端账号、不做同步、不做自动执行外部操作。

## 架构

新增三层：

- `ModelJsonClient`：抽象“给模型输入，返回 JSON 字符串”。
- `DeepSeekChatClient`：通过 `https://api.deepseek.com/chat/completions` 调 DeepSeek Chat Completions API。
- `OpenAiConversationInterpreter`：把模型 JSON 映射成 `DraftReady` 或 `NeedsClarification`。当前类名沿用上一版，后续可重命名为更通用的 `JsonConversationInterpreter`。

现有 `LocalRuleInterpreter` 保留为兜底。`FallbackConversationInterpreter` 先调用模型，模型缺 key、网络失败、返回非法 JSON 时自动回退本地解释器。

## 模型选择

根据 2026-07-23 查询的 DeepSeek 官方文档，DeepSeek Chat Completions API 支持 JSON Output；当前默认使用 `deepseek-v4-flash`，可通过 `DEEPSEEK_MODEL` 切换到 `deepseek-v4-pro` 等模型。

参考：

- https://api-docs.deepseek.com/
- https://api-docs.deepseek.com/api/create-chat-completion/
- https://api-docs.deepseek.com/guides/json_mode/

## API Key 策略

模型 v0 先读取启动环境变量 `DEEPSEEK_API_KEY`。如果没有配置，则透明回退本地规则，应用仍可正常使用。可选环境变量 `DEEPSEEK_MODEL` 用于覆盖默认模型。这样不会把密钥写进代码或仓库，也方便桌面端快速验证。后续再加入应用内设置与本地安全存储。

## 数据流

1. 用户在聊天输入自然语言。
2. `PlannerController.submitMessage` 立即追加用户气泡，并清理旧确认卡。
3. `FallbackConversationInterpreter` 尝试调用 DeepSeek 模型解析。
4. 模型返回结构化 JSON：类型、标题、时间、是否追问、确认文案。
5. 若解析成功，助手显示回复和确认卡；用户确认后才调用 `PlannerService.create`。
6. 若模型失败或缺 key，自动使用本地规则。

## 交互修正

- 新消息到来时，历史确认卡不再保留可点击状态。
- 用户确认或取消后，确认卡从对话流中移除，只留下助手状态消息。
- `明天下午我要浇花` 在本地规则中先记为待办「明天下午浇花」，避免把用户逼回固定格式。
- 聊天列表在新消息后自动滚到底部。

## 错误处理

- 无 `DEEPSEEK_API_KEY`：回退本地规则，不弹错误。
- 网络/API 错误：回退本地规则。
- 模型 JSON 不合法：回退本地规则。
- 模型认为需要追问：显示追问，不创建草稿。

## 测试

- 控制器测试：新消息清理旧确认卡；确认/取消后清理确认卡。
- 解析器测试：`明天下午我要浇花` 生成可确认待办。
- 模型解释器测试：模型 JSON 转为日程草稿；追问 JSON 转为追问；非法输出失败。
- 回退解释器测试：缺 key 或模型失败时回退本地规则。
- OpenAI 客户端测试：请求体包含 Responses API 所需字段，能从 `output_text` 或 `output` 提取文本。
- UI 测试：连续发送后只有最新确认卡可见。
