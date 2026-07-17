# 04 动手开发MCP工具

MCP 真正有价值的场景是把工具变成标准化的服务，适合多人使用、需要集中管控的场景

# MCP架构

- MCP 采用 Client\-Server 架构。你可以把它想象成 USB 接口：不管你的设备是键盘、鼠标还是硬盘，只要都用 USB 接口，插上电脑就能用。

- Server 是你要写的东西：封装工具逻辑和认证信息，对外暴露标准化的接口。

- Client 是 AI 客户端：Claude Code、Claude Desktop、Cursor 这些工具都内置了 MCP Client，能自动发现和调用 Server 提供的工具

假设我们要实现一个搜索 GitHub 仓库的工具 `search\_repos`（后面会写具体代码），来对比一下本地调用和 MCP 调用的区别。

如果按 [实现编程 Agent](https://labuladong.online/zh/ai-coding/basics/coding-agent/) 里的方式，`search\_repos` 就是 Agent 进程内的一个本地函数，调用时直接执行，没有任何网络通信：

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZjZhNDFmYTBlYmNjMzgyZjZjY2FjN2EwMThiNDNmY2RfMDgxZTRlZTJkZWNjY2RjMzFkY2RkZWI2ZTQzMzZjN2NfSUQ6NzYzMTExMzk1NjI1MDI3NTAxMl8xNzgwMjkwNDc1OjE3ODAzNzY4NzVfVjM)

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZDdlMTU4ZWFkZTRhYzEyZjk3N2UxMzEzN2EzMTYyOTJfMWM1NzRkNTI5OWZiYmI1NDQ1Y2I0NDMxMjExNTdmNzFfSUQ6NzYzMTExNDA1ODYyNDU4NDkyNV8xNzgwMjkwNDc1OjE3ODAzNzY4NzVfVjM)

两张图的流程完全一样，唯一的差异就是右边那个方框：从「本地函数」变成了「MCP Server」。本质上就是本地调用变远程调用，代价是多了一层进程间或网络通信，换来的是工具和客户端的解耦：同一个 MCP Server，Claude Code 能用，Cursor 也能用，自己写的 Agent 也能用。

MCP Server 可以提供多种能力，最核心的三种是：Tools（工具，让模型调用函数）、Resources（资源，让模型读取数据）、Prompts（提示词模板）。最常用的是 Tools，本文只关注它。

## 协议流程

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZmI2NDY2NjNjYmE5MzgwMjNiMDk2NDc3OGY5OTIxZDhfMDhjZjIwYmUzZTA0YWZmN2QxZjUyNmE2YzA5ODQwYjBfSUQ6NzYzMTExNjE0OTQ4ODUzNjc2NF8xNzgwMjkwNDc1OjE3ODAzNzY4NzVfVjM)

第一步是关键：工具的参数类型、描述信息都是 Client 从 Server 动态拉取的，不是写死在客户端代码里的。

这就是开头提到的「集中维护」优势的底层机制：Server 端改了工具定义（比如给 `search\_repos` 加一个 `language` 过滤参数），Client 下次连接自动拿到新的参数列表，使用者不需要做任何事情。

第三步的变更通知也说一下：如果 Server 在运行过程中动态增删了工具，它会主动推送一个通知，Client 收到后重新拉取工具清单。不过大多数场景下，工具列表在 Server 启动后就是固定的，这一步不常用到。



# 动手写一个MCP Server

来实现上面说的场景：一个 GitHub 仓库查询服务，提供两个工具：

- `search\_repos`：按关键词搜索仓库

- `get\_repo\_info`：获取指定仓库的详细信息

Token 存在 Server 端，调用者只能通过工具查数据，接触不到 Token。

# 环境准备

```Plain Text
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```Plain Text
uv init github-mcp
cd github-mcp
uv add "mcp[cli]" httpx
```

# 实现工具

```Python
import os
import httpx
from mcp.server.fastmcp import FastMCP

# 创建 MCP Server 实例
# 名字会显示在客户端的工具列表里
mcp = FastMCP("github")

# Token 从环境变量读取，不硬编码在代码里
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "github-mcp-server",
}
if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"


@mcp.tool()
async def search_repos(query: str, max_results: int = 5) -> str:
    """搜索 GitHub 仓库。

    Args:
        query: 搜索关键词，支持 GitHub 搜索语法
              （如 language:python stars:>100）
        max_results: 返回结果数量，默认 5
    """
    url = "https://api.github.com/search/repositories"
    params = {"q": query, "per_page": max_results, "sort": "stars"}

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url, headers=HEADERS, params=params
        )
        # 如果请求失败（如 404、500），直接抛出异常
        response.raise_for_status()
        data = response.json()

    if not data["items"]:
        return "没有找到匹配的仓库。"

    results = []
    for repo in data["items"]:
        results.append(
            f"{repo['full_name']} (Star {repo['stargazers_count']})\n"
            f"  {repo['description'] or '无描述'}\n"
            f"  语言: {repo['language'] or '未知'}  "
            # GitHub 返回的时间格式如 "2024-01-15T08:30:00Z"，取前 10 位即日期
            f"最近更新: {repo['updated_at'][:10]}"
        )
    return "\n\n".join(results)


