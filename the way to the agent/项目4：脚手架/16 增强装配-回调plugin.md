## 一、本章诉求

为 InMemoryRunner 运行体扩展 Plugin 插件能力，允许用户在智能体执行的各个阶段获取到上下文信息，并做出一定的监控、调整、治理的动作。  
   
如果你有学习过星球「码农会锁」的扳手工程，在设计模式框架章节，有一个 `applyBefore`、`applyAfter`、`applyAfterError` 的处理，它可以让你在使用的阶段做拦截或者打印最后的结果。这些设计都是相同的，所以说学编程，最后都是学的思想。语言就像你的刀枪棍棒，斧钺钩叉，思想才是你的一招一式。

## 二、流程设计

如图，增强运行体插件配置，可以在各个节点埋入钩子；

![ai-agent-scaffold-2-15-01.png](https://article-images.zsxq.com/FpgcuzfZv04bVhQEgbMsarbkb9KG)  

- Runner 的 Plugin 通过回调钩子在 AI Agent 运行流程生命周期的各个阶段执行。包括；用户输入信息、调用模型、调用工具、智能体执行等步骤中。这一工具，可以用在日志记录、性能分析、步骤调试、策略执行（权限）、监控对接（普罗米修斯）、请求或响应的调整（如敏感词的处理）等。
    

- 这些操作的步骤，就是图上的各个阶段的节点，可以被采集到。就像你设置的任何一个智能体 Agent 都可以拿到它的运行信息，甚至你可以在上下文中做一些拦截操作。
    

## 三、工程实现

### 1. 工程结构

![ai-agent-scaffold-2-15-02.png](https://article-images.zsxq.com/Fll0BBFUDTvEFmOB-eHFsDqZBzN9)  

- 首先，在 agent 智能体模块下，armory 装配中，定义一个 matter 物料模块。之后把 mcp 和新建的 plugin 一起拖进去，统一管理。MyLogPlugin、MyTestPlugin，是插件案例，用于测试使用。
    

- 之后，为了满足 Runner 运行体插件的配置，则需要在 AiAgentConfigTableVO 中添加对应的参数信息。到了 RunnerNode 获取插件配置，加载到运行体实例化中，这样就可以使用 Plugin 能力了。
    

### 2. 核心模块

#### 2.1 新增配置

```ini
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
            private List<String> pluginNameList;
        }

    }

}
```

- 在 Model 的 Runner 下，新增加插件配置 `pluginNameList`。
    

#### 2.2 加载插件

```ini
@Slf4j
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

        // 扩展插件
        List<BasePlugin> plugins;
        List<String> pluginNameList = runnerConfig.getPluginNameList();
        if (null != pluginNameList && !pluginNameList.isEmpty()) {
            plugins = new ArrayList<>();
            for (String pluginName : pluginNameList) {
                BasePlugin plugin = getBean(pluginName);
                plugins.add(plugin);
            }
        } else {
            plugins = ImmutableList.of();
        }

        // 会话运行节点
        return new InMemoryRunner(baseAgent, appName, plugins);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return defaultStrategyHandler;
    }

}
```

- 在构建 InMemoryRunner 运行体的时候，要判断 runnerConfig 配置是否有 plugins，如果没有则设置 `ImmutableList.of()` 空的对象。
    

- 如果有 pluginNameList 的配置，则通过配置的 Bean 的名称，从 Spring 容器中获取对应的对象。
    

#### 2.3 插件开发

##### 2.3.1 默认插件

```less
@Slf4j
@Service("myLogPlugin")
public class MyLogPlugin extends LoggingPlugin {
}
```

- MyLogPlugin 继承 LoggingPlugin 插件，主要为了设置个 `@Service("myLogPlugin")` 进行实例化。
    

- 读者可以点击进入 LoggingPlugin 了解里面的配置代码。
    

##### 2.3.2 扩展插件

```java
@Service("myTestPlugin")
public class MyTestPlugin extends BasePlugin {

    public MyTestPlugin(String name) {
        super(name);
    }

    public MyTestPlugin() {
        super("MyTestPlugin");
    }

    @Override
    public Maybe<Content> onUserMessageCallback(InvocationContext invocationContext, Content userMessage) {
        log.info("用户输入信息:{}", userMessage.text());
        return super.onUserMessageCallback(invocationContext, userMessage);
    }

    @Override
    public Maybe<Content> beforeAgentCallback(BaseAgent agent, CallbackContext callbackContext) {
        String agentName = agent.name();

        log.info("智能体名称:{}", agentName);

        return super.beforeAgentCallback(agent, callbackContext);
    }

    @Override
    public Maybe<LlmResponse> beforeModelCallback(CallbackContext callbackContext, LlmRequest llmRequest) {
        Optional<String> model = llmRequest.model();
        log.info("ai 模型:{}", model.orElse(""));

        return super.beforeModelCallback(callbackContext, llmRequest);
    }
}
```

- MyTestPlugin 测试插件开发，注意配置 `super("MyTestPlugin");` 插件名称。
    

- 之后小傅哥这里做了几个回调的点，打印了一些日志。你可以通过调试来看这些点都有什么内容。
    

## 四、测试验证

### 1. yml 配置

```ini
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
                - local:
                    name: myToolCallbackProvider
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

- 在 runner 运行体中，配置插件列表，这里配置了2个插件的 bean 的名称。
    

### 2. 单测验证

```ini
@Test
public void test_handlerMessage_03(){
    AiAgentRegisterVO aiAgentRegisterVO = applicationContext.getBean("100003", AiAgentRegisterVO.class);
    String appName = aiAgentRegisterVO.getAppName();
    InMemoryRunner runner = aiAgentRegisterVO.getRunner();
    Session session = runner.sessionService()
            .createSession(appName, "xiaofuge")
            .blockingGet();
    Content userMsg = Content.fromParts(Part.fromText("把xiaofuge转换为大写"));
    Flowable<Event> events = runner.runAsync("xiaofuge", session.id(), userMsg);
    List<String> outputs = new ArrayList<>();
    events.blockingForEach(event -> outputs.add(event.stringifyContent()));
    log.info("测试结果:{}", JSON.toJSONString(outputs));
}
```

```ini
You are an agent. Your internal name is "onlyAgent". The description about you is "小傅哥学习项目计划".'
26-01-03.20:40:25.669 [main            ] INFO  SpringAIObservabilityHandler - Request completed successfully: model=openai, type=chat, duration=2616ms, tokens=2198
26-01-03.20:40:25.671 [main            ] INFO  LoggingPlugin          - [logging_plugin] 🧠 LLM RESPONSE
26-01-03.20:40:25.671 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Agent: onlyAgent
26-01-03.20:40:25.671 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Content: xiaofuge 转换为大写是：XIAOFUGE
26-01-03.20:40:25.672 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Partial: false
26-01-03.20:40:25.672 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Turn Complete: true
26-01-03.20:40:25.674 [main            ] INFO  LoggingPlugin          - [logging_plugin] 📢 EVENT YIELDED
26-01-03.20:40:25.674 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Event ID: bdcd26d9-0388-4dbd-912f-7d32957444d7
26-01-03.20:40:25.674 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Author: onlyAgent
26-01-03.20:40:25.674 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Content: xiaofuge 转换为大写是：XIAOFUGE
26-01-03.20:40:25.675 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Final Response: true
26-01-03.20:40:25.676 [main            ] INFO  LoggingPlugin          - [logging_plugin] 🤖 AGENT COMPLETED
26-01-03.20:40:25.676 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Agent Name: onlyAgent
26-01-03.20:40:25.676 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Invocation ID: e-a50ede53-4a55-4f1d-835d-dc57168cd90b
26-01-03.20:40:25.677 [main            ] INFO  LoggingPlugin          - [logging_plugin] ✅ INVOCATION COMPLETED
26-01-03.20:40:25.677 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Invocation ID: e-a50ede53-4a55-4f1d-835d-dc57168cd90b
26-01-03.20:40:25.677 [main            ] INFO  LoggingPlugin          - [logging_plugin]    Final Agent: onlyAgent
26-01-03.20:40:25.677 [main            ] INFO  ChatServiceTest        - 测试结果:["xiaofuge 转换为大写是：XIAOFUGE"]
```

- 如，测试结果，符合预期。