# Claudian Planner DeepSeek Provider 设计

## 目标

把 Claudian Planner 的默认模型后端从 OpenAI 切换到 DeepSeek，让个人 MVP 可以用更贴近中文、成本更可控的模型做自然语言计划理解。

## 官方接口依据

根据 2026-07-23 查询的 DeepSeek 官方文档：

- OpenAI 兼容 base URL 是 `https://api.deepseek.com`。
- Chat Completion 路径是 `/chat/completions`。
- 当前模型包括 `deepseek-v4-flash` 和 `deepseek-v4-pro`。
- 旧模型名 `deepseek-chat` 和 `deepseek-reasoner` 将于 2026-07-24 15:59 UTC 废弃。
- JSON Output 需要设置 `response_format: {"type":"json_object"}`，并在 system 或 user prompt 中包含 `json` 字样和 JSON 样例。

参考：

- https://api-docs.deepseek.com/
- https://api-docs.deepseek.com/api/create-chat-completion/
- https://api-docs.deepseek.com/guides/json_mode/

## 架构

保留现有 `ModelJsonClient` 和模型解释器边界，新增 `DeepSeekChatClient`：

- `DeepSeekChatClient`：负责向 DeepSeek Chat Completions API 发送请求并提取 `choices[0].message.content`。
- `OpenAiConversationInterpreter`：暂时保留现名，继续作为“JSON 模型输出 -> 计划草稿”的解释器。后续可重命名为 `JsonConversationInterpreter`。
- `FallbackConversationInterpreter`：DeepSeek 不可用时回退本地规则。

## 默认配置

- 默认读取环境变量 `DEEPSEEK_API_KEY`。
- 默认模型为 `deepseek-v4-flash`。
- 可选环境变量 `DEEPSEEK_MODEL` 覆盖模型，例如 `deepseek-v4-pro`。
- 不读取、不写入、不提交任何用户密钥。

## 请求策略

DeepSeek 请求使用非流式 Chat Completions：

- `model`: `deepseek-v4-flash` 或环境变量指定值。
- `messages`: system 放模型解释器说明、schema 和 JSON 样例；user 放用户原始输入。
- `response_format`: `{ "type": "json_object" }`。
- `max_tokens`: 800，避免 JSON 被截断。
- `thinking`: `{ "type": "disabled" }`，计划解析优先低延迟。

## 失败处理

- `DEEPSEEK_API_KEY` 缺失：抛出 `StateError`，由 fallback 自动改走本地规则。
- HTTP 非 2xx：抛出 `HttpException`，由 fallback 自动改走本地规则。
- 空 content 或非 JSON：由模型解释器抛错，fallback 自动改走本地规则。

## 用户体验

用户无需知道具体 provider。启用方式：

```bash
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
flutter run -d linux
```

如果不设置 key，应用照常可用，只是使用本地规则。
