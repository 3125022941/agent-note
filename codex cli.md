## 核心结论

**Claudian 没有直接调用 OpenAI API，而是把本机安装的 Codex CLI 当作一个后台服务。**

也就是说：

> Claudian 负责 Obsidian 界面和消息展示；Codex CLI 负责身份认证、模型请求、工具执行和会话管理。

因此 Claudian 自身不需要填写 API Key。

---

## 实际通信链路

```text
你在 Obsidian 输入问题
        ↓
Claudian 插件
        ↓
启动本地进程：
codex app-server --listen stdio://
        ↓
通过 stdin/stdout 发送 JSON-RPC 2.0 消息
        ↓
Codex CLI 使用已有的 ChatGPT 登录凭证
        ↓
访问 OpenAI 模型
        ↓
流式事件返回 Claudian
        ↓
显示在 Obsidian 对话窗口
```

## 1. Claudian 启动 Codex CLI

当前 Claudian 版本是 **2.0.34**，插件位于：

[[.obsidian/plugins/realclaudian/manifest.json]]

它通过 Node.js 的 `child_process.spawn()` 启动：

```bash
codex app-server --listen stdio://
```

工作目录被设置为当前 Obsidian vault，所以 Codex 能直接读写 vault 文件。

当前机器实际找到的 Codex 是：

```text
/home/neurobo/.local/bin/codex
codex-cli 0.145.0
```

相关实现位于：

[[.obsidian/plugins/realclaudian/main.js]]

其中主要模块包括：

- `CodexAppServerProcess`：启动和关闭 Codex 进程
- `CodexLaunchSpecBuilder`：构造启动命令
- `CodexRpcTransport`：JSON-RPC 通信
- `CodexChatRuntime`：管理对话、线程和消息流

---

## 2. Claudian 与 Codex 之间不是 HTTP，而是本地 JSON-RPC

Claudian 把 JSON 消息写入 Codex 进程的 `stdin`：

```javascript
this.proc.stdin.write(JSON.stringify(msg) + "\n");
```

Codex 从 `stdout` 返回一行一条的 JSON 消息。

初始化大致是：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "clientInfo": {
      "name": "claudian",
      "version": "1.0.0"
    },
    "capabilities": {
      "experimentalApi": true
    }
  }
}
```

然后 Claudian 再发送：

```text
initialized
```

这相当于 Claudian 成为 **Codex App Server 的本地客户端**。

---

## 3. 发送问题时发生什么

新对话时，Claudian 首先调用：

```text
thread/start
```

继续原来的对话时调用：

```text
thread/resume
```

真正发送一轮问题时调用：

```text
turn/start
```

请求大致类似：

```json
{
  "method": "turn/start",
  "params": {
    "threadId": "对话线程ID",
    "input": [
      {
        "type": "text",
        "text": "用户输入的问题"
      }
    ],
    "model": "gpt-...",
    "effort": "high",
    "approvalPolicy": "never",
    "sandboxPolicy": {
      "type": "dangerFullAccess"
    }
  }
}
```

除了文字，还能传递：

- 当前笔记路径
- 编辑器选中文本
- 浏览器选中文本
- 图片临时文件路径
- Codex Skill
- 外部上下文路径
- 模型及 reasoning effort
- 沙箱和权限策略

---

## 4. Codex 的回答如何显示出来

Codex App Server 会不断推送事件，例如：

```text
item/agentMessage/delta
item/reasoning/summaryTextDelta
item/started
item/completed
turn/completed
```

其中：

- `item/agentMessage/delta`：回答文字增量
- `item/reasoning/summaryTextDelta`：推理摘要
- `item/commandExecution/outputDelta`：终端命令输出
- `item/fileChange/patchUpdated`：文件修改
- `turn/completed`：本轮结束

Claudian 的 `CodexNotificationRouter` 将这些事件转换为 Obsidian 中看到的：

- 流式文字
- 思考区域
- 命令执行卡片
- 文件修改卡片
- 审批窗口
- 提问窗口

---

## 5. 不使用 API Key，那认证来自哪里？

认证来自你本机的 **Codex CLI 登录状态**。

我检查了当前环境：

```text
codex login status
Logged in using ChatGPT
```

本机的 Codex 认证文件是：

```text
~/.codex/auth.json
```

其状态是：

```text
auth_mode: chatgpt
OPENAI_API_KEY is set: false
tokens:
  - access_token
  - refresh_token
  - id_token
  - account_id
```

因此严格来说：

> 不是“不需要凭证”，而是不用传统的 OpenAI API Key；它使用 ChatGPT 登录产生的访问令牌和刷新令牌。

职责分工是：

| 组件 | 职责 |
|---|---|
| Claudian | Obsidian UI、上下文整理、JSON-RPC、结果展示 |
| Codex CLI | 读取登录状态、刷新 Token、调用模型、执行工具 |
| `~/.codex/auth.json` | 保存 ChatGPT 登录凭证 |
| OpenAI 服务 | 验证令牌并处理模型请求 |

这些 Token 不需要 Claudian 自己读取或管理。Claudian 只启动 Codex CLI，认证完全由 CLI 接管。

---

## 6. 为什么能直接使用 ChatGPT/Codex 额度

因为当前登录模式是：

```text
auth_mode = chatgpt
```

Codex CLI 使用的是你登录 ChatGPT/Codex 后对应的账户授权，而不是按 API 调用量计费的 `sk-...` API Key。

所以本质上是：

```text
Claudian
  → 借用本机 Codex CLI
  → Codex CLI 借用已有 ChatGPT 登录会话
  → 使用账户对应的 Codex 权限与额度
```

## 一句话概括

**Claudian 是 Codex CLI 的 Obsidian 图形客户端：通过本地 stdio JSON-RPC 和 `codex app-server` 对话，而 Codex CLI 使用 `~/.codex/auth.json` 中的 ChatGPT OAuth 类令牌完成认证。**