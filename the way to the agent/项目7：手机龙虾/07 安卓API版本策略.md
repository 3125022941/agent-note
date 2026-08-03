## 一、本章诉求

安卓端的网关终端接收 AI Agent 智能体，通过 Socket 下发指令，完成一系列操作动作。但在一些安卓设备测试中发现，不同的版本安卓它的 API 也是有差异的，如低版本的截图方法在高版本中就没法支持。因此我们需要做一些策略化的处理，自动检测安卓版本，选择不同的 API 进行处理。

> 本节的代码调整主要在安卓端（Kotlin），这部分代码直接使用就可以。如果看了不少 Kotlin 语言，也可以编写实现。

## 二、流程设计

如图，关于安卓端的API策略设计；

![ai-agent-scaffold-5-8-01.png](https://article-images.zsxq.com/FuWHYzntqtz7DjvspexyjQviZ41d)  

- 首先，安卓网关终端的改动主要在于api策略这部分的处理，按照不同的 api 版本来处理。这部分是使用 AI IDE 工具实现的内容。AI 对于非业务的复杂串联的，开发单一工具的会比较容易。很适合有编程思维，但对某个类型的语言，没有太多开发的伙伴。
    

- 另外，如果你有安卓设备测试，还可能还有一些其他截屏的限制，这部分后面还要引入录屏截取一帧的操作。
    

## 三、功能开发

### 1. 后端应用（AI Agent）

后端这部分，本节没有变动。

### 2. 安卓应用（网关终端）

#### 2.1 工程结构

![ai-agent-scaffold-5-8-02.png](https://article-images.zsxq.com/FiKZUWx-o6-rnqNVdi0ofGmO8PbQ)  

- 安卓端，主要增加了 strategy 策略层，处理不同版本的 api。之后附带的提供了屏幕的操作。
    

#### 2.2 策略设计

##### 2.1 策略接口

```ini
interface GatewayStrategy {
    fun performClick(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performDoubleTap(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performLongPress(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performSwipe(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performInput(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performOpenApp(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performGlobalAction(action: Int, command: Command, onResult: (GatewayResponse) -> Unit)
    fun performGetInstalledApps(command: Command, onResult: (GatewayResponse) -> Unit)
    fun performScreenshot(command: Command, onResult: (GatewayResponse) -> Unit)
}
```

- 把所有的操作，抽取出策略接口和对应的方法。
    

##### 2.2 策略实现

###### 2.2.1 低版本

```ini
class LegacyStrategy(service: GatewayAccessibilityService) : BaseGatewayStrategy(service) {
    override fun performScreenshot(command: Command, onResult: (GatewayResponse) -> Unit) {
        // 使用 MediaProjection 进行截图
        ScreenCaptureManager.capture(service) { bitmap ->
            if (bitmap != null) {
                try {
                    val outputStream = ByteArrayOutputStream()
                    bitmap.compress(
                        Bitmap.CompressFormat.JPEG,
                        40,
                        outputStream
                    )
                    val byteArray = outputStream.toByteArray()
                    val base64String = Base64.encodeToString(byteArray, Base64.NO_WRAP)

                    val screenWidth = service.resources.displayMetrics.widthPixels
                    val screenHeight = service.resources.displayMetrics.heightPixels
                    val screenOrientation = service.resources.configuration.orientation
                    val imageInfo = ImageInfo(
                        base64String,
                        screenWidth,
                        screenHeight,
                        screenOrientation,
                    )

                    onResult(
                        GatewayResponse(
                            command.id,
                            "success",
                            "Screenshot taken via MediaProjection",
                            imageInfo
                        )
                    )
                    bitmap.recycle()
                } catch (e: Exception) {
                    Log.e("LegacyStrategy", "Screenshot processing error", e)
                    onResult(
                        GatewayResponse(
                            command.id,
                            "error",
                            "Screenshot processing failed: ${e.message}",
                            null
                        )
                    )
                }
            } else {
                onResult(
                    GatewayResponse(
                        command.id,
                        "error",
                        "Failed to capture screenshot (Permission denied or error)",
                        null
                    )
                )
            }
        }
    }
}
```

###### 2.2.2 高版本

```ini
class AndroidRStrategy(service: GatewayAccessibilityService) : BaseGatewayStrategy(service) {
    override fun performScreenshot(command: Command, onResult: (GatewayResponse) -> Unit) {
        performScreenshotInternal(command, onResult, 3)
    }

    private fun performScreenshotInternal(command: Command, onResult: (GatewayResponse) -> Unit, retryCount: Int) {
        val executor = service.mainExecutor
        service.takeScreenshot(
            Display.DEFAULT_DISPLAY,
            executor,
            object : AccessibilityService.TakeScreenshotCallback {
                override fun onSuccess(screenshotResult: AccessibilityService.ScreenshotResult) {
                    try {
                        val hardwareBuffer = screenshotResult.hardwareBuffer
                        val colorSpace = screenshotResult.colorSpace
                        val bitmap = Bitmap.wrapHardwareBuffer(hardwareBuffer, colorSpace)

                        if (bitmap != null) {
                            val softwareBitmap = bitmap.copy(Bitmap.Config.ARGB_8888, false)
                            val outputStream = ByteArrayOutputStream()
                            softwareBitmap.compress(
                                Bitmap.CompressFormat.JPEG,
                                40,
                                outputStream
                            )
                            val byteArray = outputStream.toByteArray()
                            val base64String = Base64.encodeToString(byteArray, Base64.NO_WRAP)

                            val screenWidth = service.resources.displayMetrics.widthPixels
                            val screenHeight = service.resources.displayMetrics.heightPixels
                            val screenOrientation = service.resources.configuration.orientation
                            val imageInfo = ImageInfo(
                                base64String,
                                screenWidth,
                                screenHeight,
                                screenOrientation,
                            )

                            onResult(
                                GatewayResponse(
                                    command.id,
                                    "success",
                                    "Screenshot taken",
                                    imageInfo
                                )
                            )

                            softwareBitmap.recycle()
                            bitmap.recycle()
                        } else {
                            onResult(
                                GatewayResponse(
                                    command.id,
                                    "error",
                                    "Bitmap is null",
                                    null
                                )
                            )
                        }
                        hardwareBuffer.close()
                    } catch (e: Exception) {
                        Log.e("GatewayService", "Screenshot processing error", e)
                        if (retryCount > 0) {
                            Log.w("GatewayService", "Screenshot processing failed, retrying... ($retryCount left)")
                            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                                performScreenshotInternal(command, onResult, retryCount - 1)
                            }, 500)
                        } else {
                            onResult(
                                GatewayResponse(
                                    command.id,
                                    "error",
                                    "Screenshot processing failed: ${e.message}",
                                    null
                                )
                            )
                        }
                    }
                }

                override fun onFailure(errorCode: Int) {
                    Log.e("GatewayService", "Screenshot capture failed with code: $errorCode")
                    if (retryCount > 0) {
                        Log.w("GatewayService", "Retrying screenshot... ($retryCount left)")
                        android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                            performScreenshotInternal(command, onResult, retryCount - 1)
                        }, 500)
                    } else {
                        onResult(
                            GatewayResponse(
                                command.id,
                                "error",
                                "Screenshot failed with error code: $errorCode",
                                null
                            )
                        )
                    }
                }
            }
        )
    }
}
```

- 这里分为低版本和高版本，做策略设计处理。
    

#### 2.3 调用处理

```ini

private lateinit var strategy: GatewayStrategy

override fun onServiceConnected() {
    super.onServiceConnected()
    Log.d("GatewayService", "Service Connected")
    
    strategy = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
        AndroidRStrategy(this)
    } else {
        LegacyStrategy(this)
    }
    
    GatewayController.setService(this)
}

fun executeCommand(command: Command, onResult: (GatewayResponse) -> Unit) {
    Log.d("GatewayService", "Executing command: ${command.action}")
    try {
        when (command.action) {
            "click" -> strategy.performClick(command, onResult)
            "double_tap" -> strategy.performDoubleTap(command, onResult)
            "long_press" -> strategy.performLongPress(command, onResult)
            "swipe" -> strategy.performSwipe(command, onResult)
            "input" -> strategy.performInput(command, onResult)
            "open" -> strategy.performOpenApp(command, onResult)
            "back" -> strategy.performGlobalAction(GLOBAL_ACTION_BACK, command, onResult)
            "home" -> strategy.performGlobalAction(GLOBAL_ACTION_HOME, command, onResult)
            "recents" -> strategy.performGlobalAction(GLOBAL_ACTION_RECENTS, command, onResult)
            "screenshot" -> strategy.performScreenshot(command, onResult)
            "apps" -> strategy.performGetInstalledApps(command, onResult)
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

- 首先，策略接口在服务启动的时候，选择出使用的 API `strategy: GatewayStrategy`
    

- 之后，executeCommand 执行命令的时候，就可以根据策略实现方法来调用了。
    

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

![ai-agent-scaffold-5-8-03.png](https://article-images.zsxq.com/FvVzHV7TMQ7F3XFcPzhph1C3kFA0)  
   
在新版本使用后，测试流程通过。