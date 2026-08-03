## 一、本章诉求

这一节从 ChatModelNode 节点流转 AgentNode 节点，做智能体 LlmAgent 的实例化操作，以及实现 AgentNode 装配操作。
## 二、流程设计

如图，智能体装配中，AgentNode 部分；

![ai-agent-scaffold-2-7-01.png](https://article-images.zsxq.com/FiNoZj24ZNebITWMfNHPgZbduidi)  

- 首先，AgentNode 节点是由 ChatModelNode 节点流转过来的，每个节点的流转都是类似的操作，处理完业务功能后，则路由到下一个节点继续完成其他业务。
    

- 之后，AgentNode 是一个多 LlmAgent 装配的过程，我们在配置智能体的时候，有一些复杂的场景则要多个 LlmAgent 分别做不同的事情，来完成一个整体的流程。所以这类的智能体是多个 LlmAgent 配置。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-7-02.png](https://article-images.zsxq.com/FvUGXrNJ6sBx9cPh4sLfdpz-RPTr)  

- 增加 AgentNode 节点，处理 LlmAgent 的构建，并装配到上下文中。
    

- 注意 AgentNode 节点的流转过程，以及整个装配中，拆分这些节点的切割思路。
### 2. 核心模块

#### 2.1 节点流转

```ini
@Slf4j
@Service
public class ChatModelNode extends AbstractArmorySupport {

    @Resource
    private AgentNode agentNode;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - ChatModelNode");

        // ... 业务

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return agentNode;
    }
    
}    
```

- 在 ChatModelNode 模型对话节点，注入 AgentNode 节点（本节新增加节点），处理完 ChatModelNode 装配后，router 路由到 agentNode
#### 2.2 智能体构建

```
@Slf4j
@Service
public class AgentNode extends AbstractArmorySupport {

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - AgentNode");

        // 1. 上下文获取数据
        ChatModel chatModel = dynamicContext.getChatModel();

        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        List<AiAgentConfigTableVO.Module.Agent> agents = aiAgentConfigTableVO.getModule().getAgents();

        for (AiAgentConfigTableVO.Module.Agent agentConfig : agents) {
            LlmAgent agent = LlmAgent.builder()
                    .name(agentConfig.getName())
                    .description(agentConfig.getDescription())
                    .model(new SpringAI(chatModel))
                    .instruction(agentConfig.getInstruction())
                    .outputKey(agentConfig.getOutputKey())
                    .build();

            dynamicContext.getAgentGroup().put(agentConfig.getName(), agent);
        }

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return defaultStrategyHandler;
    }

}
```

- 通过 AgentNode 节点，循环装配所有配置的 LlmAgent 装配后设置到上下文中。以 name 作为唯一键，后续需要使用这个 name 获取到对应的智能体。所有的这些智能体的基类都是 LlmAgent
    

- Google ADK 和 Spring AI 通过 new SpringAI(chatModel) 的方式进行衔接的。如果换做 langchain4j 也是可以的。