# 03 workflow和agent

Workflow 里也可以用 LLM，但 LLM 只负责某些特定步骤的处理（比如「把这段英文总结成中文」），不负责决定流程走向。你可以把它理解为一条流水线，LLM 只是流水线上的一个工位，而不是流水线的调度员。

# 例子：Git Trending 日报

来看一个具体的例子。我们要实现一个自动化任务：每天抓取 GitHub Trending 页面的热门项目，用 LLM 总结成中文日报，保存到本地文件。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZmIzOWY3NmEwZmJmNWY5ODYxYTJjMTg0MjYwZDhiOGNfZDEyYzZiNTljYmNlNGIzZGRiODFhYzcxZTI2NjE0YWZfSUQ6NzYzMTEwMzA5ODQzODQzODEwMF8xNzgwMjkwNDY0OjE3ODAzNzY4NjRfVjM)

四个步骤里，其余三个都是普通代码就能搞定的（HTTP 请求、HTML 解析、文件写入），只有蓝色的第三步需要 LLM 参与。

这就是 Workflow 的典型特征：大部分步骤是固定的，LLM 只在需要「理解」或「生成」的环节介入。

```Plain Text
pip install requests beautifulsoup4 openai
```

```Python
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from datetime import date

# --- 第一步：抓取 GitHub Trending 页面 ---
def fetch_trending():
    url = "https://github.com/trending?since=daily"
    # 模拟浏览器请求，避免被 GitHub 拒绝访问
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers)
    # 如果请求失败（如 404、500），直接抛出异常
    response.raise_for_status()
    return response.text

# --- 第二步：解析 HTML，提取项目信息 ---
# 下面的选择器（如 article.Box-row）是从 GitHub 页面的 HTML 结构里找到的
# 你不需要理解它们的语法，只要知道它们的作用是从页面里定位到对应的元素
def parse_repos(html):
    soup = BeautifulSoup(html, "html.parser")
    repos = []
    for article in soup.select("article.Box-row"):
        # 项目名（owner/repo 格式）
        link = article.select_one("h2 a")
        name = link["href"].strip("/") if link else "unknown"

        # 项目描述
        desc_tag = article.select_one("p.col-9")
        desc = desc_tag.text.strip() if desc_tag else "无描述"

        # 编程语言
        lang_tag = article.select_one('span[itemprop="programmingLanguage"]')
        lang = lang_tag.text.strip() if lang_tag else ""

        # 今日新增 star
        stars_tag = article.select_one("span.d-inline-block.float-sm-right")
        stars = stars_tag.text.strip() if stars_tag else ""

        repos.append(f"- {name} ({lang}) {stars}\n  {desc}")
    return repos

# --- 第三步：调用 LLM 生成中文摘要 ---
def summarize(repos):
    client = OpenAI(
        api_key="你的 API Key",
        base_url="https://api.deepseek.com"
    )
    # 只取前 15 个项目，避免文本太长、消耗过多 token
    repo_text = "\n".join(repos[:15])
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{
            "role": "user",
            "content": f"下面是今天 GitHub Trending 的热门项目列表，"
                       f"请用中文写一份简短的日报摘要，"
                       f"挑出最值得关注的 5 个项目，"
                       f"简要说明每个项目是做什么的、为什么值得关注。"
                       f"\n\n{repo_text}"
        }]
    )
    return response.choices[0].message.content

# --- 第四步：保存到本地文件 ---
def save_report(summary):
    filename = f"trending_{date.today()}.md"
    with open(filename, "w") as f:
        f.write(f"# GitHub Trending 日报 ({date.today()})\n\n")
        f.write(summary)
    print(f"日报已保存到 {filename}")

# --- 执行 Workflow ---
html = fetch_trending()
repos = parse_repos(html)
summary = summarize(repos)
save_report(summary)
```

# 同样的任务交给agent

