## 一、本章诉求

这一节从 AiApiNode 节点流转 ChatModelNode 模型对话节点的实例化操作，以及实现 ChatModelNode 装配操作。
## 二、流程设计

如图，智能体装配中 ChatModelNode 部分；

![ai-agent-scaffold-2-6-01.png](https://article-images.zsxq.com/FlYG6KhY5R9Lwwo-UDtSFfZ-dUeG)  

- 首先，这一个节点是从 AiApiNode 处理完流程，流转过来的节点。节点的流转是在 doApply 处理完成后，执行 router 路由方法。路由方法会调用当前实现类的 get 方法，获取下一个要执行节点。通过这样的方式分离逻辑区和流转区，可以让代码更好维护。
    

- 之后，到了 ChatModelNode 使用 Spring AI 处理模型构建。构建前还需要从上下文获取 AiApiNode 中关于 OpenAiApi 实例化对象，用于填充到 ChatModel 实例化中。
    

- 此外，ChatModelNode 还要构建关于 MCP 的构建，这里是把 MCP 填充到模型中使用，这一套都是基于 Spring AI 框架处理的。当然，除了可以使用 Spring AI 也可以使用 langchain4j、google adk 来处理关于 mcp 的部分。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-6-02.png](https://article-images.zsxq.com/FoRieTGn8wPm9Vlpis2kz0RZoHMH)  

- 增加 ChatModelNode 节点，负责对话模型构建以及处理 MCP 工具添加到模型中。
    

- 此外 ChatModelNode 节点，还要注入到 AiApiNode 节点中，由 AiApiNode 节点流转到 ChatModelNode 节点关联起来。
### 2. 核心模块

#### 2.1 节点流转

```java
@Slf4j
@Service
public class AiApiNode extends AbstractArmorySupport {

    @Resource
    private ChatModelNode chatModelNode;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - AiApiNode");

        // ... 省略

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return chatModelNode;
    }

}
```

- 在 AiApiNode 节点，注入 ChatModelNode 节点，当 doApply 业务流程处理完毕后，则走 router(requestParameter, dynamicContext); 路由。之后设计模式框架，会调用到 get 方法，判断拿到下一个要路由的节点，也就是 chatModelNode 节点。
#### 2.2 对话模型

```javascript
@Slf4j
@Service
public class ChatModelNode extends AbstractArmorySupport {

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - ChatModelNode");

        OpenAiApi openAiApi = dynamicContext.getOpenAiApi();

        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        AiAgentConfigTableVO.Module.ChatModel chatModelConfig = aiAgentConfigTableVO.getModule().getChatModel();

        // 构建tool mcp
        List<McpSyncClient> mcpSyncClients = new ArrayList<>();
        List<AiAgentConfigTableVO.Module.ChatModel.ToolMcp> toolMcpList = chatModelConfig.getToolMcpList();
        for (AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp : toolMcpList) {
            mcpSyncClients.add(createMcpSyncClient(toolMcp));
        }

        ChatModel chatModel = OpenAiChatModel.builder()
                .openAiApi(openAiApi)
                .defaultOptions(OpenAiChatOptions.builder()
                        .model(chatModelConfig.getModel())
                        .toolCallbacks(SyncMcpToolCallbackProvider.builder().mcpClients(mcpSyncClients).build().getToolCallbacks())
                        .build())
                .build();

        dynamicContext.setChatModel(chatModel);

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ArmoryCommandEntity, DefaultArmoryFactory.DynamicContext, AiAgentRegisterVO> get(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        return defaultStrategyHandler;
    }

    private McpSyncClient createMcpSyncClient(AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp) {

        AiAgentConfigTableVO.Module.ChatModel.ToolMcp.SSEServerParameters sseConfig = toolMcp.getSse();
        AiAgentConfigTableVO.Module.ChatModel.ToolMcp.StdioServerParameters stdioConfig = toolMcp.getStdio();

        if (null != sseConfig) {
            // https://127.0.0.1:9999/sse?apikey=DElk89iu8Ehhnbu
            String originalBaseUri = sseConfig.getBaseUri();
            String baseUri;
            String sseEndpoint;

            int queryParamStartIndex = originalBaseUri.indexOf("sse");
            if (queryParamStartIndex != -1) {
                baseUri = originalBaseUri.substring(0, queryParamStartIndex - 1);
                sseEndpoint = originalBaseUri.substring(queryParamStartIndex - 1);
            } else {
                baseUri = originalBaseUri;
                sseEndpoint = sseConfig.getSseEndpoint();
            }

            sseEndpoint = StringUtils.isBlank(sseEndpoint) ? "/sse" : sseEndpoint;

            HttpClientSseClientTransport sseClientTransport = HttpClientSseClientTransport
                    .builder(baseUri) // 使用截取后的 baseUri
                    .sseEndpoint(sseEndpoint) // 使用截取或默认的 sseEndpoint
                    .build();

            McpSyncClient mcpSyncClient = McpClient.sync(sseClientTransport).requestTimeout(Duration.ofMinutes(sseConfig.getRequestTimeout())).build();
            var init_sse = mcpSyncClient.initialize();

            log.info("Tool SSE MCP Initialized {}", init_sse);
            return mcpSyncClient;
        }

        if (null != stdioConfig) {
            AiAgentConfigTableVO.Module.ChatModel.ToolMcp.StdioServerParameters.ServerParameters serverParameters = stdioConfig.getServerParameters();
            // https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem
            var stdioParams = ServerParameters.builder(serverParameters.getCommand())
                    .args(serverParameters.getArgs())
                    .env(serverParameters.getEnv())
                    .build();

            var mcpClient = McpClient.sync(new StdioClientTransport(stdioParams, new JacksonMcpJsonMapper(new ObjectMapper())))
                    .requestTimeout(Duration.ofSeconds(stdioConfig.getRequestTimeout())).build();
            var init_stdio = mcpClient.initialize();

            log.info("Tool Stdio MCP Initialized {}", init_stdio);
            return mcpClient;
        }

        throw new RuntimeException("toolMcp sse and stdio is null!");
    }

}
```

- 进入到 doApply 后，开始构建 ChatModel，但一个 ChatModel 的构建是需要几项信息的，包括；openAiApi、以及 toolCallbacks （MCP），这里的 openAiApi 可以从上下文获取，而 MCP 则需要自己构建。
    

- MCP 分为 sse、stdio 两种，要增加一个 createMcpSyncClient 方法，来分别实例化不同类型的 MCP 服务。因为 sse 的 MCP 服务构建，是有 sseEndpoint 端点的，如果用户配置的是一整个链接，这里则做了一些连接的截取，把最后一个 sse 作为端点（如果对方的服务实现，还有其他特点，则还需要补充兼容方法，如，是从某个域名后开始作为端点）。另外一个就是 Stdio 模型的构建。
    

- 关于 MCP 部分在前面已经做了讲解，如果不是太清楚，可以进入星球的 AI MCP Gateway 进行补充学习（第2部分优先看）
    

- 最后 ChatModel chatModel 构建完成后，也需要写入到上下文中，因为后续构建的其他节点仍需要使用。