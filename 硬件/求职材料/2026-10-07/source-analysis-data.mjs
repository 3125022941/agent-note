// Source-backed project facts. These describe team code, not confirmed personal ownership.
export const projects = {
  linux: {
    name: 'RK3506 智能陪伴设备 Linux 应用',
    tech: 'C++17 / Linux / I2C / UART / V4L2 / ALSA / BlueZ / HTTP',
    intro: '团队项目：围绕玩偶识别、角色切换、拍照与陪伴业务，联动红外、NFC、相机、IMU、扬声器、灯效及 MCU。',
    points: [
      ['业务状态与休眠', '参与事件驱动业务编排，以状态机组织角色切换、拍照与陪伴模式；按离仓告警、等待刷卡、睡眠分阶段计时，并协调外设休眠、按键唤醒与 BLE 保活。', ['nuerobo/src/core/DeviceFsm.cpp', 'nuerobo/src/app/AppContext.cpp', 'nuerobo/src/app/AppContextSleepPolicy.cpp']],
      ['相机业务与采集', '参与 V4L2/MJPEG 采集及 JPEG 跨块组帧；手动拍照支持对焦、连拍对齐融合，陪伴采样进行清晰度/曝光筛选与双分辨率上传；拆分快门、成片与上传结果，失败图缓存补传。', ['nuerobo/src/managers/camera/MjpegCaptureService.cpp', 'nuerobo/src/managers/camera/JpegFrameParser.cpp', 'nuerobo/src/managers/camera/CameraManagerWorkflow.cpp', 'nuerobo/src/managers/camera/MultiFrameMerge.cpp', 'nuerobo/src/managers/camera/CameraManagerBacklog.cpp']],
      ['异步网络与通信', '参与 HTTP 双工作线程、优先级队列及队列容量控制，通过异步回调回流业务结果；角色切换区分空卡、归属错误和网络失败，图片通过 BLE 分包供 App 拉取。', ['nuerobo/src/managers/network/NetworkManager.cpp', 'nuerobo/src/app/AppContext.cpp', 'nuerobo/src/managers/ble/BleManagerTransfer.cpp']],
      ['扬声器与交互反馈', '参与业务提示音编排，联动角色切换、快门、模式切换和异常反馈；以优先级/FIFO 队列串行调度 mpg123/ALSA 播放，并实现音量持久化及 BLE 状态回传。', ['nuerobo/src/managers/audio/AudioManager.cpp', 'nuerobo/src/app/AppContext.cpp']],
      ['红外与 NFC 联动', '参与 VL53L0X 用户态 I2C 校准与双阈值连续计数消抖、HR01 UART 帧解析/CRC 校验及 UID 去重；红外离仓恢复读卡轮询，刷卡经后端切换角色，放回发送 NFC 低功耗命令。', ['nuerobo/src/managers/ir/IRManager.cpp', 'nuerobo/src/managers/nfc/NfcManager.cpp', 'nuerobo/src/managers/nfc/NfcProtocol.h', 'nuerobo/src/app/AppContext.cpp']]
    ]
  },
  mcu: {
    name: 'PY32 常驻 MCU 固件与主控协议',
    tech: 'C / PY32F002B / HAL / I2C / GPIO / Keil MDK-ARM',
    intro: '团队项目：以主循环和定时中断实现常驻按键、电源时序、电量计及灯效控制，通过 I2C 与 Linux 主控协同。',
    points: [
      ['按键与事件', '参与按键扫描，采用定时中断置位、主循环处理与 20ms 消抖，识别单击、双击、长按和组合键；区分固件按键事实与 Linux 层拍照、模式切换业务。', ['PV32/prj/Bsp/Keyscan.c', 'nuerobo/src/core/DeviceFsm.cpp']],
      ['主控通信', '参与 I2C 寄存器协议适配，以 GPIO 通知主控读取事件；通过稳定状态复读与事件回执处理按键通知和释放，并将固件事件接入 Linux 状态机。', ['nuerobo/src/managers/mcu/McuProtocol.cpp', 'PV32/prj/Src/app.c']],
      ['电源管理', '参与开关机时序、电量计校准及显示控制，在不同电源状态切换 I2C 主从角色；Linux 收到关机事件后执行软件收尾，MCU 按既定时序控制主控断电。', ['PV32/prj/Src/app.c', 'nuerobo/src/managers/mcu/McuManager.cpp']]
    ]
  },
  ai: {
    name: 'IMU 动作识别与 ncnn 端侧推理',
    tech: 'Python / PyTorch / SciPy / ONNX / ncnn / C++11',
    intro: '团队项目：六通道 IMU 时序输入、固定窗口多类动作识别，包含训练、格式转换和独立 C++ 推理程序。',
    points: [
      ['输入处理', '参与低通滤波、200Hz 至 50Hz 重采样和标准化，将 1.5 秒六通道窗口转换为 75×6 输入；保存并复用训练侧标准化参数，核对端侧预处理一致性。', 'IMU_Neurobo_NN/ToDevice/main_device.cpp'],
      ['模型推理', '参与 PyTorch MLP → ONNX → ncnn 转换及 C++ 推理链路，通过 Unix socket 接收数据；在动作类别外保留置信度判定及空档处理。', ['IMU_Neurobo_NN/export_ncnn.py', 'IMU_Neurobo_NN/ToDevice/main_device.cpp']],
      ['训练与评估', '参与分层五折交叉验证、权重保存与评估结果汇总；团队历史记录中验证准确率均值为 89.73%，本人训练记录、设备实测及主应用集成待补充。', 'IMU_Neurobo_NN/output/results_20260307_201255.json']
    ]
  }
};

