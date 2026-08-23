## 一、本章诉求

基础的智能体装配一个链路做完，并验证了会话的设计，让整个链路跑通。之后我们做一下增强设计操作。让整个智能体可以在后续适应更多的场景使用。  
   
这一节，我们先来做下 RunnerNode 的增强，也就是前面提到的，用户如果只是配置一个基础的 Agent 不在配置其他的 loop（循环）、parallel（并行）、sequential（序列），就结束了。那么这里要怎么流转到 RunnerNode。

## 二、流程设计

如图，从 AgentWorkflowNode 流转到 RunnerNode 设计；

![ai-agent-scaffold-2-12-01.png](https://article-images.zsxq.com/FgGm-AZm2YVILWR6idWMYH5M7S2v)  

- 首先，在有了前面的内容学习后，我们了解到 RunnerNode 会做 InMemoryRunner 的构建，而这个对象的构建是需要拿到 SequentialAgentNode 作为最后一个节点，构建的 SequentialAgent 写入到上下文，到 RunnerNode 节点使用。它的核心本质是拿到 InMemoryRunner 创建的时候，所需 Agent 智能体。
    

- 之后，这个 Agent 智能体，不非得以一个固定的写死，而是可以在配置文件中添加以 runner 配置，指定装配到 runner 中的 agent 名称。之后在 RunnerNode 构建 InMemoryRunner 的时候，则从上下文通过智能体名称获取 agent 装配进来即可。
    

- 最后，思考下，AgentWorkflowNode 什么时候流转，这个流转则是根据当前 agentWorkflows 是不为空了，为空则直接流转到 RunnerNode 即可。RunnerNode 会根据配置的关联 agentName 进行配置。`这部分看代码的yml文件会更加清晰`
    

## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-12-02.png](https://article-images.zsxq.com/Fl0qr1AKFxYhmCCkt-24XfqSimGr)  

- 首先，在 AiAgentConfigTableVO 中增加一个 Runner.agentName 配置，以这样的方式指定运行节点配置的智能体名称。
    

- 之后，这样操作后，就可以从 AgentWorkflowNode 流转到 RunnerNode，不需要在去处理 loop、parallel、sequence 的包装节点了。
    

### 2. 核心模块

#### 2.1 增加配置

##### 2.1.1 配置对象

```
@Data
public class AiAgentConfigTableVO {

    /**
     * 应用名称
     */
    private String appName;

    /**
     * 智能体配置
     */
    private Agent agent;

    /**
     * 智能体模块
     */
    private Module module;

    @Data
    public static class Agent {

        /**
         * 智能体ID
         */
        private String agentId;

        /**
         * 智能体名称
         */
        private String agentName;

        /**
         * 智能体描述
         */
        private String agentDesc;

    }

    @Data
    public static class Module {

        private AiApi aiApi;

        private ChatModel chatModel;

        private List<Agent> agents;

        private List<AgentWorkflow> agentWorkflows;

        private Runner runner;

        // ... 省略部分

        @Data
        public static class Runner {
            private String agentName;
        }

    }

}
```

- 本节在 Module 下增加了 Runner 配置，在 Runner 下指定 agentName，这样就可以更加灵活的控制最后要执行的智能体是哪个，测试的时候也非常方便的验证单一智能体和组合智能体。
    

- 此外，RunnerNode 的配置，创建 InMemoryRunner 还可以扩展 plugin 插件，比如一些日志的拦截，或则 callback 回调的操作。本章节课程还没涉及到，学习的伙伴可以阅读官网 [google adk plugins](https://google.github.io/adk-docs/plugins/) 文档来拓展学习下。后续我们做扩展。
    

##### 2.1.2 配置文件

**yml配置** only-one-agent.yml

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
                    request-timeout: 5000
            agents:
              - name: onlyAgent
                description: 小傅哥学习项目计划
                instruction: |
                  通过百度检索小傅哥编程实战项目，并根据检索内容，针对初学用户给出学习计划。
            runner:
              agent-name: onlyAgent

```

- tables 下增加一个 testAgent03 配置，配置一个单体 agent 智能体。
    

- 注意 runner 配置的 `agent-name: onlyAgent` 指定智能体名称。无论配置的是单体还是其他的都要指定。
    

```
agent-workflows:
  - type: parallel
    name: ParallelWebResearchAgent
    description: Runs multiple research agents in parallel to gather information.
    sub-agents:
      - RenewableEnergyResearcher
      - EVResearcher
      - CarbonCaptureResearcher
  - type: sequential
    name: ResearchAndSynthesisPipeline
    description: Coordinates parallel research and synthesizes the results.
    sub-agents:
      - ParallelWebResearchAgent
      - SynthesisAgent
runner:
  agent-name: ResearchAndSynthesisPipeline
```

- 举例，复杂智能体配置，也要指定 runner 配置的智能体名称。指定了哪个，就用哪个装配到 InMemoryRunner 中。
    

#### 2.2 节点流转

```
@Slf4j
@Service
public class AgentWorkflowNode extends AbstractArmorySupport {

    @Resource
    private LoopAgentNode loopAgentNode;

    @Resource
    private ParallelAgentNode parallelAgentNode;

    @Resource
    private SequentialAgentNode sequentialAgentNode;

    @Resource
    private RunnerNode runnerNode;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - AgentWorkflowNode");

        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = aiAgentConfigTableVO.getModule().getAgentWorkflows();

        if (null == agentWorkflows || agentWorkflows.isEmpty()) {
            // 如果未配置 agentWorkflows 则直接流转到 RunnerNode
            return router(requestParameter, dynamicContext);
        }

        dynamicContext.setAgentWorkflows(agentWorkflows);

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {

        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();

        if (null == agentWorkflows || agentWorkflows.isEmpty()) {
            return runnerNode;
        }

        AiAgentConfigTableVO.Module.AgentWorkflow agentWorkflow = agentWorkflows.get(0);

        String type = agentWorkflow.getType();
        AgentTypeEnum agentTypeEnum = AgentTypeEnum.fromType(type);

        if (null == agentTypeEnum) {
            throw new RuntimeException("agentWorkflow type is error!");
        }

        String node = agentTypeEnum.getNode();

        return switch (node) {
            case "loopAgentNode" -> loopAgentNode;
            case "parallelAgentNode" -> parallelAgentNode;
            case "sequentialAgentNode" -> sequentialAgentNode;
            default -> defaultStrategyHandler;
        };

    }

}
```

注意这一节的调整；

- doApply，判断 agentWorkflows 如果为空，则直接执行 router 方法。
    

- get，在判断下，agentWorkflows 如果为空，则走到 runnerNode，就不需要再走下面的 loopAgentNode、parallelAgentNode、sequentialAgentNode 的操作了。
    

#### 2.3 执行构建（Runner）

```
@Service
public class RunnerNode extends AbstractArmorySupport {

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - RunnerNode");

        // 入参对象
        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        String appName = aiAgentConfigTableVO.getAppName();
        String agentId = aiAgentConfigTableVO.getAgent().getAgentId();
        String agentName = aiAgentConfigTableVO.getAgent().getAgentName();
        String agentDesc = aiAgentConfigTableVO.getAgent().getAgentDesc();

        // Runner 运行体
        InMemoryRunner runner = this.createRunner(requestParameter, dynamicContext, appName);

        // 构建注册对象
        AiAgentRegisterVO aiAgentRegisterVO = AiAgentRegisterVO.builder()
                .agentId(agentId)
                .appName(appName)
                .agentName(agentName)
                .agentDesc(agentDesc)
                .runner(runner)
                .build();

        // 注册到 Spring 容器
        registerBean(agentId, AiAgentRegisterVO.class, aiAgentRegisterVO);

        return aiAgentRegisterVO;
    }

    private InMemoryRunner createRunner(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext, String appName) {
        AiAgentConfigTableVO.Module.Runner runnerConfig = requestParameter.getAiAgentConfigTableVO().getModule().getRunner();

        // 获取智能体（用这个智能体装配 InMemoryRunner）
        BaseAgent baseAgent = dynamicContext.getAgentGroup().get(runnerConfig.getAgentName());

        // 会话运行节点
        return new InMemoryRunner(baseAgent, appName);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return defaultStrategyHandler;
    }

}
```

- RunnerNode 节点的变化，主要在于构建 InMemoryRunner 的时候，不再是从上下文取一个固定的 SequentialAgent 智能体实现类，而是根据配置的 `runnerConfig.getAgentName()` 从 `dynamicContext.getAgentGroup()` 上下文获取对象来填充。
    

## 四、测试验证

### 1. 配置调整（yml）

![ai-agent-scaffold-2-12-03.png](https://article-images.zsxq.com/FiKrxyf2kNAFGzejFPhjF4QQxmcB)  

- 这部分可以对照本节的课程代码来看，新增加了 only-one-agent.yml 配置文件，并在 application-dev.yml 进行加载操作。此外也注意其他的配置文件要做相应的调整。
    

- agent 配置文件里的 url、apikey 要做相应的调整，确保是可用的。
    

### 2. 单测方法

```
@Slf4j
@RunWith(SpringRunner.class)
@SpringBootTest
public class ChatServiceTest {

    @Resource
    private IChatService chatService;

    @Test
    public void test_handleMessage_01() throws InterruptedException {
        List<String> messages = chatService.handleMessage("100001", "xiaofuge", "你具备哪些能力");
        log.info("测试结果:{}", JSON.toJSONString(messages));
    }

    @Test
    public void test_handleMessage_03() throws InterruptedException {
        List<String> messages = chatService.handleMessage("100003", "xiaofuge", "给我一份学习计划");
        log.info("测试结果:{}", JSON.toJSONString(messages));
    }

    @Test
    public void test_queryAiAgentConfigList() {
        List<AiAgentConfigTableVO.Agent> agents = chatService.queryAiAgentConfigList();
        log.info("测试结果:{}", JSON.toJSONString(agents));
    }

}
```

![ai-agent-scaffold-2-12-04.png](https://article-images.zsxq.com/FuZkJGOUnTr895e-h_YHFaK4uNcV)  

- test_handleMessage_01、test_handleMessage_03，两个测试方法，03 是怎么新增加的单一智能体。
    

- 运行 test_handleMessage_03 我们可以得到一份智能体规划的学习计划。你也可以尝试配置自己的智能体，并给它更为准确的信息，让它来做规划处理。