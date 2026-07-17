# 02 详解 LLM API 的流式响应模式

# 用Python实现流式输出

```Python
from openai import OpenAI

client = OpenAI(
    api_key="你的 API Key",
    base_url="https://api.deepseek.com"
)

messages = [{"role": "system", "content": "你是一个有用的助手"}]
print("输入消息开始聊天，输入 q 退出\n")

while True:
    user_input = input("你: ")
    if user_input.strip() == "q":
        break

    messages.append({"role": "user", "content": user_input})

    # 同步模式（之前的写法）：
    # response = client.chat.completions.create(
    #     model="deepseek-chat",
    #     messages=messages
    # )
    # reply = response.choices[0].message.content
    # print(f"AI: {reply}\n")
    # messages.append({"role": "assistant", "content": reply})

    # 流式模式：stream=True，返回一个可迭代对象
    stream = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        stream=True
    )

    # 遍历每个 chunk，把 delta.content 实时打印出来
    print("AI: ", end="")
    full_reply = ""
    for chunk in stream:
        content = chunk.choices[0].delta.content
        # 仅拼接 content 的数据
        if content:
            print(content, end="", flush=True)
            full_reply += content
    # 模型说完了，换行
    print("\n")

    # 把完整回复存入 messages，维护对话历史
    messages.append({"role": "assistant", "content": full_reply})
```

代码和同步版本对比，改动就三处。`create\(\)` 多了 `stream=True`，返回值不再是一个完整的 response 对象，而是一个可迭代的 chunk 流。

用 `for chunk in stream` 按顺序获取每个 chunk，`chunk\.choices\[0\]\.delta\.content` 就是这个片段携带的文字。

`print\(content, end=\&\#34;\&\#34;, flush=True\)` 里 `end=\&\#34;\&\#34;` 让打印后不换行，`flush=True` 让每个字立刻输出到屏幕。不加 `flush` 的话，Python 的 `print` 默认会攒着字符，等到换行符才一起输出，流式的打字机效果就没了。

# Agent场景下的流式传输

更复杂一些，因为 Agent 不只输出文字，还要调用工具。在流式模式下，工具调用信息也是分 chunk 到达的。

比如模型决定调用 `read\_file\(\&\#34;buggy\.py\&\#34;\)`，流式响应会先发来函数名，然后分多次发来参数的 JSON 片段

你得把这些 `arguments` 碎片拼成完整的 `\{\&\#34;path\&\#34;: \&\#34;buggy\.py\&\#34;\}` 才能执行工具，处理起来比纯文本流式复杂不少。

不过 OpenAI SDK 和各种 Agent 框架已经封装了这些拼接逻辑，你不用手动处理 chunk，框架会在内部把流式的工具调用还原成完整结构。

这也是生产级 Agent 不从零手写所有逻辑的原因之一：流式 chunk 拼接、超时处理、错误恢复这些细节，交给框架更靠谱，我们只需要关注业务逻辑即可。

