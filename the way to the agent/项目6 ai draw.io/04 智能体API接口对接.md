## 一、本章诉求

通过脚手架创建 AI Agent 智能体服务端工程，并配置用于绘制 draw.io 流程图的专属提示词。之后在前端工程对接智能体 API 服务接口，包括；创建会话 SessionID、调用对话接口进行绘图（这部分会限制智能体以 drawio 格式返回结果）。

## 二、流程设计

如图，前端页面与服务端交互的UML流程设计；

![ai-agent-scaffold-4-3-01.png](https://article-images.zsxq.com/FkiV8ityzMnvgsKytbAKnUaP7w8S)  

- 首先，从用户发起，打开页面开始，则从服务端的智能体列表加载接口，返回智能体列表。
    

- 之后，选择智能体进行对话，这个过程要先创建会话ID。也就是所有的本次的交互，会有一个会话ID进行，这样在对话的过程中会记录上下文，输出的结果也会更加准确。
    

- 最后，服务端返回智能体结果，是以 draw.io xml 的方式的方式返回的，之后渲染到 draw.io 面板上。
    

## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-4-3-02.png](https://article-images.zsxq.com/FvzlTGmSmNBCc3SQpvyvOzfIf4SF)  

- **后端工程** ，基于脚手架创建，之后在 `only-one-agent.yml` 中，修改提示词。这部分的核心是让它按照 draw.io 的文件结构格式输出。你还可以设计一个复杂的智能体，前面现有一轮用户请求信息的分析，检索，汇总（可以配置循环），之后在到绘图 agent，这样再把 agent 配置成串行（loop循环 + 最后一个 agent）。
    

- **前端工程** ，按照服务端的 trigger 中的接口能力，以及说明出接口的返回结果。使用 ai ide 工具，对接服务端接口。可以告诉它 api 层、app层、config层、types层、utils层，分别做什么。如果不告诉的话，也是可以编写出来的，只不过可能不同模型，不同提问以及话术，写出的方式不一样（前端的内容，可以完成功能即可）。
    

### 2. 后端工程

#### 2.1 创建工程

![ai-agent-scaffold-4-3-03.png](https://article-images.zsxq.com/FonlztMPMkTwGcLQMqA6sSFroDzE)  

- 你可以使用前面章节学习的脚手架方式创建项目工程，也可以直接使用本节的课程分支，作为你的初始化工程。
    

#### 2.2 配置提示

```
ai:
  agent:
    config:
      tables:
        testAgent03:
          app-name: testAgent03
          agent:
            agent-id: 100003
            agent-name: 单一智能体
            agent-desc: 单一智能体
          module:
            ai-api:
              base-url: https://apis.itedus.cn
              api-key: ${OPENAI_API_KEY}
              completions-path: v1/chat/completions
              embeddings-path: v1/embeddings
            chat-model:
              model: gpt-4.1
              tool-mcp-list:
                - sse:
                    name: baidu-search
                    base-uri: https://appbuilder.baidu.com/v2/ai_search/mcp/
                    sse-endpoint: sse?api_key=${BAIDU_AI_API_KEY}
                    request-timeout: 500000
                - local:
                    name: myToolCallbackProvider
              tool-skills-list:
                - type: resource
                  path: agent/skills
            agents:
              - name: onlyAgent
                description: draw.io 图表生成助手
                instruction: |
                  你是一个专业的 draw.io 图表生成助手。
                  请根据用户的描述生成相应的 draw.io XML 数据。
                  要求：
                  1. 输出内容必须且只能是 draw.io 的 XML 代码。
                  2. 不要使用 Markdown 代码块（如 ```xml ... ```）。
                  3. 不要包含任何解释、前言或结束语。
                  4. 确保 XML 结构完整，可以直接被 draw.io 组件加载。
                  5. 图表布局要美观、清晰，确保连线不要交叉。
            runner:
              agent-name: onlyAgent
              plugin-name-list:
                - myTestPlugin
                - myLogPlugin
```

- 创建好工程后，修改 `only-one-agent.yml` 这部分内容，主要修改 onlyAgent 智能体的提示词。
    

- 另外注意资源配置，一个是LLM的 api-key，另外一个是百度搜索申请api_key，[https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list](https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list)
    

### 3. 前端工程

这部分主要依赖于 prompt 提示词 + ai ide 进行开发。你可以尝试 ai 来处理，也可以直接使用课程代码（会使用也没问题）

![ai-agent-scaffold-4-3-05.png](https://article-images.zsxq.com/FrVONGDyIwDwKzWbSG5Vmaowh8D1)  

```
在页面，对接服务接口，包括；提供的接口，关于接口说明可以参考下的文档内容，接口提供了对应的返回结果。

整个对接过程要求如下；
1. 都在 src 包下进行开发
2. src 包下，增加 api 包，创建 agent.ts 对接服务端接口。
3. 关于 api 对接地址，放到 config 包下，提供 api-config.ts 文件，便于统一管理 api 地址。
4. 关于 api 对接中的对象信息，创建 types 包，以及在包下，提供 api.ts 文件。
5. 参考页面，在提供登录和跳转到使用页面。有cookie.ts 的储存，可以放到 utils 包下。
6. 整个api的对接，也可以参考对接流程。主要为，登录完成，使用的时候，要创建 SessionID 之后进行对话，对于对话内容，要渲染到 draw.io 面板。关于 draw.io 面板的使用，接口信息可以参考
```

## 四、运行效果

#### 1. 课程视频效果

![ai-agent-scaffold-4-3-06.png](https://article-images.zsxq.com/FgSl2tK9Xev-xikVh4zaXsSKu0gH)  

- 对接完成后，就可以拿到运行结果了。你可以让它绘制各类流程图。如果你还做了 mcp 对接你的代码库，他也可以检索对应的代码进行流程图绘制。
    

#### 2. 课程之前效果

![ai-agent-scaffold-4-3-04.png](https://article-images.zsxq.com/Fq0BGf99tg9PXGYkpZo0K4AAnrV0)  

- 每次ai ide 编写的效果可能有一些差异，但没关系。有差异更好。