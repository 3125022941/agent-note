---
项目: walissh-server
课程: 06
主题: SSH 工具调用链路
学习路线: 主线拆解法-小白版
状态: 已生成
创建日期: 2026-07-27
---

# 06-SSH 工具调用链路

## 先记一句话

SSH 工具就是 AI 的“手”。

大模型本身不能真的操作服务器，它只能提出要执行什么命令。真正执行命令的是后端工具。

## 两类重要工具

项目里和 SSH 命令执行相关的核心类有两个：

- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/service/armory/matter/tools/SshExecuteAdkTool.java]]
- [[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-domain/src/main/java/cn/bugstack/ai/domain/agent/service/armory/matter/mcp/server/SshExecuteMcpService.java]]

小白先这样理解：

```text
SshExecuteAdkTool = 给 ADK Agent 用的工具
SshExecuteMcpService = 给 Spring AI / MCP 风格用的工具
```

当前主线里，`AgentNode` 会直接把 `SshExecuteAdkTool.executeCommand` 注册给 Agent。

## 工具执行前需要什么？

必须知道：

```text
terminalSessionId
```

也就是：

> 这条命令要在哪个 SSH 终端里执行？

如果没有绑定终端，工具不能乱执行。

## 终端从哪里来？

先通过终端接口打开 SSH 终端：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-trigger/src/main/java/cn/bugstack/ai/trigger/http/SshTerminalController.java]]

大致流程：

```text
创建 SSH 连接
→ 打开终端
→ 得到 terminalSessionId
→ 绑定到 chatSessionId
→ AI 工具执行命令时使用 terminalSessionId
```

绑定接口在：

[[the way to the agent/项目3：ai运维工具/walissh - AI 运维工具/walissh-server/walissh-server-trigger/src/main/java/cn/bugstack/ai/trigger/http/SshAgentController.java]]

## 工具执行流程

```text
模型决定调用 executeCommand
        ↓
ToolCallNode 或 ADK 工具机制触发工具
        ↓
SshExecuteAdkTool.executeCommand
        ↓
检查 terminalSessionId
        ↓
检查 SSH 会话是否存在
        ↓
危险命令检测
        ↓
SshTerminalService.executeCommand
        ↓
远程服务器执行命令
        ↓
返回 output / success / suggestion
```

## 安全检查做什么？

工具会拦截危险命令。

典型危险操作：

```text
rm -rf /
dd
mkfs
shutdown
reboot
```

为什么要拦截？

因为 AI 有可能误判，不能让模型直接拥有无限制服务器权限。

## 命令结果如何返回？

工具返回大致包含：

```text
command = 执行的命令
output = 命令输出
success = 是否成功
suggestion = 失败时的建议
```

模型再根据这些结果总结给用户。

## 对应复刻项目怎么做？

复刻时先不要做 SSH。

先做本地命令执行：

```text
ShellCommandService.execute(command)
```

第一版只允许：

```text
pwd
ls
date
whoami
```

等本地命令跑通，再替换成 SSH 命令。

## 本课结论

```text
模型负责决定做什么
工具负责真的执行
terminalSessionId 负责告诉工具在哪执行
危险命令检测负责兜底安全
```

下一课：[[the way to the agent/项目3：ai运维工具/07-数据库与持久化|07-数据库与持久化]]
