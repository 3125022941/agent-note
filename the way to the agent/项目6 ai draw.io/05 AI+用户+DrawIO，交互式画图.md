## 一、本章诉求

增强服务端 ai agent 智能体配置，以分析，绘制，检查的流程处理 draw.io 的图的制作，如果用户信息不准确的时候，则返回给前端让用户补全信息。  
   
此外，对于前端的使用也做一些优化处理，包括；增加对话列表页、保存用户绘图信息到浏览器、交互式完成绘图操作、提供案例绘图、携带历史绘图等。

## 二、流程设计

如图，AI 交互式绘图流程设计；

![ai-agent-scaffold-4-4-01.png](https://article-images.zsxq.com/Ftsj-iZsu3h5zuhWLDq0qWYj1Kkb)  

- 首先，第一个改造点是服务端的智能体流程配置，让 ai agent 对用户的请求进行分析、绘制、检查，如果用户提供的信息不全则让用户继续补充，如果全面则可以直接绘制。那么这个时候，就要给前端返回一个 json 结构，并按照不同的类型返回数据。
    

- 之后，因为服务端智能体返回的不再是一个 draw.io 的 xml，所以要对 agent 智能体返回的结果，进行序列化成对象，再返回给前端。前端拿到结果后要对不同的类型的结果，反馈给用户（user）、渲染到 draw.io 页面（xml）。
    

- 此外，除了结果的渲染，对前端的对话操作，增加一个历史记录页，保存 draw.io 的绘图内容到浏览器里。这样刷新页面也可以看到历史的画图。
    

- 注意，你还可以再此基础上，增加更多的功能。如，学习了星球里的小型支付，那么可以把扫码登录、支付购买额度，对接进来。也可以把大营销的积分，兑换，抽奖对接进来。这些内容，都是可以衔接起来的。
    

## 三、功能实现

### 1. 后端开发

![ai-agent-scaffold-4-4-02.png](https://article-images.zsxq.com/FvlIOefKxtjSU7wkSRkxHoK0Inal)  

为了让大家，更加容易配置智能体和编写对应的提示词，在项目工程中，小傅哥提供了一个 `demo.yml` 版本的智能体配置提示介绍。同时为这套智能体配置 + 本节的 draw.io 增加了对应的提示词（`demo.prompt.md`），可以让 AI 辅助我们完成智能体的配置。有了这样的案例，你以后也可以为需要的场景让 AI 来帮你配置出一套智能体。

#### 1.1 智能体模板

```
ai:
  agent:
    config:
      tables:
        demoAgent:
          app-name: demoAgent
          agent:
            agent-id: 100000
            agent-name: 智能体名称
            agent-desc: 智能体用途描述
          module:
            ai-api:
              base-url: https://apis.itedus.cn
              api-key: ${OPENAI_API_KEY}
              completions-path: v1/chat/completions
              embeddings-path: v1/embeddings
            chat-model:
              model: gpt-4.1
              tool-mcp-list:
                # sse格式结构，配置所需的 mcp 服务
                - sse:
                    name: baidu-search
                    base-uri: http://appbuilder.baidu.com/v2/ai_search/mcp/
                    sse-endpoint: sse?api_key=${BAIDU_AI_API_KEY}
                    request-timeout: 500000
                # local本地实现的，mcp 服务，在 ai-agent-scaffold-lite-domain 模块下，cn.bugstack.ai.domain.agent.service.armory.matter.mcp.server 下实现服务
                - local:
                    name: myToolCallbackProvider
              # 可以配置 skills 技能书，放到 resource/agent/skills 下。
              tool-skills-list:
                - type: resource
                  path: agent/skills
            # agents 下可以按需配置多个单一智能体，这些智能体可以在 agent-workflows 组合，使用 loop 循环、parallel 并行、sequential 串行来组装。你需要根据用户的诉求，配置一套智能体组合。
            agents:
              # 配置智能体，name 名称、description 描述、instruction 指令提示词、output-key 输出结果(按需选择)。如果需要使用输出结果，需要在下一个智能体里，使用 {输出key} 来获得。
              - name: agentDemo01，英文名称
                description: 智能体用途描述
                instruction: |
                  智能体指令 prompt 详细介绍
                output-key: my_01_out_result
              # 配置智能体，name 名称、description 描述、instruction 指令提示词、output-key 输出结果(按需选择)。如果需要使用输出结果，需要在下一个智能体里，使用 {输出key} 来获得。
              - name: agentDemo02，英文名称
                description: 智能体用途描述
                instruction: |
                  智能体指令 prompt 详细介绍，{my_01_out_result}
                output-key: my_02_out_result
            # agent-workflows 是智能体工作流，可以被组合。
            # 1. loop 作用，循环执行 sub-agents 下的每个智能体，sub-agents 下配置的是 agents 下的单一智能体。配置后，它的执行方式是；分析、规划、执行，可以配置最大循环步骤，max-iterations
            # 2. parallel 作用，并行执行 sub-agents 下的每个智能体，sub-agents 下配置的是 agents 下的单一智能体。配置后，它的执行方式是；一起执行这些配置的子智能体，获取结果。
            # 3. sequential 作用，串行执行 sub-agents 下的每个智能体，sub-agents 下配置的是 agents 下的智能体，以及 loop 智能体名称、parallel 智能体名称。它的用途就是把 sub-agents 下的智能体顺序的执行，可以是子智能体和 loop、parallel 智能体。
            agent-workflows:
              - type: loop
                name: loop01，英文名称
                description: 循环智能体用途描述
                max-iterations: 最大循环步骤
                sub-agents:
                  - 可以配置 agents 下的单一智能体
                  - 可以配置 agents 下的单一智能体
              - type: parallel
                name: parallel01，英文名称
                description: 并行智能体用途描述
                sub-agents:
                  - 可以配置 agents 下的智能体
                  - 可以配置 agents 下的智能体
              - type: sequential
                name: sequential01
                description: 串行智能体用途描述
                sub-agents:
                  - 配置 agents 下的智能体名称，可以按需配置多个
                  - 配置 agent-workflows 下的智能体名称，如 loop01、parallel01，可以按需配置多个
            runner:
              agent-name: 指定运行的智能体入口，可以是 agents 下的单个智能体名称，也可以是 agent-workflows 配置的工作流智能体名称，如，agentDemo01、loop01、parallel01、sequential01
```

- 全面的描述了各个智能体的用途，以及这些智能体怎么组合使用。
    

#### 1.2 提示词使用

```
根据 demo.yml 描述模板，按照我的要求配置一个 agent-draw-io.yml 智能体。用户和智能体对话，发起绘图诉求。要求如下；

1. 智能体返回的消息要有json结构，类型区分为 user、drawio。user 则是让用户继续回复补充信息，drawio 则是把绘图的内容，直接让 draw.io 面板渲染出来。
2. 如果智能体不能确认，用户具体的绘图诉求，则需要反馈信息给前端，让用户补充信息。
3. 用户的请求信息，要进行检索，分析，决策，执行，得到一个最准确的绘图内容，包括绘制uml图、流程图等各类图。如果用户配置的mcp，具备一些git仓库，本地检索文件等能力，也要根据用户的请求进行使用。
4. 之后要进行绘图操作，绘图后要在检查，绘图内容连线有没有交叉等问题。

综上，基于这样的场景，要区分出来单一智能体，之后可以通过循环、并行、串行配置，用于达到最佳的绘图效果。
```

本套描述提示词，为的让 AI 帮我们完善出一套智能体配置（当然AI提供的可能也有幻觉需要优化）。基于此提示词，做了一套新的 ai agent draw.io 的绘图。

```
ai:
  agent:
    config:
      tables:
        drawIoAgent:
          app-name: drawIoAgent
          agent:
            agent-id: 300000
            agent-name: AI交互式绘图智能体
            agent-desc: 人 + AI + Draw.io，交互式对话完成 draw.io 绘图。
          module:
            ai-api:
              base-url: https://apis.itedus.cn
              api-key: ${OPENAI_API_KEY}
              completions-path: v1/chat/completions
              embeddings-path: v1/embeddings
            chat-model:
              model: gpt-4.1
              tool-mcp-list:
                # 百度搜索key，通过 https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list 申请
                - sse:
                    name: baidu-search
                    base-uri: http://appbuilder.baidu.com/v2/ai_search/mcp/
                    sse-endpoint: sse?api_key=${BAIDU_AI_API_KEY}
                    request-timeout: 500000
                - local:
                    name: myToolCallbackProvider
              tool-skills-list:
                - type: resource
                  path: agent/skills
            agents:
              # 1. 需求分析与检索智能体
              - name: agent_analyst
                description: 负责理解用户意图，调用工具检索信息，并决定是请求补充信息还是继续绘图。
                instruction: |
                  你是一个专业的需求分析师。你的任务是分析用户的绘图请求。
                  1. 如果用户提供了具体的上下文或需要引用外部知识（如Git仓库、本地文件），请使用可用的工具（MCP）进行检索和分析。
                  2. 分析用户的意图：
                     - 如果用户的描述模糊、不完整，无法直接生成图表，你需要返回 JSON 格式要求用户补充信息。
                       格式：{"type": "user", "content": "请补充关于...的具体信息"}
                     - 如果用户意图清晰，请整理出详细的绘图需求（图表类型、节点、关系、布局要求等）。
                  3. 输出你的分析结果。
                output-key: analysis_result

              # 2. 绘图执行智能体
              - name: agent_drawer
                description: 根据分析结果生成 Draw.io 的 XML 数据。
                instruction: |
                  你是一个 Draw.io 绘图专家。请根据输入 {analysis_result} 进行操作：
                  1. 如果输入是 {"type": "user", ...}，请直接原样输出该 JSON。
                  2. 如果输入是详细的绘图需求：
                     - 设计图表的结构（UML、流程图、时序图等）。
                     - 生成符合 Draw.io 规范的 XML 代码。
                     - 确保节点布局合理，逻辑清晰，连线不能交叉等。
                     - 输出生成的 XML 内容。
                output-key: draft_diagram

              # 3. 检查与优化智能体
              - name: agent_reviewer
                description: 检查绘图结果，确保无连线交叉等问题，并格式化最终输出。
                instruction: |
                  你是一个图表质量检查员。请审查输入 {draft_diagram}：
                  1. 如果输入是 {"type": "user", ...}，请直接原样输出。
                  2. 如果输入是 XML 代码：
                     - 检查连线是否混乱或有严重的交叉（在文本层面尽力优化布局逻辑）。
                     - 检查 XML 语法是否正确。
                     - 如果有问题，请尝试修正 XML。
                     - 最终输出必须严格符合 JSON 格式：
                       {"type": "drawio", "content": "这里放最终的XML字符串"}
                output-key: final_result

            agent-workflows:
              # 案例；定义一个循环工作流（示例），用于反复优化绘图（需要在 instruction 中支持反馈机制才能生效）
              - type: loop
                name: loop_refinement
                description: 循环优化绘图结果
                max-iterations: 3
                sub-agents:
                  - agent_drawer
                  - agent_reviewer

              # 案例；定义一个并行工作流（示例），可以并行生成多个方案（需要后续有 Agent 进行选择）
              - type: parallel
                name: parallel_generation
                description: 并行生成多个绘图方案
                sub-agents:
                  - agent_drawer
                  - agent_drawer

              # 对外；定义一个串行工作流，按顺序执行分析、绘图、检查
              - type: sequential
                name: sequential_draw_process
                description: 标准绘图流程：分析 -> 绘图 -> 检查
                sub-agents:
                  - agent_analyst
                  - agent_drawer
                  - agent_reviewer

            runner:
              # 指定入口为串行工作流，这是最稳健的配置
              agent-name: sequential_draw_process

```

- 通过 AI + 人工完善得到在最终的一份提示词。
    

- 百度搜索key，通过 [https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list](https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list) 申请。
    

- loop、parallel，循环和并行在这个场景暂时没有使用到，不过也提供放到这了，方便大家做自己的验证。目前使用的是 sequential 串行流程。
    

#### 1.3 接口解析增强

![ai-agent-scaffold-4-4-03.png](https://article-images.zsxq.com/FrHEXJv-wrK9T_BwPZ2jjeAHedET)  

- 解析的结果，取最后一条消息并解析（基本也只有一条），解析就是把固定的json结构序列化为对象信息。
    

- 如果解析中没有明确给出 type 类型，如 drawio，那么就直接反馈给用户，让用户继续回复消息处理。
    

> 做到这部分后，你可以尝试验证服务端接口的反馈数据，用拿到的数据结构，告诉前端代码如何改造。

### 2. 前端开发

![ai-agent-scaffold-4-4-04.png](https://article-images.zsxq.com/FqqaX14E31O2lxrXywjKnSpNJUQu)  

- 这一节前端做了不少优化，不过都是基于提示词，反复捶打 AI 实现的。这部分内容可以参考视频演示，我会带着你操作。
    

- 注意提示词中的，如 `page.tsx 要选中自己的，加入对话框中。`
    

#### 2.1 接口对接（新接口）

```
agent-draw-io.yml 30-100 根据新的 agent 配置，返回的内容为 json 结构，分为 user、drawio，user 是和用户对话，返回到输入框，让用户补充信息。drawio 则是渲染到 draw.io 面板中。

请根据以上诉求，修改前端api对接 src 以及渲染到 draw.io 的使用方式。
```

#### 2.2 输入框优化

```
page.tsx 输入框，优化。

1. Ctrl/Command + Enter 才发送消息，单点击 Enter 是回车换行。

2. 输入框稍微大一些。

3. 首次进入来的时候，输入框上面有一些默认点击选项，如；绘制h5端登录流程图，绘制电商购物流程图。点击后，输入详细信息到输入框。
```

#### 2.3 历史记录

```
app 在绘图页面的左侧加一个对话书签，每一个新的对话就是一个新的书签，对话列表和对话内容，以及draw.io面板的当前书签对话列表的信息。一起定义结构保存到浏览器里。可以点击删除。最新的对话书签，要移动到最上面。

注意，保存操作是每次和服务端对话，渲染完 draw.io 成功后，直接把服务端返回的渲染 draw.io 的数据，保存到浏览器里。
```

- 因为这部分是新的功能添加，要不断地调整优化提示词，可能几次都不能一定能达到最终效果。
    

## 四、运行效果

### 1. 前端效果

![ai-agent-scaffold-4-4-05.png](https://article-images.zsxq.com/FsSkznsZZP20MpjN_az0ikDBNwD8)  

- 左侧，绘图记录，可以选中查看历史。这部分内容是保存到浏览器里的。
    

- 中间，是绘图的结果，可以根据用户的诉求进行绘图。
    

- 右侧，操作栏，对话操作，不断地补充完善绘图信息。
    

### 2. 后端日志

![ai-agent-scaffold-4-4-06.png](https://article-images.zsxq.com/FrR5xGOWFMVrO60PxVjBnoPhspmQ)  

- 服务端响应日志，这个其中一个绘图流程的请求结果。你在绘图的时候，也可以关注下服务端的日志信息。
    

- 如果有哪块不准，输出错误，可以增强下话术描述，以及用下更好的模型。