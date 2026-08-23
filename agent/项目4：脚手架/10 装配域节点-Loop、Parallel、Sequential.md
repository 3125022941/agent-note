## 一、本章诉求

从 AgentWorkflowNode 开始，要进入 LoopAgent、ParallelAgent、SequentialAgent，这几个节点都是类似的，我们一起来处理下。
## 二、流程设计

如图，智能体装配中，LoopAgentNode、ParallelAgentNode、SequentialAgentNode 部分；

![ai-agent-scaffold-2-9-01.png](https://article-images.zsxq.com/Fmc_q2tkDV42etIgCI9s4m84IqRb)  

- LoopAgentNode - 处理循环操作，如一个用户请求，要进行分析、执行、检测，也可以是一段git提交的代码，进行 diff 获取差异，检索代码匹配召回、做出执行review计划，后面在依次执行分析。这些都是可以做循环处理的。
    

- ParallelAgentNode - 处理并行操作，如我们有一些场景，需要同步并行的一起完成数据处理任务，多条链路一起完成数据的获取、分析和决策，这样可以对复杂的流程显著的提高执行效率。
    

- SequentialAgentNode - 处理串行操作，主要用于编排子智能体，和 loop 循环、parallel 并行，组合出复杂的智能体流程。当然，你也可以使用 loop 组合 sequence 或者 parallel 等处理过程。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-9-02.png](https://article-images.zsxq.com/FrMTu2wk-SrwM-TBRmOEPmrYhqo0)  

- 本节完善 LoopAgentNode、ParallelAgentNode、SequentialAgentNode，几个加载智能体的操作。
### 2. 核心模块

#### 2.1 Loop 循环

```java
@Service
public class LoopAgentNode extends AbstractArmorySupport {

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - LoopAgentNode");

        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();
        AiAgentConfigTableVO.Module.AgentWorkflow agentWorkflow = agentWorkflows.remove(0);

        List<BaseAgent> subAgents = dynamicContext.queryAgentList(agentWorkflow.getSubAgents());

        LoopAgent loopAgent =
                LoopAgent.builder()
                        .name(agentWorkflow.getName())
                        .description(agentWorkflow.getDescription())
                        .subAgents(subAgents)
                        .maxIterations(agentWorkflow.getMaxIterations())
                        .build();

        dynamicContext.getAgentGroup().put(agentWorkflow.getName(), loopAgent);

        return router(requestParameter, dynamicContext);
    }
    
    // ... 省略 get，前面章节已经体现过
}    
```

- 通过上下文获取装配节点，拿到当前节点所需的子节点，装配到 LoopAgent 中，并写入到上下文对象里。
    

- 所以要注意，agentWorkflow.getName() 这些配置的智能体名称都是唯一的。### 2. 核心模块

#### 2 .2 Parallel 并行

```ini
@Slf4j
@Service
public class ParallelAgentNode extends AbstractArmorySupport {

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - ParallelAgentNode");

        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();
        AiAgentConfigTableVO.Module.AgentWorkflow agentWorkflow = agentWorkflows.remove(0);

        List<BaseAgent> subAgents = dynamicContext.queryAgentList(agentWorkflow.getSubAgents());

        ParallelAgent parallelAgent =
                ParallelAgent.builder()
                        .name(agentWorkflow.getName())
                        .subAgents(subAgents)
                        .description(agentWorkflow.getDescription())
                        .build();

        dynamicContext.getAgentGroup().put(agentWorkflow.getName(), parallelAgent);

        return router(requestParameter, dynamicContext);
    }
    
    // ... 省略 get，前面章节已经体现过
}    
```

- 同上，装配 ParallelAgent，完成后填充到上下文中。
#### 2.3 Sequentail 串行

```ini
@Service
public class SequentialAgentNode extends AbstractArmorySupport {

    @Resource
    private RunnerNode runnerNode;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - SequentialAgentNode");

        List<AiAgentConfigTableVO.Module.AgentWorkflow> agentWorkflows = dynamicContext.getAgentWorkflows();
        AiAgentConfigTableVO.Module.AgentWorkflow agentWorkflow = agentWorkflows.remove(0);

        List<BaseAgent> subAgents = dynamicContext.queryAgentList(agentWorkflow.getSubAgents());

        SequentialAgent sequentialAgent =
                SequentialAgent.builder()
                        .name(agentWorkflow.getName())
                        .description(agentWorkflow.getDescription())
                        .subAgents(subAgents)
                        .build();

        dynamicContext.getAgentGroup().put(agentWorkflow.getName(), sequentialAgent);

        // 设置上下文（Agent 工作流包装体）
        dynamicContext.setSequentialAgent(sequentialAgent);

        // 注册到 Spring 容器
        registerBean(agentWorkflow.getName(), SequentialAgent.class, sequentialAgent);

        return router(requestParameter, dynamicContext);
    }

}
```

- 这一部分是装配 SequentialAgent 节点，目前到这一块是咱们这一期的设计，把 SequentialAgent 作为最终节点。后续我们在做一些扩展。