---
项目: ai-ops-mini
阶段: 第2阶段
主题: 执行本地shell命令
状态: 已完成
创建日期: 2026-07-27
---

# 12-第2阶段：执行本地shell命令

## 这一阶段做了什么？

新增一个接口：

```http
POST /api/shell
```

用户传入命令，后端执行允许列表里的本地 shell 命令，并返回输出。

## 为什么做这一步？

AI 运维工具最核心的能力是：

```text
AI 决定要执行什么命令
后端真正执行命令
后端把结果交还给 AI 或用户
```

这一阶段先不接 AI，只练第二步：

```text
后端真正执行命令
```

## 新增文件

项目目录：[[the way to the agent/项目3：ai运维工具/ai-ops-mini]]

```text
src/main/java/com/example/aiops
├── controller/ShellController.java
├── model/ShellRequest.java
└── service/ShellCommandService.java
```

## 每个文件负责什么？

### ShellRequest

位置：[[the way to the agent/项目3：ai运维工具/ai-ops-mini/src/main/java/com/example/aiops/model/ShellRequest.java]]

作用：接收请求 JSON 里的 `command` 字段。

示例：

```json
{
  "command": "pwd"
}
```

### ShellCommandService

位置：[[the way to the agent/项目3：ai运维工具/ai-ops-mini/src/main/java/com/example/aiops/service/ShellCommandService.java]]

作用：执行本地命令。

当前只允许：

```text
pwd
date
whoami
ls
```

如果传入其他命令，就返回：

```text
命令不允许执行：xxx
```

这里已经有一个很小的安全边界。

### ShellController

位置：[[the way to the agent/项目3：ai运维工具/ai-ops-mini/src/main/java/com/example/aiops/controller/ShellController.java]]

作用：暴露 HTTP 接口。

流程：

```text
POST /api/shell
→ 读取 ShellRequest.command
→ 调用 ShellCommandService.execute(command)
→ 返回 output
```

## 关键代码理解

核心命令执行逻辑是：

```java
ProcessBuilder processBuilder = new ProcessBuilder("bash", "-lc", normalizedCommand);
```

意思是：

```text
让 Java 启动一个 bash 进程
用 bash 执行 command
读取命令输出
```

为什么要有允许列表？

因为不能让用户或者 AI 随便执行任意命令。

现在允许列表是：

```java
Set.of("pwd", "date", "whoami", "ls")
```

## 验证命令

编译：

```bash
cd "the way to the agent/项目3：ai运维工具/ai-ops-mini"
mvn -q -DskipTests package
```

启动：

```bash
mvn spring-boot:run
```

请求允许命令：

```bash
curl -X POST http://localhost:8080/api/shell \
  -H "Content-Type: application/json" \
  -d '{"command":"pwd"}'
```

示例返回：

```json
{"output":"/home/neurobo/桌面/ObsidianVault/the way to the agent/项目3：ai运维工具/ai-ops-mini"}
```

请求禁止命令：

```bash
curl -X POST http://localhost:8080/api/shell \
  -H "Content-Type: application/json" \
  -d '{"command":"rm -rf /"}'
```

返回：

```json
{"output":"命令不允许执行：rm -rf /"}
```

## 对照原项目

| ai-ops-mini | walissh-server |
|---|---|
| ShellController | SshTerminalController / 工具调用入口 |
| ShellCommandService | SshExecuteAdkTool / SshExecuteMcpService |
| ShellRequest | SshExecuteRequest |
| 本地 shell | 远程 SSH 终端 |
| 允许列表 | 危险命令检测 |

## 本阶段结论

现在我们已经跑通了第二条链路：

```text
HTTP 请求
→ Controller
→ Service
→ 本地 shell
→ 命令输出
→ JSON 响应
```

下一阶段进入：第 3 阶段，完善危险命令拦截。
