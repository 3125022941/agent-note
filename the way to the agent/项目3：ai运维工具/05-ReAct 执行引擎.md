---
项目: walissh-server
课程: 05
主题: ReAct 执行引擎
学习路线: 主线拆解法-小白版
状态: 已生成
创建日期: 2026-07-27
---

# 05-ReAct 执行引擎

## 先记一句话

ReAct 就是让 AI 按这个节奏工作：

```text
想一想 → 做一步 → 看结果 → 再决定下一步
```

它不是一次性回答，而是一个循环。

## 为什么需要 ReAct？

运维任务经常不是一步完成的。

比如用户说：

```text
帮我排查 nginx 502
```

AI 可能需要：

```text
1. 查看 nginx 状态
2. 查看错误日志
3. 查看后端端口
4. 判断原因
5. 给出修复建议或执行修复
```

这就需要循环，而不是只问模型一次。

## 入口在哪里？

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-case/src/main/java/cn/bugstack/ai/cases/react/AIAgentReActServiceCase.java]]

它负责启动 ReAct 流程。

## 主要节点

```text
RootNode
AiCallNode
ToolCallNode
LoopDecisionNode
UserFeedbackNode
```

对应源码：

- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-case/src/main/java/cn/bugstack/ai/cases/react/node/RootNode.java]]
- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-case/src/main/java/cn/bugstack/ai/cases/react/node/AiCallNode.java]]
- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-case/src/main/java/cn/bugstack/ai/cases/react/node/ToolCallNode.java]]
- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-case/src/main/java/cn/bugstack/ai/cases/react/node/LoopDecisionNode.java]]
- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-case/src/main/java/cn/bugstack/ai/cases/react/node/UserFeedbackNode.java]]

## 每个节点干什么？

### RootNode

流程入口。

作用：

```text
准备上下文，然后进入下一步
```

### AiCallNode

调用大模型。

作用：

```text
把用户问题、历史信息、工具结果交给模型
让模型决定下一步说什么或调用什么工具
```

### ToolCallNode

执行工具。

作用：

```text
如果模型要执行命令，就在这里调用工具
```

对运维项目来说，最重要的是执行 SSH 命令。

### LoopDecisionNode

判断要不要继续循环。

作用：

```text
任务完成了吗？
还需要再调用模型或工具吗？
```

### UserFeedbackNode

把结果返回给用户。

作用：

```text
整理当前结果，发给前端
```

## 小白版流程

```text
用户：帮我看看磁盘空间
        ↓
RootNode：开始任务
        ↓
AiCallNode：问模型应该执行什么
        ↓
模型：执行 df -h
        ↓
ToolCallNode：调用 SSH 工具执行 df -h
        ↓
LoopDecisionNode：判断是否还要继续
        ↓
UserFeedbackNode：把结果告诉用户
```

## 对应复刻项目怎么做？

不要一开始就做完整 ReAct。

先做两步版：

```text
第一步：模型生成命令
第二步：执行命令后，让模型总结结果
```

这就是 ReAct 的最小雏形。

## 本课结论

```text
ReAct = 循环式 Agent 执行流程
AiCallNode = 问模型
ToolCallNode = 执行工具
LoopDecisionNode = 判断是否继续
```

下一课：[[the way to the agent/项目3：ai运维工具/06-SSH 工具调用链路|06-SSH 工具调用链路]]
