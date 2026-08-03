## 一、本章诉求

从本节装配 AI Agent 智能体各个节点开始，每一节都只负责一小部分独立内容的实现，方便大家可以在回顾的时候，直接找到对应章节进行查看。  
   
这一节装配第一个节点 AiApiNode，它的目的是和 AI 接口，建立请求连接。
## 二、流程设计

如图，智能体装配中 AiApiNode 部分；

![ai-agent-scaffold-2-5-01.png](https://article-images.zsxq.com/FiXNNED7eX_fLnal76qpRnTdWfew)  

AiApiNode 节点的装配，使用的是 Spring AI 框架提供的构建方法。在咱们课程前面也讲解过 LangChain4j，后面如果你想锻炼，也可以更换下，完全都是可以到 Agent 装配的时候做兼容的。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-5-02.png](https://article-images.zsxq.com/FkmsdagCRFdnwD_UbRCHo1KjvrG7)  

- 本节处理第一个装配节点 AiApiNode 并把装配结果写入到上下文中。
    

- 整个装配过程的实现，拆分的章节很细，你可以慢慢学习。
### 2. 核心模块

#### 2.1 节点装配

```java
@Slf4j
@Service
public class AiApiNode extends AbstractArmorySupport {

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - AiApiNode");

        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        AiAgentConfigTableVO.Module.AiApi aiApiConfig = aiAgentConfigTableVO.getModule().getAiApi();

        OpenAiApi openAiApi = OpenAiApi.builder()
                .baseUrl(aiApiConfig.getBaseUrl())
                .apiKey(aiApiConfig.getApiKey())
                .completionsPath(StringUtils.isNotBlank(aiApiConfig.getCompletionsPath()) ? aiApiConfig.getCompletionsPath() : "v1/chat/completions")
                .embeddingsPath(StringUtils.isNotBlank(aiApiConfig.getEmbeddingsPath()) ? aiApiConfig.getEmbeddingsPath() : "v1/embeddings")
                .build();

        dynamicContext.setOpenAiApi(openAiApi);

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {

        // 如果不需要下一个节点了，可以配置 defaultStrategyHandler
        return defaultStrategyHandler;
    }

}
```

- 首先，从入参对象 ArmoryCommandEntity requestParameter 获取 Ai Agent 智能体配置表，并表中拿到关于模型下的 Ai Api 的装配参数。
    

- 之后，通过 Spring Ai 提供的 `OpenAiApi.builder()` 填充装配参数。一个 Api 的装配，会有 baseUrl、apiKey，以及 completionsPath、embeddingsPath - 向量库请求地址。如果你有注意，你会看到很多Ai 厂商提供的 API 接口，有些是带有 `xxx/v1` 默认的 v1 参数，这个时候你要注意，调整 completionsPath、embeddingsPath 配置，避免出现 `xxx/v1/v1` 这样就不能访问。
    

- 最后，把构建的参数写入到上下文中 `dynamicContext.setOpenAiApi(openAiApi)` 因为后续的节点还需要使用这个内容。
#### 2.2 上下文对象

```
@Data
@Builder
@AllArgsConstructor
@NoArgsConstructor
public static class DynamicContext {
    /**
     * LLM API
     */
    private OpenAiApi openAiApi;
  
    private Map<String, Object> dataObjects = new HashMap<>();
    public <T> void setValue(String key, T value) {
        dataObjects.put(key, value);
    }
    public <T> T getValue(String key) {
        return (T) dataObjects.get(key);
    }
}
```

- 在 DynamicContext 上下文中加入一个 OpenAiApi 节点，这样做的目的是让后续的节点，可以获取到 OpenAiApi 并使用。这个也是上下文的作用。