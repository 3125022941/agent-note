## 一、本章诉求

通过功能测试代码，使用 `Spring AI`、`LangChain4J`、`Google ADK` 框架对接 AI 服务，完成功能验证。为后续做 AI Agent 智能体脚手架做准备。  
   
这部分内容会设计到 API 的使用，这些 AI 框架，属于把接口包装成通用能力。如果感兴趣，可以看下这个资料；[https://bugstack.cn/md/project/chatgpt/sdk/chatglm-sdk-java-v2.html](https://bugstack.cn/md/project/chatgpt/sdk/chatglm-sdk-java-v2.html)
## 二、框架介绍

### 1. Spring AI

官网：[https://docs.spring.io/spring-ai/reference/1.0/index.html](https://docs.spring.io/spring-ai/reference/1.0/index.html)  
   
Spring AI 项目旨在简化集成人工智能功能的应用程序的开发，避免不必要的复杂性。  
   
该项目从 LangChain 和 LlamaIndex 等知名的 Python 项目中汲取灵感，但 Spring AI 并非这些项目的直接移植。该项目创立的初衷是，下一代生成式人工智能应用不仅面向 Python 开发者，还将广泛应用于多种编程语言。

> 在使用体验下 Spring AI 可以更好的结合 Spring 整个框架，整个接口的定义形式和使用方式，会更符合你对于 Spring 整体的使用习惯。

### 2. LangChain4J

官网：[https://docs.langchain4j.info/](https://docs.langchain4j.info/)  
   
LangChain4j 的目标是简化将 LLM 集成到 Java 应用程序中的过程。  
   
LangChain4j 始于 2023 年初 ChatGPT 热潮期间。 我们注意到与众多 Python 和 JavaScript LLM 库和框架相比，缺少 Java 对应物， 我们必须解决这个问题！ 虽然我们的名字中有"LangChain"，但该项目是 LangChain、Haystack、 LlamaIndex 和更广泛社区的想法和概念的融合，并加入了我们自己的创新。

### 3. Google ADK

官网：[https://google.github.io/adk-docs/get-started/java/#example](https://google.github.io/adk-docs/get-started/java/#example)  
   
代理开发工具包 (ADK) 是一个灵活且模块化的框架，用于开发和部署 AI 代理 。ADK 针对 Gemini 和 Google 生态系统进行了优化，但它与模型和部署方式无关，并且是为……而构建的。 与其他框架的兼容性 。ADK 的设计宗旨是让代理开发更像软件开发，使开发人员能够更轻松地创建、部署和编排从简单任务到复杂工作流程的各种代理架构。

> 在使用体验上 Google ADK 自身是可以完整构建全部智能体的，但它又兼容了 Spring AI、LangChain4j 两个框架，让这2个框架负责 AI 对接，而 Google ADK 负责 Agent 的编排和插件的处理，这样使用起来非常不错

## 三、功能测试

### 1. 工程结构

![ai-agent-scaffold-2-2-01.png](https://article-images.zsxq.com/Fui7mfi63nIZ6LKo4H-W9e-CWBSd)  

- ai-agent-scaffld-lite 是整个创建出来的脚手架工程，这一节我们在 app 模块下，进行功能测试，了解这些框架 API 的使用。
    

- 在使用的时候，需要先在 pom 引入 `Spring AI`、`LangChain4J`、`Google ADK` 框架，同时还引入了设计模式框架（星球「码农会锁」规则树框架）
    

- `test/api` 下，增加了 tool、model，之后分别使用 `Spring AI`、`LangChain4J` 两个框架的进行验证。最后再在 agent 下，进行 Google ADK 的验证。
### 2. 接口说明

```
curl https://apis.**** *.cn/v1/chat/completions -H "Content-Type: application/json" -H "Authorization: Bearer sk-REDACTED**** *你的完整apikey" -d '{
  "model": "gpt-4o",
  "messages": [
    {
      "role": "user",
      "content": "1+1"
    }
  ]
}'
```

- 无论是 OpenAI、Google、智谱、阿里、百度等，这些大模型都有这样的请求接口地址，而我们使用的框架，`Spring AI`、`LangChain4J`、`Google ADK`，都可以理解为是对这些基础接口的封装，之后在做一些功能的扩展。
    

- 在星球项目，也有关于 SDK 组件的开发，来对接 AI 接口。详细可以看；[https://bugstack.cn/md/project/chatgpt/sdk/chatglm-sdk-java-v2.html](https://bugstack.cn/md/project/chatgpt/sdk/chatglm-sdk-java-v2.html)
### 3. 功能测试

因为我们做的是一个脚手架开发，很多地方都要进行动态化创建。所以要做编码的处理，而不能直接使用一些 Starter 通过 YML 文件处理。比如，像是 Spring AI 可以通过 YML 配置就能启动，但我们这里要做脚手架，所以要知道怎么编码的方式处理。

#### 3.1 模型服务

##### 3.1.1 Spring AI

```
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.ai.openai.OpenAiChatOptions;
import org.springframework.ai.openai.api.OpenAiApi;

/**
 * Spring AI Test
 * 文档：<a href="https://docs.spring.io/spring-ai/reference/1.0/api/advisors.html">spring ai</a>
 * @author xiaofuge bugstack.cn @小傅哥
 * 2025/12/14 09:15
 */
@Slf4j
public class SpringAiApiTest {

    public static void main(String[] args) {
        OpenAiApi openAiApi = OpenAiApi.builder()
                .baseUrl("https://apis.itedus.cn")
                .apiKey("sk-REDACTED**** 需要换成你的apikey")
                .completionsPath("v1/chat/completions")
                .embeddingsPath("v1/embeddings")
                .build();

        ChatModel chatModel = OpenAiChatModel.builder()
                .openAiApi(openAiApi)
                .defaultOptions(OpenAiChatOptions.builder()
                        .model("gpt-4.1")
                        .build())
                .build();

        String call = chatModel.call("hi 你好哇!");

        log.info("测试结果:{}", call);
    }

}
```

- 文档：[https://docs.spring.io/spring-ai/reference/1.0/api/advisors.html](https://docs.spring.io/spring-ai/reference/1.0/api/advisors.html)
    

- OpenAiApi 接口的目的，是创建对接 ai 服务接口，HTTP 框架的方式进行衔接。
    

- ChatModel 是具体的对话的模型，把创建的 AI 接口和要使用的模型，都在 ChatModel 构建的时候进行创建。
    

##### 3.1.2 LangChain4J

```
import dev.langchain4j.model.openai.OpenAiChatModel;
import lombok.extern.slf4j.Slf4j;

/**
 * LangChain4j
 * <p>
 * 文档：<a href="https://docs.langchain4j.info/">langchain4j</a>
 * 案例：<a href="https://github.com/langchain4j/langchain4j-examples">langchain4j-examples</a>
 *
 * @author xiaofuge bugstack.cn @小傅哥
 * 2025/12/14 09:20
 */
@Slf4j
public class LangChain4jApiTest {

    public static void main(String[] args) {
        OpenAiChatModel model = OpenAiChatModel.builder()
                .baseUrl("https://apis.itedus.cn/v1")
                .apiKey("sk-REDACTED**** 需要换成你的apikey")
                .modelName("gpt-4o-mini")
                .build();

        String chat = model.chat("hi 你好哇!");
        log.info("测试结果:{}", chat);
    }

}
```

- langchain4j 的对接和 Spring AI 基本类似，这东西主要使用了一套明白了，其他的你也能对照找到。因为 Spring AI 也说：`该项目从 LangChain 和 LlamaIndex 等知名的 Python 项目中汲取灵感`。
    

- 后面脚手架更多是会使用 Spring AI 框架，做 langchain4j 案例，更多的是为了增强这么知识。
    

#### 3.2 工具对接（MCP）

关于 MCP 是什么，可以在 [《AI MCP Gateway 网关服务系统》](https://t.zsxq.com/SNsgH) 第二部分协议分析进行补充，还会带着你做 MCP 的编写案例。

##### 3.2.1 Spring AI

**cn.bugstack.ai.test.api.agent.LoopAgentTest**

```
OpenAiApi openAiApi = OpenAiApi.builder()
        .baseUrl("https://apis.itedus.cn")
        .apiKey("sk-REDACTED**** 联系小傅哥获取申请渠道")
        .completionsPath("v1/chat/completions")
        .embeddingsPath("v1/embeddings")
        .build();
ChatModel chatModel = OpenAiChatModel.builder()
        .openAiApi(openAiApi)
        .defaultOptions(OpenAiChatOptions.builder()
                .model("gpt-4.1")
                .build())
        .build();

LlmAgent initialWriterAgent =
        LlmAgent.builder()
                .model(new SpringAI(chatModel))
                .name("InitialWriterAgent")
                .description(
                        "Writes the initial document draft based on the topic, aiming for some initial"
                                + " substance.")
                .instruction(
                        """
                            You are a Creative Writing Assistant tasked with starting a story.
                            Write the *first draft* of a short story (aim for 2-4 sentences).
                            Base the content *only* on the topic provided below. Try to introduce a specific element (like a character, a setting detail, or a starting action) to make it engaging.
        
                            Output *only* the story/document text. Do not add introductions or explanations.
                        """)
                .outputKey(STATE_CURRENT_DOC)
                .includeContents(NONE)
                .build();
                
LoopAgent refinementLoop =
        LoopAgent.builder()
                .name("RefinementLoop")
                .description("Repeatedly refines the document with critique and then exits.")
                .subAgents(criticAgentInLoop, refinerAgentInLoop)
                .maxIterations(5)
                .build();                
```

- Google ADK 是通过 LlmAgent 类构建单一一个智能体的，构建中需要通过实例化 Spring AI 包装 Model 对象。
    

- 之后每一个 LlmAgent 智能体，可以通过 LoopAgent 做一层包装，也就是 subAgents 配置。这个过程，是一个智能体的分析、决策、执行的过程。但要限定最大步骤 maxIterations(5)，避免一直执行下去。
    

##### 3.3.2 并行

**cn.bugstack.ai.test.api.agent.ParallelAgentTest**

```
ParallelAgent parallelResearchAgent =
        ParallelAgent.builder()
                .name("ParallelWebResearchAgent")
                .subAgents(researcherAgent1, researcherAgent2, researcherAgent3)
                .description("Runs multiple research agents in parallel to gather information.")
                .build();
```

- ParallelAgent 可以组装 LlmAgent、LoopAgent，当然你也可以嵌套组合更复杂的智能体。
    

##### 3.3.3 串行

**cn.bugstack.ai.test.api.agent.SequentialAgentTest**

```
SequentialAgent codePipelineAgent =
        SequentialAgent.builder()
                .name("CodePipelineAgent")
                .description("Executes a sequence of code writing, reviewing, and refactoring.")
                // The agents will run in the order provided: Writer -> Reviewer -> Refactorer
                .subAgents(codeWriterAgent(chatModel), codeReviewerAgent(chatModel), codeRefactorerAgent(chatModel))
                .build();
```

- SequentialAgent 则可以把 LlmAgent、LoopAgent、ParallelAgent 进行组合使用。