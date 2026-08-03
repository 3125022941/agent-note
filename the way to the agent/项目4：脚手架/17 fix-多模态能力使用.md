## 一、本章诉求

为接入 Google ADK 的 Spring AI 提供图片识别的多模态能力。  
   
这本应该是一个简单直接使用的功能，但在 `Google ADK 0.5.0`、`Spring AI 1.1.0` 版本上，它还是一个隐藏待处理的 Bug，小傅哥已于 2026年1月6日，提交 [https://github.com/google/adk-java/issues/705](https://github.com/google/adk-java/issues/705)  
   
Google ADK Java 开发工程师，在 2026年1月7日，处理提交了修复代码，应该会在后续版本更新。  
   
不过，对于我们学习来说，这并不是坏事。我们可以借助这样的问题点，深入理解 Google ADK 和 Spring AI 的对接，以及学习如何排查这样的报错。最终，鉴于 Google ADK 版本更新周期，我们目前先在程序中打一个”补丁“实现。

## 二、发现问题

### 步骤1，功能诉求

```
@Test
public void test_handlerMessage_03() throws IOException {
    AiAgentRegisterVO aiAgentRegisterVO = applicationContext.getBean("100003", AiAgentRegisterVO.class);
   
   String appName = aiAgentRegisterVO.getAppName();
    InMemoryRunner runner = aiAgentRegisterVO.getRunner();
    Session session = runner.sessionService()
            .createSession(appName, "xiaofuge")
            .blockingGet();
            
    Content userMsg = Content.fromParts(Part.fromText("这是什么图片？"),
            Part.fromBytes(imageResource.getContentAsByteArray(), MimeTypeUtils.IMAGE_PNG_VALUE));
            
    Flowable<Event> events = runner.runAsync("xiaofuge", session.id(), userMsg);
    
    List<String> outputs = new ArrayList<>();
    events.blockingForEach(event -> outputs.add(event.stringifyContent()));
    log.info("测试结果:{}", JSON.toJSONString(outputs));
}
```

![ai-agent-scaffold-2-16-01.png](https://article-images.zsxq.com/FrTJw5yXmfVSfpCRoVUMDNam7eUN)  

- 在新的章节，需要验证多模态能力的时候，传入了一个图片 byte，但无论如何修改运行，都只是提示无法识别图片。
    

- 这个时候猜想，是不是 InMemoryRunner 构建问题，或者 Agent 实例化参数问题。所以，决定把问题缩小，单独验证 Google ADK + Spring AI。
    

### 步骤2，分块验证

```
@Slf4j
public class SpringAiTest {

    @SneakyThrows
    public static void main(String[] args) {

        OpenAiApi openAiApi = OpenAiApi.builder()
                .baseUrl("https://apis.itedus.cn")
                .apiKey("sk-REDACTED")
                .completionsPath("v1/chat/completions")
                .embeddingsPath("v1/embeddings")
                .build();

        ChatModel chatModel = OpenAiChatModel.builder()
                .openAiApi(openAiApi)
                .defaultOptions(OpenAiChatOptions.builder()
                        .model("gpt-4.1")
                        .build())
                .build();

        LlmAgent agent = LlmAgent.builder()
                .name("test")
                .description("Chess coach agent")
                .model(new SpringAI(chatModel))
                .instruction("""
                        You are a knowledgeable chess coach
                        who helps chess players train and sharpen their chess skills.
                        """)
                .build();

        InMemoryRunner runner = new InMemoryRunner(agent);

        Session session = runner
                .sessionService()
                .createSession("test", "xiaofuge")
                .blockingGet();

        URL resource = Thread.currentThread().getContextClassLoader().getResource("dog.png");

        byte[] bytes;
        assert resource != null;
        try (InputStream inputStream = resource.openStream()) {
            bytes = inputStream.readAllBytes();
        }

        List<Part> parts = new ArrayList<>();
        parts.add(Part.fromText("这是什么图片"));
        parts.add(Part.fromBytes(bytes, MimeTypeUtils.IMAGE_PNG_VALUE));

        Content content = Content.builder().role("user").parts(parts).build();

        Flowable<Event> events = runner.runAsync("xiaofuge", session.id(),
                content
        );

        System.out.print("\nAgent > ");
        events.blockingForEach(event -> System.out.println(event.stringifyContent()));
    }

}
```

- 效果；运行结果依然是识别不了，告诉我要上传图片，它才能识别。
    

- 猜想；这说明单独按照官网案例构建 Agent 并测试依然不行，再细化验证。
    

### 步骤3，单个功能

```
import com.alibaba.fastjson.JSON;
import com.google.adk.agents.LlmAgent;
import com.google.adk.events.Event;
import com.google.adk.models.springai.SpringAI;
import com.google.adk.runner.InMemoryRunner;
import com.google.adk.sessions.Session;
import com.google.genai.types.Content;
import com.google.genai.types.Part;
import io.reactivex.rxjava3.core.Flowable;
import org.springframework.ai.chat.messages.UserMessage;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.prompt.Prompt;
import org.springframework.ai.content.Media;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.ai.openai.OpenAiChatOptions;
import org.springframework.ai.openai.api.OpenAiApi;

import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.Resource;
import org.springframework.util.MimeType;
import org.springframework.util.MimeTypeUtils;

import java.io.InputStream;

public class SpringAiApiTest {

    public static void main(String[] args) throws Exception {
        ClassLoader classLoader = Thread.currentThread().getContextClassLoader();
        InputStream resourceAsStream = classLoader.getResourceAsStream("dog.png");
        Resource resource = new ClassPathResource("dog.png", classLoader);
        assert resourceAsStream != null;

        OpenAiApi openAiApi = OpenAiApi.builder()
                .baseUrl("https://apis.xxx")
                .apiKey("sk-REDACTED...**** *")
                .completionsPath("v1/chat/completions")
                .embeddingsPath("v1/embeddings")
                .build();

        ChatModel chatModel = OpenAiChatModel.builder()
                .openAiApi(openAiApi)
                .defaultOptions(OpenAiChatOptions.builder()
                        .model("gpt-4o")
                        .build())
                .build();

        // 模型测试，没问题可以识别图片
        ChatResponse response = chatModel.call(new Prompt(
                UserMessage.builder()
                        .text("请描述这张图片的主要内容，并说明图中物品的可能用途。")
                        .media(Media.builder()
                                .mimeType(MimeType.valueOf(MimeTypeUtils.IMAGE_PNG_VALUE))
                                .data(resource)
                                .build())
                        .build(),
                OpenAiChatOptions.builder()
                        .model("gpt-4o")
                        .build()));

        System.out.println("测试结果" + JSON.toJSONString(response));

    }

}

```

![ai-agent-scaffold-2-16-02.png](https://article-images.zsxq.com/FgLKLCCXSOBa90CUGvGxPxixr4Rj)  

- 效果；直接用 Spring AI 原有的功能进行验证，验证通过，可以识别图片。
    

- 猜想；大概率是 Google ADK 和 Spring AI 对接的问题，需要debug调试验证，找到对接点的参数传递。
    

### 步骤4，升级框架

```
<google.adk.version>0.5.0</google.adk.version>

<dependency>
    <groupId>com.google.adk</groupId>
    <artifactId>google-adk-spring-ai</artifactId>
    <version>${google.adk.version}</version>
</dependency>
```

- 升级框架到 0.5.0 版本，依然不行。
    

### 步骤4，找到问题

![ai-agent-scaffold-2-16-03.png](https://article-images.zsxq.com/FvzT_7Oub1dWQBGqNs2e90xC7FF0)  

- 当 Debug 到 MessageConverter 消息转换的时候发现，它压根就没处理图片类的东西，写了个 TODO。
    

- **那么，接下来，小傅哥再带着大家看下，这样的问题怎么排查。**
    

## 三、排查问题

### 1. IntelliJ IDEA 下载源码

![ai-agent-scaffold-2-16-04.png](https://article-images.zsxq.com/FppudRPx_sZaxwsbWq9i4b3AQdsf)  

- 把项目里对应引入的包，点击进入 Class 文件，之后点击 Download Sources 下载源码资源。这样方便调试。
    

### 2. 调试代码

#### 2.1 入口方法

![ai-agent-scaffold-2-16-05.png](https://article-images.zsxq.com/FuzU5gogAsDOPovimJ8RO4jjetXf)  

- Google ADK 和 Spring AI 是通过，`new SpringAI(chatModel)` 对接的。
    

#### 2.2 打断点

![ai-agent-scaffold-2-16-06.png](https://article-images.zsxq.com/Ft0yblFME2HsqwL5Z42Morkz8mFh)  

- 如果刚开始你不清楚在哪打，可以在各个方法都加一下，看看程序走到哪里了。
    

- 有经验一些，会知道这几个方法是什么意思，尤其是做过星球的 OpenAI 应用项目，里面有 AI SDK 开发，会积累经验。
    

#### 2.3 初步调试，检查入参

![ai-agent-scaffold-2-16-07.png](https://article-images.zsxq.com/FtzAPq5SYYxnjCkhyNWeyDY7lk8p)  

- 左下这里，可以点击返回，谁调用到这的，这样你可以不断的找到执行代码路径。
    

- 观察入参，这会还没有丢，说明正确传递进来了。
    

#### 2.4 进入内部，查看参数

![ai-agent-scaffold-2-16-08.png](https://article-images.zsxq.com/FunQUc7Ke_ZHEGWlpRSxwp3l-_tN)  

- 再继续往下走，你会进入到 toLlmPrompt 里，这里要留意下。它是在构建参数。
    

#### 2.5 下一层级，组装参数

```
private List<Message> toSpringAiMessages(Content content) {
  String role = content.role().orElse("user").toLowerCase();
  return switch (role) {
    case "user" -> handleUserContent(content);
    case "model", "assistant" -> List.of(handleAssistantContent(content));
    case "system" -> List.of(handleSystemContent(content));
    default -> throw new IllegalStateException("Unexpected role: " + role);
  };
}
```

- 按照不同的 rule 类型在组装，咱们是 user 类型。
    

- 之后你就到了 handleUserContent 方法，这里就是问题的地方。
    

![ai-agent-scaffold-2-16-09.png](https://article-images.zsxq.com/Foy5a-Q9c3U_EzCFoSO8qhOBh-iM)  

- 组装了MimeType 类型的数据，但并没有填充到 Message 集合中。
    

## 四、解决问题

### 1. 重新转换

```
public class MyMessageConverter extends MessageConverter {

    public MyMessageConverter(ObjectMapper objectMapper) {
        super(objectMapper);
    }

    @Override
    public Prompt toLlmPrompt(LlmRequest llmRequest) {
        List<Media> mediaList = new ArrayList<>();
        for (Content content : llmRequest.contents()) {
            String role = content.role().orElse("user").toLowerCase();
            if (!"user".equals(role)) continue;

            for (Part part : content.parts().orElse(List.of())) {
                if (part.inlineData().isPresent()) {
                    // Handle inline media data (images, audio, video, etc.)
                    com.google.genai.types.Blob blob = part.inlineData().get();
                    if (blob.mimeType().isPresent() && blob.data().isPresent()) {
                        try {
                            MimeType mimeType = MimeType.valueOf(blob.mimeType().get());
                            // Create Media object from inline data using ByteArrayResource
                            org.springframework.core.io.ByteArrayResource resource =
                                    new org.springframework.core.io.ByteArrayResource(blob.data().get());
                            mediaList.add(new Media(mimeType, resource));
                        } catch (Exception e) {
                            // Log warning but continue processing other parts
                            // In production, consider proper logging framework
                            System.err.println(
                                    "Warning: Failed to parse media mime type: " + blob.mimeType().get());
                        }
                    }
                } else if (part.fileData().isPresent()) {
                    // Handle file-based media (URI references)
                    com.google.genai.types.FileData fileData = part.fileData().get();
                    if (fileData.mimeType().isPresent() && fileData.fileUri().isPresent()) {
                        try {
                            MimeType mimeType = MimeType.valueOf(fileData.mimeType().get());
                            // Create Media object from file URI
                            URI uri = URI.create(fileData.fileUri().get());
                            mediaList.add(new Media(mimeType, uri));
                        } catch (Exception e) {
                            System.err.println(
                                    "Warning: Failed to parse media mime type: " + fileData.mimeType().get());
                        }
                    }
                }
            }
        }

        Prompt llmPrompt = super.toLlmPrompt(llmRequest);
        llmPrompt.getUserMessage().getMedia().addAll(mediaList);

        return llmPrompt;
    }
    
}
```

- 实现一个自己的 MyMessageConverter 继承 MessageConverter，之后把 mediaList 设置到 llmPrompt 用户请求参数中。
    

### 2. 重写连接（SpringAI）

```
public class MySpringAI extends BaseLlm {

    private final ChatModel chatModel;
    private final StreamingChatModel streamingChatModel;
    private final ObjectMapper objectMapper;
    private final MessageConverter messageConverter;
    private final SpringAIObservabilityHandler observabilityHandler;

    public MySpringAI(ChatModel chatModel) {
        super(extractModelName(chatModel));
        this.chatModel = Objects.requireNonNull(chatModel, "chatModel cannot be null");
        this.streamingChatModel =
                (chatModel instanceof StreamingChatModel) ? (StreamingChatModel) chatModel : null;
        this.objectMapper = new ObjectMapper();
        this.messageConverter = new MyMessageConverter(objectMapper);
        this.observabilityHandler =
                new SpringAIObservabilityHandler(createDefaultObservabilityConfig());
    }
    
    // ... 省略部分，其他也是类似修改
}    
```

- 这部分重点在于 `this.messageConverter = new MyMessageConverter(objectMapper);` 设置的对象，为我们新实现的对象。
    

- 通过这样的操作，我们就可以把其他类型参数设置到 file/bytes 设置到请求对象中了。