如果把这个需求丢给[前面实现的编程 Agent](https://labuladong.online/zh/ai-coding/basics/coding-agent/)，会怎样？

你可能会对它说：「帮我抓取 GitHub Trending 的热门项目，总结成一份中文日报，保存到本地」。

Agent 当然能完成，但过程是不可预测的。它可能先用 `run\_command` 执行 `curl` 抓取页面，也可能先 `write\_file` 写一个 Python 脚本再执行。它可能用正则表达式解析 HTML，也可能装一个第三方库。日报的格式、文件名的命名规则，每次跑都可能不一样。

对于这种步骤固定的任务，Agent 的自主决策能力反而成了负担：你不需要它「想办法」，你需要它「照着做」。

而且成本差异很明显：Agent 每一步都要调用 LLM 来决策，消耗的 token 远比 Workflow 多。

Workflow 全程只调用了一次 LLM（总结环节），其余步骤零 token 消耗。

但反过来，如果任务本身就是模糊的，Workflow 就搞不定了，比如你说「这个函数跑得太慢了，帮我优化一下」，这就没法预定义步骤：

得先读代码理解逻辑，可能要加性能测量找到瓶颈，然后尝试一种优化方案，跑测试发现不对，换另一种方案再试。到底要读哪些文件、试几种方案、什么时候算优化到位了，这些你写代码的时候根本不知道，只有模型在执行过程中才能判断，这就是 Agent 最适合的场景。

# workflow工具

手写 Python 脚本是最直接的方式，但如果你的 Workflow 节点很多，就得考虑 逻辑复用、定时调度、失败重试等生产级能力，可以借助专门的工具。

前段时间 [n8n](https://github.com/n8n-io/n8n)、[dify](https://github.com/langgenius/dify/) 这种框架很火，它们其实就是把 workflow 显示成流程图，你可以在 UI 上拖拽节点来构建 workflow。它们也添加了 LLM 的支持，把 LLM 的能力封装成节点在流程图里使用。

我感觉这类工具就像低代码平台，主要还是面向非开发者，让不懂代码的人也能通过可视化的方式快速搭建 workflow。

对于开发者来说，拖拽 UI 真的不如写代码方便，毕竟代码是最灵活可控的，也方便复用和测试。

目前 [Prefect](https://www.prefect.io/) 是 Python 生态里比较流行的 Workflow 框架，用 `@flow` 和 `@task` [装饰器](https://labuladong.online/zh/programming-language/py/decorator-and-with/) 定义流程，自带定时调度和失败重试。

```Plain Text
pip install prefect
```

```Python
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from datetime import date
from prefect import flow, task

# 加上 @task 装饰器，函数就变成了 Prefect 管理的任务节点
# retries=3 表示如果请求失败，自动重试最多 3 次
@task(retries=3)
def fetch_trending():
    url = "https://github.com/trending?since=daily"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.text

@task
def parse_repos(html):
    soup = BeautifulSoup(html, "html.parser")
    repos = []
    for article in soup.select("article.Box-row"):
        link = article.select_one("h2 a")
        name = link["href"].strip("/") if link else "unknown"
        desc_tag = article.select_one("p.col-9")
        desc = desc_tag.text.strip() if desc_tag else "无描述"
        lang_tag = article.select_one('span[itemprop="programmingLanguage"]')
        lang = lang_tag.text.strip() if lang_tag else ""
        stars_tag = article.select_one("span.d-inline-block.float-sm-right")
        stars = stars_tag.text.strip() if stars_tag else ""
        repos.append(f"- {name} ({lang}) {stars}\n  {desc}")
    return repos

@task
def summarize(repos):
    client = OpenAI(
        api_key="你的 API Key",
        base_url="https://api.deepseek.com"
    )
    repo_text = "\n".join(repos[:15])
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{
            "role": "user",
            "content": f"下面是今天 GitHub Trending 的热门项目列表，"
                       f"请用中文写一份简短的日报摘要，"
                       f"挑出最值得关注的 5 个项目，"
                       f"简要说明每个项目是做什么的、为什么值得关注。"
                       f"\n\n{repo_text}"
        }]
    )
    return response.choices[0].message.content

@task
def save_report(summary):
    filename = f"trending_{date.today()}.md"
    with open(filename, "w") as f:
        f.write(f"# GitHub Trending 日报 ({date.today()})\n\n")
        f.write(summary)
    print(f"日报已保存到 {filename}")

# @flow 标记入口函数，Prefect 会自动追踪里面每个 @task 的执行状态
@flow
def daily_report():
    html = fetch_trending()
    repos = parse_repos(html)
    summary = summarize(repos)
    save_report(summary)

# 直接运行一次试试效果
daily_report()

# 如果想部署为定时任务，把上面的 daily_report() 换成下面这行：
# daily_report.serve(name="github-trending", cron="0 9 * * *")
```

和手搓版本的 Python 代码对比一下，逻辑完全一样，只是每个函数加了 `@task` 装饰器。

但你自动获得了任务状态追踪、失败重试、执行日志这些能力。如果 `fetch\_trending` 遇到网络错误，Prefect 会自动重试最多 3 次，不用你写任何重试逻辑。如果把最后一行换成 `\.serve\(cron=\.\.\.\)`，它就变成一个常驻进程，每天定时自动跑。

所以对于开发者来说，workflow 开发框架的优势就是帮你把一些通用能力封装好了，对于大量节点的场景来说，比自己写的的脚本更可靠，更容易维护。



