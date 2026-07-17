# 05拆解MCP通信协议

[动手开发 MCP 工具](https://labuladong.online/zh/ai-coding/basics/mcp-tool/) 那篇文章讲了怎么写一个 MCP Server，怎么用 stdio 和 HTTP 两种方式让 AI 客户端连上来。当时提到 Client 和 Server 之间的协议流程大致分三步



Client 连上 Server 的那一瞬间，底层到底发生了什么？双方是怎么互报家门的？工具列表是怎么「动态拉取」的？每一步传输的 JSON 消息长什么样？



我们用一个叫 MCP Inspector 的官方调试工具，连上 [动手开发 MCP 工具](https://labuladong.online/zh/ai-coding/basics/mcp-tool/) 里写的 GitHub MCP Server，一步一步看真实的协议消息。

# 准备工具MCP Inspector

```Plain Text
npx @modelcontextprotocol/inspector uv --directory /你的路径/github-mcp run server.py
```

## 消息格式：JSON\-RPC 2\.0

请求（Request）：一方发起调用，带一个 `id` 字段用于匹配响应

```JSON
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": { ... }
}
```

响应（Response）：收到请求后返回结果，`id` 和请求对应：

```Plain Text
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": { ... }
}
```

通知（Notification）：单向消息，不需要对方回复，所以没有 `id` 字段

```Plain Text
{
  "jsonrpc": "2.0",
  "method": "notifications/initialized"
}
```

## 第一步：初始化握手

### 第一步，Client 发送 `initialize` 请求，告诉 Server 三样东西：

```JSON
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-11-25",
    "capabilities": {
      "roots": { "listChanged": true },
      "sampling": {}
    },
    "clientInfo": {
      "name": "MCP Inspector",
      "version": "0.21.1"
    }
  }
}
```

- `protocolVersion`：我支持的协议版本

- `capabilities`：我能提供哪些能力。`roots` 表示 Client 可以告诉 Server 自己当前打开了哪个项目目录；`sampling` 表示 Server 可以反过来请求 Client 帮忙调用 LLM 生成文本（这是高级用法，大多数场景用不到）

- `clientInfo`：我是谁，叫什么名字，版本号多少

### 第二步，Server 回一个响应，也报上自己的信息：

```JSON
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2025-11-25",
    "capabilities": {
      "tools": { "listChanged": false },
      "resources": { "subscribe": false, "listChanged": false },
      "prompts": { "listChanged": false }
    },
    "serverInfo": {
      "name": "github",
      "version": "1.27.0"
    }
  }
}
```

Server 的 `capabilities` 里声明了它能提供什么：`tools` 表示有工具可以调用，`resources` 表示有数据可以读取，`prompts` 表示有提示词模板。本文只关注 `tools`，其他两项知道有这个东西就行。每项里的 `listChanged` 表示这个列表在 Server 运行过程中是否可能发生变化。

在 Inspector 截图的 History 面板里，你可以看到 Response 部分展示了这些能力声明和服务端信息。

### 第三步，Client 发一个 `notifications/initialized` 通知，告诉 Server「我准备好了，可以正常通信了」。注意这是一个通知（没有 `id`），Server 不需要回复。

这三步完成后，双方就建立了连接。这个握手过程有一个重要作用：能力协商。

### 能力协商的意义

为什么需要互报能力？因为 MCP 协议定义了很多功能，但不是每个 Client 和 Server 都全部实现了。



比如一个简单的 MCP Server 只提供工具，不提供资源和提示词模板，那它的 `capabilities` 里就只有 `tools`。Client 看到这个声明后就知道：别去请求 `resources/list` 了，这个 Server 不支持。



反过来也一样。Server 的工具可能需要调用 LLM（通过 `sampling/createMessage` 请求 Client 帮忙生成文本），但如果 Client 没有声明 `sampling` 能力，Server 就不会发这个请求。

能力协商让双方在一开始就对齐预期，避免运行中出现「你发了个请求，我根本不支持」的尴尬。

### 版本协商

握手还解决了协议版本兼容的问题。Client 在请求里带上自己支持的最新版本号，Server 如果也支持就原样返回。如果 Server 只支持更旧的版本，它会返回自己能支持的最新版本。Client 拿到后判断自己能不能接受，不能接受就断开连接。MCP 协议的版本号用日期表示（如 `2025\-11\-25`），而不是传统的语义化版本号。

## 第二步：工具发现

握手完成后，Client 就可以开始使用 Server 的功能了。最常见的操作就是获取工具列表。



动态发现机制：工具的名称、描述、参数类型全部由 Server 返回，不需要写死在 Client 代码里。Client 拿到这份工具清单后，把它转换成 LLM 能理解的格式（比如 OpenAI 的 `tools` 参数），让模型自己决定什么时候调什么工具。

`tools/call` 的请求带两个字段，工具名和参数：

```JSON
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "search_repos",
    "arguments": {
      "query": "language:python web framework stars:>1000",
      "max_results": 5
    }
  }
}
```

Server 执行完工具逻辑后，返回结果：

```JSON
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "fastapi/fastapi (Star 97055)\n  FastAPI framework...\n\ndjango/django (Star 87254)\n  The Web framework..."
      }
    ],
    "isError": false
  }
}
```

结果放在 `content` 数组里，每个元素有一个 `type` 字段。`text` 是最常见的类型，此外还支持 `image`（base64 图片）、`audio`（音频）和 `resource`（嵌入的服务端资源）。`isError` 为 `false` 表示执行成功。

### 两种错误

协议错误：请求本身就有问题，比如调了一个 Server 没有注册的工具名，或者参数格式不对。这种错误用 JSON\-RPC 标准的 error 响应返回：

```JSON
{
  "jsonrpc": "2.0",
  "id": 3,
  "error": {
    "code": -32602,
    "message": "Unknown tool: unknown_tool"
  }
}
```

`32602` 是 JSON\-RPC 规范预定义的错误码，表示「无效参数」。这些数字主要供程序自动处理，你不需要记住它们。

执行错误：工具确实存在，也正常执行了，但业务逻辑出了问题（比如 GitHub API 返回 404）。这种错误放在正常的 `result` 里，通过 `isError: true` 标记：

```JSON
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      { "type": "text", "text": "仓库不存在：xxx/yyy" }
    ],
    "isError": true
  }
}
```

为什么要区分？因为执行错误是 LLM 可以理解并自我修正的，比如模型看到「仓库不存在」可以换个名字重试。而协议错误通常是代码 bug，模型处理不了。

# 变更通知

如果 Server 在运行过程中动态增删了工具，它会主动推送一个通知：

```Plain Text
{
  "jsonrpc": "2.0",
  "method": "notifications/tools/list_changed"
}
```

这是一个通知（没有 `id`），Client 收到后不需要回复，只需要重新发一次 `tools/list` 拉取最新的工具清单，即可做到动态更新工具列表。

不过大多数 MCP Server 的工具列表在启动后就是固定的，这个通知机制用得不多。

# 完整流程

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=OTQxZmRkNzczYjllOWFkYmMyOTMwYmY2OTExNmFkNTZfYmM0MDllZWI4ZGRjOTU1MTk0NzMxY2UwN2Y5NDU0MTlfSUQ6NzYzMTE0NzE4NzQyMzM2NjA4NV8xNzgwMjkwNDgyOjE3ODAzNzY4ODJfVjM)

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MThjNTBkYzdjMjdmZTBjZTVhMDU2OGU5OGU2Yzg4NDJfOWJlMDA2MGUzMjgwZjU5NzVjNTljNmYwYTBjOWMyYTNfSUQ6NzYzMTE0NzI4NjUwNDczNzc0MF8xNzgwMjkwNDgyOjE3ODAzNzY4ODJfVjM)



回头看，MCP 协议做的事情并不复杂：



底层用的是 JSON\-RPC 2\.0，只有请求、响应、通知三种消息。建立连接时先握手互报能力，然后 Client 按需拉取工具列表、调用工具，Server 在工具变化时主动推送通知。



理解这些协议细节之后，再看 [动手开发 MCP 工具](https://labuladong.online/zh/ai-coding/basics/mcp-tool/) 里的代码就更明白了：

`@mcp\.tool\(\)` 装饰器注册的工具信息，最终就是通过 `tools/list` 返回给 Client 的；`session\.call\_tool\(\)` 底层就是发了一个 `tools/call` 的 JSON\-RPC 请求。



如果你想自己验证这些消息，用 `npx @modelcontextprotocol/inspector` 命令随时可以连上你的 Server 看真实的协议流量，写 MCP Server 遇到问题时，Inspector 是最直接的排查工具。

