## 一、本章诉求

在 AiApi、ChatModel、Agent 装配完成后，接下来要进入到智能体工作流编排的操作了，他们的组合可能是 LoopAgent 把几个 LlmAgent 作为子 Agent，也有可能是 ParallelAgent 把几个 LlmAgent 作为并行，最后又会被 SequentialAgent 串行使用。

正是因为这块能有多重组合，所以，我们才需要有一个流转判断器的节点，让这些节点的执行可以串联起来。
## 二、流程设计

如图，智能体装配中，AgentWorkflowNode 部分；

![ai-agent-scaffold-2-8-01.png](https://article-images.zsxq.com/FkRFVr0f_g-N7Uz2ZJ6S7hv8vSAo)  

- 首先，这一节重点设计关于 AgentWorkflowNode 到其他3个节点节点的流转操作，包括；LoopAgent、ParallelAgentNode、SequentialAgentNode，并最终由 SequentialAgentNode 作为结束，也就是最后是一个序列化的执行。
    

- 注意，LoopAgent、ParallelAgentNode、SequentialAgentNode 这三个节点，本节只关注他们的流转操作，后续在做具体的节点功能实现。
    

- 另外，还有一种可能，就是单一智能体 LlmAgent 直接作为结束，没有配置 SequentialAgentNode 包装一层序列化执行，后续在扩展这部分。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-8-02.png](https://article-images.zsxq.com/Fu2rmkM__VnPeq5VscqgEnQ-3fIm)  

- 如图，设计 AgentWorkflowNode 进入到 workflow 中每一个节点的流转操作。这部分可以参考 LoopAgentTest、ParallelAgentTest、SequentialAgentTest 来对照思考本部分设计。
### 2. 链路分析

```ini
agent-workflows:
  - type: sequential
    name: CodePipelineAgent
    description: Executes a sequence of code writing, reviewing, and refactoring.
    sub-agents:
      - CodeWriterAgent
      - CodeReviewerAgent
      - CodeRefactorerAgent
```

- 首先，这部分的编码要根据设计的 `agent-workflows` 配置来，type 是三种 Agent 智能体类型，可能是 LoopAgent、ParallelAgentNode、SequentialAgentNode 的任何一个。所以，要先有 AgentWorkflowNode 进行分发。
    

- 之后，从 LoopAgent、ParallelAgentNode 开始，这2个节点可能会出现循环，先进入哪一个，都有可能在进入另外一个。比如；LoopAgent -> ParallelAgentNode，或者 ParallelAgentNode -> LoopAgent，那么就需要在这2个节点的流转中，还要处理他们的内部循环。
    

- 最后，SequentialAgentNode 作为最终结束节点，因为 SequentialAgentNode 本身就是顺序的序列化执行，从配置上来说，作为最后的兜底最为合适，也更易于配置出各种智能体流转组合的类型。
    

- 注意，如果将来你要的组合更为复杂，甚至可能是 `SequentialAgentNode(LlmAgent01、LlmAgent02) -> SequentialAgentNode(LlmAgent03、LlmAgent04) -> LoopAgent(SequentialAgentNode01、SequentialAgentNode02、LlmAgent05) -> ParallelAgentNode(LlmAgent06、LlmAgent07、LlmAgent08) -> SequentialAgentNode(LoopAgent01、ParallelAgentNode01、LlmAgent09、xiaofugeAgent10)` 也可以扩展 AgentWorkflowNode + 后续几个节点的流转，来做处理的。不过有时候设计 Agent 执行链路，太过于复杂，会导致上下文过长，出现幻觉更大。而更加明确清晰的 Agent 链路，效果也会更好。
### 3. 核心模块

#### 3.1 枚举定义

```ini
public enum AgentTypeEnum {

    Loop("循环执行","loop","loopAgentNode"),
    Parallel("并行执行","parallel","parallelAgentNode"),
    Sequential("串行执行","sequential","sequentialAgentNode"),

    ;

    private String name;
    private String type;
    private String node;

    public static AgentTypeEnum fromType(String type) {
        if (type == null) {
            return null;
        }
        for (AgentTypeEnum value : values()) {
            if (value.getType().equalsIgnoreCase(type)) {
                return value;
            }
        }
        return null;
    }

}
```

- 为了方便使用不同类型的流转操作，这里把几种类型定义枚举，并提供通过 yml 文件配置 agent 的 type 获取到对应的智能体。
#### 3.2 主流转节点

```ini
@Slf4j
@Service
public class AgentWorkflowNode extends AbstractArmorySupport {

    @Resource
    private LoopAgentNode loopAgentNode;

    @Resource
    private ParallelAgentNode parallelAgentNode;

    @Resource
    private SequentialAgentNode sequentialAgentNode;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - AgentWorkflowNode");

        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = aiAgentConfigTableVO.getModule().getAgentWorkflows();

        if (null == agentWorkflows || agentWorkflows.isEmpty()) {
            throw new RuntimeException("agentWorkflows is null");
        }

        dynamicContext.setAgentWorkflows(agentWorkflows);

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {

        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();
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

- 通过 AgentWorkflowNode 的判断，可以流转到任意一个类型的节点。
    

- 注意，如果用户配置的流转节点不在此枚举范围会报错，那么如果用户只想配置一个 LlmAgent 不配置任何的包装动作，loop、parallel、sequential，则会报错。后续也会对这块在做处理，我们先来学习最基础的流转（如果你学习透彻了，也可以自己扩展）。


#### 3.3 子流转节点
##### 3.3.1 loop 循环

```ini
@Slf4j
@Service
public class LoopAgentNode extends AbstractArmorySupport {
  
    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();
        if (null == agentWorkflows || agentWorkflows.isEmpty()) {
            return defaultStrategyHandler;
        }

        AiAgentConfigTableVO.Module.AgentWorkflow agentWorkflow = agentWorkflows.get(0);

        String type = agentWorkflow.getType();
        AgentTypeEnum agentTypeEnum = AgentTypeEnum.fromType(type);

        if (null == agentTypeEnum) {
            throw new RuntimeException("agentWorkflow type is error!");
        }

        String node = agentTypeEnum.getNode();

        return switch (node) {
            case "parallelAgentNode" -> getBean("parallelAgentNode");
            case "sequentialAgentNode" -> getBean("sequentialAgentNode");
            default -> defaultStrategyHandler;
        };
    }

}
```

- 进入 LoopAgentNode 可以流转到 parallelAgentNode、sequentialAgentNode
##### 3.3.2 parallel 并行

```ini
@Slf4j
@Service
public class ParallelAgentNode extends AbstractArmorySupport {

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();
        if (null == agentWorkflows || agentWorkflows.isEmpty()) {
            return defaultStrategyHandler;
        }

        AiAgentConfigTableVO.Module.AgentWorkflow agentWorkflow = agentWorkflows.get(0);

        String type = agentWorkflow.getType();
        AgentTypeEnum agentTypeEnum = AgentTypeEnum.fromType(type);

        if (null == agentTypeEnum) {
            throw new RuntimeException("agentWorkflow type is error!");
        }

        String node = agentTypeEnum.getNode();

        return switch (node) {
            case "loopAgentNode" -> getBean("loopAgentNode");
            case "sequentialAgentNode" -> getBean("sequentialAgentNode");
            default -> defaultStrategyHandler;
        };
    }
}
```

- 进入 ParallelAgentNode 可以流转到 loopAgentNode、sequentialAgentNode
##### 3.3.3 sequential 序列

```less
@Slf4j
@Service
public class SequentialAgentNode extends AbstractArmorySupport {

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return runnerNode;
    }

}
```

- 这三个节点，主要先体现关于流转的操作，后续在讲解每个几点里的功能装配。
    

- 进入到 SequentialAgentNode 目前则只作为兜底，不在循环。后续我们在做一些复杂的扩展。