// Stable claim numbers refer to the complete points above. Each role selects its emphasis.
export const rolePointSelections = {
  'Linux-Cpp': { linux: [1, 5, 2, 4, 3], mcu: [2, 3], ai: [1, 2] },
  'MCU': { mcu: [1, 2, 3], linux: [5, 1, 2, 4], ai: [1, 2] },
  'Edge-AI': { ai: [1, 2, 3], linux: [2, 5, 1, 4], mcu: [2, 3] }
};

export const roleSkills = {
  'Linux-Cpp': [
    ['应用与工程', 'C / C++、Linux、CMake、Git、状态机、异步任务与资源管理'],
    ['外设与交互', '用户态 I2C / UART、V4L2 / MJPEG、ALSA、BlueZ GATT'],
    ['设备业务', '角色切换、外设联动、休眠唤醒、HTTP 调度、端侧推理']
  ],
  'MCU': [
    ['固件开发', 'C、PY32F002B、HAL、Keil、定时中断与主循环'],
    ['外设与协议', 'I2C 主从切换、GPIO 事件通知、UART 帧/CRC、按键消抖'],
    ['系统协同', 'Linux / MCU 事件交互、电源时序、红外/NFC 联动']
  ],
  'Edge-AI': [
    ['模型与数据', 'Python、PyTorch、SciPy、MLP、交叉验证、时序预处理'],
    ['部署与视觉', 'ONNX、ncnn、C++、V4L2、JPEG、多帧对齐融合'],
    ['设备集成', 'IMU 滤波/重采样、Unix socket、事件驱动与外设联动']
  ]
};

