---
项目: walissh-server
课程: 03
主题: Agent YAML 装配流程
学习路线: 主线拆解法-小白版
状态: 已生成
创建日期: 2026-07-27
---

# 03-Agent YAML 装配流程

## 先记一句话

`ssh-agent.yml` 就是 **Agent 的说明书**。

项目启动时，后端会读这张说明书，然后装配出一个可以聊天、可以调用工具的 Agent。

## 它在哪里？

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-app/src/main/resources/agent/ssh-agent.yml]]

## 它主要写了什么？

```text
这个 Agent 叫什么
用哪个大模型
提示词是什么
有哪些工具
入口 Agent 是谁
```

## 最小结构

```text
ai.agent.config.tables.sshAgent
├── app-name
├── agent
│   ├── agent-id
│   ├── agent-name
│   └── agent-desc
└── module
    ├── ai-api
    ├── chat-model
    ├── agents
    └── runner
```

## 每块是什么意思？

### 1. agent

表示这个 Agent 的基本信息。

```text
agent-id   = 后面 ChatService 用来找它的 ID
agent-name = 展示名称
agent-desc = 描述
```

在当前项目里，核心 ID 是：

```text
100000
```

后面用户聊天时，会拿这个 ID 找到对应 Runner。

### 2. ai-api

表示大模型服务地址。

这里包括：

```text
base-url
api-key
completions-path
embeddings-path
```

学习时只需要知道：

> 这部分决定“请求发给哪个大模型平台”。

不要把真实密钥复制进笔记。

### 3. chat-model

表示具体使用哪个模型。

例如：

```text
model = gpt-5.1
```

它还可以配置工具和技能，但当前先不用深究。

### 4. agents

这里是真正的 Agent 定义。

它包含：

```text
name
说明
instruction
output-key
```

最重要的是 `instruction`。

你可以把它理解为：

> 写给大模型的岗位说明书。

例如告诉模型：

```text
你是 Linux 运维工程师
遇到安装软件要主动执行命令
危险操作要拦截
输出要简洁
```

### 5. runner

表示入口 Agent 是谁。

```text
runner.agent-name = sshOperator
```

也就是：

> 真正运行时，从 `sshOperator` 这个 Agent 开始。

## YAML 如何变成 Java 对象？

关键类：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/model/valobj/properties/AiAgentAutoConfigProperties.java]]

它会把：

```text
ai.agent.config.tables
```

绑定成：

```java
Map<String, AiAgentConfigTableVO> tables
```

也就是：

```text
sshAgent → AiAgentConfigTableVO
```

## 谁开始装配？

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-app/src/main/java/cn/bugstack/ai/config/AiAgentAutoConfig.java]]

项目启动完成后，它把配置交给：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/service/armory/ArmoryService.java]]

## 装配成什么？

最终会装配出：

```text
AiAgentRegisterVO
```

里面包含：

```text
appName
agentId
agentName
agentDesc
runner
chatModel
```

最重要的是：

```text
runner
```

因为后面真正聊天要靠它。

## 对应复刻项目怎么做？

一开始不要做 YAML。

先把 prompt 写死在代码里：

```text
你是一个 Linux 运维助手，只能生成安全命令。
```

等最小项目跑通后，再把 prompt 抽到配置文件里。

## 本课结论

```text
ssh-agent.yml = Agent 说明书
AiAgentAutoConfigProperties = 把说明书变成 Java 对象
ArmoryService = 开始装配
RunnerNode = 生成最终 Runner
```

下一课：[[the way to the agent/项目3：ai运维工具/04-ChatService 对话流程|04-ChatService 对话流程]]
