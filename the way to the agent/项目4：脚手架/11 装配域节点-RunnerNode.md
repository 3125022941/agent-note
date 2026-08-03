## 一、本章诉求

把构建的智能体，填充到 InMemoryRunner 中，以及注册到 Spring 容器中。这样后续就可以使用 Spring 容器中的对象，进行 AI Agent 对话了。

> 目前是把最后构建的 SequentialAgent 写入到 InMemoryRunner 中，后续会做成动态的，让配置任何的一个智能体都可以填充到 InMemoryRunner 中。

## 二、流程设计

如图，智能体构建完成后，则填充到 InMemoryRunner 中；

![ai-agent-scaffold-2-10-01.png](https://article-images.zsxq.com/FkX3mqs_42tL9TPQWhT7KM8dHcKR)  

- 从 SequentialAgentNode 节点，流转到 RunnerNode 节点。
    

- 在 RunnerNode 节点，创建 InMemoryRunner 以及注册到 Spring 容器。这样可以任何一个地方获取到执行对象。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-10-02.png](https://article-images.zsxq.com/FjEp87R-240WFwTUZ6psnErXV_wo)  

- 新增加 RunnerNode 从 SequentialAgentNode 流转过来。
    

- 在 RunnerNode 负责构建 InMemoryRunner 执行对象，并注册到 Spring 容器。
### 2. 核心模块

#### 2.1 节点流转

```java
@Slf4j
@Service
public class SequentialAgentNode extends AbstractArmorySupport {

    @Resource
    private RunnerNode runnerNode;
    
    // ... 省略部分

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return runnerNode;
    }

}
```

- 从 SequentialAgentNode 流转到 RunnerNode