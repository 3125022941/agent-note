## 一、本章诉求

为对话模型（ChatModelNode）的装配，添加 skills 技能配置，允许用户使用 resource 资源和映射的 path 路径的方式，在构建 AI Agent 智能体时，完成装配。  
   
skill 是什么？它像是一本技能书📚，把一阳指（mcp/py/shell/js）和狮吼功（prompt）合成了一整招。缩短了从用户把提示词发给AI客户端，进行分析，决策，再到 mcp 执行的过程，让诉求直达结果，token 减少了，幻觉减少了！  
   
随着 LLM 大模型能力的不断提升，并与 RAG、MCP、Skill 的结合，使得 Agent 智能体与完整的计算机环境（Computer/Phone）交互成为可能。这个过程中，一方面不断产生新的技术方案，一方面又不断的优化设计。就像 Skill 的出现，它不是替代 MCP，而是更准确的使用 MCP 能力。

## 二、技术介绍（skills 和 prompt + mcp）

如图，演示了一段 skill 的编写案例；

![ai-agent-scaffold-2-20-01.png](https://article-images.zsxq.com/Fq-oz35LQqL7ys0q652AcehFm2fj)  

- 场景：案例中体现的是，对电脑性能检测后，用一段下达命令的方式，告知用户如何优化电脑性能。
    

- 重点：如果不使用 skill，则需要描述一大段话术，让 ai 自己完成对用户场景诉求的分析，并按照步骤来调用对应的各个 mcp 服务（没有 skill 则需要把各类内容，都包装为 mcp 服务）。这个过程是比较消耗 token 的，也可能有不小的幻觉。现在有了 skill，我们可以适当的完整的写一段诉求文档，文档里嵌入可执行的脚本/mcp服务，让执行更可靠。
    

- 用途：那都有哪些场景可以写 skill 技能书呢？🤔 如；互联网公司里的系统巡检，在接收到报警日志后，拿到一个报警的系统和接口信息，之后用 skill 技能书，分别采集出对应的系统配置、上线日志、数据库/缓存情况、运营操作记录、全链路监控上的接口耗时情况等。之后在根据我们日常排查问题的时候经验，编写过程步骤，这样会更加准确。
    

> 所以，不是 skill、mcp 谁替代谁，而是 skill 对 mcp 进行增强，让 ai 执行时更加可靠。

## 三、工程实现

### 1. 工程结构

![ai-agent-scaffold-2-20-02.png](https://article-images.zsxq.com/Fk2-XUSPeGfRcIKsvWFhUdfqR95M)  

- 首先，对于 skills 的使用，Spring AI library 已经发布了相关的工具组件库 `spring-ai-agent-utils`，这套组件库里支持了 skills 的装配使用，可以使用 resources 资源加载方式或者绝对路径方式进行装配。
    

- 之后，在工程下 app 层 resources 资源中，添加了一些 skills 技能书，这些技术书可以按照自己的 agent 诉求编写，也可以在 Github 或则 skills 库里找一些配置。这里的 `battle-plan` 是小傅哥写好的一个基础技能书，pdf 是从官网下载技术书，地址：`[https://github.com/anthropics/skills/tree/main/skills](https://github.com/anthropics/skills/tree/main/skills)`
    

- 最后，在每个 agent 的 yml 配置中，与 tool-mcp-list 对应的，就是配置一个 tool-skills-list。
    

![ai-agent-scaffold-2-20-02.png](https://article-images.zsxq.com/Fk2-XUSPeGfRcIKsvWFhUdfqR95M)  

- 整个智能体 agent 的 yml 配置完成后，就在 ChatModelNode 节点，获取配置数据进行自动化装配。
    

### 2. 功能验证

#### 2.1 组件官网

**一个SpringAI库，它将ClaudeCode启发的工具和代理技能引入到您的AI应用程序中。**

地址: [https://github.com/spring-ai-community/spring-ai-agent-utils](https://github.com/spring-ai-community/spring-ai-agent-utils)

#### 2.2 引入配置（pom）

```
<!-- https://github.com/spring-ai-community/spring-ai-agent-utils -->
<dependency>
    <groupId>org.springaicommunity</groupId>
    <artifactId>spring-ai-agent-utils</artifactId>
    <version>0.4.2</version>
</dependency>
```

- 26年2月，发布到 0.4 版本，后续应该还会继续升级。如果有升级了。类调整了，可以调整下代码调用。jar 不断升级后，效果也会更好。咱们先完成一个对接，知道这样的场景是怎么玩起来的。
    

- 文档说明中，0.4.2 需要 2.0.0-M2 spring ai，测试中发现不使用也可以运行。如果需要升级，视频里演示了，可以升级框架以及 spring-boot-starter-parent 到 4.1.0-M1。不过鉴于很多实际应用场景，还是 3.x 版本 spring starter 框架，可以不用升级。
    

- 此外，除了引入 spring ai 库，也可以使用 [https://github.com/gotalab/skillport](https://github.com/gotalab/skillport) 配置 mcp（调用skills） 的方式进行使用，案例；[https://bugstack.cn/md/road-map/agent-skill.html](https://bugstack.cn/md/road-map/agent-skill.html)
    

#### 2.3 测试案例

```
public class SpringAiToolTest {

    public static void main(String[] args) {
        OpenAiApi openAiApi = OpenAiApi.builder()
                .baseUrl("https://apis.itedus.cn")
                .apiKey("sk-REDACTED**** 联系小傅哥申请")
                .completionsPath("v1/chat/completions")
                .embeddingsPath("v1/embeddings")
                .build();

        // https://github.com/spring-ai-community/spring-ai-agent-utils
//        ToolCallback toolCallback01 = SkillsTool.builder()
//                .addSkillsDirectory("/Users/fuzhengwei/coding/gitcode/KnowledgePlanet/road-map/xfg-dev-tech-agent-skills/docs/skills")
//                .build();

        ToolCallback toolCallback02 = SkillsTool.builder()
                .addSkillsResource(new ClassPathResource("agent/skills"))
                .build();

        ChatModel chatModel = OpenAiChatModel.builder()
                .openAiApi(openAiApi)
                .defaultOptions(OpenAiChatOptions.builder()
                        .model("gpt-4.1")
                        .toolCallbacks(new ArrayList<>(){{
                            add(toolCallback02);
                        }})
                        .build())
                .build();

        String call = chatModel.call("你具备什么技能");

        log.info("测试结果:{}", call);
    }

}
```

```
08:44:49.324 [main] INFO cn.bugstack.ai.test.api.tool.skills.SpringAiToolTest -- 测试结果:我具备多种技能，可以帮助你完成不同类型的任务。目前我有以下技能：

1. **pdf** ：这是一个综合性的PDF处理工具包，能够提取PDF文档中的文本和表格、生成新的PDF、合并/拆分PDF文档、填写表单和进行批量分析处理等。如果你需要操作PDF文档，比如提取内容、生成报告、填写表格等问题，我都可以帮你搞定。

2. **battle-plan** ：这是一个电脑性能优化工具。如果你的电脑运行缓慢或者需要提高性能，可以通过这个技能得到优化建议，帮助提升你的电脑运行速度和体验。

如果你有相关需求，可以直接告诉我，我会根据你的问题调用合适的技能来帮助你完成任务！你想尝试哪个呢？
```

- skills 技能书的编写可以支持 python、js、shell 脚本语言，如果你本地执行有失败，可能脚本和系统不适配（尤其Windows系统）。也可以做一些简单调整（用 trae.ai 这样的 ai ide 都可以）。
    

- toolCallback01、toolCallback02，配置的是一样的 skills，测试的时候加载一套就可以了。
    

- 如测试结果，它是可以帮你完成pdf的处理，或者为你的电脑优化做一些说明。
    

### 3. 技能装配（智能体）

#### 3.1 属性定义

**AiAgentConfigTableVO**

```
@Data
public static class ChatModel {
    private String model;
    private List<ToolMcp> toolMcpList;
    private List<ToolSkills> toolSkillsList;
    
    @Data
    public static class ToolSkills {
        /**
         * 类型；directory（用户配置的，映射进来的）、resource（放到工程下的）
         */
        private String type = "directory";
        /**
         * 路径；
         */
        private String path;
    }
}
```

- 在 ChatModel 下，定义 ToolSkills 技能书的配置对象，包括要配置的类型和路径。
    

#### 3.2 装配服务（skills）

```
public interface ToolSkillsCreateService {

    ToolCallback[] buildToolCallback(AiAgentConfigTableVO.Module.ChatModel.ToolSkills toolSkills) throws Exception;

}

@Service
public class DefaultToolSkillsCreateService implements ToolSkillsCreateService {

    @Override
    public ToolCallback[] buildToolCallback(AiAgentConfigTableVO.Module.ChatModel.ToolSkills toolSkills) throws Exception {

        String type = toolSkills.getType();
        String path = toolSkills.getPath();

        List<ToolCallback> toolCallbackList = new ArrayList<>();

        if ("directory".equals(type)){
            ToolCallback toolCallback = SkillsTool.builder()
                    .addSkillsDirectory(path)
                    .build();
            toolCallbackList.add(toolCallback);
        }

        if ("resource".equals(type)){
            ToolCallback toolCallback = SkillsTool.builder()
                    .addSkillsResource(new ClassPathResource(path))
                    .build();
            toolCallbackList.add(toolCallback);
        }

        return toolCallbackList.toArray(new ToolCallback[0]);
    }

}
```

- 按照 TooMcpCreateService 的接口，定义 ToolSkillsCreateService 装配服务接口。一个装配 mcp，一个装配 skills，他们都属于 tool 工具。
    

- 根据 type 类型，实现两种构建方式。`addSkillsDirectory(path)`、`addSkillsResource(new ClassPathResource(path))`
    

#### 3.3 调用装配

```
@Slf4j
@Service
public class ChatModelNode extends AbstractArmorySupport {

    @Resource
    private AgentNode agentNode;

    @Resource
    private DefaultMcpClientFactory defaultMcpClientFactory;

    @Resource
    private ToolSkillsCreateService toolSkillsCreateService;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - ChatModelNode");

        // 获取上下文对象
        OpenAiApi openAiApi = dynamicContext.getOpenAiApi();

        // 获取配置对象
        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        AiAgentConfigTableVO.Module.ChatModel chatModelConfig = aiAgentConfigTableVO.getModule().getChatModel();
        List<AiAgentConfigTableVO.Module.ChatModel.ToolMcp> toolMcpList = chatModelConfig.getToolMcpList();
        List<AiAgentConfigTableVO.Module.ChatModel.ToolSkills> toolSkillsList = chatModelConfig.getToolSkillsList();

        // 构建mcp服务（工厂）
        List<ToolCallback> toolCallbackList = new ArrayList<>();

        if (null != toolMcpList && !toolMcpList.isEmpty()) {
            for (AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp : toolMcpList) {
                TooMcpCreateService tooMcpCreateService = defaultMcpClientFactory.getTooMcpCreateService(toolMcp);
                ToolCallback[] toolCallbacks = tooMcpCreateService.buildToolCallback(toolMcp);
                toolCallbackList.addAll(List.of(toolCallbacks));
            }
        }

        // 构建skills服务
        if (null != toolSkillsList && !toolSkillsList.isEmpty()) {
            for (AiAgentConfigTableVO.Module.ChatModel.ToolSkills toolSkills : toolSkillsList) {
                ToolCallback[] toolCallbacks = toolSkillsCreateService.buildToolCallback(toolSkills);
                toolCallbackList.addAll(List.of(toolCallbacks));
            }
        }

        // 构建对话模型
        ChatModel chatModel = OpenAiChatModel.builder()
                .openAiApi(openAiApi)
                .defaultOptions(OpenAiChatOptions.builder()
                        .model(chatModelConfig.getModel())
                        .toolCallbacks(toolCallbackList)
                        .build())
                .build();

        dynamicContext.setChatModel(chatModel);

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return agentNode;
    }

}
```

- ChatModelNode 的装配，在构建 mcp 服务（工厂）后面，继续做 skills 服务的装配。
    

## 四、测试验证

### 1. yml配置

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

#                - type: directory
#                  path: /Users/fuzhengwei/coding/gitcode/KnowledgePlanet/ai-agent-scaffold/ai-agent-scaffold-lite/docs/dev-ops/agent/skills
            agents:
              - name: onlyAgent
                description: 小傅哥学习项目计划
                instruction: |
                  通过百度检索小傅哥编程实战项目，并根据检索内容，针对初学用户给出学习计划。
            runner:
              agent-name: onlyAgent
              plugin-name-list:
                - myTestPlugin
                - myLogPlugin
```

- 资源（baidu-search）：[https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list](https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list)
    

- tool-skills-list，这里装配了 resource 下的技能书，另外 directory 方式也可以使用。目前案例的话，2个方式，使用一个即可。如果你还有其他 skills 的引入也可以配置。
    

### 2. 单测验证

```
@Slf4j
@RunWith(SpringRunner.class)
@SpringBootTest
public class ChatServiceTest {

    @Resource
    private IChatService chatService;

    @Value("classpath:file/dog.png")
    private org.springframework.core.io.Resource imageResource;

    @Test
    public void test_handleMessage_01() {
        List<String> message = chatService.handleMessage("100003", "xiaofuge", "你具备哪些skill技能");
        log.info("测试结果:{}", JSON.toJSONString(message));
    }
    
}    
```

- 如测试一样，我们就可以看到 ai agent 已经具备了 skills 的能力了。