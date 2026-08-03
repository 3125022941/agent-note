## 一、本章诉求

在智能体完成装配以后，接下来我们要做的就是提供标准的会话服务接口能力，使用智能体。这包括了，所装配智能体的列表（agentId）、会话的创建、消息的处理（同步/异步）。
## 二、流程设计

如图，会话接口服务所在分层；

![ai-agent-scaffold-2-17-01.png](https://article-images.zsxq.com/FhJy9EQ2KO5mgrdKVEvARYmXaXoU)  

- 首先，在 Agent 装配后，是要对外提供服务，服务由 trigger 分层下的 http 接口提供。这个 trigger 也就是 mvc 分层里的 controller，但因为在微服务下，接口、消息、定时任务，都是一种触发行为。触发可以理解为，别人打你，可以用拳头，可以用石头，还分可以榔头，这些都可以抽象为一种名称，触发。所以在 ddd 分层下，增加了 trigger 触发器层。
    

- 之后，这一节我们先来实现 service 服务层，也就是在 domain 领域下，agent 里除了做装配实现，还要做一层会话处理。在 service 实现后，后面就是包装 trigger 层的对外接口。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-17-02.png](https://article-images.zsxq.com/FnhphEAn11XOTftvC3MySjmifnPM)《AI Agent 脚手架》第2-17节：会话服务接口实现-service

- 在定义的 IChatService 服务接口中，添加；queryAiAgentConfigList、createSession、handleMessage、handleMessageStream，方法。
    

- 注意，定义了个 ChatCommandEntity 对话命令对象，按照用户的诉求，可以直接传参使用方法，也可以通过对象处理。对象的好处，就是可以更好的扩展参数，满足后续的方法使用。
### 2. 核心模块

#### 2.1 命令对象

```
@Data
@Builder
@AllArgsConstructor
@NoArgsConstructor
public class ChatCommandEntity {

    private String agentId;

    private String userId;

    private String sessionId;

    private List<Content.Text> texts;

    private List<Content.File> files;

    private List<Content.InlineData> inlineDatas;
 
    // ... 对象信息
}    
```

- 需要包括；agentId、userId、sessionId，以及 texts、files、inlineDatas，涵盖了多模态信息。
    

- 之后在 ChatCommandEntity 提供了 build 建造者对象，按照不同入参定义对象。
    

#### 2.2 接口定义

```
public interface IChatService {

    List<AiAgentConfigTableVO.Agent> queryAiAgentConfigList();

    String createSession(String agentId, String userId);

    List<String> handleMessage(String agentId, String userId, String message);

    List<String> handleMessage(String agentId, String userId, String sessionId, String message);

    Flowable<Event> handleMessageStream(String agentId, String userId, String sessionId, String message);

    List<String> handleMessage(ChatCommandEntity chatCommandEntity);

}
```

- 首先，所有这些创建会话，处理消息的方法，都必须有一个 agentId，以此指定使用哪个智能体服务。那么这个 agentId 则需要来自于 queryAiAgentConfigList 的查询或者前端配置一个固定的，这样才能使用。
    

- 之后，userId 是用户的ID信息，表明是谁在进行会话，而 sessionId 则可以串联上下文，确保会话过程中，可以持续的拿到历史信息进行会话操作。
    

- 最后，chatCommandEntity 是提供了对话的多模态，可以传递文本+图片，一起处理。
    

#### 2.3 接口实现

```
@Slf4j
@Service
public class ChatService implements IChatService {

    @Resource
    private DefaultArmoryFactory defaultArmoryFactory;

    @Resource
    private AiAgentAutoConfigProperties aiAgentAutoConfigProperties;

    private final Map<String, String> userSessions = new ConcurrentHashMap<>();

    @Override
    public List<AiAgentConfigTableVO.Agent> queryAiAgentConfigList() {
        Map<String, AiAgentConfigTableVO> tables = aiAgentAutoConfigProperties.getTables();
        List<AiAgentConfigTableVO.Agent> agentList = new ArrayList<>();
        if (null != tables) {
            for (AiAgentConfigTableVO vo : tables.values()) {
                if (null != vo.getAgent()) {
                    agentList.add(vo.getAgent());
                }
            }
        }
        return agentList;
    }
  
    @Override
    public String createSession(String agentId, String userId) {
        // 获取对象
        AiAgentRegisterVO aiAgentRegisterVO = defaultArmoryFactory.getAiAgentRegisterVO(agentId);

        if (null == aiAgentRegisterVO) {
            throw new AppException(ResponseCode.E0001);
        }

        String appName = aiAgentRegisterVO.getAppName();
        InMemoryRunner runner = aiAgentRegisterVO.getRunner();

        return userSessions.computeIfAbsent(userId, uid -> {
            Session session = runner.sessionService()
                    .createSession(appName, uid)
                    .blockingGet();
            return session.id();
        });
    }

    @Override
    public List<String> handleMessage(String agentId, String userId, String message) {
        // 获取对象
        AiAgentRegisterVO aiAgentRegisterVO = defaultArmoryFactory.getAiAgentRegisterVO(agentId);

        if (null == aiAgentRegisterVO) {
            throw new AppException(ResponseCode.E0001);
        }

        String sessionId = createSession(agentId, userId);

        return handleMessage(agentId, userId, sessionId, message);
    }
    
    //... 省略部分实现
  
    @Override
    public List<String> handleMessage(ChatCommandEntity chatCommandEntity) {
        // 获取对象
        AiAgentRegisterVO aiAgentRegisterVO = defaultArmoryFactory.getAiAgentRegisterVO(chatCommandEntity.getAgentId());

        if (null == aiAgentRegisterVO) {
            throw new AppException(ResponseCode.E0001);
        }

        // 构建参数
        List<Part> parts = new ArrayList<>();

        List<ChatCommandEntity.Content.Text> texts = chatCommandEntity.getTexts();
        for (ChatCommandEntity.Content.Text text : texts) {
            parts.add(Part.fromText(text.getMessage()));
        }

        List<ChatCommandEntity.Content.File> files = chatCommandEntity.getFiles();
        for (ChatCommandEntity.Content.File file : files) {
            parts.add(Part.fromUri(file.getFileUri(), file.getMimeType()));
        }

        List<ChatCommandEntity.Content.InlineData> inlineDatas = chatCommandEntity.getInlineDatas();
        for (ChatCommandEntity.Content.InlineData inlineData : inlineDatas) {
            parts.add(Part.fromBytes(inlineData.getBytes(), inlineData.getMimeType()));
        }

        Content content = Content.builder().role("user").parts(parts).build();

        // 获取运行体
        InMemoryRunner runner = aiAgentRegisterVO.getRunner();

        // 执行
        Flowable<Event> events = runner.runAsync(chatCommandEntity.getUserId(), chatCommandEntity.getSessionId(), content);

        List<String> outputs = new ArrayList<>();
        events.blockingForEach(event -> {
            outputs.add(event.stringifyContent());
        });

        return outputs;
    }
  
}
```

- 以上，是整个接口的封装实现，这部分代码也就是测试代码中的能力，拿过来使用即可。
    

## 四、功能测试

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
    public void test_handleMessage_01() throws InterruptedException {
        List<String> messages = chatService.handleMessage("100001", "xiaofuge", "你具备哪些能力");
        log.info("测试结果:{}", JSON.toJSONString(messages));
    }

    @Test
    public void test_handleMessage_02() throws InterruptedException {
        List<String> messages = chatService.handleMessage("100002", "xiaofuge", "你具备哪些能力");
        log.info("测试结果:{}", JSON.toJSONString(messages));
    }

    @Test
    public void test_handleMessage_03() throws InterruptedException {
        List<String> messages = chatService.handleMessage("100003", "xiaofuge", "把xiaofuge转换为大写");
        log.info("测试结果:{}", JSON.toJSONString(messages));
    }

    @Test
    public void test_queryAiAgentConfigList() {
        List<AiAgentConfigTableVO.Agent> agents = chatService.queryAiAgentConfigList();
        log.info("测试结果:{}", JSON.toJSONString(agents));
    }

    @Test
    public void test_handleMessage_04_withImage() throws Exception {
        String agentId = "100003";
        String userId = "xiaofuge";

        String sessionId = chatService.createSession(agentId, userId);

        URL resource = Thread.currentThread().getContextClassLoader().getResource("dog.png");

        Assert.assertNotNull(resource);

        byte[] bytes;
        try (InputStream inputStream = resource.openStream()) {
            bytes = inputStream.readAllBytes();
        }

        ChatCommandEntity chatCommandEntity = ChatCommandEntity.builder()
                .agentId(agentId)
                .userId(userId)
                .sessionId(sessionId)
                .texts(List.of(new ChatCommandEntity.Content.Text("请识别这张图片，告诉我是什么动物，并用一句话描述。")))
//                .texts(List.of())
                .files(List.of())
//                .inlineDatas(List.of(new ChatCommandEntity.Content.InlineData(imageResource.getContentAsByteArray(), MimeTypeUtils.IMAGE_PNG_VALUE)))
                .inlineDatas(List.of(new ChatCommandEntity.Content.InlineData(bytes, MimeTypeUtils.IMAGE_PNG_VALUE)))
                .build();

        List<String> messages = chatService.handleMessage(chatCommandEntity);
        log.info("测试结果:{}", JSON.toJSONString(messages));
    }

}
```

- 在工程 resource 下添加一个 `dog.png` 图片资源，你也可以放其他的图片或者文件。
    

- 之后这里就是分别测试验证这些服务的能力了，可以依次验证。