@mcp.tool()
async def get_repo_info(owner: str, repo: str) -> str:
    """获取指定 GitHub 仓库的详细信息。

    Args:
        owner: 仓库所有者（如 anthropics）
        repo: 仓库名称（如 claude-code）
    """
    url = f"https://api.github.com/repos/{owner}/{repo}"

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=HEADERS)
        response.raise_for_status()
        data = response.json()

    license_name = "无"
    if data.get("license"):
        license_name = data["license"].get("name", "无")

    return (
        f"仓库: {data['full_name']}\n"
        f"描述: {data['description'] or '无描述'}\n"
        f"语言: {data['language'] or '未知'}\n"
        f"Star: {data['stargazers_count']}  "
        f"Fork: {data['forks_count']}\n"
        f"创建时间: {data['created_at'][:10]}\n"
        f"最近更新: {data['updated_at'][:10]}\n"
        f"默认分支: {data['default_branch']}\n"
        f"开源协议: {license_name}"
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

代码结构和前面写 Agent 工具很像，区别在定义方式上。[实现编程 Agent](https://labuladong.online/zh/ai-coding/basics/coding-agent/) 里我们用 JSON 描述工具的名称、参数和用途，这里用 `@mcp\.tool\(\)` 装饰器，FastMCP 会自动从函数的类型标注（如 `query: str` 表示参数类型是字符串，`\-\&gt; str` 表示返回字符串）和 docstring 中提取这些信息，自动生成工具的参数描述，省了手写 JSON 的麻烦。

你可能注意到这里的函数用了 `async def` 而不是普通的 `def`，这是 Python 的异步写法。FastMCP 其实也支持普通的 `def`，但对于涉及网络请求的工具，建议用 `async def`，这样多个请求可以并发处理，不会互相阻塞。你只需要记住固定套路：函数用 `async def` 定义，调用网络请求前加 `await`，其他逻辑和普通函数没有区别。

注意 `GITHUB\_TOKEN` 从环境变量读取，调用者完全不知道 Token 的存在，只能通过 `search\_repos` 和 `get\_repo\_info` 这两个接口查数据。这就是 MCP 在安全性上的价值。

# 测试

MCP SDK 自带了一个叫 Inspector 的测试工具，可以不接入任何 AI 客户端，单独验证你的 Server 是否正常：

```Plain Text
# 设置 Token（可选，不设也能查公开仓库）
# Token 在 https://github.com/settings/tokens 页面生成
export GITHUB_TOKEN="ghp_xxxxxxxxxxxx"

# 启动 Inspector
uv run mcp dev server.py
```

# 两种传输方式：stdio 和 HTTP

stdio 就是标准输入输出（stdin/stdout），这是操作系统里进程间通信的最基本方式。



要让别人也能用你的工具，就需要 HTTP 模式。这就是我们熟悉的网络服务：Server 独立运行在某台机器上，Client 通过 URL 连接



代码改动很小，只需要两处：在创建 `FastMCP` 时指定监听地址和端口，把 transport 换成 `streamable\-http`（这是 MCP 协议规定的 HTTP 传输方式名称，支持流式推送）：

```Python
# 创建时指定 host 和 port
# 0.0.0.0 表示监听所有网络接口，这样其他机器才能访问
mcp = FastMCP("github", host="0.0.0.0", port=8000)

# ... 工具定义不变 ...

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
```

启动server

```Plain Text
export GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
uv run server.py
```

Server 启动后，FastMCP 默认把 MCP 端点挂载在 `/mcp` 路径下，完整地址是 `http://localhost:8000/mcp`。

如果你把它部署到云服务器上，假设地址是 `https://your\-server\.com`，团队成员在自己项目的 `\.mcp\.json` 里这样配就行了：

```JSON
{
  "mcpServers": {
    "github": {
      "type": "http",
      "url": "https://your-server.com/mcp"
    }
  }
}
```

## 怎么选

两种模式的区别用一句话概括：stdio 是「启动进程」，HTTP 是「连接服务」。

自己本地用、不需要远程访问，选 stdio，简单省事。需要给别人用、部署到服务器上，选 HTTP（记得加认证）。

实际开发中常见的做法是：先用 stdio 在本地开发调试，确认工具逻辑没问题后，改一行代码切到 HTTP 部署上线。

# 给Agent接上MCP工具

前面都是在 Claude Code 这样的现成客户端里使用 MCP。但如果你想在自己写的 Agent 里调用 MCP 工具呢？



MCP Python SDK 提供了 Client 模块，几行代码就能连上 Server 并调用工具。我们来把 [实现编程 Agent](https://labuladong.online/zh/ai-coding/basics/coding-agent/) 里的 Agent 改造一下，把本地工具换成 MCP 远程工具。



核心改动就两点：工具定义不再手写 JSON，而是从 MCP Server 动态获取；工具调用不再执行本地函数，而是通过 `session\.call\_tool\(\)` 发给 MCP Server。



MCP Client 的连接代码涉及 Python 的异步语法（`async/await`），看着有点长，但其实是固定套路。我们先把连接逻辑封装成一个 `mcp\_connect` 函数，这样主代码里只需要一行 `async with mcp\_connect\(\.\.\.\) as session` 就能拿到连接：

```Python
import os
import asyncio
import json
from contextlib import asynccontextmanager
from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# ===== 以下变量需要你自己填（API Key 的获取见 https://labuladong.online/algo/basics/api-and-apikey/）=====
API_KEY = "你的 DeepSeek API Key"
API_BASE = "https://api.deepseek.com"
# 前面创建的 MCP Server 脚本的完整路径
MCP_SERVER = "/你的路径/github-mcp/server.py"
# =================================

llm = OpenAI(api_key=API_KEY, base_url=API_BASE)


@asynccontextmanager
async def mcp_connect(server_script):
    """连接本地 MCP Server 的固定写法，直接用就行"""
    server_dir, script = os.path.split(server_script)
    params = StdioServerParameters(
        command="uv", args=["--directory", server_dir, "run", script]
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def main():
    async with mcp_connect(MCP_SERVER) as session:
        # 从 MCP Server 动态获取工具列表
        # 转换成 OpenAI SDK 要求的格式
        mcp_tools = await session.list_tools()
        tools = []
        for tool in mcp_tools.tools:
            tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema,
                }
            })

        # 打印从 Server 获取到的工具信息
        print(f"已连接 MCP Server，发现 {len(tools)} 个工具：")
        for t in tools:
            print(f"  - {t['function']['name']}: {t['function']['description'].split(chr(10))[0]}")
        print()

        # Agent 循环（和前面的编程 Agent 结构一模一样）
        messages = [{"role": "system", "content": "你是一个 GitHub 助手。"}]
        print("输入问题开始对话，输入 q 退出\n")

        while True:
            user_input = input("你: ")
            if user_input.strip() == "q":
                break

            messages.append({"role": "user", "content": user_input})

            while True:
                response = llm.chat.completions.create(
                    model="deepseek-chat",
                    messages=messages,
                    tools=tools
                )
                msg = response.choices[0].message

                if not msg.tool_calls:
                    break

                messages.append(msg)
                for tool_call in msg.tool_calls:
                    args = json.loads(tool_call.function.arguments)
                    # 通过 MCP 协议调用远程工具
                    result = await session.call_tool(
                        tool_call.function.name, arguments=args
                    )
                    tool_result = result.content[0].text
                    print(f"  [MCP] {tool_call.function.name}({args})")
                    print(f"  [结果] {tool_result[:200]}")
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_result,
                    })

            messages.append({"role": "assistant", "content": msg.content})
            print(f"AI: {msg.content}\n")


asyncio.run(main())
```

保存为 `agent\_mcp\.py`，运行 `uv run python agent\_mcp\.py`，输入「帮我搜一下 star 最多的 Python web 框架，然后看看排名第一的仓库详情」：



变化只有两处。第一处，工具定义：之前是手写一大段 JSON，现在几行代码从 Server 动态拉取。第二处，工具调用：之前是 `func\(\*\*args\)` 直接调本地函数，现在是 `session\.call\_tool\(name, arguments=args\)` 发给 MCP Server。



这就是 MCP 的全貌：Server 端用 `@mcp\.tool\(\)` 定义工具，Client 端用 `session\.call\_tool\(\)` 调用工具，中间用标准协议通信。不管你的 Agent 是用 OpenAI SDK、Anthropic SDK 还是自己写的，接入 MCP 的方式都是一样的。

# 回顾

回头看，MCP 做的事情并不复杂：把工具从「写死在某个 Agent 的代码里」变成了「独立运行的标准化服务」。



[实现编程 Agent](https://labuladong.online/zh/ai-coding/basics/coding-agent/) 里我们用 JSON 描述工具、用 Python 函数实现逻辑，MCP 只是把这个过程标准化了：用 `@mcp\.tool\(\)` 装饰器代替手写 JSON，用 stdio 或 HTTP 代替进程内直接调用。工具还是那些工具，只是通信方式变了，可以独立部署、跨客户端复用。



如果你只是自己本地用几个简单工具，直接写脚本让 Claude Code 调用就行，别折腾 MCP。



MCP 的战场在「对外提供服务」：涉及 Token、API Key 这类敏感信息，需要多人共用、集中管控的场景，MCP 就是正确的选择。认证留在服务端，调用者通过标准协议使用工具，接触不到底层凭证。

