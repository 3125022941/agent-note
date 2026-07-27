---
项目: walissh-server
课程: 04
主题: ChatService 对话流程
学习路线: 主线拆解法-小白版
状态: 已生成
创建日期: 2026-07-27
---

# 04-ChatService 对话流程

## 先记一句话

`ChatService` 是 **聊天业务的服务员**。

它不负责装配 Agent，也不负责真正执行 SSH 命令。它负责：

```text
接收用户消息
找到对应 Agent Runner
把消息交给 Runner
拿回模型输出
```

## 它在哪里？

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/service/chat/ChatService.java]]

接口定义：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/service/IChatService.java]]

## 谁调用它？

主要是 Controller：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-trigger/src/main/java/cn/bugstack/ai/trigger/http/AgentServiceController.java]]

常见接口：

```text
POST /api/v1/create_session
POST /api/v1/chat
POST /api/v1/chat_stream
```

## 普通对话流程

```text
前端请求 /api/v1/chat
        ↓
AgentServiceController.chat
        ↓
ChatService.handleMessage
        ↓
根据 agentId 找 AiAgentRegisterVO
        ↓
拿到 Runner
        ↓
runner.runAsync
        ↓
返回模型输出
```

## ChatService 的输入是什么？

最核心输入：

```text
agentId
userId
sessionId
message
terminalSessionId 可选
```

意思分别是：

```text
agentId = 使用哪个 Agent
userId = 哪个用户
sessionId = 哪个对话
message = 用户说的话
terminalSessionId = 绑定哪个 SSH 终端
```

## ChatService 的输出是什么？

普通接口输出：

```text
List<String>
```

流式接口输出：

```text
Flowable<Event>
```

小白理解：

```text
普通输出 = 一次性返回
流式输出 = 边生成边返回
```

## 它怎么找到 Agent？

它通过：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/service/armory/factory/DefaultArmoryFactory.java]]

调用：

```text
getAiAgentRegisterVO(agentId)
```

也就是：

```text
拿 agentId 去 Spring 容器找已经装配好的 Agent
```

## 为什么需要 session？

因为聊天不是一次性的。

同一个用户可能连续问：

```text
帮我看磁盘
再看看哪个目录最大
清理一下日志
```

如果没有 session，模型不知道“再看看”指的是什么。

## terminalSessionId 是干嘛的？

AI 要执行命令时，必须知道在哪个终端执行。

所以流式聊天时会设置：

```text
terminalSessionId
```

后面的 SSH 工具就能拿到它。

## 对应复刻项目怎么做？

你的最小项目里先做一个简单版本：

```text
ChatController
→ ChatService
→ 返回固定文本
```

先不要管：

```text
session
runner
Flowable
SSE
```

等能跑通后，再一点点加。

## 本课结论

```text
Controller 接请求
ChatService 管聊天流程
Runner 负责真正调用模型
SSH 工具负责真正执行命令
```

下一课：[[the way to the agent/项目3：ai运维工具/05-ReAct 执行引擎|05-ReAct 执行引擎]]