export const sourceAnalysis = {
  date: '2026-10-07',
  repository: 'F:/obsidian_agent/agent/硬件/项目/nuerobo',
  revision: 'd44ec888dcdd557ce2a6bc13aef92c0d4000e0e7',
  scope: '静态源码分析；未运行 SDK 构建、板端外设测试或后端联调。团队实现与个人贡献分开记录。',
  architecture: [
    { layer: '业务层', implementation: 'DeviceFsm 决定状态与命令；AppContext 处理后端回调、提示音/灯效/BLE 反馈，并执行服务命令；SleepPolicy 管理阶段计时。' },
    { layer: '服务层', implementation: 'Camera/IR/NFC/Audio 等 Manager 拥有设备和异步执行资源；检测与执行结果以事件回流。' },
    { layer: '用户态底层适配', implementation: 'I2C 寄存器访问、UART 帧收发与 CRC、ffmpeg/V4L2 MJPEG 管道、mpg123/ALSA 播放、BlueZ GATT；本地证据未覆盖 RK3506 SDK 内核驱动/BSP。' }
  ],
  modules: [
    {
      module: '红外',
      business: '稳定的在仓/离仓事实进入状态机，参与离仓告警、恢复及 NFC 轮询策略。',
      low_level: 'VL53L0X 用户态 I2C，型号检查、VHV/相位校准、连续测距；在仓与离仓采用不同距离阈值和连续计数，降低临界抖动。',
      sources: ['src/managers/ir/IRManager.cpp:287', 'src/managers/ir/IRManager.cpp:353', 'src/app/AppContext.cpp:562'],
      boundary: 'IRManager::Sleep 暂停软件轮询、清理状态，未调用停止连续测距；不能据此宣称传感器已断电。'
    },
    {
      module: 'NFC',
      business: 'UID 请求后端切换角色；403/404/网络失败分别反馈归属错误、空卡及网络错误，成功后发布角色切换事件。',
      low_level: 'HR01 UART 事务清理旧 RX、整体超时与收包静默窗口；帧扫描、地址/功能码/CRC 校验，卡片 UID 去重及离卡复位。',
      sources: ['src/managers/nfc/NfcManager.cpp:245', 'src/managers/nfc/NfcProtocol.h', 'src/app/AppContext.cpp:362'],
      boundary: 'ResumePolling 只明确恢复软件轮询；低功耗入口发送协议命令。本地尚无 NFC 硬件唤醒/断电链路的完整验证。'
    },
    {
      module: '相机',
      business: '手动拍照产生成片并供 App 拉取；陪伴模式周期采样，通过质量筛选及低/高分辨率分阶段上传与后端交互。',
      low_level: 'ffmpeg V4L2 MJPEG 采集，SOI/EOI 跨块解析、有限帧缓存；可配置连拍、缩小灰度图相位相关平移估计、仿射对齐和差异权重融合，失败回退单帧。',
      sources: ['src/managers/camera/MjpegCaptureService.cpp', 'src/managers/camera/JpegFrameParser.cpp', 'src/managers/camera/MultiFrameMerge.cpp', 'src/managers/camera/CameraManagerWorkflow.cpp:323'],
      boundary: '连拍是配置路径；帧时间戳是主机接收/组帧时刻，非传感器精确曝光时间；无板端图像质量、延迟或吞吐测量。'
    },
    {
      module: '扬声器',
      business: '角色切换成功/失败、快门、陪伴模式切换及电量等提示音，与状态/灯效/BLE 通知对应。',
      low_level: 'mpg123 对接 ALSA；优先级及同级 FIFO 队列串行播放，子进程超时/取消；amixer 设置音量，alsactl 持久化并发布音量变化事件。',
      sources: ['src/managers/audio/AudioManager.cpp', 'src/app/AppContext.cpp:469', 'src/app/AppContext.cpp:596', 'src/app/AppContext.cpp:636'],
      boundary: '优先级决定下一条播放顺序，未实现高优先级抢占当前播放；未发现队列容量上限。'
    }
  ],
  workflows: [
    {
      name: '取出玩偶并换角色',
      chain: ['红外稳定离仓事件', 'Working 中进入离仓异常并恢复 NFC 轮询', 'NFC 去重后的 UID 事件', '后端切换角色请求及返回码判断', '成功角色事件恢复默认拍照/陪伴能力', '提示音与灯效反馈', '红外确认放回解除异常并发送 NFC 低功耗命令'],
      nuance: '等待刷卡标志、离仓异常标志和主状态不同；当前源码放回即可解除离仓异常，不要求再次在线验证身份。等待刷卡阶段放回且无角色时发送 NOChar。'
    },
    {
      name: '手动拍照',
      chain: ['Key1 短按事件', 'FSM 生成拍照命令', '相机异步任务及可配置 AF/连拍', '帧已获取后快门事件先回流', '存在 CHAR_ID 时播放快门音；非陪伴模式触发灯效', '多帧合成/裁剪及单帧回退', '成片完成事件通知 BLE 并暂存成片', '网络上传独立完成/失败，失败缓存后补传'],
      nuance: '快门事件在采集之后、图像合成之前；成片完成不等于上传成功。'
    },
    {
      name: '陪伴周期采样',
      chain: ['伴随模式开启定时任务', '采集图像并获取时间对齐的 IMU 元数据', '中心方形同视野低/高分辨率 JPEG', '模糊/曝光质量过滤', '先上传低分辨率图', '后端 need_hd 与 upload_id 决定高分辨率补充'],
      nuance: '主应用中的相机 IMU 对齐/旋转元数据，与独立 IMU 动作分类器是两条不同链路，不能据此宣称 ncnn 模型已集成主应用。'
    },
    {
      name: '分阶段睡眠与唤醒',
      chain: ['离仓告警计时结束进入等待刷卡', '等待刷卡超时进入睡眠', '相机/GPS/IMU 等服务收到睡眠或停用命令，BLE 保持', '按键事件唤醒并恢复业务模块'],
      nuance: '陪伴模式取消无按键睡眠计时；NFC 刷卡不是 Sleeping 状态的唤醒源；软件暂停和硬件断电必须分别验证。'
    }
  ],
  verification: {
    method: '阅读当前源码、对照已有测试意图；测试未执行。',
    supporting_tests: ['tests/app_context_tests.cpp:1440', 'tests/app_context_nfc_backend_tests.cpp', 'tests/camera_tests.cpp', 'tests/audio_tests.cpp'],
    gaps: ['本人实际修改模块与提交/调试记录', '真实外设与后端联调', 'NFC 低功耗退出硬件行为', '真实拍照时延/功耗/图像质量', '动作模型板端指标与主应用集成']
  }
};
