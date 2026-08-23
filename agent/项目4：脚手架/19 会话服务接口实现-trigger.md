## 一、本章诉求

对 domain 领域层的 service 服务，进行 trigger 包装，提供 http 接口能力。这样，后续就可以包装页面到调用接口，完整整个会话服务的操作。

## 二、流程设计

如图，会话接口服务所在分层；

![ai-agent-scaffold-2-18-01.png](https://article-images.zsxq.com/FnrDSVcahDfxPKceLUoZEWyJFPS5)  

- 如图，这一节主要是完成 trigger http 接口部分的能力处理，对外提供；`智能体列表`、`创建会话 session`、`发起会话（流式/非流式）`
    

- 注意，在实际业务开发中，接口的提供方式比较多的，也有可能提供 rpc 接口，还有可能对接口进行扩展，包装更多业务流程进去。那么这个时候，可以考虑增加 case 编排层（一个新的module模块），处理复杂流程业务。case 层的能力，主要就是分摊 trigger 层下的压力，让对外的接口层，更加轻量，只是做一些包装即可。
    

## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-2-18-02.png](https://article-images.zsxq.com/FuYvdcBRD908nGlYhE62DQ_SpYcu)  

- 首先，在 ai-agent-scaffold-api 定义接口，并把相应的所需的 dto 对象，一起在 api 层定义出来。dto 是数据传输对象，如果你有使用过支付宝、微信等三方的包，会看到各类的 XXXRequestDTO、XXXResponseDTO，这些都是数据传输对象，用于接口层的定义。
    

- 那么，这里之所以拆分出一个 api 层，一个是因为要通过 api 定义标准，可以有多种实现便于后续切换，另外这样定于也会让 trigger 层的内容更加清晰。此外还有一点，如果是 rpc（dubbo）的接口，因为这一层还要打包jar对外，让其他工程引入。
    

- 之后，就是 AgentServiceController 实现接口，包括，查询智能体、创建会话、处理消息的接口。
    

### 2. 功能实现

#### 2.1 接口定义

```scss
public interface IAgentService {

    Response<List<AiAgentConfigResponseDTO>> queryAiAgentConfigList();

    Response<CreateSessionResponseDTO> createSession(CreateSessionRequestDTO requestDTO);

    Response<ChatResponseDTO> chat(ChatRequestDTO requestDTO);

    ResponseBodyEmitter chatStream(ChatRequestDTO requestDTO);

}
```

- 在 ai-agent-scaffold-api 模块下，定义了一个 IAgentService 服务接口，包括；查询智能体列表，创建会话，处理消息。
    

#### 2.2 接口开发

```ini
@Slf4j
@RestController
@RequestMapping("/api/v1/")
@CrossOrigin(origins = "*")
public class AgentServiceController implements IAgentService {

    @Resource
    private IChatService chatService;

    /**
     * 查询智能体配置列表
     *
     * <p>HTTP：GET /api/v1/query_ai_agent_config_list
     *
     * <p>curl：
     * <pre>
     * curl -X GET 'https://localhost:8901/api/v1/query_ai_agent_config_list'
     * </pre>
     *
     * <p>成功响应示例：
     * <pre>
     * {
     *   "code": "0000",
     *   "info": "成功",
     *   "data": [
     *     {
     *       "agentId": "100003",
     *       "agentName": "单一智能体",
     *       "agentDesc": "单一智能体"
     *     }
     *   ]
     * }
     * </pre>
     */
    @RequestMapping(value = "query_ai_agent_config_list", method = RequestMethod.GET)
    @Override
    public Response<List<AiAgentConfigResponseDTO>> queryAiAgentConfigList() {
        try {
            log.info("查询智能体配置列表");
            List<AiAgentConfigTableVO.Agent> agentConfigs = chatService.queryAiAgentConfigList();

            List<AiAgentConfigResponseDTO> responseDTOS = agentConfigs.stream().map(agentConfig -> {
                AiAgentConfigResponseDTO responseDTO = new AiAgentConfigResponseDTO();
                responseDTO.setAgentId(agentConfig.getAgentId());
                responseDTO.setAgentName(agentConfig.getAgentName());
                responseDTO.setAgentDesc(agentConfig.getAgentDesc());
                return responseDTO;
            }).collect(Collectors.toList());

            return Response.<List<AiAgentConfigResponseDTO>>builder()
                    .code(ResponseCode.SUCCESS.getCode())
                    .info(ResponseCode.SUCCESS.getInfo())
                    .data(responseDTOS)
                    .build();
        } catch (AppException e) {
            log.error("查询智能体配置列表异常", e);
            return Response.<List<AiAgentConfigResponseDTO>>builder()
                    .code(e.getCode())
                    .info(e.getInfo())
                    .build();
        } catch (Exception e) {
            log.error("查询智能体配置列表失败", e);
            return Response.<List<AiAgentConfigResponseDTO>>builder()
                    .code(ResponseCode.UN_ERROR.getCode())
                    .info(ResponseCode.UN_ERROR.getInfo())
                    .build();
        }
    }

    /**
     * 创建会话
     *
     * <p>HTTP：GET /api/v1/create_session
     *
     * <p>请求体：{@link CreateSessionRequestDTO}，字段：agentId、userId
     *
     * <p>curl：
     * <pre>
     * curl -X GET 'https://localhost:8901/api/v1/create_session' \
     *   -H 'Content-Type: application/json' \
     *   -d '{"agentId":"100003","userId":"xfg"}'
     * </pre>
     *
     * <p>成功响应示例：
     * <pre>
     * {
     *   "code": "0000",
     *   "info": "成功",
     *   "data": {
     *     "sessionId": "4d44e3d0-4caf-40cb-9fb8-1e07d7c5a830"
     *   }
     * }
     * </pre>
     */
    @RequestMapping(value = "create_session", method = RequestMethod.GET)
    @Override
    public Response<CreateSessionResponseDTO> createSession(@RequestBody CreateSessionRequestDTO requestDTO) {
        try {
            log.info("创建会话 agentId:{} userId:{}", requestDTO.getAgentId(), requestDTO.getUserId());
            String sessionId = chatService.createSession(requestDTO.getAgentId(), requestDTO.getUserId());

            CreateSessionResponseDTO responseDTO = new CreateSessionResponseDTO();
            responseDTO.setSessionId(sessionId);

            return Response.<CreateSessionResponseDTO>builder()
                    .code(ResponseCode.SUCCESS.getCode())
                    .info(ResponseCode.SUCCESS.getInfo())
                    .data(responseDTO)
                    .build();
        } catch (AppException e) {
            log.error("查询智能体配置列表异常", e);
            return Response.<CreateSessionResponseDTO>builder()
                    .code(e.getCode())
                    .info(e.getInfo())
                    .build();
        } catch (Exception e) {
            log.error("创建会话失败 agentId:{} userId:{}", requestDTO.getAgentId(), requestDTO.getUserId(), e);
            return Response.<CreateSessionResponseDTO>builder()
                    .code(ResponseCode.UN_ERROR.getCode())
                    .info(ResponseCode.UN_ERROR.getInfo())
                    .build();
        }
    }

    /**
     * 智能体对话（非流式）
     *
     * <p>HTTP：POST /api/v1/chat
     *
     * <p>请求体：{@link ChatRequestDTO}，字段：agentId、userId、sessionId（可空）、message
     *
     * <p>说明：sessionId 为空时，接口内部会自动创建会话并继续对话。
     *
     * <p>curl：
     * <pre>
     * curl -X POST 'https://localhost:8901/api/v1/chat' \
     *   -H 'Content-Type: application/json' \
     *   -d '{"agentId":"100003","userId":"xfg","sessionId":"","message":"你可以做什么"}'
     * </pre>
     *
     * <p>成功响应示例：
     * <pre>
     * {
     *   "code": "0000",
     *   "info": "成功",
     *   "data": {
     *     "content": "..."
     *   }
     * }
     * </pre>
     */
    @RequestMapping(value = "chat", method = RequestMethod.POST)
    @Override
    public Response<ChatResponseDTO> chat(@RequestBody ChatRequestDTO requestDTO) {
        try {
            log.info("智能体对话 agentId:{} userId:{}", requestDTO.getAgentId(), requestDTO.getUserId());
            String sessionId = requestDTO.getSessionId();
            if (sessionId == null || sessionId.isEmpty()) {
                sessionId = chatService.createSession(requestDTO.getAgentId(), requestDTO.getUserId());
            }

            List<String> messages = chatService.handleMessage(requestDTO.getAgentId(), requestDTO.getUserId(), sessionId, requestDTO.getMessage());

            ChatResponseDTO responseDTO = new ChatResponseDTO();
            responseDTO.setContent(String.join("\n", messages));

            return Response.<ChatResponseDTO>builder()
                    .code(ResponseCode.SUCCESS.getCode())
                    .info(ResponseCode.SUCCESS.getInfo())
                    .data(responseDTO)
                    .build();
        } catch (AppException e) {
            log.error("智能体对话异常", e);
            return Response.<ChatResponseDTO>builder()
                    .code(e.getCode())
                    .info(e.getInfo())
                    .build();
        } catch (Exception e) {
            log.error("智能体对话败 agentId:{} userId:{}", requestDTO.getAgentId(), requestDTO.getUserId(), e);
            return Response.<ChatResponseDTO>builder()
                    .code(ResponseCode.UN_ERROR.getCode())
                    .info(ResponseCode.UN_ERROR.getInfo())
                    .build();
        }
    }


    /**
     * 智能体对话（流式）
     *
     * <p>HTTP：POST /api/v1/chat_stream
     *
     * <p>请求体：{@link ChatRequestDTO}，字段：agentId、userId、sessionId、message
     *
     * <p>说明：流式输出会不断写入响应体内容，客户端建议使用不缓存输出的方式读取（curl 使用 -N）。
     *
     * <p>curl：
     * <pre>
     * curl -N -X POST 'https://localhost:8901/api/v1/chat_stream' \
     *   -H 'Content-Type: application/json' \
     *   -H 'Accept: text/event-stream' \
     *   -d '{"agentId":"100003","userId":"xfg","sessionId":"cea731dc-37a9-42e9-936b-0094b1b74ceb","message":"你可以做什么"}'
     * </pre>
     */
    @RequestMapping(value = "chat_stream", method = RequestMethod.POST)
    @Override
    public ResponseBodyEmitter chatStream(@RequestBody ChatRequestDTO requestDTO) {
        ResponseBodyEmitter emitter = new ResponseBodyEmitter(3 * 60 * 1000L);
        try {
            log.info("流式对话 agentId:{} userId:{} sessionId:{} message:{}", requestDTO.getAgentId(), requestDTO.getUserId(), requestDTO.getSessionId(), requestDTO.getMessage());
            chatService.handleMessageStream(requestDTO.getAgentId(), requestDTO.getUserId(), requestDTO.getSessionId(), requestDTO.getMessage())
                    .subscribe(
                            event -> {
                                try {
                                    emitter.send(event.stringifyContent());
                                } catch (Exception e) {
                                    log.error("流式对话发送失败", e);
                                    emitter.completeWithError(e);
                                }
                            },
                            emitter::completeWithError,
                            emitter::complete
                    );
        } catch (Exception e) {
            log.error("流式对话失败", e);
            emitter.completeWithError(e);
        }
        return emitter;
    }

}
```

- 这里的封装就简单了，只是把 service 层的服务，调用使用即可。
    

- 在每个接口上，提供了对应的 curl 请求方式，之后可以导入到 apipost 工具，调用测试了。
    

## 四、测试验证

测试时，可以在 IntelliJ IDEA 安装 apipost 插件，之后进行接口测试使用。这些接口还可以发布到你的 apipost 里，保持起来。

![ai-agent-scaffold-2-18-03.png](https://article-images.zsxq.com/FteoqVkhly_4Xj_2aLSaIiv2uu1b)  

- 你可以依次测试这些接口，在入参的地方，传入对应的参数即可。
    

- 视频课程，也会演示各个接口的测试。如果测试不对，也可以参考视频。