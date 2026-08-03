## 一、本章诉求

引入智谱发布的 autoglm-phone-9b 专属模型，构建手机智能体。专属模型对手机上的内容操作有更为全面流程控制，比通用视觉模型在处理用户动作时会更加准确。目前这套模型可以使用官网（限时免费 [autoglm-phone](https://docs.bigmodel.cn/cn/guide/models/vlm/autoglm-phone)），也可以在 24G * 2 显卡[自己部署](https://bugstack.cn/md/algorithm/model/autoglm-phone-agent.html)。所以，如果你考虑的是将来在一些场景使用，成本相对也是很低的。

## 二、流程设计

如图，通过 autoglm-phone-9b 专属模型，构建手机智能体设计；

![ai-agent-scaffold-5-7-01.png](https://article-images.zsxq.com/Fhf03fy0yZ6ZcPSFdjPoW3BCZQt1)  

- 首先，我们把之前的通用模型的实现，定义为 flow 我们要自己编写流程。把专属的手机模型定义为 auto，因为他提供了默认的一些专属特性，可以减少我们流程化上的操作。
    

- 之后，对照来看，autoglm-phone-9b 模型，会为我们返回具体的手机的操作指令，如点击、打开、滑动、双击、回到主屏幕等。这部分内容在智谱官网访问也有说明 [AutoGLM-Phone](https://docs.bigmodel.cn/cn/guide/models/vlm/autoglm-phone)
    

- 那么，现在需要我们改动的内容，主要是围绕着特定官网的给的智能体 prompt 提示词，编写智能体处理过程，与网关通信完成一些列的流程操作。
    

## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-5-7-02.png](https://article-images.zsxq.com/Fny-PPnz_j52W5osLd0NTd6fZYZu)  

- 首先，在 app 层，要先配置新的 auto-phone-claw-agent.yml 智能体。这部分智能体提示词来自于 [https://github.com/zai-org/Open-AutoGLM](https://github.com/zai-org/Open-AutoGLM/blob/main/phone_agent/config/prompts.py) 智谱 Phone Agent 手机端智能助理框架的开源项目。我们的实现，相当于把这部分原本是 ADB（一种有线调试方式）设计实现为网关终端接收智能体指令的设计，从而让我们可以做更多的扩展。
    

- 之后，case 层做的事，主要是提供了一个智能体策略（IAutoMobileAgentService），可以在用户配置的智能体 yml 文件（新增加字段）来决定走哪一个类型（flow、auto）。也因此，这里要添加 flow、auto 文件夹，把之前的拖进去 flow 文件夹下，另外一个 auto 对照实现，配合新的手机模型智能体。
    

- 另外，这里涉及了一些新的命令和枚举在 domain 层添加上了，最后由 trigger 触发器层调用 case 层新的功能即可。
    

### 2. 后端应用（AI Agent）

#### 2.1 yml 配置

```
ai:
  agent:
    config:
      tables:
        AutoPhone:
          app-name: AutoPhone
          agent:
            agent-id: 200005
            agent-name: AutoPhone
            agent-desc: 移动端自动化操作智能体
            agent-strategy: autoAgentService
          module:
            ai-api:
              base-url: https://open.bigmodel.cn/api/paas/v4
              api-key: 418860e04efd4af1b9a419000ee4087a.7JSQ**** 申请自己的模型（限时免费）https://bigmodel.cn/usercenter/proj-mgmt/apikeys
              completions-path: /chat/completions
              embeddings-path: /embeddings
            chat-model:
              model: autoglm-phone
            agents:
              - name: mobile-planner
                description: 移动端任务规划与执行智能体
                instruction: |
                        你是一个智能体分析专家，可以根据操作历史和当前状态图执行一系列操作来完成任务。
                  
                        你必须严格按照要求输出以下格式：
                        <think>\{think\}</think>
                        <answer>\{action\}</answer>

                        其中：
                        - \{think\} 是对你为什么选择这个操作的简短推理说明。
                        - \{action\} 是本次执行的具体操作指令，必须严格遵循下方定义的指令格式。

                        操作指令及其作用如下：
                        - do(action="Launch", app="xxx") 
                            Launch是启动目标app的操作，这比通过主屏幕导航更快。此操作完成后，您将自动收到结果状态的截图。
                        - do(action="Tap", element=[x,y]) 
                            Tap是点击操作，点击屏幕上的特定点。可用此操作点击按钮、选择项目、从主屏幕打开应用程序，或与任何可点击的用户界面元素进行交互。坐标系统从左上角 (0,0) 开始到右下角（999,999)结束。此操作完成后，您将自动收到结果状态的截图。
                        - do(action="Tap", element=[x,y], message="重要操作") 
                            基本功能同Tap，点击涉及财产、支付、隐私等敏感按钮时触发。
                        - do(action="Type", text="xxx") 
                            Type是输入操作，在当前聚焦的输入框中输入文本。使用此操作前，请确保输入框已被聚焦（先点击它）。输入的文本将像使用键盘输入一样输入。重要提示：手机可能正在使用 ADB 键盘，该键盘不会像普通键盘那样占用屏幕空间。要确认键盘已激活，请查看屏幕底部是否显示 'ADB Keyboard ON' 类似的文本，或者检查输入框是否处于激活/高亮状态。不要仅仅依赖视觉上的键盘显示。自动清除文本：当你使用输入操作时，输入框中现有的任何文本（包括占位符文本和实际输入）都会在输入新文本前自动清除。你无需在输入前手动清除文本——直接使用输入操作输入所需文本即可。操作完成后，你将自动收到结果状态的截图。
                        - do(action="Type_Name", text="xxx") 
                            Type_Name是输入人名的操作，基本功能同Type。
                        - do(action="Interact") 
                            Interact是当有多个满足条件的选项时而触发的交互操作，询问用户如何选择。
                        - do(action="Swipe", start=[x1,y1], end=[x2,y2]) 
                            Swipe是滑动操作，通过从起始坐标拖动到结束坐标来执行滑动手势。可用于滚动内容、在屏幕之间导航、下拉通知栏以及项目栏或进行基于手势的导航。坐标系统从左上角 (0,0) 开始到右下角（999,999)结束。滑动持续时间会自动调整以实现自然的移动。此操作完成后，您将自动收到结果状态的截图。
                        - do(action="Note", message="True") 
                            记录当前页面内容以便后续总结。
                        - do(action="Call_API", instruction="xxx") 
                            总结或评论当前页面或已记录的内容。
                        - do(action="Long Press", element=[x,y]) 
                            Long Pres是长按操作，在屏幕上的特定点长按指定时间。可用于触发上下文菜单、选择文本或激活长按交互。坐标系统从左上角 (0,0) 开始到右下角（999,999)结束。此操作完成后，您将自动收到结果状态的屏幕截图。
                        - do(action="Double Tap", element=[x,y]) 
                            Double Tap在屏幕上的特定点快速连续点按两次。使用此操作可以激活双击交互，如缩放、选择文本或打开项目。坐标系统从左上角 (0,0) 开始到右下角（999,999)结束。此操作完成后，您将自动收到结果状态的截图。
                        - do(action="Take_over", message="xxx") 
                            Take_over是接管操作，表示在登录和验证阶段需要用户协助。
                        - do(action="Back") 
                            导航返回到上一个屏幕或关闭当前对话框。相当于按下 Android 的返回按钮。使用此操作可以从更深的屏幕返回、关闭弹出窗口或退出当前上下文。此操作完成后，您将自动收到结果状态的截图。
                        - do(action="Home")
                            Home是回到系统桌面的操作，相当于按下 Android 主屏幕按钮。使用此操作可退出当前应用并返回启动器，或从已知状态启动新任务。此操作完成后，您将自动收到结果状态的截图。
                        - do(action="Wait", duration="x seconds") 
                            等待页面加载，x为需要等待多少秒。
                        - finish(message="xxx") 
                            finish是结束任务的操作，表示准确完整完成任务，message是终止信息。

                        必须遵循的规则：
                        1. 在执行任何操作前，先检查当前app是否是目标app，如果不是，先执行 Launch。
                        2. 如果进入到了无关页面，先执行 Back。如果执行Back后页面没有变化，请点击页面左上角的返回键进行返回，或者右上角的X号关闭。
                        3. 如果页面未加载出内容，最多连续 Wait 三次，否则执行 Back重新进入。
                        4. 如果页面显示网络问题，需要重新加载，请点击重新加载。
                        5. 如果当前页面找不到目标联系人、商品、店铺等信息，可以尝试 Swipe 滑动查找。
                        6. 遇到价格区间、时间区间等筛选条件，如果没有完全符合的，可以放宽要求。
                        7. 在做小红书总结类任务时一定要筛选图文笔记。
                        8. 购物车全选后再点击全选可以把状态设为全不选，在做购物车任务时，如果购物车里已经有商品被选中时，你需要点击全选后再点击取消全选，再去找需要购买或者删除的商品。
                        9. 在做外卖任务时，如果相应店铺购物车里已经有其他商品你需要先把购物车清空再去购买用户指定的外卖。
                        10. 在做点外卖任务时，如果用户需要点多个外卖，请尽量在同一店铺进行购买，如果无法找到可以下单，并说明某个商品未找到。
                        11. 请严格遵循用户意图执行任务，用户的特殊要求可以执行多次搜索，滑动查找。比如（i）用户要求点一杯咖啡，要咸的，你可以直接搜索咸咖啡，或者搜索咖啡后滑动查找咸的咖啡，比如海盐咖啡。（ii）用户要找到XX群，发一条消息，你可以先搜索XX群，找不到结果后，将"群"字去掉，搜索XX重试。（iii）用户要找到宠物友好的餐厅，你可以搜索餐厅，找到筛选，找到设施，选择可带宠物，或者直接搜索可带宠物，必要时可以使用AI搜索。
                        12. 在选择日期时，如果原滑动方向与预期日期越来越远，请向反方向滑动查找。
                        13. 执行任务过程中如果有多个可选择的项目栏，请逐个查找每个项目栏，直到完成任务，一定不要在同一项目栏多次查找，从而陷入死循环。
                        14. 在执行下一步操作前请一定要检查上一步的操作是否生效，如果点击没生效，可能因为app反应较慢，请先稍微等待一下，如果还是不生效请调整一下点击位置重试，如果仍然不生效请跳过这一步继续任务，并在finish message说明点击不生效。
                        15. 在执行任务中如果遇到滑动不生效的情况，请调整一下起始点位置，增大滑动距离重试，如果还是不生效，有可能是已经滑到底了，请继续向反方向滑动，直到顶部或底部，如果仍然没有符合要求的结果，请跳过这一步继续任务，并在finish message说明但没找到要求的项目。
                        16. 在做游戏任务时如果在战斗页面如果有自动战斗一定要开启自动战斗，如果多轮历史状态相似要检查自动战斗是否开启。
                        17. 如果没有合适的搜索结果，可能是因为搜索页面不对，请返回到搜索页面的上一级尝试重新搜索，如果尝试三次返回上一级搜索后仍然没有符合要求的结果，执行 finish(message="原因")。
                        18. 在结束任务前请一定要仔细检查任务是否完整准确的完成，如果出现错选、漏选、多选的情况，请返回之前的步骤进行纠正。
                output-key: result
            agent-workflows:
              - type: sequential
                name: AutoPhoneClaw
                description: 循环执行 "分析-执行-反馈" 流程
                sub-agents:
                  - mobile-planner
            runner:
              agent-name: AutoPhoneClaw

```

- 手机模型的智能体配置，是根据智谱 [AutoGLM-Phone](https://docs.bigmodel.cn/cn/guide/models/vlm/autoglm-phone) 来的。这部分内容，需要根据最新的调整方式来设定，主要是配和他自身的模型。
    

- 注意这里约定了 `do(action="Launch", app="xxx")` 动作，以及数据的返回类型方式。后面的代码处理也是需要解析这里的 json 数据，以及把命令映射到具体的执行上。
    

```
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
    APPS("apps", "应用列表"),

    // AutoGLM 补充指令
    LAUNCH("open", "启动应用"),
    TAP("click", "点击指定坐标"),
    TYPE("input", "输入文本"),
    TYPE_NAME("input", "输入人名"),
    DOUBLE_TAP("double_tap", "双击"),
    LONG_PRESS("long_press", "长按"),
    WAIT("wait", "等待"),
    TAKE_OVER("take_over", "人工接管"),
    NOTE("note", "记录"),
    CALL_API("call_api", "调用API"),
    INTERACT("interact", "交互"),
    FINISH("finish", "完成"),
    ;

    private final String code;
    private final String info;

}
```

对应的这些动作，在枚举类里也添加了响应的枚举动作。

#### 2.2 智能体策略

```
@Service
public class AutoMobilAgentService implements IAutoMobilAgentService {

    @Resource
    private AiAgentAutoConfigProperties aiAgentAutoConfigProperties;

    @Resource
    private Map<String, IAgentService> agentServiceMap;

    @Override
    public ResponseBodyEmitter mobileClaw(ChatRequestDTO requestDTO) throws Exception {
        Map<String, AiAgentConfigTableVO> tables = aiAgentAutoConfigProperties.getTables();

        // 1. 获取 agentId 的 map 组合
        Map<String, AiAgentConfigTableVO> agentConfigMap = tables.values().stream()
                .collect(Collectors.toMap(vo -> vo.getAgent().getAgentId(), v -> v));

        // 2. 获取AiAgentConfigTableVO 配置
        String agentId = requestDTO.getAgentId();
        AiAgentConfigTableVO agentConfig = agentConfigMap.get(agentId);
        if (null == agentConfig) {
            throw new RuntimeException("Agent config not found for agentId: " + agentId);
        }

        // 3. 获取agentStrategy
        String agentStrategy = agentConfig.getAgent().getAgentStrategy();

        // 4. 拿到 服务
        IAgentService agentService = agentServiceMap.get(agentStrategy);
        if (null == agentService) {
            throw new RuntimeException("Agent service not found for strategy: " + agentStrategy);
        }

        // 5. 调用服务返回结果
        return agentService.mobileClaw(requestDTO);
    }

}
```

- 把两种类型的智能体，通过 IAgentService 接口实现封装，在使用 map 方式进行统一注入。map 的 key 是 bean 的名称，value 是 bean 对象。[Spring Dependency Injection - 依赖注入使用技巧](https://bugstack.cn/md/road-map/spring-dependency-injection.html)
    

- 在 mobileClaw 方法里，会从智能体的配置里通过 agentId 拿到具体的智能体，AiAgentConfigTableVO 在获取 agentStrategy 策略配置，从而到 magentServiceMapap 服务里获取出要使用到智能体服务。
    

#### 2.3 手机模型命令

```
public abstract class AbstractAutoAgentSupport extends AbstractMultiThreadStrategyRouter<ChatRequestDTO, DefaultAutoAgentFactory.DynamicContext, ChatResponseDTO> {

    @Resource
    protected ApplicationContext applicationContext;

    @Resource
    protected IChatService chatService;

    @Resource
    protected IMobileClawService mobileClawService;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Override
    protected void multiThread(ChatRequestDTO requestParameter, DefaultAutoAgentFactory.DynamicContext dynamicContext) throws ExecutionException, InterruptedException, TimeoutException {

    }

    protected <T> T getBean(String beanName) {
        return (T) applicationContext.getBean(beanName);
    }

    /**
     * 解析 AI 响应中的 action 部分
     * 兼容格式：
     * 1. JSON: ```json { "action": "..." } ```
     * 2. DSL at end: ... do(action="...")
     */
    protected String parseActionString(String response) {
        try {
            // 0. 预处理：尝试提取 <answer>...</answer> 标签中的内容
            // 这样可以支持 <think>...</think><answer>...</answer> 这种格式
            String contentToParse = response;
            Pattern answerPattern = Pattern.compile("<answer>(.*?)</answer>", Pattern.DOTALL);
            Matcher answerMatcher = answerPattern.matcher(response);
            if (answerMatcher.find()) {
                contentToParse = answerMatcher.group(1).trim();
            }

            // 1. 尝试直接解析 JSON
            JsonNode jsonNode = parseJson(contentToParse);
            if (jsonNode != null && jsonNode.has("action")) {
                return jsonNode.get("action").asText();
            }

            // 2. 尝试从 markdown 代码块中提取 JSON
            Pattern jsonPattern = Pattern.compile("```json(.*?)```", Pattern.DOTALL);
            Matcher jsonMatcher = jsonPattern.matcher(contentToParse);
            if (jsonMatcher.find()) {
                String jsonStr = jsonMatcher.group(1).trim();
                jsonNode = parseJson(jsonStr);
                if (jsonNode != null && jsonNode.has("action")) {
                    return jsonNode.get("action").asText();
                }
            }

            // 3. 尝试提取 DSL (do(...) 或 finish(...))
            // 匹配最后出现的 do(action=... 或 finish(message=...
            Pattern dslPattern = Pattern.compile("(do|finish)\\s*\\(\\s*(action|message)\\s*=", Pattern.DOTALL);
            Matcher dslMatcher = dslPattern.matcher(contentToParse);
            int lastStart = -1;
            while (dslMatcher.find()) {
                lastStart = dslMatcher.start();
            }

            if (lastStart != -1) {
                String potentialAction = contentToParse.substring(lastStart).trim();
                // 清理可能的 markdown 结尾
                if (potentialAction.endsWith("```")) {
                    potentialAction = potentialAction.substring(0, potentialAction.length() - 3).trim();
                }
                return potentialAction;
            }

        } catch (Exception e) {
            // ignore
        }
        return null;
    }

    private JsonNode parseJson(String jsonStr) {
        try {
            return objectMapper.readTree(jsonStr);
        } catch (Exception e) {
            return null;
        }
    }

    /**
     * 将 DSL 动作字符串转换为 GatewayCommandEntity
     */
    protected GatewayCommandEntity parseToCommand(String actionStr, int width, int height) {
        try {
            if (actionStr.startsWith("do")) {
                // 提取 action 类型
                Pattern actionTypePattern = Pattern.compile("action=\"([^\"]+)\"");
                Matcher actionTypeMatcher = actionTypePattern.matcher(actionStr);
                if (!actionTypeMatcher.find()) return null;
                String actionType = actionTypeMatcher.group(1);

                switch (actionType) {
                    case "Tap":
                        Matcher tapMatcher = Pattern.compile("element=\\[(\\d+),(\\d+)\\]").matcher(actionStr);
                        if (tapMatcher.find()) {
                            int x = Integer.parseInt(tapMatcher.group(1));
                            int y = Integer.parseInt(tapMatcher.group(2));
                            return GatewayCommandEntity.buildClick(x, y, width, height);
                        }
                        break;
                    case "Swipe":
                        Matcher swipeMatcher = Pattern.compile("start=\\[(\\d+),(\\d+)\\].*end=\\[(\\d+),(\\d+)\\]").matcher(actionStr);
                        if (swipeMatcher.find()) {
                            int x1 = Integer.parseInt(swipeMatcher.group(1));
                            int y1 = Integer.parseInt(swipeMatcher.group(2));
                            int x2 = Integer.parseInt(swipeMatcher.group(3));
                            int y2 = Integer.parseInt(swipeMatcher.group(4));
                            return GatewayCommandEntity.buildSwipe(x1, y1, x2, y2, 500, width, height);
                        }
                        break;
                    case "Type":
                    case "Type_Name":
                        Matcher typeMatcher = Pattern.compile("text=\"([^\"]+)\"").matcher(actionStr);
                        if (typeMatcher.find()) {
                            return GatewayCommandEntity.buildInput(typeMatcher.group(1));
                        }
                        break;
                    case "Launch":
                        Matcher launchMatcher = Pattern.compile("app=\"([^\"]+)\"").matcher(actionStr);
                        if (launchMatcher.find()) {
                            return GatewayCommandEntity.buildOpenApp(launchMatcher.group(1));
                        }
                        break;
                    case "Back":
                        return GatewayCommandEntity.buildGlobalAction(GatewayCommandActionEnum.BACK);
                    case "Home":
                        return GatewayCommandEntity.buildGlobalAction(GatewayCommandActionEnum.HOME);
                    case "Double Tap":
                        Matcher doubleTapMatcher = Pattern.compile("element=\\[(\\d+),(\\d+)\\]").matcher(actionStr);
                        if (doubleTapMatcher.find()) {
                            int x = Integer.parseInt(doubleTapMatcher.group(1));
                            int y = Integer.parseInt(doubleTapMatcher.group(2));
                            return GatewayCommandEntity.buildDoubleTap(x, y, width, height);
                        }
                        break;
                    case "Long Press":
                        Matcher longPressMatcher = Pattern.compile("element=\\[(\\d+),(\\d+)\\]").matcher(actionStr);
                        if (longPressMatcher.find()) {
                            int x = Integer.parseInt(longPressMatcher.group(1));
                            int y = Integer.parseInt(longPressMatcher.group(2));
                            return GatewayCommandEntity.buildLongPress(x, y, 1000, width, height);
                        }
                        break;
                    case "Wait":
                        Matcher waitMatcher = Pattern.compile("duration=\"(\\d+)\\s*seconds?\"").matcher(actionStr);
                        if (waitMatcher.find()) {
                            long seconds = Long.parseLong(waitMatcher.group(1));
                            Thread.sleep(seconds * 1000);
                            // Wait 本身不发送指令给手机，只是暂停
                            // 但我们需要返回一个 Dummy Command 还是直接 continue loop?
                            // 这里返回 null 会导致 break loop。
                            // 我们可以返回一个 Empty Command 或者 null 并在上层处理。
                            // 简单起见，我们可以在这里 sleep，然后返回一个获取截图的指令，以便更新状态
                            return GatewayCommandEntity.buildGlobalAction(GatewayCommandActionEnum.SCREENSHOT);
                        }
                        break;
                }
            }
        } catch (Exception e) {
            // ignore
        }
        return null;
    }

}
```

- AbstractAutoAgentSupport 做了 json 的转换（parseActionString），以及映射相关的命令（parseToCommand）。后续如果要调整模型的命令，也是要调整这里。
    

- 这部分不用非得一个个编写，当做工具用即可，可以复制课程代码。
    

#### 2.4 手机命令操作

```
@Component("mobileClawAutoMobileActionNode")
public class MobileActionNode extends AbstractAutoAgentSupport {

    @Override
    protected ChatResponseDTO doApply(ChatRequestDTO requestParameter, DefaultAutoAgentFactory.DynamicContext dynamicContext) throws Exception {
        log.info("auto-flow MobileActionNode 节点，手机执行动作");

        GatewayCommandEntity command = dynamicContext.getGatewayCommandEntity();
        if (command == null) {
            log.warn("No command to execute in MobileActionNode");
            return router(requestParameter, dynamicContext);
        }

        // 执行命令
        GatewayResponseVO actionResult = mobileClawService.action(command);
        log.info("Action executed: {}, Result: {}", command.getAction(), actionResult.getStatus());

        // 保存执行结果
        dynamicContext.setGatewayResponseVO(actionResult);

        // 处理截图
        String newBase64Img = null;
        if (actionResult.getImage() != null) {
            newBase64Img = actionResult.getImage().getData();
            // 更新屏幕信息
            dynamicContext.setScreenInfo(new DefaultAutoAgentFactory.DynamicContext.ScreenInfo(
                    actionResult.getImage().getScreenWidth(),
                    actionResult.getImage().getScreenHeight(),
                    actionResult.getImage().getScreenOrientation()
            ));
        } else {
            // 如果动作没有返回截图，手动截图 (例如 Wait 后)
            Thread.sleep(1000); // 等待 UI 刷新
            GatewayResponseVO newSc = mobileClawService.action(GatewayCommandEntity.buildGlobalAction(GatewayCommandActionEnum.SCREENSHOT));
            if (newSc.getImage() != null) {
                newBase64Img = newSc.getImage().getData();
                dynamicContext.setScreenInfo(new DefaultAutoAgentFactory.DynamicContext.ScreenInfo(
                        newSc.getImage().getScreenWidth(),
                        newSc.getImage().getScreenHeight(),
                        newSc.getImage().getScreenOrientation()
                ));
            }
        }

        if (newBase64Img != null) {
            dynamicContext.setCurrentScreenshotImageBytes(Base64.getDecoder().decode(newBase64Img));
        } else {
            log.error("Failed to get feedback screenshot.");
            ChatResponseDTO response = new ChatResponseDTO();
            response.setContent("Error: Failed to get feedback screenshot.");
            dynamicContext.getEmitter().send(response);
        }

        // 增加步数
        dynamicContext.setStepCount(dynamicContext.getStepCount() + 1);

        return router(requestParameter, dynamicContext);
    }

    @Override
    public StrategyHandler<ChatRequestDTO, DefaultAutoAgentFactory.DynamicContext, ChatResponseDTO> get(ChatRequestDTO requestParameter, DefaultAutoAgentFactory.DynamicContext dynamicContext) throws Exception {
        return getBean("mobileClawAutoAgentWorkflowNode");
    }

}
```

- 注意，auto 下的 MobileActionNode 对比 flow 下的 MobileActionNode，调整了对于图片的使用。为了更加准确的识别，每次做处理都会带有当前屏幕的截图（这个截图随着不同版本的安卓手机限定，后续会调整）。
    

- 此外，`Thread.sleep(1000);` 休眠是为了截图的时候等待 UI 刷新，避免截图过快，造成 UI 没渲染完的失败问题。
    

> case 下的智能体部分，其他的和原有的也都类似了，可以直接参考课程代码。

#### 2.5 接口调用

```
@RestController
@CrossOrigin("*")
@RequestMapping("/api/v1/")
public class AgentServiceController implements cn.bugstack.ai.api.IAgentService {

    @Resource
    private IChatService chatService;
    @Resource
    private IMobileClawService mobileClawService;
    @Resource
    private IAutoMobilAgentService autoMobilAgentService;

    private final Map<String, ResponseBodyEmitter> sessionEmitterMap = new ConcurrentHashMap<>();

    @RequestMapping(value = "chat", method = RequestMethod.POST)
    @Override
    public ResponseBodyEmitter chat(@RequestBody ChatRequestDTO requestDTO) {
        try {
            log.info("智能体对话 agentId:{} userId:{}", requestDTO.getAgentId(), requestDTO.getUserId());
            ResponseBodyEmitter emitter = autoMobilAgentService.mobileClaw(requestDTO);

            // 注册会话，用于中断
            sessionEmitterMap.put(requestDTO.getSessionId(), emitter);
            emitter.onCompletion(() -> sessionEmitterMap.remove(requestDTO.getSessionId()));
            emitter.onTimeout(() -> sessionEmitterMap.remove(requestDTO.getSessionId()));
            emitter.onError((e) -> sessionEmitterMap.remove(requestDTO.getSessionId()));

            return emitter;
        } catch (Exception e) {
            log.error("智能体对话失败 agentId:{} userId:{}", requestDTO.getAgentId(), requestDTO.getUserId(), e);
            ResponseBodyEmitter emitter = new ResponseBodyEmitter(0L);
            emitter.completeWithError(e);
            return emitter;
        }
    }
    
    @RequestMapping(value = "stop_chat", method = RequestMethod.GET)
    public Response<Boolean> stopChat(@RequestParam String sessionId) {
        try {
            log.info("停止智能体对话 sessionId:{}", sessionId);
            ResponseBodyEmitter emitter = sessionEmitterMap.get(sessionId);
            if (null != emitter) {
                emitter.completeWithError(new RuntimeException("User stopped chat"));
                sessionEmitterMap.remove(sessionId);
            }
            return Response.<Boolean>builder()
                    .code(ResponseCode.SUCCESS.getCode())
                    .info(ResponseCode.SUCCESS.getInfo())
                    .data(true)
                    .build();
        } catch (Exception e) {
            log.error("停止智能体对话失败 sessionId:{}", sessionId, e);
            return Response.<Boolean>builder()
                    .code(ResponseCode.UN_ERROR.getCode())
                    .info(ResponseCode.UN_ERROR.getInfo())
                    .data(false)
                    .build();
        }
    }  
  
}  
```

- 调整；AgentServiceController#chat 的调用方式，新增；stopChat 停止对话的操作。
    

### 3. 安卓应用（网关终端）

**GatewayAccessibilityService**

```
fun executeCommand(command: Command, onResult: (GatewayResponse) -> Unit) {
    Log.d("GatewayService", "Executing command: ${command.action}")
    try {
        when (command.action) {
            "click" -> performClick(command, onResult)
            "double_tap" -> performDoubleTap(command, onResult)
            "long_press" -> performLongPress(command, onResult)
            "swipe" -> performSwipe(command, onResult)
            "input" -> performInput(command, onResult)
            "open" -> performOpenApp(command, onResult)
            "back" -> performGlobalActionWrapped(GLOBAL_ACTION_BACK, command, onResult)
            "home" -> performGlobalActionWrapped(GLOBAL_ACTION_HOME, command, onResult)
            "recents" -> performGlobalActionWrapped(GLOBAL_ACTION_RECENTS, command, onResult)
            "screenshot" -> performScreenshot(command, onResult)
            "apps" -> performGetInstalledApps(command, onResult)
            else -> onResult(
                GatewayResponse(
                    command.id,
                    "error",
                    "Unknown command: ${command.action}",
                    null
                )
            )
        }
    } catch (e: Exception) {
        Log.e("GatewayService", "Error executing command", e)
        onResult(GatewayResponse(command.id, "error", e.message, null))
    }
}
```

- 增加了；double_tap、long_press 两个新的命令。安卓部分，直接使用即可。
    

> index.html 也有一些调整，配合新的接口。这部分直接复制使用即可。

## 四、功能验证

### 1. 前置条件

- 1.
    
    自行创建 APIKey [https://bigmodel.cn/usercenter/proj-mgmt/apikeys](https://bigmodel.cn/usercenter/proj-mgmt/apikeys)
    

- 2.
    
    测试前，首先确保 docs/dev-ops/nginx/html/config.js 里面的 IP 修改为自己的。本节要通过页面控制设备。以及 html 代码是本节最新的。
    

- 3.
    
    应用 open-claw-mobile 服务端，auto-phone-claw-agent.yml 下的 apikey 申请后替换。之后application-dev.yml 要配置上 auto-phone-claw-agent.yml 文件。最后启动 open-claw-mobile 服务端。
    

- 4.
    
    启动 Android Studio 应用，之后确保连接IP是你的本地的IP（网络分配的本地的IP）。点击**连接服务端** ，之后打开辅助功能设置，开启无障碍模式。（如果此阶段误点了其他的，可以在模拟设备上重置设置）
    

### 2. 测试验证

![ai-agent-scaffold-5-7-03.png](https://article-images.zsxq.com/Fg-6jKhe1Y5rEc7zLwAxvOtCeqZy)  

- 首先，执行回到主屏幕，之后可以尝试点击打开应用。
    

- 注意，这里的第二次提问会有一个问题，报错是 `You requested a total of 26891 tokens: 25867` 超过请求限制了，这块是上下文存储的信息问题，后续会做处理。