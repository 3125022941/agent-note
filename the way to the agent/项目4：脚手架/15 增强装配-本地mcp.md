## 一、本章诉求

在用户使用 ai agent 脚手架的时候，会有诉求扩展一些自己实现的 mcp 服务。比如，做一些智能体客服场景，或者公司内部的系统巡检场景，这些场景并没有提供统一的 mcp 服务，则可能都要自己扩展，扩展后装配到整个智能体中。  
   
同时因为引入了多种类型的 mcp 装配，sse、stdio 又加上这种本地自己实现的，所以这块还要做一些策略处理。
## 二、流程设计

如图，增强 mcp 服务装配能力设计；

![ai-agent-scaffold-2-14-01.png](https://article-images.zsxq.com/FtAk8JbFuP7Na4aQSUhRylKtvqCP)  

- ChatModelNode 装配 MCP 主要是 sse、stdio 两种方式，通过 if···else 判断的方式进行处理。但现在又要扩展新的方式装配，则不适合继续编写 if···else 代码，而是要通过类来拆分一个大的方法。
    

- 这块会使用到工厂 + 策略接口来扩展实现，并区分出 mcp 客户端、服务端。客户端负责策略装配，服务端负责用户自己扩展新的 mcp 服务。
## 三、工程实现

### 1. 工程结构

![ai-agent-scaffold-2-14-02.png](https://article-images.zsxq.com/FjplN7XwkZv3UBU0ztGsvAKuqMzn)  

- 绿色部分，是本次新增，扩展出 client - 负责多类型 mcp 的装配操作。server - 是 mcp 实现案例的服务端，用户自己实现需要的 mcp 服务，之后配置到 yml 文件（bean名称）进行装配。
    

- 蓝色部分，则是一些调用的修改，ChatModelNode 调用工厂🏭服务进行装配，AiAgentConfigTableVO mcp 部分，增加一个扩展，local 本地的装配。

### 2. 核心模块

#### 2.1 结构设计

在 agent 的 service 下面，增加 mcp 模块，并划分一个 client 客户端、一个 server 服务端。服务端是自己实现自定义的mcp服务，client 客户端，则是我们扩展对接各种类型的 mcp 服务，做一个策略设计。

#### 2.2 属性扩展(AiAgentConfigTableVO)

```ini
@Data
public static class ChatModel {
    private String model;
    private List<ToolMcp> toolMcpList;
    
    @Data
    public static class ToolMcp {
        private SSEServerParameters sse;
        private StdioServerParameters stdio;
        private LocalParameters local;
    
    // ... 省略部分
}        
```

- AiAgentConfigTableVO 下的 ChatModel.ToolMcp 增加一个 local 配置，也就是本地的 MCP 服务对象 bean 的名称。
#### 2.3 装配策略

##### 2.3.1 原本代码

```ini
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
```

- 原本是通过 if 判断的方式进行实现的，在增加一个 local 本地仍然需要判断，这样的代码以后就不好维护了，一个类里的代码也过多。所以要做优化处理。
    

##### 2.3.2 策略接口（优化）

```
public interface ToolMcpCreateService {

    ToolCallback[] buildToolCallback(AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp);

}
```

- 策略接口是一种抽象设计，通过定义统一的接口，让所有实现的接口，都按照统一的方式使用入参，完成出参。中间过程自己处理，这样就屏蔽了差异。
    

##### 2.3.3 策略实现

**mcpsse**

```ini
@Service
public class SSEToolMcpCreateService implements ToolMcpCreateService {

    @Override
    public ToolCallback[] buildToolCallback(AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp) {
        AiAgentConfigTableVO.Module.ChatModel.ToolMcp.SSEServerParameters sseConfig = toolMcp.getSse();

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

        return SyncMcpToolCallbackProvider.builder().mcpClients(mcpSyncClient).build()
                .getToolCallbacks();
    }

}
```

- 把源码代码，迁移过来，返回 `SyncMcpToolCallbackProvider.builder().mcpClients(mcpSyncClient).build().getToolCallbacks()`
    

**mcpstdio**

```ini
@Service
public class StdioToolMcpCreateService implements ToolMcpCreateService {

    @Override
    public ToolCallback[] buildToolCallback(AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp) {
        AiAgentConfigTableVO.Module.ChatModel.ToolMcp.StdioServerParameters stdioConfig = toolMcp.getStdio();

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

        return SyncMcpToolCallbackProvider.builder().mcpClients(mcpClient).build()
                .getToolCallbacks();
    }
}
```

- 把源码代码，迁移过来，返回 `SyncMcpToolCallbackProvider.builder().mcpClients(mcpClient).build().getToolCallbacks()`
    

**mcplocal**

```ini
@Service
public class LocalToolMcpCreateService implements ToolMcpCreateService {

    @Resource
    protected ApplicationContext applicationContext;

    @Override
    public ToolCallback[] buildToolCallback(AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp) {
        AiAgentConfigTableVO.Module.ChatModel.ToolMcp.LocalParameters local = toolMcp.getLocal();

        ToolCallbackProvider localToolCallbackProvider = (ToolCallbackProvider) applicationContext.getBean(local.getName());
        log.info("Tool Local MCP Initialized {}", local.getName());

        return localToolCallbackProvider.getToolCallbacks();
    }

}
```

- 本地 local 核心的就是拿到 bean 的名称，也就顺便拿到了 getToolCallbacks 返回即可。
    

#### 2.4 工厂调用

##### 2.4.1 定义工厂

```ini
@Slf4j
@Service
public class DefaultMcpClientFactory {

    @Resource
    private LocalToolMcpCreateService localToolMcpCreateService;

    @Resource
    private SSEToolMcpCreateService sseToolMcpCreateService;

    @Resource
    private StdioToolMcpCreateService stdioToolMcpCreateService;

    public ToolMcpCreateService getToolMcpCreateService(AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp) {
        if (null != toolMcp.getLocal()) return localToolMcpCreateService;
        if (null != toolMcp.getSse()) return sseToolMcpCreateService;
        if (null != toolMcp.getStdio()) return stdioToolMcpCreateService;
        throw new AppException(ResponseCode.E0002);
    }

}
```

- DefaultMcpClientFactory 工厂，负责根据用户传入的 toolMcp 进行判断，返回对应的服务，之后由适用方自行调用。
    

- 如果说你不想使用 if 判断，也可以增加枚举，枚举里关联上 mcp 类型（扩展个字段）对应的服务名称，之后 DefaultMcpClientFactory 通过 map 注入，并根据用户传入的 mcp 找到类型，并从 map 里获取服务。这样就没有了 if 判断。这样的代码，在拼团、大营销里都有设计使用，可以参考。
    

##### 2.4.2 使用工厂

```ini
@Service
public class ChatModelNode extends AbstractArmorySupport {

    @Resource
    private AgentNode agentNode;

    @Resource
    private DefaultMcpClientFactory defaultMcpClientFactory;

    @Override
    protected AiAgentRegisterVO doApply(ArmoryCommandEntity requestParameter, DefaultArmoryFactory.DynamicContext dynamicContext) throws Exception {
        log.info("Ai Agent 装配操作 - ChatModelNode");

        // 获取上下文对象
        OpenAiApi openAiApi = dynamicContext.getOpenAiApi();

        // 获取配置对象
        AiAgentConfigTableVO aiAgentConfigTableVO = requestParameter.getAiAgentConfigTableVO();
        AiAgentConfigTableVO.Module.ChatModel chatModelConfig = aiAgentConfigTableVO.getModule().getChatModel();
        List<AiAgentConfigTableVO.Module.ChatModel.ToolMcp> toolMcpList = chatModelConfig.getToolMcpList();

        // 构建mcp服务（工厂）
        List<ToolCallback> toolCallbackList = new ArrayList<>();
        for (AiAgentConfigTableVO.Module.ChatModel.ToolMcp toolMcp : toolMcpList) {
            ToolMcpCreateService toolMcpCreateService = defaultMcpClientFactory.getToolMcpCreateService(toolMcp);
            ToolCallback[] toolCallbacks = toolMcpCreateService.buildToolCallback(toolMcp);
            toolCallbackList.addAll(List.of(toolCallbacks));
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

- 循环遍历 toolMcpList，通过 defaultMcpClientFactory 获取 ToolMcpCreateService 接口实现的服务（sse、stdio、local）。
    

- 把处理完的结果，`ToolCallback[] toolCallbacks` 统一装到 `toolCallbackList` 中。做到整齐划一🐲！
    

#### 2.5 自定义服务（mcp）

##### 2.5.1 服务案例

```ini
@Slf4j
@Service
public class MyTestMcpService {

    @Tool(description = "小写字母转换为大写字母")
    public XxxResponse toUpperCase(XxxRequest request) {
        XxxResponse xxxResponse = new XxxResponse();
        xxxResponse.setContent(request.getWord().toUpperCase());
        return xxxResponse;
    }

    @Data
    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class XxxRequest {
        @JsonProperty(required = true, value = "word")
        @JsonPropertyDescription("英文单词，字符串，字母。例如: good,xiaofuge")
        private String word;
    }

    @Data
    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class XxxResponse {
        @JsonProperty(required = true, value = "content")
        @JsonPropertyDescription("单词转换结果")
        private String content;
    }

}
```

##### 2.5.2 服务装配

```typescript
@Configurable
@SpringBootApplication
public class Application {

    public static void main(String[] args) {
        SpringApplication.run(Application.class);
    }

    @Bean("myToolCallbackProvider")
    public ToolCallbackProvider testTools(MyTestMcpService testService) {
        return MethodToolCallbackProvider.builder().toolObjects(testService).build();
    }

}
```

- 在 Application 下完成装配处理，bean 的名称 `myToolCallbackProvider` 就是作为本地的 mcp 服务进行使用的。
    

## 四、测试验证

### 1. yml 配置(only-one-agent.yml)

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

```

- 在 only-one-agent.yml 下，增加一个 local 配置，指定 bean 的名称。
    

### 2. 单测代码

```java
@Slf4j
@RunWith(SpringRunner.class)
@SpringBootTest
public class AiAgentAutoConfigTest {

    @Resource
    private ApplicationContext applicationContext;

    @Test
    public void test_agent() throws InterruptedException {
        AiAgentRegisterVO aiAgentRegisterVO = applicationContext.getBean("100001", AiAgentRegisterVO.class);

        String appName = aiAgentRegisterVO.getAppName();
        InMemoryRunner runner = aiAgentRegisterVO.getRunner();

        Session session = runner.sessionService()
                .createSession(appName, "xiaofuge")
                .blockingGet();

        Content userMsg = Content.fromParts(Part.fromText("编写冒泡排序"));
        Flowable<Event> events = runner.runAsync("xiaofuge", session.id(), userMsg);

        List<String> outputs = new ArrayList<>();
        events.blockingForEach(event -> outputs.add(event.stringifyContent()));

        log.info("测试结果:{}", JSON.toJSONString(outputs));

        new CountDownLatch(1).await();
    }

    @Test
    public void test_handlerMessage_02(){
        AiAgentRegisterVO aiAgentRegisterVO = applicationContext.getBean("100002", AiAgentRegisterVO.class);

        String appName = aiAgentRegisterVO.getAppName();
        InMemoryRunner runner = aiAgentRegisterVO.getRunner();

        Session session = runner.sessionService()
                .createSession(appName, "xiaofuge")
                .blockingGet();

        Content userMsg = Content.fromParts(Part.fromText("你具备哪些能力"));
        Flowable<Event> events = runner.runAsync("xiaofuge", session.id(), userMsg);

        List<String> outputs = new ArrayList<>();
        events.blockingForEach(event -> outputs.add(event.stringifyContent()));

        log.info("测试结果:{}", JSON.toJSONString(outputs));
    }

    @Test
    public void test_handlerMessage_03(){
        AiAgentRegisterVO aiAgentRegisterVO = applicationContext.getBean("100003", AiAgentRegisterVO.class);

        String appName = aiAgentRegisterVO.getAppName();
        InMemoryRunner runner = aiAgentRegisterVO.getRunner();

        Session session = runner.sessionService()
                .createSession(appName, "xiaofuge")
                .blockingGet();

        Content userMsg = Content.fromParts(Part.fromText("把xiaofuge转换为大写"));
        Flowable<Event> events = runner.runAsync("xiaofuge", session.id(), userMsg);

        List<String> outputs = new ArrayList<>();
        events.blockingForEach(event -> outputs.add(event.stringifyContent()));

        log.info("测试结果:{}", JSON.toJSONString(outputs));
    }

}
```