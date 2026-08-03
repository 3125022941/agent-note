## 一、本章诉求

引入 Netty 框架，设计服务端 Socket Server 通信模型 + Future 等待响应方式获取客户端（手机）反馈结果。  
   
这样设计的目的就是为了整个流程设计，从用户端发起请求，到后续章节AI分析决策产生指令，再通过 Socket 服务下发到手机端完成一些列的操作动作。

## 二、流程设计

如图，从服务端下发指令到客户端（手机）的流程设计；

![ai-agent-scaffold-5-3-01.png](https://article-images.zsxq.com/Fkk-JYm8BtQo8p3ZXz06Qmh-r1dD)  

- 首先，要为整个通信设计一个 Socket 通信模型，以便于服务端和客户端，保持信息数据交互。那么这里在领域层添加了一套 MobileClawService 的服务。
    

- 之后，整个通信服务的处理，是由基础设施层完成的，发送给手机端指令后，还需要一个等待，用于达到同步响应的效果。否则 socket 通信是异步的，再从其他入口返回来就不好处理了。
    

> 关于 Netty 这里有一些基础案例教程可以学习[《Netty 基础教程》](https://bugstack.cn/md/netty/base/2019-07-30-netty%E6%A1%88%E4%BE%8B%EF%BC%8Cnetty4.1%E5%9F%BA%E7%A1%80%E5%85%A5%E9%97%A8%E7%AF%87%E9%9B%B6%E3%80%8A%E5%88%9D%E5%85%A5JavaIO%E4%B9%8B%E9%97%A8BIO%E3%80%81NIO%E3%80%81AIO%E5%AE%9E%E6%88%98%E7%BB%83%E4%B9%A0%E3%80%8B.html)

## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-5-3-02.png](https://article-images.zsxq.com/FjGrcjb1UjaPnl9-feuftQ3e-oTH)  

- 以 api 层定义接口，之后 trigger 层实现接口，这部分的接口主要用于测试验证从用户发起指令请求到 socket 通信，下达指令给手机端完成操作动作。中间过程先不引用 ai agent，整个流程处理完成后，在做 ai agent 的操作。届时用户只是发送所需诉求，不需要发送具体指令。
    

- 从 trigger 层到 domain 层，再到 infrastructure 基础设施层通信，这部分的核心逻辑就是把操作指令通过领域层下发给基础设施层，通过 socket 服务端下发给客户端（手机）。
    

> 以上的整个编码，是以上一节(5-2)的单测 socket 案例，转换为具体的服务逻辑。把各项功能放置到对应的模块里，而 api 是为了驱动通信的指令下达。

### 2. 核心模块

以下内容会讲解核心代码逻辑实现，全量代码可以参考本节分支，还可以使用本节分支与一节进行 show diff 查看差异。git 教程：[https://bugstack.cn/md/road-map/git.html](https://bugstack.cn/md/road-map/git.html) - `5.3.4 查看对比`

#### 2.1 Netty 通信 - 指令下达

##### 2.1.1 引入框架(pom)

```xml
<!-- 引入 netty 做 socket 通信处理 -->
<dependency>
    <groupId>io.netty</groupId>
    <artifactId>netty-all</artifactId>
</dependency>
```

##### 2.1.2 通信框架

```ini
@Slf4j
@Service
public class NettySocketServer {

    @Value("${gateway.socket.port}")
    private int port;

    private EventLoopGroup bossGroup;
    private EventLoopGroup workerGroup;
    private Channel serverChannel;

    // 存储连接的 Channel，这里简单起见只存储最近的一个或者用 Map 存储
    // 假设是单设备控制，或者后续可以根据 ID 路由
    private Channel clientChannel;

    // 存储待响应的 Future: Map<requestId, Future>
    private final Map<String, CompletableFuture<GatewayResponseVO>> pendingResponses = new ConcurrentHashMap<>();

    @PostConstruct
    public void start() {
        new Thread(() -> {
            bossGroup = new NioEventLoopGroup(1);
            workerGroup = new NioEventLoopGroup();
            try {
                ServerBootstrap b = new ServerBootstrap();
                b.group(bossGroup, workerGroup)
                        .channel(NioServerSocketChannel.class)
                        .childHandler(new ChannelInitializer<SocketChannel>() {
                            @Override
                            public void initChannel(SocketChannel ch) {
                                ChannelPipeline p = ch.pipeline();
                                // 基于换行符的解码器，解决粘包拆包问题
                                p.addLast(new LineBasedFrameDecoder(1024 * 1024 * 5)); // 5MB max frame (for screenshots)
                                p.addLast(new StringDecoder(StandardCharsets.UTF_8));
                                p.addLast(new StringEncoder(StandardCharsets.UTF_8));
                                p.addLast(new NettyServerHandler());
                            }
                        })
                        .option(ChannelOption.SO_BACKLOG, 128)
                        .childOption(ChannelOption.SO_KEEPALIVE, true);

                ChannelFuture f = b.bind(port).sync();
                log.info("Netty Socket Server started on port: {}", port);
                serverChannel = f.channel();
                serverChannel.closeFuture().sync();
            } catch (Exception e) {
                log.error("Netty Server start error", e);
            } finally {
                workerGroup.shutdownGracefully();
                bossGroup.shutdownGracefully();
            }
        }).start();
    }

    /**
     * 发送指令并等待响应
     *
     * @param command 指令对象
     * @return 响应结果
     */
    public GatewayResponseVO sendCommand(GatewayCommandEntity command) {
        if (clientChannel == null || !clientChannel.isActive()) {
            throw new RuntimeException("No client connected");
        }

        CompletableFuture<GatewayResponseVO> future = new CompletableFuture<>();
        pendingResponses.put(command.getId(), future);

        try {
            String json = JSON.toJSONString(command);
            // 发送数据，注意要带上换行符，因为客户端（或者解码器）可能依赖它
            clientChannel.writeAndFlush(json + "\n");
            log.info("Sent command: {}", json);

            // 等待响应，设置超时时间，例如 30 秒
            return future.get(30, TimeUnit.SECONDS);
        } catch (Exception e) {
            pendingResponses.remove(command.getId());
            throw new RuntimeException("Command execution failed or timed out", e);
        }
    }

    /**
     * Netty Handler
     */
    private class NettyServerHandler extends SimpleChannelInboundHandler<String> {

        @Override
        public void channelActive(ChannelHandlerContext ctx) {
            log.info("Client connected: {}", ctx.channel().remoteAddress());
            clientChannel = ctx.channel();
        }

        @Override
        public void channelInactive(ChannelHandlerContext ctx) {
            log.info("Client disconnected: {}", ctx.channel().remoteAddress());
            if (clientChannel == ctx.channel()) {
                clientChannel = null;
            }
        }

        @Override
        protected void channelRead0(ChannelHandlerContext ctx, String msg) {
            log.info("Received message: {}", msg);
            try {
                GatewayResponseVO response = JSON.parseObject(msg, GatewayResponseVO.class);
                if (response != null && response.getId() != null) {
                    CompletableFuture<GatewayResponseVO> future = pendingResponses.remove(response.getId());
                    if (future != null) {
                        future.complete(response);
                    } else {
                        log.warn("Received response for unknown or expired request ID: {}", response.getId());
                    }
                }
            } catch (Exception e) {
                log.error("Error parsing response", e);
            }
        }

        @Override
        public void exceptionCaught(ChannelHandlerContext ctx, Throwable cause) {
            log.error("Connection error", cause);
            ctx.close();
        }
    }

}
```

- start()，Netty 服务端启动入口，本部分设计的是 `LineBasedFrameDecoder` 基于换行符处理通信。这部分涉及到 Socket 通信的半包、粘包问题，在[《Netty 基础教程》](https://bugstack.cn/md/netty/base/2019-07-30-netty%E6%A1%88%E4%BE%8B%EF%BC%8Cnetty4.1%E5%9F%BA%E7%A1%80%E5%85%A5%E9%97%A8%E7%AF%87%E9%9B%B6%E3%80%8A%E5%88%9D%E5%85%A5JavaIO%E4%B9%8B%E9%97%A8BIO%E3%80%81NIO%E3%80%81AIO%E5%AE%9E%E6%88%98%E7%BB%83%E4%B9%A0%E3%80%8B.html)中有提供（这部分想深入了解，需要看下 Netty 教程部分）。
    

- sendCommand，用于发送指令，注意这部分添加了一个 future 的处理，之后 future 又在 channelRead0 读取到客户端反馈数据后，执行 `future.complete(response);` 操作。这样的处理过程，我们就可以把 socket 的异步通信，模拟为同步响应了，方便我们对数据的处理。
    

#### 2.2 枚举指令

```ini
@Getter
@AllArgsConstructor
public enum GatewayCommandActionEnum {

    CLICK("click", "点击"),
    SWIPE("swipe", "滑动"),
    INPUT("input", "输入文本"),
    OPEN("open", "打开应用"),
    BACK("back", "返回"),
    HOME("home", "主页"),
    RECENTS("recents", "最近任务"),
    SCREENSHOT("screenshot", "截图"),
    ;

    private final String code;
    private final String info;

}
```

- 根据手机端网关可操作范围，定义操作动作枚举，方便我们来处理指令的下发。
    

#### 2.3 实体对象

```ini
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class GatewayCommandEntity {

    /** 唯一ID */
    private String id;
    /** 动作类型 */
    private String action;
    /** 参数集合 */
    private Map<String, Object> params;

    // ... 省略部分

    /**
     * 构建全局动作命令 (Back, Home, Recents, Screenshot)
     */
    public static GatewayCommandEntity buildGlobalAction(GatewayCommandActionEnum actionEnum) {
        return GatewayCommandEntity.builder()
                .id(UUID.randomUUID().toString())
                .action(actionEnum.getCode())
                .params(new HashMap<>())
                .build();
    }

}
```

- 定义网关命令实体对象，这部分对象结构的定义也是和手机端网关入参一致。服务端通过命令实体下发操作动作，手机端接收指令后完成动作。
    

- 在实体对象中可以定义一些列的内聚方法，方便我们构建对象。如；buildGlobalAction（返回、主页、截屏），之后也提供了其他的内聚方法，可以看具体的代码。
    

#### 2.4 领域服务(指令动作)

```typescript
@Service
public class MobileClawService implements IMobileClawService {

    @Resource
    private IBusinessPort port;

    @Override
    public GatewayResponseVO action(GatewayCommandEntity commandEntity) {
        return port.action(commandEntity);
    }

}
```

- 下发指令操作，这部分领域实现就很简单了，只是把指令下发下去就可以。
    

#### 2.5 请求接口

```ini
public interface IAgentService {

  // ... 省略部分
  
    Response<MobileClawResponseDTO> autoMobileClaw(MobileClawRequestDTO requestDTO);

}

@RequestMapping(value = "auto_mobile_claw", method = RequestMethod.POST)
public Response<MobileClawResponseDTO> autoMobileClaw(@RequestBody MobileClawRequestDTO requestDTO) {
    try {
        log.info("移动端自动化操作 action:{} params:{}", requestDTO.getAction(), JSON.toJSONString(requestDTO.getParams()));
        GatewayCommandEntity commandEntity = GatewayCommandEntity.builder()
                .id(UUID.randomUUID().toString())
                .action(requestDTO.getAction())
                .params(requestDTO.getParams())
                .build();
      
        GatewayResponseVO responseVO = mobileClawService.action(commandEntity);
      
        MobileClawResponseDTO responseDTO = MobileClawResponseDTO.builder()
                .id(responseVO.getId())
                .status(responseVO.getStatus())
                .message(responseVO.getMessage())
                .data(responseVO.getData())
                .build();
      
        return Response.<MobileClawResponseDTO>builder()
                .code(ResponseCode.SUCCESS.getCode())
                .info(ResponseCode.SUCCESS.getInfo())
                .data(responseDTO)
                .build();
    } catch (Exception e) {
        log.error("移动端自动化操作失败 action:{}", requestDTO.getAction(), e);
        return Response.<MobileClawResponseDTO>builder()
                .code(ResponseCode.UN_ERROR.getCode())
                .info(ResponseCode.UN_ERROR.getInfo())
                .build();
    }
}
```

- trigger 层实现 api 层定义的 IAgentService 服务下的 autoMobileClaw 接口方法。
    

- 这部分接口接收请求，通过指令调用领域服务，最后返回结果。此部分后续或迭代为 ai agent 智能体来分析用户需求，转换为指令的方式来操作。
    

## 四、功能测试

### 1. 前置条件

- 1.
    
    为了方便测试，可以在 IntelliJ IDEA 安装个 apipost 插件，方便测试 http 接口。
    

- 2.
    
    启动 open-claw-mobile 服务端
    

- 3.
    
    启动 Android Studio 应用，之后确保连接IP是你的本地的IP（网络分配的本地的IP）。点击**连接服务端** ，之后打开辅助功能设置，开启无障碍模式。（如果此阶段误点了其他的，可以在模拟设备上重置设置）
    

- 4.
    
    通过 apipost 测试接口（这部分本节课程视频有演示）
    

### 2. 服务测试

![ai-agent-scaffold-5-3-03.png](https://article-images.zsxq.com/FoNa_SYDR0eMGU3lbP7FTpwaE3ve)  

```ini
26-02-24.08:24:17.278 [http-nio-8091-exec-2] INFO  AgentServiceController - 移动端自动化操作 action:home params:{}
26-02-24.08:24:17.284 [http-nio-8091-exec-2] INFO  NettySocketServer      - Sent command: {"action":"home","id":"f9ca6b9e-7165-44a8-a32c-1488f23e1f0a","params":{}}
26-02-24.08:24:17.332 [nioEventLoopGroup-3-1] INFO  NettySocketServer      - Received message: {"id":"f9ca6b9e-7165-44a8-a32c-1488f23e1f0a","message":"Global action 2 performed","status":"success"}
26-02-24.08:24:21.909 [nioEventLoopGroup-3-1] INFO  NettySocketServer      - Client disconnected: /192.168.1.110:58518
26-02-24.08:24:23.259 [SpringApplicationShutdownHook] INFO  GracefulShutdown       - Commencing graceful shutdown. Waiting for active requests to complete
26-02-24.08:24:23.262 [tomcat-shutdown ] INFO  GracefulShutdown       - Graceful shutdown complete
```

- 服务启动后，在接口调用中，测试 auto_mobile_claw 接口服务。从连接端，验证回到主屏幕。