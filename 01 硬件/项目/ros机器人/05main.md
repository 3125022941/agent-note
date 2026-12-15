> 在本章，会详细从 main 函数开始，介绍并讲解各个任务及创新点，通过逐层深入的方式，来层层分析所调用的函数所起到的作用，希望大家能够以此来形成系统性思维！

# 1. main 函数及系统初始化设置

## 1.1 main 函数整体代码预览

```c
/*----------------------------------------------------------------------------*/
/* 主函数：系统初始化与任务调度启动 */
int main(void)
{
    /* 硬件初始化（时钟、外设、中断等） */
    systemInit();

    /* 电源状态检测与恢复 */
    if (PWR_GetFlagStatus(PWR_FLAG_SB) != RESET)
    {
        // 从待机模式唤醒后的处理
        PWR_ClearFlag(PWR_FLAG_SB);  // 清除待机标志位
        // 可在此添加状态恢复代码（如外设重初始化）
    }

    /* 创建启动任务 */
    xTaskCreate((TaskFunction_t)start_task,         // 任务函数指针
                (const char *)"start_task",         // 任务名称（调试用）
                (uint16_t)START_STK_SIZE,           // 堆栈深度（256*4=1024 字节）
                (void *)NULL,                       // 任务参数（无）
                (UBaseType_t)START_TASK_PRIO,       // 任务优先级
                (TaskHandle_t *)&StartTask_Handler  // 任务句柄存储地址
    );

    /* 启动 FreeRTOS 任务调度器 */
    vTaskStartScheduler();  // 永不返回，除非发生异常

    /* 理论上不会执行到这里 */
    while (1);
}
```

该 `main()` 函数是基于 FreeRTOS 的嵌入式系统主入口，主要完成系统初始化、低功耗恢复处理、创建启动任务，最终启动 RTOS 调度器进入任务调度阶段。

## 1.2 代码分段解析

### 1.2.1 主函数

这段 `main()` 函数代码是一个嵌入式系统中典型的启动入口，采用了 FreeRTOS 实时操作系统。

**函数原型：**

```c
/* 主函数：系统初始化与任务调度启动 */
int main(void)
{
    ......
}
```

这是所有 C 程序的主入口。在嵌入式系统中，它承担着“初始化系统硬件”与“启动任务调度器”的职责。整个主函数的执行是一次性的，系统后续行为由 FreeRTOS 任务管理。

### 1.2.2 硬件初始化部分——主要核心+创新点 3:支持单扇区空间内循环存储少量参数与结果，减少扇区擦除次数。

```c
/**
 * @brief 初始化系统硬件和软件模块
 * @note 执行流程：
 * 1. 中断优先级分组设置
 * 2. 延时函数初始化
 * 3. 配置 RTC
 * 4. 初始化 LED、蜂鸣器、按键、ADC、CAN 通信、LCD、MPU6050、编码器
 * 5. 初始化电机 PWM 控制
 */
void systemInit(void)
{
    /*----- 中断优先级分组设置 -----*/
    // 设置中断优先级分组为 4，确保中断优先级的精细控制
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_4);

    /*----- 延时函数初始化 -----*/
    // 初始化延时函数，参数 168 对应系统时钟频率（假设 168MHz）
    delay_init(168);

    /*----- RTC 配置 -----*/
    // 配置实时时钟
    RTC_Config();

    /*----- LED 初始化 -----*/
    // 初始化与 LED 灯连接的硬件接口
    LED_Init();

    /*----- 蜂鸣器初始化 -----*/
    // 初始化与蜂鸣器连接的硬件接口
    Buzzer_Init();

    /*----- 用户按键初始化 -----*/
    // 初始化与用户按键连接的硬件接口
    KEY_Init();

    /*----- 串口初始化 -----*/
    // 初始化串口 3，通信波特率 115200，用于与 ROS 端通信
    uart3_init(115200);
    USART_DMA_Config();  // 使用 DMA 进行串口通信

    /*----- ADC 初始化 -----*/
    // 初始化 ADC 引脚，用于读取电池电压与电位器档位
    Adc_Init();
    Adc_POWER_Init();

    /*----- CAN 通信接口初始化 -----*/
    // 初始化 CAN 通信接口
    CAN_Mode_Init(1, 7, 6, 3, 0);

    /*----- LCD 初始化 -----*/
    // 初始化 LCD 屏幕
    ILI9806G_Init();

    /*----- 机器人型号选择 -----*/
    // 根据电位器的档位判断需要适配的是哪一种型号的机器人，然后进行对应的参数初始化
    Robot_Select();

    /*----- 编码器初始化 -----*/
    // 初始化编码器 A，用于读取电机 A 的实时速度
    Encoder_Init_TIM2();

    // 初始化编码器 B，用于读取电机 B 的实时速度
    Encoder_Init_TIM3();

    // 初始化编码器 C，用于读取电机 C 的实时速度
    Encoder_Init_TIM4();

    // 初始化编码器 D，用于读取电机 D 的实时速度
    Encoder_Init_TIM5();

    /*----- 读取 Flash 中的舵机校准数据 -----*/
    // 读取 Flash 中存储的舵机上电微调位置
    Flash_Read();

    /*----- 舵机接口初始化 -----*/
    // 初始化舵机接口，使用 TIM8 高级定时器，时钟频率为 100Hz
    TIM8_SERVO_Init(9999, 168 - 1);

    /*----- 电机 PWM 初始化 -----*/
    // 初始化电机速度控制，使用 PWM 频率为 10kHz
    // 电机 A PWM 初始化
    TIM10_PWM_Init(16799, 0);
    TIM11_PWM_Init(16799, 0);
    // 电机 B PWM 初始化
    TIM9_PWM_Init(16799, 0);

    // 电机 C 和 D PWM 初始化
    TIM1_PWM_Init(16799, 0);

    /*----- IIC 初始化 -----*/
    // 初始化 IIC 总线，用于 MPU6050 通信
    I2C_GPIOInit();

    //初始化资源映射系统
    vInitializeResourceMapping();

    /*----- MPU6050 初始化 -----*/
    // 初始化 MPU6050，用于读取车辆的三轴姿态、三轴角速度和三轴加速度信息
    MPU6050_initialize();
}
```

此函数的主要任务是完成系统硬件外设、通信接口、传感器、控制组件等模块的初始化，为主任务和后续调度打下基础。初始化步骤具备清晰的层次性，从基础控制到高层应用。

- 作用：调用自定义的系统初始化函数 `systemInit()`，通常包含以下内容：
    - 系统时钟配置（例如使能 HSE、PLL 等）
    - GPIO、UART、SPI、I2C、CAN 等外设初始化
    - 中断优先级设置与使能
- 目的：为后续任务调度与外设操作打好基础。

#### 1.2.2.1 中断优先级配置

```c
/*----- 中断优先级分组设置 -----*/
// 设置中断优先级分组为 4，确保中断优先级的精细控制
NVIC_PriorityGroupConfig(NVIC_PriorityGroup_4);
```

```c
/**
  * @brief [函数功能] 配置中断优先级分组方式（设置抢占优先级和响应优先级的位数分配）
  * @param NVIC_PriorityGroup: 指定优先级分组方式
  * @details 该函数通过配置 SCB->AIRCR 寄存器的 PRIGROUP[10:8]位域，决定：
  *           - 中断发生时抢占优先级和子优先级的位数分配方案
  *           - 影响中断嵌套能力和优先级解析方式
  *
  *          参数可选值及对应配置：
  *          +----------------------+---------------------+-------------------+
  *          | 参数值              | 抢占优先级位数     | 子优先级位数     |
  *          +----------------------+---------------------+-------------------+
  *          | NVIC_PriorityGroup_0 | 0 位（无抢占）      | 4 位（16 级）      |
  *          | NVIC_PriorityGroup_1 | 1 位（2 级）         | 3 位（8 级）       |
  *          | NVIC_PriorityGroup_2 | 2 位（4 级）         | 2 位（4 级）       |
  *          | NVIC_PriorityGroup_3 | 3 位（8 级）         | 1 位（2 级）       |
  *          | NVIC_PriorityGroup_4 | 4 位（16 级）        | 0 位（无子优先级） |
  *          +----------------------+---------------------+-------------------+
  *
  * @note 重要说明：
  *       1. 当选择 NVIC_PriorityGroup_0 时，系统将禁用抢占优先级，仅通过子优先级管理中断
  *       2. 该配置影响整个系统的中断优先级处理策略，通常应在系统初始化阶段设置
  *       3. 修改分组方式会改变现有中断优先级的解析方式，建议初始化后不要随意更改
  *       4. AIRCR 寄存器写入需要配合 VECTKEY 验证密钥（通过AIRCR_VECTKEY_MASK 实现）
  *
  * @retval 无返回值
  */
void NVIC_PriorityGroupConfig(uint32_t NVIC_PriorityGroup)
{
    /* 参数有效性检查：确保输入参数在合法范围内 */
    /* IS_NVIC_PRIORITY_GROUP 宏验证参数是否为预定义的 5 种分组方式之一 */
    assert_param(IS_NVIC_PRIORITY_GROUP(NVIC_PriorityGroup));

    /* 配置系统控制块(SCB)的应用程序中断及复位控制寄存器(AIRCR) */
    /* 操作说明：
     1. AIRCR_VECTKEY_MASK（0x05FA0000）提供写入密钥，确保安全写入操作
     2. 使用位或操作将密钥与优先级分组参数组合
     3. 写入后：
        - PRIGROUP[10:8]位域被设置为指定分组方式
        - 同时会复位系统（当包含 SYSRESETREQ 位时），此处仅修改优先级设置
  */
    SCB->AIRCR = AIRCR_VECTKEY_MASK | NVIC_PriorityGroup;
}
```

##### 第一层：主函数调用（表面功能）

```c
NVIC_PriorityGroupConfig(NVIC_PriorityGroup_4);
```

这是用户在主系统初始化代码中看到的一句函数调用，其目的非常明确：

> 设置中断优先级分组方式为 Group 4：4 位抢占优先级 + 0 位子优先级。

**结果：**

- 支持最多 16 级抢占优先级；
- 不考虑响应顺序（无子优先级），完全以“能否打断”为标准决定优先级。

##### 第二层：函数功能逻辑（整体作用）

```c
void NVIC_PriorityGroupConfig(uint32_t NVIC_PriorityGroup);
```

这是该函数的声明和功能说明，核心意义在于：

> 将用户传入的优先级分组值，写入系统控制块 SCB->AIRCR 的 PRIGROUP 字段，以影响所有中断的优先级计算方式。

**✳ 主要实现功能：**

- 验证输入是否有效（防止误操作）
- 设置 PRIGROUP 位，划分抢占 vs 子优先级位宽
- 保证通过写入授权密钥（VECTKEY）确保写操作安全

##### 第三层：SCB->AIRCR 寄存器操作（关键机制）

关键寄存器：SCB->AIRCR（Application Interrupt and Reset Control Register）

```c
SCB->AIRCR = AIRCR_VECTKEY_MASK | NVIC_PriorityGroup;
```

**✅ 寄存器作用：**

- 控制中断分组配置（PRIGROUP 位）
- 系统复位（SYSRESETREQ）
- 保证写入安全性（VECTKEY）

**位字段解读：**

| 位段 | 功能说明 |
| --- | --- |
| [31:16] | VECTKEY：写入授权密钥（必须为 0x5FA） |
| [10:8] | PRIGROUP：设置抢占优先级与子优先级的位宽划分 |
| 其它位 | 可能与复位、异常控制等相关，此处未使用 |

##### 第四层：分组模式的深度解析（中断行为影响）

| 分组宏定义 | 抢占优先级位数 | 子优先级位数 | 用途场景 |
| --- | --- | --- | --- |
| NVIC_PriorityGroup_0 | 0 | 4 | 无嵌套，仅控制中断响应顺序 |
| NVIC_PriorityGroup_4 | 4 | 0 | 高嵌套需求系统，任务实时性强，纯抢占控制 |

设置为 `PriorityGroup_4`，效果是：

**系统中所有中断都通过抢占优先级（4 位）来排序**

**相同抢占级别下，无法再细分处理顺序（没有子优先级）**

**嵌套控制更强，可让高优中断立即打断低优**

##### 第五层：为什么需要这个设置？（实际应用意义）

在 STM32 等嵌入式系统中，不同中断（如串口接收、定时器溢出、CAN 收发）往往具有不同重要性。

**✅ 设置抢占优先级的目的：**

- 确保关键任务优先响应（例如：电机过流报警、传感器故障信号）
- 支持高实时性嵌套中断结构，提高系统响应效率

在机器人控制系统中，如舵机控制、电机反馈、姿态修正，都可能需要“打断”其他不那么关键的中断。

#### 1.2.2.2 延时函数初始化

```c
/*----- 延时函数初始化 -----*/
// 初始化延时函数，参数 168 对应系统时钟频率（假设 168MHz）
delay_init(168);
```

```c
// 初始化延迟函数
// SYSTICK 的时钟固定为 AHB 时钟，基础例程里面 SYSTICK 时钟频率为 AHB/8
// 这里为了兼容 FreeRTOS，所以将 SYSTICK 的时钟频率改为 AHB 的频率！
// SYSCLK: 系统时钟频率（MHz）
void delay_init(u8 SYSCLK)
{
    u32 reload;
    SysTick_CLKSourceConfig(SysTick_CLKSource_HCLK);  // 设置 SYSTICK 时钟源为 AHB 时钟
    fac_us = SYSCLK;  // 不论是否使用 OS，fac_us 都需要使用（每微秒的节拍数）
    reload = SYSCLK;  // 每秒钟的计数次数，单位为 M
    reload *= 1000000 / configTICK_RATE_HZ;  // 根据 configTICK_RATE_HZ 设定溢出时间
    // reload 为 24 位寄存器,最大值:16777216,在 168MHz 下,约合 0.0998s 左右
    fac_ms = 1000 / configTICK_RATE_HZ;         // 代表 OS 可以延时的最少单位（每毫秒的节拍数）
    SysTick->CTRL |= SysTick_CTRL_TICKINT_Msk;  // 开启 SYSTICK 中断
    SysTick->LOAD = reload;                     // 每 1/configTICK_RATE_HZ 断一次
    SysTick->CTRL |= SysTick_CTRL_ENABLE_Msk;   // 开启 SYSTICK
}
```

##### 第一层：上层调用与功能目的

```c
delay_init(168); // 传入系统时钟频率（单位 MHz）
```

**功能目标：**

初始化基于 SysTick 定时器的延时机制，为系统提供：

- 微秒级延时函数 `delay_us()`
- 毫秒级延时函数 `delay_ms()`
- 与 FreeRTOS 调度器兼容的延时机制

> 168 表示当前 STM32 的系统主频为 168MHz（如 STM32F407）。

##### 第二层：延时机制的实现原理

**⏱ 使用的硬件资源：SysTick 系统定时器**

| 资源 | 描述 |
| --- | --- |
| SysTick | Cortex-M 系统内置定时器，24位倒计数器 |
| 时钟源 | AHB 或 AHB/8，默认是 AHB/8 |
| 中断功能 | 支持定时中断，可与 RTOS 系统节拍协同使用 |
| reload值 | 控制倒计数周期（最大值为 16777215） |

##### 第三层：函数实现详解

**设置时钟源**

```c
SysTick_CLKSourceConfig(SysTick_CLKSource_HCLK);
```

- 将 SysTick 时钟源改为 AHB（即系统时钟 SYSCLK）
- 保证计时精度与 `delay_us()` 的微秒级延时同步
- 默认是 AHB/8，为了与 FreeRTOS 兼容需要手动改成 AHB

**延时基准计算**

```c
fac_us = SYSCLK; // 每微秒的计数单位数，例如 168MHz → 每微秒 168 个 tick
fac_ms = 1000 / configTICK_RATE_HZ;
```

- `fac_us`：为微秒延时函数计算延时时钟周期数
- `fac_ms`：为配合 RTOS 的 `delay_ms()` 提供节拍转换基础

**设定 SysTick 定时中断周期**

```c
reload = SYSCLK * (1_000_000 / configTICK_RATE_HZ);
SysTick->LOAD = reload;
```

- 计算出 1 个 RTOS tick（即一个系统调度周期）所需的倒计数周期
- 设定 SysTick 的重装载寄存器，使其每 1/`configTICK_RATE_HZ` 秒触发一次中断

> 通常 RTOS 的 `configTICK_RATE_HZ` = 1000，即每 1ms 触发一次中断

**启动 SysTick 定时器与中断**

```c
SysTick->CTRL |= SysTick_CTRL_TICKINT_Msk; // 启用中断
SysTick->CTRL |= SysTick_CTRL_ENABLE_Msk;    // 启用计数器
```

这使得 `SysTick_Handler()` 会在设定的节拍频率下被调用，从而实现：

- 系统时间基准
- 与 RTOS 节拍调度同步（尤其用于 `vTaskDelay()` 等函数）

##### 第四层：延时函数背后的配套机制

**常见延时函数依赖这些基准：**

```c
// 延时 nus
// nus: 要延时的 us 数
// nus: 0~204522252 (最大值即 2^32/fac_us@fac_us=168)
void delay_us(u32 nus)
{
    u32 ticks;
    u32 told, tnow, tcnt = 0;
    u32 reload = SysTick->LOAD;  // LOAD 的值
    ticks = nus * fac_us;        // 需要的节拍数
    told = SysTick->VAL;         // 刚进入时的计数器值
    while (1)
    {
        tnow = SysTick->VAL;  // 当前计数器值
        if (tnow != told)
        {
            if (tnow < told)
                tcnt += told - tnow;  // SYSTICK 是一个递减的计数器
            else
                tcnt += reload - tnow + told;
            told = tnow;
            if (tcnt >= ticks)
                break;  // 时间超过或等于要延迟的时间,则退出.
        }
    };
}

// 延时 nms
// nms: 要延时的 ms 数
// nms: 0~65535
void delay_ms(u32 nms)
{
    if (xTaskGetSchedulerState() != taskSCHEDULER_NOT_STARTED)  // 系统已经运行
    {
        if (nms >= fac_ms)  // 延时的时间大于 OS 的最少时间周期
        {
            vTaskDelay(nms / fac_ms);  // FreeRTOS 延时
        }
        nms %= fac_ms;  // OS 已经无法提供这么小的延时了,采用普通方式延时
    }
    delay_us((u32)(nms * 1000));  // 普通方式延时
}
```

> 兼容裸机与 RTOS 运行环境。

##### 第五层：系统意义

**✅ 功能总结：**

| 目标 | 说明 |
| --- | --- |
| 精确定时 | 提供微秒 / 毫秒级延时精度 |
| 兼容 FreeRTOS | 将 SysTick 时钟源设为 AHB，避免与 RTOS Tick 配置冲突 |
| 支持中断调度 | 每 1/configTICK_RATE_HZ 秒触发一次系统时钟中断 |
| 为全局时间管理打基础 | 支持延时函数、任务调度延时、超时计时等系统级模块 |

#### 1.2.2.3 时间管理与 RTC 配置

```c
/*----- RTC 配置 -----*/
// 配置实时时钟
RTC_Config();
```

```c
/**
 * 函数功能：RTC 时钟初始化（仅在系统启动时执行一次）
 * 关键点：
 * - 使用外部低速晶振(LSE 32.768kHz)
 * - 配置为 24 小时制
 * - 异步分频 127，同步分频 255 → 1Hz 时基
 */
void RTC_Config(void)
{
    // 1. 启用 PWR 和备份域访问
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_PWR, ENABLE);  // 开启电源控制时钟
    PWR_BackupAccessCmd(ENABLE);                         // 允许访问备份域寄存器

    // 2. 初始化 LSE 晶振（需硬件连接 32.768kHz 晶体）
    RCC_LSEConfig(RCC_LSE_ON);  // 开启 LSE 时钟
    while (!RCC_GetFlagStatus(RCC_FLAG_LSERDY))
        ;  // 等待 LSE 稳定

    // 3. 配置 RTC 时钟源
    RCC_RTCCLKConfig(RCC_RTCCLKSource_LSE);  // 选择 LSE 作为 RTC 时钟源
    RCC_RTCCLKCmd(ENABLE);                   // 使能 RTC 时钟
    RTC_WaitForSynchro();                    // 等待 RTC 寄存器同步

    // 4. RTC 基本参数配置
    RTC_InitTypeDef rtcInit;
    rtcInit.RTC_HourFormat = RTC_HourFormat_24;  // 24 小时制
    rtcInit.RTC_AsynchPrediv = 127;              // 异步预分频系数（LSE/(127+1)=256Hz）
    rtcInit.RTC_SynchPrediv = 255;               // 同步预分频系数（256/(255+1)=1Hz）
    RTC_Init(&rtcInit);                          // 应用配置
}

/**
  * @brief 使能或禁用 APB1 总线上的外设时钟
  * @note - 复位后外设时钟默认关闭，访问外设寄存器前必须启用对应时钟
  *         - APB1 为低速总线（最高 42MHz），连接定时器、窗口看门狗、USART2-5、SPI2/3、I2C1-3 等外设
  *         - 该函数通过修改 RCC_APB1ENR 寄存器的对应位实现时钟控制
  *
  * @param RCC_APB1Periph: 需要控制的 APB1 外设选择
  *          - 使用位掩码组合方式选择多个外设（最多同时支持 31 个外设）：
  *            @arg RCC_APB1Periph_TIM2: 定时器 2 时钟
  *            @arg RCC_APB1Periph_TIM3: 定时器 3 时钟
  *            @arg RCC_APB1Periph_TIM4: 定时器 4 时钟
  *            （此处保持原有参数说明完整列表）
  *            @arg RCC_APB1Periph_UART8: UART8 时钟
  *
  * @param NewState: 时钟状态控制
  *          - ENABLE: 开启指定外设时钟（设置寄存器对应位为 1）
  *          - DISABLE: 关闭指定外设时钟（清零寄存器对应位）
  *
  * @retval None
  * @warning 修改时钟设置需谨慎，不当操作可能导致外设工作异常
  * @example
  * // 同时启用 TIM2 和 USART2 时钟
  * RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM2 | RCC_APB1Periph_USART2, ENABLE);
  */
void RCC_APB1PeriphClockCmd(uint32_t RCC_APB1Periph, FunctionalState NewState)
{
    /* 参数有效性检查 */
    // 验证外设选择参数是否在允许范围内（通过 IS_RCC_APB1_PERIPH 宏实现）
    assert_param(IS_RCC_APB1_PERIPH(RCC_APB1Periph));
    // 验证状态参数必须是 ENABLE/DISABLE（通过 IS_FUNCTIONAL_STATE 宏实现）
    assert_param(IS_FUNCTIONAL_STATE(NewState));

    /* 根据新状态执行寄存器操作 */
    if (NewState != DISABLE)  // 使能分支
    {
        // 使用位或操作设置对应位（不影响其他位）
        // APB1ENR 寄存器地址：0x40023840，每个 bit 对应一个外设时钟使能位
        RCC->APB1ENR |= RCC_APB1Periph;
    }
    else  // 禁用分支
    {
        // 使用位与操作清除对应位（~操作符取反位掩码）
        // 示例：当 RCC_APB1Periph=0x00000001 时，~操作后变为 0xFFFFFFFE
        RCC->APB1ENR &= ~RCC_APB1Periph;
    }
    /* 注：寄存器操作后不需要手动插入延迟，硬件会自动处理时钟切换 */
}

/**
  * @brief 配置外部低速振荡器(LSE)
  * @param RCC_LSE: LSE 工作模式选择，可选：
  *         @arg RCC_LSE_OFF     关闭 LSE
  *         @arg RCC_LSE_ON      启用 LSE 晶体振荡
  *         @arg RCC_LSE_Bypass 启用 LSE 外部时钟旁路
  * @note 操作前提：
  *        - 必须提前使能备份域访问(PWR_BackupAccessCmd(ENABLE))
  *        - 启用后需检测 LSERDY 标志等待时钟稳定
  * @warning 硬件连接要求：
  *          - ON 模式需接 32.768kHz 晶体
  *          - Bypass 模式需外部提供时钟信号
  */
void RCC_LSEConfig(uint8_t RCC_LSE)
{
    /* 验证参数合法性 */
    assert_param(IS_RCC_LSE(RCC_LSE));  // 检查是否为有效模式参数

    /* 复位 LSE 配置位（两步操作确保清除 LSEON 和 LSEBYP）*/
    // 第一步：清除 LSEON 位（BDCR 寄存器 bit0）
    *(__IO uint8_t *)BDCR_ADDRESS = RCC_LSE_OFF;  // 写入 0x00 到 BDCR 低字节

    // 第二步：清除 LSEBYP 位（BDCR 寄存器 bit2）
    *(__IO uint8_t *)BDCR_ADDRESS = RCC_LSE_OFF;  // 再次写入 0x00 确保 bit2 清零

    /* 根据模式参数配置 LSE */
    switch (RCC_LSE)
    {
        case RCC_LSE_ON:  // 启用晶体振荡模式
            /* 设置 LSEON 位（bit0）*/
            *(__IO uint8_t *)BDCR_ADDRESS = RCC_LSE_ON;  // 写入 0x01
            break;

        case RCC_LSE_Bypass:  // 启用外部时钟旁路模式
            /* 同时设置 LSEBYP(bit2)和 LSEON(bit0) */
            *(__IO uint8_t *)BDCR_ADDRESS = RCC_LSE_Bypass | RCC_LSE_ON;  // 写入0x05
            break;

        default:  // RCC_LSE_OFF 情况已在前面处理
            break;
    }
}

/**
  * @brief 启用/禁用 RTC 时钟
  * @param NewState: 控制状态（ENABLE/DISABLE）
  * @note 操作前提：
  *        - 必须已通过 RCC_RTCCLKConfig()配置时钟源
  *        - 使能后 RTC 开始计数
  *        - 禁用将停止 RTC 计时
  */
void RCC_RTCCLKCmd(FunctionalState NewState)
{
    /* 参数合法性验证 */
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 检查 ENABLE/DISABLE 参数有效性

    /* 通过位带操作设置 BDCR 寄存器的 RTCEN 位（bit15）*/
    *(__IO uint32_t *)BDCR_RTCEN_BB = (uint32_t)NewState;  // 位带地址：0x424E005C
}

/**
  * @brief 等待 RTC 时间日期寄存器与 APB 时钟同步
  * @note 使用场景：
  *        - RTC 初始化后
  *        - 日历更新操作后
  *        - 从低功耗模式唤醒后
  * @retval 同步状态：
  *          SUCCESS(同步成功)/ERROR(同步超时)
  * @warning 操作流程：
  *          1. 禁用 RTC 写保护
  *          2. 清除 RSF 同步标志
  *          3. 轮询等待 RSF 置位
  *          4. 恢复写保护
  */
ErrorStatus RTC_WaitForSynchro(void)
{
    __IO uint32_t synchrocounter = 0;  // 同步等待计数器
    ErrorStatus status = ERROR;        // 默认返回错误状态
    uint32_t synchrostatus = 0x00;     // 同步状态暂存

    /* 步骤 1：解除 RTC 寄存器写保护 */
    RTC->WPR = 0xCA;  // 第一阶段解锁密钥
    RTC->WPR = 0x53;  // 第二阶段解锁密钥（必须顺序写入）

    /* 步骤 2：清除寄存器同步标志（RSF bit5） */
    RTC->ISR &= (uint32_t)RTC_RSF_MASK;  // RTC_RSF_MASK = ~RTC_ISR_RSF

    /* 步骤 3：轮询等待同步完成（最大等待 SYNCHRO_TIMEOUT 次） */
    do
    {
        synchrostatus = RTC->ISR & RTC_ISR_RSF;  // 读取 RSF 标志位
        synchrocounter++;                        // 增加超时计数器
    } while ((synchrocounter != SYNCHRO_TIMEOUT) && (synchrostatus == 0x00));
    /* 步骤 4：验证同步结果 */
    if ((RTC->ISR & RTC_ISR_RSF) != RESET)  // 检查 RSF 是否置位
    {
        status = SUCCESS;  // 同步成功
    }
    else
    {
        status = ERROR;  // 同步超时
    }

    /* 步骤 5：重新启用 RTC 写保护 */
    RTC->WPR = 0xFF;  // 任意非密钥值即可锁定

    return (status);
}

/**
  * @brief RTC 初始化函数
  * @功能根据配置结构体初始化 RTC 核心参数：
  *        - 小时格式（12/24 小时制）
  *        - 异步/同步预分频系数
  * @参数 RTC_InitStruct: 包含配置参数的结构体指针
  * @返回值 ErrorStatus: 操作状态（SUCCESS/ERROR）
  * @注意预分频寄存器(PRER)必须在初始化模式下配置
  */
ErrorStatus RTC_Init(RTC_InitTypeDef *RTC_InitStruct)
{
    ErrorStatus status = ERROR;

    /* 参数合法性检查 */
    assert_param(IS_RTC_HOUR_FORMAT(RTC_InitStruct->RTC_HourFormat));      //12/24 小时格式验证
    assert_param(IS_RTC_ASYNCH_PREDIV(RTC_InitStruct->RTC_AsynchPrediv));  //异步分频值 0-0x7F
    assert_param(IS_RTC_SYNCH_PREDIV(RTC_InitStruct->RTC_SynchPrediv));  // 同步分频值 0-0x7FFF

    /* 解除 RTC 寄存器写保护 */
    RTC->WPR = 0xCA;  // 第一阶段解锁码
    RTC->WPR = 0x53;  // 第二阶段解锁码

    /* 进入初始化模式 */
    if (RTC_EnterInitMode() == ERROR)  // 尝试进入初始化模式
    {
        status = ERROR;  // 模式进入失败直接返回错误
    }
    else
    {
        /* 配置小时格式（CR 寄存器 FMT 位） */
        RTC->CR &= ~RTC_CR_FMT;                     // 清除原有格式设置（位 6）
        RTC->CR |= RTC_InitStruct->RTC_HourFormat;  // 应用新格式（RTC_HourFormat_12/24）

        /* 配置预分频寄存器（PRER） */
        RTC->PRER = (uint32_t)(RTC_InitStruct->RTC_SynchPrediv);          // 同步预分频低16 位
        RTC->PRER |= (uint32_t)(RTC_InitStruct->RTC_AsynchPrediv << 16);  // 异步预分频高 16 位

        /* 退出初始化模式 */
        RTC_ExitInitMode();  // 自动触发硬件同步

        status = SUCCESS;  // 标记操作成功
    }
    /* 重新使能写保护 */
    RTC->WPR = 0xFF;  // 写入任意值激活保护

    return status;
}
```

##### 第一层：顶层调用意图和作用

```c
RTC_Config(); // 配置实时时钟
```

该调用目的是在系统启动时对 RTC（实时时钟）外设进行一次性初始化配置，实现：

- 持续稳定的 1Hz 时间基准（用于时间戳、计时）
- 低功耗唤醒计时支持
- 数据记录的实时性标注（如日志时间）

使用 LSE 低速外部晶振（32.768kHz） 为时钟源，确保长期运行时钟精准且低功耗。

##### 第二层：中层初始化逻辑流程（按步骤分解）

**1. 启用访问权限**

```c
RCC_APB1PeriphClockCmd(RCC_APB1Periph_PWR, ENABLE);
PWR_BackupAccessCmd(ENABLE);
```

- 打开 PWR 模块的 APB1 总线时钟
- 开启对备份域（RTC/电池供电部分） 的写访问权限
- 必须执行这一步，否则后续写 RTC 控制寄存器会失败

**2. 启动并稳定外部低速晶振（LSE）**

```c
RCC_LSEConfig(RCC_LSE_ON);
while (!RCC_GetFlagStatus(RCC_FLAG_LSERDY));
```

- 配置并启动外部 32.768kHz 晶体
- 等待晶振稳定（检测 LSERDY 标志位）

**LSE 是 RTC 的理想时钟源，因其：**

- 独立于系统时钟
- 精度高（32768 = 2¹⁵，适合做秒分频）
- 低功耗，适用于待机唤醒等应用场景

**3. 配置 RTC 使用 LSE 作为时钟源**

```c
RCC_RTCCLKConfig(RCC_RTCCLKSource_LSE);
RCC_RTCCLKCmd(ENABLE);
RTC_WaitForSynchro();
```

- 设置 LSE 为 RTC 的输入时钟
- 启用 RTC 外设时钟
- 等待 RTC 时基寄存器与主时钟同步（必须执行）

**同步等待过程会解锁/上锁写保护机制，确保 RTC 能正确获取稳定时钟源。**

⚙ 4. 设置 RTC 初始化参数（小时制与分频）

```c
rtcInit.RTC_HourFormat = RTC_HourFormat_24;
rtcInit.RTC_AsynchPrediv = 127;
rtcInit.RTC_SynchPrediv = 255;
RTC_Init(&rtcInit);
```

- 设置 24 小时制（也可选 12 小时）
- 设置 RTC 分频器，使其输出时间基准为 1Hz

**分频计算方式：**

```text
LSE = 32768 Hz
异步预分频 = 127 → 32768 / (127 + 1) = 256 Hz
同步预分频 = 255 → 256 / (255 + 1) = 1 Hz
```

**最终效果：RTC 每秒更新一次 → 形成秒级时基**

##### 第三层：底层寄存器机制详解

**`RCC_APB1PeriphClockCmd()`**

作用：控制外设的时钟总线开关，写 RCC->APB1ENR。

**`PWR_BackupAccessCmd()`**

作用：写 PWR->CR 寄存器开启对备份域（RTC 寄存器等）的访问权限。

**`RCC_LSEConfig()`**

作用：配置 LSE 模式并设置 BDCR 寄存器：

- LSEON → 使能外部晶振
- LSEBYP → 切换为外部时钟输入旁路模式（不用晶体）

**`RCC_RTCCLKConfig` / `RCC_RTCCLKCmd`**

**分别用于：**

- 设定时钟源：LSE/LSI/HSE 分频
- 启用 RTC 模块（写 BDCR 寄存器的 RTCEN 位）

**`RTC_WaitForSynchro()`**

目的：等待 RTC 与 APB 总线同步，确保读写 RTC 寄存器稳定有效。

- 清除 RSF 位（同步标志）
- 轮询等待 RSF 被硬件置位
- 同步成功后才能进行初始化或设定日期时间

⏳ `RTC_Init()`

**作用：写入用户设定的：**

- 小时格式（24/12）
- 异步 + 同步预分频值
- 自动进入初始化模式，写完后退出
- 确保时间计数基准频率正确（1Hz）

> ⚠ 初始化模式需要配合 `RTC_EnterInitMode()` 与 `RTC_ExitInitMode()` 配合操作。

##### 应用意义（为什么要这样做？）

| 功能 | 说明 |
| --- | --- |
| 秒级计时 | 为系统任务、事件记录提供准确时间戳 |
| 低功耗唤醒源 | 在待机模式下，RTC 可单独供电运行，并定时唤醒 MCU |
| 时间同步/持久性 | RTC 与备份电池配合，即便主电源断电，也能继续运行，保持时间连续性 |
| 数据记录/触发 | 常用于黑匣子日志、定时器触发、定点任务调度 |

#### 1.2.2.4 LED 初始化

```c
/*----- LED 初始化 -----*/
// 初始化与 LED 灯连接的硬件接口
LED_Init();
```

```c
/************************************************************************ **
函数功能：LED 硬件接口初始化
硬件配置：
- 配置 LED 引脚为高速推挽输出
- 初始状态设置为熄灭（根据硬件设计可能相反）
关键参数：
- LED_PIN：实际连接的 LED 引脚宏定义
- LED_GPIO_CLK：GPIO 所在总线时钟宏定义
注意事项：
1. 需在头文件正确定义 LED_PIN 和 LED_PORT
2. 若 LED 低电平点亮，需将 GPIO_ResetBits 改为 GPIO_SetBits
************************************************************************* */
void LED_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;

    // 使能 GPIO 时钟（根据硬件连接选择 AHB1 总线）
    RCC_AHB1PeriphClockCmd(LED_GPIO_CLK, ENABLE);
    // 配置 LED 引脚参数
    GPIO_InitStructure.GPIO_Pin = LED_PIN;            // 选择 LED 对应引脚
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_OUT;     // 普通输出模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;    // 推挽输出（强驱动能力）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_2MHz;  // 低速模式
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;      // 上拉（确保默认高电平）

    // 应用 GPIO 配置
    GPIO_Init(LED_PORT, &GPIO_InitStructure);  // 初始化 LED 引脚

    // 初始化 LED 状态（根据硬件设计选择置位或复位）
    GPIO_ResetBits(LED_PORT, LED_PIN);  // 假设低电平点亮 LED

    // 初始化闪烁周期计数器
    Led_Count = Led_Init_Count;  // 从宏定义加载初始闪烁间隔
}

/**
  * @brief 启用/禁用 AHB1 总线外设时钟
  * @param RCC_AHB1Periph: 外设时钟选择，支持以下位或组合：
  *         @arg RCC_AHB1Periph_GPIOx (x=A~K)
  *         @arg RCC_AHB1Periph_CRC
  *         @arg RCC_AHB1Periph_DMA1/DMA2
  *         @arg RCC_AHB1Periph_ETH_MAC
  *         @arg RCC_AHB1Periph_OTG_HS
  * @param NewState: 时钟控制状态（ENABLE/DISABLE）
  * @note 操作直接影响 RCC_AHB1ENR 寄存器
  *        使能时钟后需等待至少两个时钟周期才能访问外设寄存器
  */
void RCC_AHB1PeriphClockCmd(uint32_t RCC_AHB1Periph, FunctionalState NewState)
{
    /* 验证外设参数合法性（检查是否有效位组合） */
    assert_param(
        IS_RCC_AHB1_CLOCK_PERIPH(RCC_AHB1Periph));  // 例：0x00100000 为有效 GPIOG 时钟位

    /* 验证状态参数合法性 */
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 必须为ENABLE/DISABLE

    if (NewState != DISABLE)  // 启用外设时钟
    {
        /* 通过位或操作设置对应时钟使能位 */
        RCC->AHB1ENR |= RCC_AHB1Periph;  // 原子操作示例：GPIOA 时钟使能（bit0置 1）
    }
    else  // 禁用外设时钟
    {
        /* 通过位与操作清除对应时钟使能位 */
        RCC->AHB1ENR &= ~RCC_AHB1Periph;  // 原子操作示例：GPIOA 时钟禁用（bit0 清 0）
    }
}

/**
  * @brief GPIO 引脚初始化配置
  * @param GPIOx: 目标 GPIO 端口（GPIOA-GPIOK，具体范围取决于芯片型号）
  * @param GPIO_InitStruct: 初始化参数结构体，包含以下成员：
  *         - GPIO_Pin: 要配置的引脚（GPIO_Pin_0~15 的位或组合）
  *         - GPIO_Mode: 引脚模式（输入/输出/复用/模拟）
  *         - GPIO_Speed: 输出速度（仅输出/复用模式有效）
  *         - GPIO_OType: 输出类型（推挽/开漏）
  *         - GPIO_PuPd: 上下拉配置
  * @note 寄存器操作顺序：
  *        1. 模式寄存器（MODER）
  *        2. 输出速度寄存器（OSPEEDR）
  *        3. 输出类型寄存器（OTYPER）
  *        4. 上下拉寄存器（PUPDR）
  */
void GPIO_Init(GPIO_TypeDef *GPIOx, GPIO_InitTypeDef *GPIO_InitStruct)
{
    uint32_t pinpos = 0x00, pos = 0x00, currentpin = 0x00;

    /* 参数合法性验证 */
    assert_param(IS_GPIO_ALL_PERIPH(GPIOx));                 // 检查是否为有效 GPIO 端口
    assert_param(IS_GPIO_PIN(GPIO_InitStruct->GPIO_Pin));    // 检查引脚参数范围
    assert_param(IS_GPIO_MODE(GPIO_InitStruct->GPIO_Mode));  // 检查模式合法性
    assert_param(IS_GPIO_PUPD(GPIO_InitStruct->GPIO_PuPd));  // 检查上下拉配置

    /* 遍历 16 个可能的引脚位置（Pin0-Pin15） */
    for (pinpos = 0x00; pinpos < 0x10; pinpos++)
    {
        pos = ((uint32_t)0x01) << pinpos;  // 生成当前引脚位掩码（如 pinpos=5 → 0x20）
        currentpin = GPIO_InitStruct->GPIO_Pin & pos;  // 检测当前引脚是否需要配置

        if (currentpin == pos)  // 当前引脚在配置列表中
        {
            /*------------------- 模式配置（MODER 寄存器） -------------------*/
            // MODER 每个引脚占 2 位，清除旧模式（3→输入模式）
            GPIOx->MODER &= ~(GPIO_MODER_MODER0 << (pinpos * 2));
            // 设置新模式（输入/输出/复用/模拟）
            GPIOx->MODER |= (((uint32_t)GPIO_InitStruct->GPIO_Mode) << (pinpos * 2));

            /* 输出/复用模式需要额外配置 */
            if ((GPIO_InitStruct->GPIO_Mode == GPIO_Mode_OUT) ||
                (GPIO_InitStruct->GPIO_Mode == GPIO_Mode_AF))
            {
                /* 验证输出速度参数 */
                assert_param(IS_GPIO_SPEED(GPIO_InitStruct->GPIO_Speed));

                /*------------------- 输出速度配置（OSPEEDR 寄存器） -------------------*/
                // 每个引脚占 2 位，清除旧速度设置
                GPIOx->OSPEEDR &= ~(GPIO_OSPEEDER_OSPEEDR0 << (pinpos * 2));
                // 设置新速度（2/25/50/100MHz）
                GPIOx->OSPEEDR |= ((uint32_t)(GPIO_InitStruct->GPIO_Speed) << (pinpos * 2));

                /* 验证输出类型参数 */
                assert_param(IS_GPIO_OTYPE(GPIO_InitStruct->GPIO_OType));

                /*------------------- 输出类型配置（OTYPER 寄存器） -------------------*/
                // 每个引脚占 1 位，清除旧类型设置
                GPIOx->OTYPER &= ~((GPIO_OTYPER_OT_0) << pinpos);
                // 设置新类型（0=推挽，1=开漏）
                GPIOx->OTYPER |= (uint16_t)((uint16_t)GPIO_InitStruct->GPIO_OType << pinpos);
            }

            /*------------------- 上下拉配置（PUPDR 寄存器） -------------------*/
            // 每个引脚占 2 位，清除旧设置
            GPIOx->PUPDR &= ~(GPIO_PUPDR_PUPDR0 << (pinpos * 2));
            // 设置新配置（无/上拉/下拉）
            GPIOx->PUPDR |= (((uint32_t)GPIO_InitStruct->GPIO_PuPd) << (pinpos * 2));
        }
    }
}

/**
  * @brief 原子操作清除指定 GPIO 引脚电平
  * @param GPIOx: 目标 GPIO 端口，范围根据芯片型号不同：
  *         - F40x/41x/F42x/43x: GPIOA-GPIOK
  *         - F401: GPIOA/B/C/D/H
  * @param GPIO_Pin: 要清除的引脚组合，支持 GPIO_Pin_0 到 GPIO_Pin_15 的位或组合
  * @note 通过 BSRRH 寄存器的高 16 位实现原子操作
  *        每个 bit 对应引脚，写 1 有效（将对应引脚输出设为低电平）
  *        操作不影响其他引脚状态
  */
void GPIO_ResetBits(GPIO_TypeDef *GPIOx, uint16_t GPIO_Pin)
{
    /* 参数合法性验证 */
    assert_param(IS_GPIO_ALL_PERIPH(GPIOx));  // 检查是否为有效的 GPIO 外设指针
    assert_param(IS_GPIO_PIN(GPIO_Pin));      // 检查引脚参数是否合法

    /* 通过 BSRRH 寄存器高位清除引脚电平：
     - 写入 1 到 BSRRH 的 bit[n]会使对应引脚输出低电平
     - 例如 GPIO_Pin_5 对应 BSRRH 的 bit5 */
    GPIOx->BSRRH = GPIO_Pin;  // 原子操作：直接设置对应引脚为低电平
}
```

##### 第一层：顶层调用意图和作用

```c
LED_Init();
```

`LED_Init()` 是系统启动阶段用于初始化 LED 控制引脚的函数，意图如下：

- 配置 LED 对应的 GPIO 引脚为输出模式，使得主控可以通过软件控制 LED 状态（亮/灭）；
- 设置输出类型为推挽输出，输出能力强，适用于 LED 驱动；
- 配置为低速模式，不需要 LED 有太高的响应速度，还能防止高速干扰；
- 设置默认电平状态，确保上电后 LED 处于可控、稳定状态（通常是熄灭）；
- 初始化 LED 控制相关的软变量（如闪烁计数器 `Led_Count`）。

➡ 简而言之，它是软硬件交互控制 LED 状态的准备动作。

##### 第二层：中层初始化逻辑流程（按步骤分解）

```c
void LED_Init(void)
{
    RCC_AHB1PeriphClockCmd(...);  // Step 1: 使能 GPIO 模块时钟
    GPIO_Init(...);               // Step 2: 配置引脚为输出推挽上拉模式
    GPIO_ResetBits(...);          // Step 3: 设置默认引脚电平（熄灭 LED）
    Led_Count = Led_Init_Count;   // Step 4: 初始化 LED 闪烁变量
}
```

| 步骤 | 说明 | 目的 |
| --- | --- | --- |
| ① | 开启 GPIO 所在 AHB1 时钟 | 确保引脚相关寄存器可以访问 |
| ② | 初始化 GPIO 配置结构体并应用 | 设置引脚功能、电气特性 |
| ③ | 设置 LED 初始电平为低电平 | 默认关闭LED，或按硬件逻辑点亮 |
| ④ | 初始化软件层的LED控制变量 | 用于软件定时、闪烁等功能支持 |

##### 第三层：底层寄存器机制详解

**1. `RCC_AHB1PeriphClockCmd()`**

```c
RCC->AHB1ENR |= RCC_AHB1Periph_GPIOx;
```

- 设置 AHB1 外设时钟使能寄存器，使 GPIO 模块工作；
- 若未执行该步，访问 GPIO 寄存器会无效。

**2. `GPIO_Init()`**

```c
GPIOx->MODER |= ...                                                     // 设置为输出模式
                GPIOx->OTYPER |= ...                                    // 设置为推挽
                                 GPIOx->OSPEEDR |= ...                  // 设置为低速
                                                   GPIOx->PUPDR |= ...  // 设置为上拉
```

- 按位配置 GPIO 控制寄存器；
- 每个寄存器控制 16 个引脚中对应功能的不同方面（模式、速率、类型、上下拉）；
- 输出推挽模式能强驱高/灌流低，适合直接控制 LED；
- 上拉确保未驱动状态时引脚电平为高，避免误触发。

**3. `GPIO_ResetBits()`**

```c
GPIOx->BSRRH = GPIO_Pin;
```

- 将目标引脚电平拉低；
- 在低电平点亮 LED 的硬件设计中，该操作将使 LED 点亮；
- 若高电平点亮，则此处应使用 `GPIO_SetBits()`。

**4. 软件控制变量初始化**

```c
Led_Count = Led_Init_Count;
```

- `Led_Init_Count` 是一个宏，表示初始闪烁间隔；
- `Led_Count` 是用于定时控制的计数器，例如用于软件定时器中自减判断；
- 该变量支撑软件任务层控制 LED 闪烁频率或显示节奏。

##### 应用意义（为什么要这样做？）

**✅ 实用功能**

| 项目 | 说明 |
| --- | --- |
| LED显示 | 系统运行状态、报警、故障、调试等可视化反馈 |
| 软件控制接口 | 后续程序中可通过 GPIO_SetBits 或 ResetBits 控制LED |
| 灵活配置支持 | 可根据宏定义快速移植到不同的GPIO引脚或端口 |
| 软硬联动控制 | 闪烁逻辑、时间控制、事件触发统一由 Led_Count 管理 |

**✅ 系统设计意义**

- 确保引脚状态一致性（上电默认熄灭或亮灯）
- 通过标准寄存器配置接口增强代码的可读性与可维护性
- 为系统调试、运行状态显示等提供用户级感知窗口

#### 1.2.2.5 蜂鸣器初始化

```c
/*----- 蜂鸣器初始化 -----*/
// 初始化与蜂鸣器连接的硬件接口
Buzzer_Init();
```

```c
/************************************************************************ **
函数功能：蜂鸣器硬件接口初始化
硬件特性：
- 使用推挽输出模式驱动有源蜂鸣器
- 100MHz 驱动速度确保快速响应
接线说明：
- 蜂鸣器正极接 VCC，负极接三极管由 GPIO 控制高低电平
- 需串联限流电阻（通常 220Ω-1kΩ）
************************************************************************* */
void Buzzer_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    // 使能 GPIO 时钟
    RCC_AHB1PeriphClockCmd(Buzzer_GPIO_CLK, ENABLE);

    // 配置蜂鸣器引脚参数
    GPIO_InitStructure.GPIO_Pin = Buzzer_PIN;         // 蜂鸣器控制引脚
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_OUT;     // 普通输出模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;    // 推挽输出（直接驱动蜂鸣器）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_2MHz;  // 低速驱动
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_DOWN;    // 下拉（默认静音）

    // 应用 GPIO 配置
    GPIO_Init(Buzzer_PORT, &GPIO_InitStructure);  // 初始化蜂鸣器控制引脚
}
```

##### 第一层：顶层调用意图和作用

```c
Buzzer_Init();
```

**调用目的是：**

- 配置蜂鸣器控制引脚为输出功能；
- 采用推挽输出，提供稳定电平驱动；
- 设置低速响应、默认下拉，以满足声音响起时延迟小，安静时不误触发；
- 为后续使用 GPIO 控制蜂鸣器响/停做准备。

➡ 简言之，此函数为 MCU 通过 GPIO 控制蜂鸣器鸣响与静音提供底层硬件初始化支持。

##### 第二层：中层初始化逻辑流程（按步骤分解）

```c
void Buzzer_Init(void)
{
    RCC_AHB1PeriphClockCmd(...);  // Step 1: 使能蜂鸣器控制端口时钟
    GPIO_Init(...);               // Step 2: 配置蜂鸣器 GPIO 参数
}
```

| 步骤 | 操作说明 | 作用 |
| --- | --- | --- |
| ① | 使能 GPIO 时钟 | 保障后续能访问该 GPIO 寄存器 |
| ② | 初始化 GPIO 引脚模式与电气参数 | 将蜂鸣器连接引脚配置为可控输出 |

**配置细节：**

```c
GPIO_InitStructure.GPIO_Mode = GPIO_Mode_OUT;     // 输出功能
GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;    // 推挽输出
GPIO_InitStructure.GPIO_Speed = GPIO_Speed_2MHz;  // 低速驱动
GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_DOWN;    // 下拉（默认静音）
```

➡ 这类配置适用于有源蜂鸣器（只需控制高/低电平即可响/停）。

##### 第三层：底层寄存器机制详解

**1. `RCC_AHB1PeriphClockCmd()`**

```c
RCC->AHB1ENR |= Buzzer_GPIO_CLK;
```

- 修改 AHB1 外设使能寄存器 RCC->AHB1ENR；
- 允许访问 GPIO 外设，如 GPIOB/GPIOG 等；
- 是所有外设初始化的前置条件。

**2. `GPIO_Init()`**

**配置寄存器如下：**

| 寄存器 | 配置内容 | 示例说明 |
| --- | --- | --- |
| MODER | 设置为输出模式 | 00输入 / 01输出 / 10复用 |
| OTYPER | 设置为推挽输出 | 推挽适合直接驱动负载（如蜂鸣器） |
| OSPEEDR | 设置为低速（2MHz） | 不追求高速变化，稳定性更强 |
| PUPDR | 设置为下拉 | 默认拉高避免误触发 |

**实际上，蜂鸣器接法通常为“正极接 GPIO，负极接 GND”，高电平输出蜂鸣器响，低电平静音。**

##### 应用意义（为什么要这样做？）

**✅ 实际功能与效果**

| 功能目标 | 说明 |
| --- | --- |
| 控制蜂鸣器响/停 | 通过 GPIO 输出高/低电平控制有源蜂鸣器发声 |
| 提示音、报警声音支持 | 可用于系统启动提示音、故障报警、状态转换提示、按键反馈等 |
| 快速响应设计 | 高速模式和推挽输出设计确保蜂鸣器切换快，避免电平抖动导致杂音或误响 |

**✅ 电气安全性与控制可靠性**

- 推挽输出提供稳定驱动电流，避免因高阻抗输出状态导致蜂鸣器误响；
- 下拉配置确保默认状态低电平静音；
- 通常建议在电路中串联 220Ω~1kΩ限流电阻，保护 GPIO 免受过流损坏。

#### 1.2.2.6 用户按键初始化

```c
/*----- 用户按键初始化 -----*/
// 初始化与用户按键连接的硬件接口
KEY_Init();
```

```c
/************************************************************************ **
函数功能：按键硬件初始化
硬件配置：
- 使用指定的 KEY_PIN 引脚
- 下拉输入模式（默认低电平）
- 100MHz GPIO 速度（适应快速检测）
注意事项：
1. 需在头文件正确定义：
   - KEY_GPIO_CLK：按键所在 GPIO 组的时钟
   - KEY_PIN：按键对应的引脚编号
   - KEY_PORT：按键所在的 GPIO 端口
2. 按键硬件需接下拉电阻，按下时高电平
************************************************************************* */
void KEY_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;

    // 使能 GPIO 时钟（根据硬件连接选择 AHB1 总线）
    RCC_AHB1PeriphClockCmd(KEY_GPIO_CLK, ENABLE);

    // 配置按键引脚参数
    GPIO_InitStructure.GPIO_Pin = KEY_PIN;              // 选择按键对应引脚
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IN;        // 普通输入模式（非中断）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 高速模式（响应更及时）
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_DOWN;      // 内部下拉（默认低电平）

    // 应用 GPIO 配置
    GPIO_Init(KEY_PORT, &GPIO_InitStructure);  // 初始化按键引脚
}

/************************************************************************ **
【函数名称】Key
【功能概述】用户按键处理及陀螺仪校准
            - 检测双击事件更新陀螺仪零点
            - 保存当前传感器原始数据作为偏差基准
【输入参数】无
【输出参数】无
【关键变量】click_N_Double_MPU6050: 双击检测函数
           Deviation_gyro/accel: 校准基准值存储数组
************************************************************************* */
void Key(void)
{
    u8 tmp;
    // 检测 50ms 时间窗口内的单击/双击（返回 1-单击，2-双击）
    tmp = click_N_Double_MPU6050(50);

    // 双击触发校准：保存当前陀螺仪和加速度计原始值作为基准
    if (tmp == 2)
    {
        memcpy(Deviation_gyro, Original_gyro, sizeof(gyro));     // 复制三轴陀螺仪数据
        memcpy(Deviation_accel, Original_accel, sizeof(accel));  // 复制三轴加速度计数据
    }
}
```

##### 第一层：顶层调用意图和作用

```c
KEY_Init(); // 初始化与用户按键连接的 GPIO
```

**该调用的目的是：**

- 设置与用户按键相连的 GPIO 引脚为输入模式；
- 开启下拉输入配置，默认电平为低，按下时被拉高；
- 准备好通过软件（轮询或中断）读取按键的状态；
- 为 `Key()` 函数中的双击检测与陀螺仪零点校准逻辑提供底层支持。

➡ 核心目标是建立一个用户交互输入的物理入口，例如通过单击、双击触发设备行为。

##### 第二层：中层初始化逻辑流程（按步骤分解）

```c
void KEY_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;

    // 使能 GPIO 时钟（根据硬件连接选择 AHB1 总线）
    RCC_AHB1PeriphClockCmd(KEY_GPIO_CLK, ENABLE);

    // 配置按键引脚参数
    GPIO_InitStructure.GPIO_Pin = KEY_PIN;              // 选择按键对应引脚
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IN;        // 普通输入模式（非中断）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 高速模式（响应更及时）
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_DOWN;      // 内部下拉（默认低电平）

    // 应用 GPIO 配置
    GPIO_Init(KEY_PORT, &GPIO_InitStructure);  // 初始化按键引脚
}
```

| 步骤 | 内容 | 意义 |
| --- | --- | --- |
| ① | 启用 GPIO 时钟 | 保证 GPIO 寄存器访问有效 |
| ② | 设置引脚为输入模式 | 能够读取电平状态，获取按键按下或释放 |
| ③ | 启用下拉电阻 | 保证未按下时引脚电平为低，避免悬空抖动 |
| ④ | 设置高速模式 | 准备适配快速触发动作，如双击识别 |

##### 第三层：底层寄存器机制详解

**1. `RCC_AHB1ENR`**

```c
RCC->AHB1ENR |= KEY_GPIO_CLK;
```

- 设置 AHB1 外设时钟使能寄存器的相应位；
- 允许访问 KEY 所在的 GPIOx（如 GPIOG）寄存器。

**2. `GPIO_Init(...)` 配置了四个关键寄存器**

| 寄存器 | 设置项 | 配置值 | 含义 |
| --- | --- | --- | --- |
| MODER | 模式 | 0 | 设置为输入模式 |
| PUPDR | 上下拉 | 1 | 启用内部上拉，未按时为高 |
| OSPEEDR | I/O速度 | 100MHz | 支持高频触发，响应快，适配双击检测 |
| OTYPER | 输出类型（未配置） | N/A | 输入模式下无意义，未涉及 |

##### 应用意义（为什么要这样做？）

**✅ 1. 物理触发输入通道建立**

通过 `KEY_Init()`，MCU 能感知用户按下物理按键的动作。这在设备需要用户交互控制时是基本前提，例如：

- 复位、配对按钮；
- 控制某一功能（如静音/模式切换）；
- 对传感器或系统行为触发校准等事件。

**✅ 2. 软件层事件管理的基础**

```c
tmp = click_N_Double_MPU6050(50); // 在 50ms 内判断点击状态
```

- `click_N_Double_MPU6050()` 根据按键电平变化及时间间隔判断：
    - 1 = 单击
    - 2 = 双击

> 基于这个输入，系统可进入不同的功能模式。

**✅ 3. MPU6050 传感器漂移校准入口**

```c
if (tmp == 2)
{
    memcpy(Deviation_gyro, Original_gyro, sizeof(gyro));
    memcpy(Deviation_accel, Original_accel, sizeof(accel));
}
```

- 用户双击按键后，将当前的陀螺仪与加速度计原始值作为零偏基准；
- 实现传感器初始化自校准，提高数据的准确性；

#### 1.2.2.7 串口初始化

```c
/*----- 串口初始化 -----*/
// 初始化串口 3，通信波特率 115200，用于与 ROS 端通信
uart3_init(115200);
```

```c
/************************************************************************ **
函数功能：USART3 初始化配置
入口参数：bound - 波特率（如 115200）
返回值：无
说明：配置 USART3 的 GPIO 和通信参数，未启用中断
************************************************************************* */
void uart3_init(u32 bound)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    USART_InitTypeDef USART_InitStructure;

    /* 时钟使能（通过预定义宏选择具体引脚）*/
    RCC_AHB1PeriphClockCmd(DEBUG_USART_RX_GPIO_CLK | DEBUG_USART_TX_GPIO_CLK, ENABLE);
    RCC_APB1PeriphClockCmd(DEBUG_USART_CLK, ENABLE);  // USART3 属于APB1 外设

    /* GPIO 复用配置*/
    GPIO_PinAFConfig(DEBUG_USART_RX_GPIO_PORT, DEBUG_USART_RX_SOURCE, DEBUG_USART_RX_AF);
    GPIO_PinAFConfig(DEBUG_USART_TX_GPIO_PORT, DEBUG_USART_TX_SOURCE, DEBUG_USART_TX_AF);

    /* TX 引脚配置（推挽输出）*/
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;     // 推挽输出
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;       // 上拉增强信号
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;       // 复用模式
    GPIO_InitStructure.GPIO_Pin = DEBUG_USART_TX_PIN;  // PB10
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;  // 高速模式
    GPIO_Init(DEBUG_USART_TX_GPIO_PORT, &GPIO_InitStructure);

    /* RX 引脚配置（复用输入）*/
    GPIO_InitStructure.GPIO_Pin = DEBUG_USART_RX_PIN;  // 如 PC11
    GPIO_Init(DEBUG_USART_RX_GPIO_PORT, &GPIO_InitStructure);

    /* USART 参数配置（8N1 模式）*/
    USART_InitStructure.USART_BaudRate = bound;                  // 设置波特率
    USART_InitStructure.USART_WordLength = USART_WordLength_8b;  // 8 位数据
    USART_InitStructure.USART_StopBits = USART_StopBits_1;       // 1 停止位
    USART_InitStructure.USART_Parity = USART_Parity_No;          // 无校验
    USART_InitStructure.USART_HardwareFlowControl = USART_HardwareFlowControl_None;  // 无流控
    USART_InitStructure.USART_Mode = USART_Mode_Tx | USART_Mode_Rx;                  // 收发模式
    USART_Init(DEBUG_USART, &USART_InitStructure);  // 应用配置到 USART3

    USART_Cmd(DEBUG_USART, ENABLE);  // 使能 USART3
}

/**
  * @brief 配置 GPIO 引脚复用功能映射
  *
  * 本函数用于设置指定 GPIO 引脚连接到特定的复用功能(AF)控制器。
  * 通过操作 GPIO 的 AFR（Alternate Function Register）寄存器，
  * 将指定引脚源映射到指定的复用功能编号（0-15）。
  *
  * @param GPIOx         GPIO 端口基地址（GPIOA-GPIOK）
  * @param GPIO_PinSource 引脚编号（GPIO_PinSource0-GPIO_PinSource15）
  * @param GPIO_AF       复用功能编号（GPIO_AF_0-GPIO_AF15）
  * @retval None
  */
void GPIO_PinAFConfig(GPIO_TypeDef *GPIOx, uint16_t GPIO_PinSource, uint8_t GPIO_AF)
{
    /* 定义临时变量用于位操作 */
    uint32_t temp = 0x00;    // 用于存储 AF 配置值的临时变量
    uint32_t temp_2 = 0x00;  // 用于组合新旧寄存器值的临时变量

    /* 参数有效性检查（保留原始注释） */
    /* Check the parameters */
    // 验证 GPIO 外设是否有效
    assert_param(IS_GPIO_ALL_PERIPH(GPIOx));
    // 验证引脚源编号是否在 0-15 范围内
    assert_param(IS_GPIO_PIN_SOURCE(GPIO_PinSource));
    // 验证 AF 编号是否在 0-15 范围内
    assert_param(IS_GPIO_AF(GPIO_AF));

    /* 计算 AF 值在寄存器中的偏移位置 */
    // 将 AF 值左移到对应的 4bit 位置（每个引脚占用 4bit）
    // GPIO_PinSource & 0x07 计算引脚在寄存器中的位置（0-7 对应 AFRL，8-15 对应AFRH）
    temp = ((uint32_t)(GPIO_AF) << ((uint32_t)((uint32_t)GPIO_PinSource & (uint32_t)0x07) * 4));

    /* 清除目标寄存器位的旧值 */
    // 选择 AFRL 或 AFRH 寄存器（GPIO_PinSource >> 3：0-7=0，8-15=1）
    // 生成清除掩码（0xF 左移对应 4bit 的位置）
    GPIOx->AFR[GPIO_PinSource >> 0x03] &=
        ~((uint32_t)0xF << ((uint32_t)((uint32_t)GPIO_PinSource & (uint32_t)0x07) * 4));

    /* 组合新旧寄存器值 */
    // 获取当前寄存器值并与新 AF 值进行或运算
    temp_2 = GPIOx->AFR[GPIO_PinSource >> 0x03] | temp;

    /* 写回配置到目标寄存器 */
    // 将组合后的值写入对应的 AFR 寄存器
    GPIOx->AFR[GPIO_PinSource >> 0x03] = temp_2;
}

/**
  * @brief USART 外设使能控制函数
  *
  * 本函数用于启用或禁用指定的 USART 外设，主要功能：
  * - 通过设置 CR1 寄存器的 UE 位控制外设开关
  * - 启用后外设开始工作
  * - 禁用后外设进入低功耗状态
  *
  * @param USARTx: 指定要操作的 USART/UART 外设
  * @param NewState: 外设新状态（ENABLE/DISABLE）
  * @retval None
  */
void USART_Cmd(USART_TypeDef *USARTx, FunctionalState NewState)
{
    /* 参数有效性检查 */
    assert_param(IS_USART_ALL_PERIPH(USARTx));    // 验证外设选择合法性
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 检查状态参数有效性

    if (NewState != DISABLE)
    {
        /* 通过设置 CR1 寄存器的 UE 位（位 13）来使能外设 */
        USARTx->CR1 |= USART_CR1_UE;  // UE 位置 1，启动 USART
    }
    else
    {
        /* 清除 UE 位来禁用外设 */
        USARTx->CR1 &= (uint16_t)~((uint16_t)USART_CR1_UE);  // UE 位清零，关闭
        USART
    }
}
```

##### 第一层：顶层调用意图和作用

```c
uart3_init(115200);
```

该调用的目的是初始化 USART3 串口外设，用于串口通信（波特率 115200），主要用于：

- 配置 GPIO 引脚为 USART3 的复用功能；
- 配置 USART3 通信参数（8 位数据位、无校验、1 位停止位，简称 8N1）；
- 启用串口收发功能，建立 MCU 与外部设备（如 PC 或 ROS 系统）的通信链路。

➡ 本函数使 MCU 获得标准的串口通信能力，用于数据调试、远程指令接收、ROS 通信接口等。

##### 第二层：中层初始化逻辑流程（按步骤分解）

```c
void uart3_init(u32 bound)
{
    RCC_AHB1PeriphClockCmd(...);     // Step 1: 使能 GPIO 时钟
    RCC_APB1PeriphClockCmd(...);     // Step 2: 使能 USART3 时钟
    GPIO_PinAFConfig(...);           // Step 3: GPIO 复用配置（TX、RX）
    GPIO_Init(...);                  // Step 4: 配置 TX 引脚
    GPIO_Init(...);                  // Step 5: 配置 RX 引脚
    USART_Init(...);                 // Step 6: 设置 USART 参数（波特率等）
    USART_Cmd(DEBUG_USART, ENABLE);  // Step 7: 启用串口外设
}
```

| 步骤 | 说明 | 目的与效果 |
| --- | --- | --- |
| ① | 启用 GPIOA/B/C... 时钟 | 使 GPIO 引脚配置生效（用于 TX/RX） |
| ② | 启用 USART3 所属的 APB1 外设时钟 | 使 USART3 模块激活，允许配置和使用 |
| ③ | GPIO 映射到 USART3（如 PC10 → TX） | 将 GPIO 引脚接入 USART3 模块 |
| ④⑤ | 配置 TX 和 RX 引脚的模式、速度、类型等 | 确保电气特性正确，满足通信稳定性要求 |
| ⑥ | 配置串口参数（波特率、数据位、停止位等） | 建立标准通信协议：8N1 无流控 |
| ⑦ | 启用 USART | 最终激活串口通信功能，等待发送/接收 |

##### 第三层：底层寄存器机制详解

**✅ 1. 时钟控制**

```c
RCC->AHB1ENR |= DEBUG_USART_TX_GPIO_CLK;
RCC->APB1ENR |= DEBUG_USART_CLK; // USART3 = APB1 外设
```

- 分别使能 GPIO 和 USART3 的外设时钟；
- 必须在任何寄存器写操作前执行，否则配置无效。

**✅ 2. GPIO 引脚复用功能配置**

```c
GPIO_PinAFConfig(GPIOC, GPIO_PinSource10, GPIO_AF_USART3); // TX
GPIO_PinAFConfig(GPIOC, GPIO_PinSource11, GPIO_AF_USART3); // RX
```

- 修改 GPIO 的 AFR[0/1] 寄存器内容；
- 每个引脚支持多功能复用，此操作指定其工作为 USART3 TX/RX 功能。

**✅ 3. GPIO 初始化（推挽 + 上拉）**

```c
GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;        // 设置为复用模式
GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;      // 推挽输出
GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;       // 上拉电阻
```

- TX：上拉 + 推挽，输出稳定
- RX：上拉，避免悬空信号导致干扰

**✅ 4. USART 通信参数配置**

```c
USART_InitStructure.USART_BaudRate = bound;  // 波特率，如 115200
USART_InitStructure.USART_WordLength = USART_WordLength_8b;
USART_InitStructure.USART_StopBits = USART_StopBits_1;
USART_InitStructure.USART_Parity = USART_Parity_No;
USART_InitStructure.USART_Mode = USART_Mode_Tx | USART_Mode_Rx;
```

**配置寄存器包括：**

| 寄存器 | 配置字段 | 描述 |
| --- | --- | --- |
| USARTx->BRR | 波特率 | 由系统频率和波特率计算 |
| CR1 | UE, TE, RE 位 | 启用串口 / 收发控制 |
| CR2 | STOP 位 | 设置停止位数量 |
| CR3 | 流控设置（未用） | 默认为无流控 |

**✅ 5. 启动 USART**

```c
USARTx->CR1 |= USART_CR1_UE; // 设置 UE 位，启用串口
```

- 将 USART 启用标志 UE 位置 1；
- 若不设置此位，串口即使配置完毕也不会工作。

##### 应用意义（为什么要这样做？）

**✅ 1. 系统与外设通信的关键桥梁**

USART 是嵌入式系统中最常用的通信方式之一。通过初始化：

- 可与上位机（如 PC 或 ROS 系统）进行数据交互；
- 实现串口调试、日志输出、参数配置、命令控制；
- 是机器人等实时系统中核心的通信通道。

**✅ 2. 支持标准波特率通信（如 115200）**

```c
uart3_init(115200); // 常用调试波特率
```

- 与终端工具、串口助手等默认配置一致；
- 在 ROS 系统中也是 UART 通信的典型配置速率；
- 串口设置为 8 位数据 + 无校验 + 1 位停止（8N1），通用兼容性好。

#### 1.2.2.8 串口 DMA 初始化

```c
USART_DMA_Config(); // 使用 DMA 进行串口通信
```

```c
/************************************************************************ **
函数功能：USART3 DMA 配置（发送&接收）
入口参数：无
返回值：无
说明：配置 DMA1 Stream3 用于发送，DMA1 Stream1 用于循环接收
************************************************************************* */
void USART_DMA_Config(void)
{

    DMA_InitTypeDef DMA_InitStructure;

    /*--------------------- DMA 发送配置 ---------------------*/
    RCC_AHB1PeriphClockCmd(DEBUG_USART_DMA_TX_CLK, ENABLE);  // 使能DMA1 时钟

    DMA_DeInit(DEBUG_USART_DMA_TX_STREAM);  // 复位 DMA1 Stream3
    while (DMA_GetCmdStatus(DEBUG_USART_DMA_TX_STREAM) != DISABLE)
        ;
    // 等待复位完成

    /*usart3 tx 对应 dma1，数据流 3*/
    DMA_InitStructure.DMA_Channel = DEBUG_USART_DMA_TX_CHANNEL;
    /*设置 DMA 源：串口数据寄存器地址*/
    DMA_InitStructure.DMA_PeripheralBaseAddr = DEBUG_USART_DR_BASE;
    /*内存地址(要传输的变量的指针)*/
    DMA_InitStructure.DMA_Memory0BaseAddr = (u32)&Send_Data;
    /*方向：从内存到外设*/
    DMA_InitStructure.DMA_DIR = DMA_DIR_MemoryToPeripheral;
    /*传输大小 DMA_BufferSize=SENDBUFF_SIZE*/
    DMA_InitStructure.DMA_BufferSize = SEND_BUFFER_SIZE;
    /*外设地址不增*/
    DMA_InitStructure.DMA_PeripheralInc = DMA_PeripheralInc_Disable;
    /*内存地址自增*/
    DMA_InitStructure.DMA_MemoryInc = DMA_MemoryInc_Enable;
    /*外设数据单位*/
    DMA_InitStructure.DMA_PeripheralDataSize = DMA_PeripheralDataSize_Byte;
    /*内存数据单位 8bit*/
    DMA_InitStructure.DMA_MemoryDataSize = DMA_MemoryDataSize_Byte;
    /*DMA 模式：一次循环*/
    DMA_InitStructure.DMA_Mode = DMA_Mode_Normal;
    /*DMA 模式：不断循环*/
    // DMA_InitStructure.DMA_Mode = DMA_Mode_Circular;
    /*优先级：中*/
    DMA_InitStructure.DMA_Priority = DMA_Priority_Medium;
    /*禁用 FIFO*/
    DMA_InitStructure.DMA_FIFOMode = DMA_FIFOMode_Disable;
    DMA_InitStructure.DMA_FIFOThreshold = DMA_FIFOThreshold_Full;
    /*存储器突发传输 1 个节拍*/
    DMA_InitStructure.DMA_MemoryBurst = DMA_MemoryBurst_Single;
    /*外设突发传输 1 个节拍*/
    DMA_InitStructure.DMA_PeripheralBurst = DMA_PeripheralBurst_Single;
    /*配置 DMA1 的数据流 3*/
    DMA_Init(DEBUG_USART_DMA_TX_STREAM, &DMA_InitStructure);

    /*使能 DMA*/
    DMA_Cmd(DEBUG_USART_DMA_TX_STREAM, ENABLE);

    /* 等待 DMA 数据流有效*/
    while (DMA_GetCmdStatus(DEBUG_USART_DMA_TX_STREAM) != ENABLE)
    {
    }

    /*--------------------- DMA 接收配置 ---------------------*/
    RCC_AHB1PeriphClockCmd(DEBUG_USART_DMA_RX_CLK, ENABLE);  // 使能DMA1 时钟

    DMA_DeInit(DEBUG_USART_DMA_RX_STREAM);  // 复位 DMA1 Stream1
    while (DMA_GetCmdStatus(DEBUG_USART_DMA_RX_STREAM) != DISABLE)
        ;

    /* 接收流参数配置 */
    DMA_InitStructure.DMA_Channel = DEBUG_USART_DMA_RX_CHANNEL;        // 通道 4
    DMA_InitStructure.DMA_PeripheralBaseAddr = (uint32_t)&USART3->DR;  // 外设地址
    DMA_InitStructure.DMA_Memory0BaseAddr = (uint32_t)&Receive_Data;   // 接收缓冲区
    DMA_InitStructure.DMA_DIR = DMA_DIR_PeripheralToMemory;            // 外设->内存
    DMA_InitStructure.DMA_BufferSize = RX_BUFFER_SIZE;                 // 接收缓冲区长度
    DMA_InitStructure.DMA_Mode = DMA_Mode_Circular;                    // 循环模式
    DMA_InitStructure.DMA_Priority = DMA_Priority_High;                // 高优先级
    DMA_Init(DEBUG_USART_DMA_RX_STREAM, &DMA_InitStructure);           // 应用配置

    DMA_Cmd(DEBUG_USART_DMA_RX_STREAM, ENABLE);  // 使能接收 DMA
    /* 接收中断配置 */
    NVIC_InitTypeDef NVIC_InitStructure;
    NVIC_InitStructure.NVIC_IRQChannel = DEBUG_USART_DMA_RX_STREAM_IRQn;  // DMA1 Stream1 中断
    NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority = 0;             // 最高抢占优先级
    NVIC_InitStructure.NVIC_IRQChannelSubPriority = 0;                    // 最高子优先级
    NVIC_InitStructure.NVIC_IRQChannelCmd = ENABLE;
    NVIC_Init(&NVIC_InitStructure);

    DMA_ITConfig(DEBUG_USART_DMA_RX_STREAM, DMA_IT_TC, ENABLE);  //使能传输完成中断
}

/**
  * @brief DMA 流反初始化函数，用于将指定 DMA 流的寄存器恢复为默认复位值
  * @param DMAy_Streamx: 需要反初始化的 DMA 流，y 可以是 1 或 2 选择 DMA 控制器，
  *         x 可以是 0-7 选择具体的 DMA 流。例如 DMA1_Stream0 表示 DMA1 控制器的 0 号流
  * @retval 无
  * @note 该函数将执行以下操作：
  *         1. 禁用指定 DMA 流
  *         2. 复位流控制寄存器(CR)
  *         3. 复位数据传输数量寄存器(NDTR)
  *         4. 复位外设地址寄存器(PAR)
  *         5. 复位存储器地址寄存器(M0AR/M1AR)
  *         6. 复位 FIFO 控制寄存器(FCR)
  *         7. 清除对应流的中断挂起标志
  *         使用前应确保 DMA 流已停止（通过 DMA_GetCmdStatus 检查）
  */
void DMA_DeInit(DMA_Stream_TypeDef *DMAy_Streamx)
{
    /* 参数合法性检查：验证传入的 DMA 流指针是否有效 */
    assert_param(IS_DMA_ALL_PERIPH(DMAy_Streamx));

    /* 禁用当前 DMA 流：清除 CR 寄存器的 EN 使能位（第 0 位），停止 DMA 传输*/
    DMAy_Streamx->CR &= ~((uint32_t)DMA_SxCR_EN);

    /* 复位控制寄存器：将 CR 寄存器所有位清零，关闭所有配置选项 */
    DMAy_Streamx->CR = 0;

    /* 复位数据传输计数器：将 NDTR 寄存器清零，清除剩余传输数量 */
    DMAy_Streamx->NDTR = 0;

    /* 复位外设地址寄存器：清除 PAR 寄存器存储的外设地址 */
    DMAy_Streamx->PAR = 0;

    /* 复位存储器 0 地址寄存器：清除 M0AR 寄存器存储的存储器地址 0 */
    DMAy_Streamx->M0AR = 0;

    /* 复位存储器 1 地址寄存器：清除 M1AR 寄存器存储的存储器地址 1（用于双缓冲模式） */
    DMAy_Streamx->M1AR = 0;

    /* 配置 FIFO 控制寄存器：
     - 设置 FTH[1:0]为 01b（1/4 FIFO 阈值）
     - 清除 DMDIS 位（使能直接模式）
     - 复位 FEIE 位（禁用 FIFO 错误中断）
     - 默认值 0x21 对应二进制 00100001，即保留默认复位值 */
    DMAy_Streamx->FCR = (uint32_t)0x00000021;

    /* 根据不同的 DMA 流选择对应的中断标志清除寄存器 */
    /* DMA1 的低 8 位流中断清除寄存器(LIFCR)处理 */
    if (DMAy_Streamx == DMA1_Stream0)
    {
        /* 清除 DMA1 流 0 的所有中断标志：TCIF/HTIF/TEIF/DMEIF/FEIF */
        DMA1->LIFCR = DMA_Stream0_IT_MASK;
    }
    else if (DMAy_Streamx == DMA1_Stream1)
    {
        /* 清除 DMA1 流 1 的中断标志 */
        DMA1->LIFCR = DMA_Stream1_IT_MASK;
    }
    else if (DMAy_Streamx == DMA1_Stream2)
    {
        /* 清除 DMA1 流 2 的中断标志 */
        DMA1->LIFCR = DMA_Stream2_IT_MASK;
    }
    else if (DMAy_Streamx == DMA1_Stream3)
    {
        /* 清除 DMA1 流 3 的中断标志 */
        DMA1->LIFCR = DMA_Stream3_IT_MASK;
    }
    /* DMA1 的高 8 位流中断清除寄存器(HIFCR)处理 */
    else if (DMAy_Streamx == DMA1_Stream4)
    {
        /* 清除 DMA1 流 4 的中断标志 */
        DMA1->HIFCR = DMA_Stream4_IT_MASK;
    }
    else if (DMAy_Streamx == DMA1_Stream5)
    {
        /* 清除 DMA1 流 5 的中断标志 */
        DMA1->HIFCR = DMA_Stream5_IT_MASK;
    }
    else if (DMAy_Streamx == DMA1_Stream6)
    {
        /* 清除 DMA1 流 6 的中断标志 */
        DMA1->HIFCR = (uint32_t)DMA_Stream6_IT_MASK;
    }
    else if (DMAy_Streamx == DMA1_Stream7)
    {
        /* 清除 DMA1 流 7 的中断标志 */
        DMA1->HIFCR = DMA_Stream7_IT_MASK;
    }
    /* DMA2 的低 8 位流中断清除寄存器(LIFCR)处理 */
    else if (DMAy_Streamx == DMA2_Stream0)
    {
        /* 清除 DMA2 流 0 的中断标志 */
        DMA2->LIFCR = DMA_Stream0_IT_MASK;
    }
    else if (DMAy_Streamx == DMA2_Stream1)
    {
        /* 清除 DMA2 流 1 的中断标志 */
        DMA2->LIFCR = DMA_Stream1_IT_MASK;
    }
    else if (DMAy_Streamx == DMA2_Stream2)
    {
        /* 清除 DMA2 流 2 的中断标志 */
        DMA2->LIFCR = DMA_Stream2_IT_MASK;
    }
    else if (DMAy_Streamx == DMA2_Stream3)
    {
        /* 清除 DMA2 流 3 的中断标志 */
        DMA2->LIFCR = DMA_Stream3_IT_MASK;
    }
    /* DMA2 的高 8 位流中断清除寄存器(HIFCR)处理 */
    else if (DMAy_Streamx == DMA2_Stream4)
    {
        /* 清除 DMA2 流 4 的中断标志 */
        DMA2->HIFCR = DMA_Stream4_IT_MASK;
    }
    else if (DMAy_Streamx == DMA2_Stream5)
    {
        /* 清除 DMA2 流 5 的中断标志 */
        DMA2->HIFCR = DMA_Stream5_IT_MASK;
    }
    else if (DMAy_Streamx == DMA2_Stream6)
    {
        /* 清除 DMA2 流 6 的中断标志 */
        DMA2->HIFCR = DMA_Stream6_IT_MASK;
    }
    /* 特殊处理 DMA2 流 7 的情况 */
    else
    {
        if (DMAy_Streamx == DMA2_Stream7)
        {
            /* 清除 DMA2 流 7 的中断标志 */
            DMA2->HIFCR = DMA_Stream7_IT_MASK;
        }
    }
}

/**
  * @brief 获取指定 DMA 流的使能状态
  * @param DMAy_Streamx: 需要查询的 DMA 流，y 可以是 1 或 2 选择 DMA 控制器，
  *         x 可以是 0-7 选择具体的 DMA 流
  * @retval FunctionalState 返回状态：
  *         - ENABLE: 流正在运行/数据传输中
  *         - DISABLE: 流已停止且传输完成
  * @note 重要应用场景：
  *         1. 在调用 DMA_Init()初始化后，应检查该状态确认流是否成功激活
  *         2. 在调用 DMA_Cmd(DISABLE)禁用后，需轮询该状态直到返回 DISABLE
  *         3. 当配置参数错误时，流可能无法真正激活（保持 DISABLE 状态）
  *         4. 禁用操作具有延迟效果，需等待当前传输完成才能完全停止
  */
FunctionalState DMA_GetCmdStatus(DMA_Stream_TypeDef *DMAy_Streamx)
{
    FunctionalState state = DISABLE;

    /* 硬件参数有效性验证：确保传入的是合法的 DMA 流指针 */
    assert_param(IS_DMA_ALL_PERIPH(DMAy_Streamx));
    /* 通过位掩码 DMA_SxCR_EN（0x00000001）检测控制寄存器 CR 的使能位状态
     - 当 EN 位=1：DMA 流处于激活状态，可能正在传输数据或保持就绪状态
     - 当 EN 位=0：DMA 流处于非活动状态，且所有传输事务已完全终止 */
    if ((DMAy_Streamx->CR & (uint32_t)DMA_SxCR_EN) != 0)
    {
        /* 检测到使能位有效的情况：
       此时 DMA 控制器可能处于：
       - 正在进行数据传输
       - 处于挂起状态等待传输触发
       - 已完成配置但尚未开始传输 */
        state = ENABLE;
    }
    else
    {
        /* 使能位无效的情况：
       表示 DMA 流已经完全停止，且满足以下条件之一：
       - 从未被启用过
       - 已被成功禁用且最后一包数据传输完成
       - 硬件复位后的初始状态 */
        state = DISABLE;
    }

    /* 返回状态值供上层逻辑判断：
     - 当返回 ENABLE 时，禁止修改流配置寄存器
     - 当返回 DISABLE 时，可以安全进行配置修改或重新初始化 */
    return state;
}

/**
  * @brief DMA 流初始化函数，根据配置结构体参数初始化指定 DMA 流的硬件寄存器
  * @param DMAy_Streamx: 目标 DMA 流，y=1/2 选择 DMA 控制器，x=0-7 选择具体流
  * @param DMA_InitStruct: 初始化配置结构体指针，包含以下关键配置：
  *         - 通道选择/传输方向/缓冲区大小
  *         - 外设&存储器地址增量模式
  *         - 数据宽度/循环模式/优先级
  *         - 突发传输/FIFO 配置
  * @retval 无
  * @note 操作流程：
  *         1. 必须先用 DMA_GetCmdStatus()确认流已禁用
  *         2. 配置顺序：CR->FCR->NDTR->PAR->M0AR
  *         3. M1AR 需在双缓冲模式下单独设置
  *         4. 直接模式与 FIFO 模式互斥（通过 DMA_FIFOMode 配置）
  */
void DMA_Init(DMA_Stream_TypeDef *DMAy_Streamx, DMA_InitTypeDef *DMA_InitStruct)
{
    uint32_t tmpreg = 0;  // 临时寄存器用于位操作

    /* 参数合法性检查：12 项配置参数验证 */
    assert_param(IS_DMA_ALL_PERIPH(DMAy_Streamx));              // DMA 流指针有效性
    assert_param(IS_DMA_CHANNEL(DMA_InitStruct->DMA_Channel));  // 通道号 0-7
    assert_param(IS_DMA_DIRECTION(DMA_InitStruct->DMA_DIR));    // 传输方向：外设<->存储器
    assert_param(IS_DMA_BUFFER_SIZE(DMA_InitStruct->DMA_BufferSize));  // 传输计数器值 0-65535
    assert_param(
        IS_DMA_PERIPHERAL_INC_STATE(DMA_InitStruct - > DMA_PeripheralInc));  // 外设地址递增使能
    assert_param(
        IS_DMA_MEMORY_INC_STATE(DMA_InitStruct - > DMA_MemoryInc));  // 存储器地址递增使能
    assert_param(IS_DMA_PERIPHERAL_DATA_SIZE(
        DMA_InitStruct - > DMA_PeripheralDataSize));  // 外设数据宽度：8/16/32 位
    assert_param(IS_DMA_MEMORY_DATA_SIZE(DMA_InitStruct - >
                                         DMA_MemoryDataSize));    // 存储器数据宽度：8/16/32 位
    assert_param(IS_DMA_MODE(DMA_InitStruct->DMA_Mode));          // 循环模式使能
    assert_param(IS_DMA_PRIORITY(DMA_InitStruct->DMA_Priority));  // 流优先级：低/中/高/最高
    assert_param(IS_DMA_FIFO_MODE_STATE(DMA_InitStruct->DMA_FIFOMode));
    // FIFO 模式使能
    assert_param(IS_DMA_FIFO_THRESHOLD(DMA_InitStruct - >
                                       DMA_FIFOThreshold));  // FIFO 阈值：1/4, 1/2, 3/4, 满
    assert_param(IS_DMA_MEMORY_BURST(DMA_InitStruct->DMA_MemoryBurst));
    // 存储器突发传输配置
    assert_param(
        IS_DMA_PERIPHERAL_BURST(DMA_InitStruct - > DMA_PeripheralBurst));  // 外设突发传输配置

    /*----------------------- CR 寄存器配置（控制寄存器）-----------------------*/
    /* 获取当前 CR 寄存器值（保留未配置的位） */
    tmpreg = DMAy_Streamx->CR;

    /* 清除需要配置的位域（共 10 个配置字段）：
     CHSEL[2:0] 通道选择      | MBURST[1:0] 存储器突发
     PBURST[1:0] 外设突发      | PL[1:0]    优先级
     MSIZE[1:0] 存储器数据宽度 | PSIZE[1:0] 外设数据宽度
     MINC        存储器地址递增 | PINC       外设地址递增
     CIRC        循环模式      | DIR[1:0] 传输方向 */
    tmpreg &=
        ~(DMA_SxCR_CHSEL | DMA_SxCR_MBURST | DMA_SxCR_PBURST | DMA_SxCR_PL | DMA_SxCR_MSIZE |
          DMA_SxCR_PSIZE | DMA_SxCR_MINC | DMA_SxCR_PINC | DMA_SxCR_CIRC | DMA_SxCR_DIR);

    /* 组合新的配置参数（按位或操作）：
     注意：以下结构体成员实际为预定义的位掩码常量 */
    tmpreg |= DMA_InitStruct->DMA_Channel               // 通道选择位
              | DMA_InitStruct->DMA_DIR                 // 传输方向
              | DMA_InitStruct->DMA_PeripheralInc       // 外设地址递增
              | DMA_InitStruct->DMA_MemoryInc           // 存储器地址递增
              | DMA_InitStruct->DMA_PeripheralDataSize  // 外设数据宽度
              | DMA_InitStruct->DMA_MemoryDataSize      // 存储器数据宽度
              | DMA_InitStruct->DMA_Mode                // 循环模式
              | DMA_InitStruct->DMA_Priority            // 流优先级
              | DMA_InitStruct->DMA_MemoryBurst         // 存储器突发传输
              | DMA_InitStruct->DMA_PeripheralBurst;    // 外设突发传输

    /* 写入配置到 CR 寄存器 */
    DMAy_Streamx->CR = tmpreg;

    /*----------------------- FCR 寄存器配置（FIFO 控制寄存器）-------------------*/
    tmpreg = DMAy_Streamx->FCR;  // 获取当前 FCR 寄存器值

    /* 清除配置位：
     DMDIS：直接模式禁用（0-启用直接模式，1-必须使用 FIFO）
     FTH[1:0]：FIFO 阈值选择 */
    tmpreg &= ~(DMA_SxFCR_DMDIS | DMA_SxFCR_FTH);

    /* 设置 FIFO 相关配置：
     DMA_FIFOMode：使能/禁用 FIFO 模式
     DMA_FIFOThreshold：设置触发阈值 */
    tmpreg |= DMA_InitStruct->DMA_FIFOMode          // FIFO 模式控制
              | DMA_InitStruct->DMA_FIFOThreshold;  // FIFO 阈值设置

    /* 更新 FCR 寄存器 */
    DMAy_Streamx->FCR = tmpreg;

    /*----------------------- NDTR 寄存器配置（数据传输数量）--------------------*/
    /* 设置传输计数器：指定需要传输的数据项数量 */
    DMAy_Streamx->NDTR = DMA_InitStruct->DMA_BufferSize;

    /*----------------------- PAR 寄存器配置（外设地址）-------------------------*/
    /* 设置外设基地址：数据交换的外设端口地址 */
    DMAy_Streamx->PAR = DMA_InitStruct->DMA_PeripheralBaseAddr;

    /*----------------------- M0AR 寄存器配置（存储器地址 0）---------------------*/
    /* 设置存储器基地址 0：数据交换的存储器起始地址
     （当使用双缓冲模式时，需额外设置 M1AR） */
    DMAy_Streamx->M0AR = DMA_InitStruct->DMA_Memory0BaseAddr;
}

/**
  * @brief DMA 流使能控制函数，用于启动或停止指定的 DMA 流传输
  * @param DMAy_Streamx: 目标 DMA 流，y=1/2 选择 DMA 控制器，x=0-7 选择具体流
  * @param NewState: 新状态
  *         - ENABLE: 激活 DMA 流传输
  *         - DISABLE: 停止/暂停 DMA 流传输
  * @retval 无
  * @note 关键行为说明：
  *         ENABLE 操作：
  *         - 执行硬件级启动，可能触发 DMA 传输
  *         - 调用前需完成初始化（DMA_Init）
  *         - 建议后续调用 DMA_GetCmdStatus()验证实际启动状态
  *
  *         DISABLE 操作：
  *         - 实现"硬件暂停"，已配置参数不会丢失
  *         - 若传输中进行暂停，会完成当前数据单元传输
  *         - 完全停止需要等待 DMA_GetCmdStatus 返回 DISABLE
  */
void DMA_Cmd(DMA_Stream_TypeDef *DMAy_Streamx, FunctionalState NewState)
{
    /* 参数有效性双重验证 */
    assert_param(IS_DMA_ALL_PERIPH(DMAy_Streamx));  // 验证 DMA 流对象有效性
    assert_param(IS_FUNCTIONAL_STATE(NewState));    // 验证使能状态参数合法性

    if (NewState != DISABLE)
    {
        /* 使能目标 DMA 流：
       通过设置 CR 寄存器的 EN 位（第 0 位）激活 DMA 传输
       - 当流未初始化时操作无效
       - 允许在暂停状态恢复传输（复用该函数实现继续传输） */
        DMAy_Streamx->CR |= (uint32_t)DMA_SxCR_EN;
    }
    else
    {
        /* 禁用目标 DMA 流：
       清除 CR 寄存器的 EN 位（第 0 位）暂停/停止 DMA
       - 立即生效但传输可能不会立即终止
       - 若传输中调用，会完成当前数据单元的传输后进入禁用状态
       - 保持 NDTR 计数器值，保留传输进度信息 */
        DMAy_Streamx->CR &= ~(uint32_t)DMA_SxCR_EN;
    }
}

/**
  * @brief 嵌套向量中断控制器(NVIC)初始化函数
  * @功能根据配置参数初始化中断通道，设置抢占优先级和子优先级
  *         或启用/禁用指定中断通道
  * @注意使用前必须调用 NVIC_PriorityGroupConfig() 设置优先级分组
  *         该函数直接影响处理器中断控制器的硬件寄存器
  * @参数 NVIC_InitStruct: 包含以下配置参数的结构体指针:
  *         - NVIC_IRQChannel: 中断通道标识(如 USART1_IRQn)
  *         - NVIC_IRQChannelPreemptionPriority: 0-15 抢占优先级
  *         - NVIC_IRQChannelSubPriority: 0-15 子优先级
  *         - NVIC_IRQChannelCmd: 中断使能开关(ENABLE/DISABLE)
  * @实现根据优先级分组计算实际优先级数值，配置 IP(中断优先级)寄存器
  *         通过 ISER/ICER 寄存器组控制中断通道的使能状态
  */
void NVIC_Init(NVIC_InitTypeDef *NVIC_InitStruct)
{
    // 初始化优先级计算临时变量
    uint8_t tmppriority = 0x00, tmppre = 0x00, tmpsub = 0x0F;

    /* 参数有效性验证 */
    assert_param(IS_FUNCTIONAL_STATE(NVIC_InitStruct->NVIC_IRQChannelCmd));
    assert_param(
        IS_NVIC_PREEMPTION_PRIORITY(NVIC_InitStruct - > NVIC_IRQChannelPreemptionPriority));
    assert_param(IS_NVIC_SUB_PRIORITY(NVIC_InitStruct - > NVIC_IRQChannelSubPriority));

    if (NVIC_InitStruct->NVIC_IRQChannelCmd != DISABLE)
    {
        /* 中断优先级计算流程 ---------------------------------------------------*/
        // 获取当前优先级分组设置（从 SCB->AIRCR 寄存器提取优先级分组位）
        tmppriority = (0x700 - ((SCB->AIRCR) & (uint32_t)0x700)) >> 0x08;
        // 计算优先级位移量（根据分组确定抢占优先级位宽）
        tmppre = (0x4 - tmppriority);
        // 生成子优先级掩码（0x0F 右移得到有效位掩码）
        tmpsub = tmpsub >> tmppriority;

        // 组合抢占优先级和子优先级到 4 位字段
        tmppriority = NVIC_InitStruct->NVIC_IRQChannelPreemptionPriority << tmppre;
        tmppriority |= (uint8_t)(NVIC_InitStruct->NVIC_IRQChannelSubPriority & tmpsub);

        // 将 4 位优先级数值左移 4 位对齐到寄存器高 4 位（NVIC 优先级寄存器使用高 4位）
        tmppriority = tmppriority << 0x04;

        // 写入中断优先级寄存器（IP 数组每个元素对应一个中断通道）
        NVIC->IP[NVIC_InitStruct->NVIC_IRQChannel] = tmppriority;

        /* 中断使能操作 -------------------------------------------------------*/
        // 计算 ISER 寄存器索引（每 32 位寄存器管理 32 个中断通道）
        // 右移 5 位相当于除以 32，获取寄存器数组下标
        // 左移操作设置对应位来使能中断（1<<(channel%32)）
        NVIC->ISER[NVIC_InitStruct->NVIC_IRQChannel >> 0x05] =
            (uint32_t)0x01 << (NVIC_InitStruct->NVIC_IRQChannel & (uint8_t)0x1F);
    }
    else
    {
        /* 中断禁用操作 -------------------------------------------------------*/
        // 使用 ICER 寄存器清除对应中断使能位
        // 操作方式与 ISER 相同，但作用为禁用中断
        NVIC->ICER[NVIC_InitStruct->NVIC_IRQChannel >> 0x05] =
            (uint32_t)0x01 << (NVIC_InitStruct->NVIC_IRQChannel & (uint8_t)0x1F);
    }
}

/**
  * @brief DMA 流中断配置函数，用于启用或禁用指定类型的中断请求
  * @param DMAy_Streamx: 目标 DMA 流，y=1/2 选择 DMA 控制器，x=0-7 选择具体流
  * @param DMA_IT: 中断类型组合，可用以下值按位或：
  *         - DMA_IT_TC 传输完成中断
  *         - DMA_IT_HT 半传输完成中断
  *         - DMA_IT_TE 传输错误中断
  *         - DMA_IT_FE FIFO 错误中断
  * @param NewState: 中断状态
  *         - ENABLE: 使能指定中断
  *         - DISABLE: 禁用指定中断
  * @retval 无
  * @note 重要说明：
  *         1. FE(FIFO 错误)中断通过 FCR 寄存器控制，其他中断通过 CR 寄存器控制
  *         2. 多个中断类型可组合配置（如 DMA_IT_TC|DMA_IT_HT）
  *         3. 启用中断前需配置 NVIC 中断控制器
  *         4. 实际中断触发需满足：全局中断使能+流中断使能+事件发生
  */
void DMA_ITConfig(DMA_Stream_TypeDef *DMAy_Streamx, uint32_t DMA_IT, FunctionalState NewState)
{
    /* 三重参数校验 */
    assert_param(IS_DMA_ALL_PERIPH(DMAy_Streamx));  // DMA 流有效性检查
    assert_param(IS_DMA_CONFIG_IT(DMA_IT));         // 中断类型合法性检查（0x1E00 范围）
    assert_param(IS_FUNCTIONAL_STATE(NewState));    // 状态参数有效性检查

    /* FIFO 错误中断单独处理（DMA_IT_FE = 0x00000080） */
    if ((DMA_IT & DMA_IT_FE) != 0)
    {
        if (NewState != DISABLE)
        {
            /* 使能 FIFO 错误中断：设置 FCR 寄存器的 FEIE 位（第 7 位）
         - 当 FIFO 下溢/上溢时触发
         - 需同时启用流传输错误中断(TE)以捕获错误源 */
            DMAy_Streamx->FCR |= (uint32_t)DMA_IT_FE;
        }
        else
        {
            /* 禁用 FIFO 错误中断：清除 FCR 寄存器的 FEIE 位 */
            DMAy_Streamx->FCR &= ~(uint32_t)DMA_IT_FE;
        }
    }

    /* 处理传输相关中断（TC/HT/TE） */
    if (DMA_IT != DMA_IT_FE)  // 排除已经处理的 FE 中断
    {
        if (NewState != DISABLE)
        {
            /* 启用传输中断：通过 CR 寄存器设置
         - TRANSFER_IT_ENABLE_MASK(0x1E00)过滤有效位
         - 可能的位操作：
           TCIE(位 4): 传输完成中断
           HTIE(位 3): 半传输中断
           TEIE(位 2): 传输错误中断 */
            DMAy_Streamx->CR |= (uint32_t)(DMA_IT & TRANSFER_IT_ENABLE_MASK);
        }
        else
        {
            /* 禁用传输中断：清除 CR 寄存器对应位
         - 位清除操作不影响其他已启用的中断类型 */
            DMAy_Streamx->CR &= ~(uint32_t)(DMA_IT & TRANSFER_IT_ENABLE_MASK);
        }
    }
}
```

##### 第一层：顶层调用意图和作用

`USART_DMA_Config()` 的目的是：

> 为 USART3 串口通信配置 DMA 控制器，使数据收发过程无需 CPU 干预，提高传输效率和系统响应能力。

**此函数实现了：**

- USART3 的 DMA 发送通道（TX：Stream3） 配置（内存 → 串口寄存器）；
- USART3 的 DMA 接收通道（RX：Stream1） 配置（串口寄存器 → 内存，循环接收模式）；
- 开启 DMA 接收中断，便于主程序获知“数据已满”事件。

**该配置用于高频率、持续性串口通信任务，如与 ROS、上位机等系统进行长时间数据交换。**

##### 第二层：中层初始化逻辑流程（步骤拆解）

**函数共分三大部分执行：**

**【步骤 1】发送 DMA 配置（Stream3）**

```c
RCC_AHB1PeriphClockCmd();  // 开启 DMA 时钟
DMA_DeInit();              // 复位 DMA 配置
DMA_InitStructure          //配置:

// - 通道、方向（内存→外设）
//- 外设/内存地址、数据大小
// - FIFO 禁用，突发设置
DMA_Init();            // 应用配置
DMA_Cmd(..., ENABLE);  // 启用 DMA Stream3
```

用途：通过 DMA 将 `Send_Data` 中内容自动传输到 USART3 发送寄存器。

**【步骤 2】接收 DMA 配置（Stream1）**

```c
RCC_AHB1PeriphClockCmd();  // 开启 DMA 时钟
DMA_DeInit();              // 复位 DMA 配置
DMA_InitStructure          //配置:

//- 通道、方向（外设→内存）
//- 外设/内存地址、缓冲区大小
//- 开启循环模式（DMA_Mode_Circular）
DMA_Init();            // 应用配置
DMA_Cmd(..., ENABLE);  // 启用 DMA Stream1
```

用途：自动将 USART3 接收数据写入 `Receive_Data` 缓冲区，并循环填充。

**【步骤 3】DMA 接收中断配置**

- `NVIC_InitStructure` 设置：
    - 中断通道：DMA1 Stream1 中断
    - 抢占优先级、子优先级 = 0（最高）
    - 使能中断

```c
NVIC_Init();                        // 应用中断配置
DMA_ITConfig(..., DMA_IT_TC, ENABLE); // 开启传输完成中断
```

用途：在接收满缓冲区时自动触发中断，通知主程序读取数据或执行处理。

##### 第三层：底层寄存器机制详解

**✅ 核心 DMA 配置映射到寄存器如下：**

| 配置参数 | 对应寄存器/字段 | 描述 |
| --- | --- | --- |
| DMA_DIR | DMA_SxCR.DIR | 数据流方向（内存→外设或反向） |
| DMA_PeripheralBaseAddr | DMA_SxPAR | 串口数据寄存器地址 |
| DMA_Memory0BaseAddr | DMA_SxM0AR | 数据缓冲区地址 |
| DMA_BufferSize | DMA_SxNDTR | 数据项数量 |
| DMA_Mode_Circular | DMA_SxCR.CIRC | 循环模式（自动重启） |
| DMA_Priority_High | DMA_SxCR.PL | DMA通道优先级 |
| FIFO设置 | DMA_SxFCR.FTH DMA_SxFCR.DMDIS | FIFO禁用或使用阈值设置 |
| 使能DMA通道 | DMA_SxCR.EN | 设置为1以启动该DMA流 |

**✅ 中断配置映射**

| 设置项 | 寄存器与字段 | 描述 |
| --- | --- | --- |
| NVIC_Init() | NVIC->IP[x], ISER[x] | 设置中断优先级及使能 |
| DMA_ITConfig() | DMA_SxCR.TCIE | 使能“传输完成”中断 |
| 中断触发条件 | 数据完全接收 + 中断位开启 | 引发 DMA1_Stream1_IRQHandler |

##### 应用意义（为什么要这样做？）

**✅ 1. 释放 CPU 负担，提高数据吞吐率**

传统串口通信（查询/中断）依赖 CPU 轮询或 ISR 响应：

- 数据多 → CPU 被打爆；
- 中断频繁 → 系统响应变慢。

**DMA 在硬件层传输数据，无需 CPU 干预，大幅提升效率。**

**✅ 2. 支持高速/批量数据传输（ROS/图像/日志）**

**DMA 传输支持：**

- 缓冲区批量搬运，如连续 100 字节数据上传；
- 发送/接收双通道并行工作，提高通讯吞吐；
- 配合循环接收，持续监听外部命令，适用于串口桥接上位机/ROS 系统。

**✅ 3. 自动中断机制：减少数据丢失**

- 使用 `DMA_Mode_Circular` 实现持续接收，不怕丢数据；
- 中断机制及时响应“数据接收完毕” → 应用层可执行处理逻辑（如解码、应答）；

#### 1.2.2.9 ADC 电位器档位读取初始化

```c
/*----- ADC1 初始化 -----*/
// 初始化 ADC1 引脚，用于读取电位器档位
Adc_Init();
```

```c
/************************************************************************ **
【函数名称】Adc_Init
【功能概述】ADC 初始化电池电压检测
            - 初始化 ADC1 及相关 GPIO
            - 设置 ADC 参数以进行单通道采样
【输入参数】none
【返回值】none
【关键变量】Voltage: 电池电压
            Voltage_Count: 单次 ADC 采样值
            Voltage_All: 多次采样累加值
【关键函数】RCC_AHB1PeriphClockCmd: 使能 GPIO 时钟
            RCC_APB2PeriphClockCmd: 使能 ADC 时钟
            GPIO_Init: 初始化 GPIO 端口
            ADC_CommonInit: 初始化 ADC 公共参数
            ADC_Init: 初始化 ADC 通道参数
            ADC_Cmd: 启动 ADC 转换器
************************************************************************* */
void Adc_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure; // GPIO 初始化结构体
    ADC_CommonInitTypeDef ADC_CommonInitStructure; // ADC 公共初始化结构体
    ADC_InitTypeDef ADC_InitStructure; // ADC 初始化结构体

    // 使能 GPIOB 时钟
    RCC_AHB1PeriphClockCmd(POTEN_ADC_GPIO_CLK, ENABLE); // 使能 GPIOB时钟
    // 使能 ADC1 时钟
    RCC_APB2PeriphClockCmd(POTEN_ADC_ADC_CLK, ENABLE); // 使能 ADC1时钟

    // 配置 GPIOB 的 PB1 引脚为模拟输入
    GPIO_InitStructure.GPIO_Pin = POTEN_ADC_PIN; // PB1 通道 9
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AN; // 模拟输入
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_NOPULL; // 不带上下拉
    GPIO_Init(POTEN_ADC_PORT, &GPIO_InitStructure); // 初始化 GPIOB 的 PB1 引脚

    // ADC1 复位
    RCC_APB2PeriphResetCmd(POTEN_ADC_ADC_CLK, ENABLE); // ADC1 复位
    RCC_APB2PeriphResetCmd(POTEN_ADC_ADC_CLK, DISABLE); // 复位结束

    // 设置 ADC 公共参数
    ADC_CommonInitStructure.ADC_Mode = ADC_Mode_Independent; // 独立模式
    ADC_CommonInitStructure.ADC_TwoSamplingDelay = ADC_TwoSamplingDelay_5Cycles; // 两个采样阶段之间的延迟 5 个时钟
    ADC_CommonInitStructure.ADC_DMAAccessMode =
ADC_DMAAccessMode_Disabled; // DMA 失能
    ADC_CommonInitStructure.ADC_Prescaler = ADC_Prescaler_Div6; // 预分频 6 分频。ADCCLK=PCLK2/6=84/6=14MHz,ADC 时钟最好不要超过 36MHz
    ADC_CommonInit(&ADC_CommonInitStructure); // 初始化 ADC 公共参数

    // 设置 ADC1 通道参数
    ADC_InitStructure.ADC_Resolution = ADC_Resolution_12b; // 12 位模式
    ADC_InitStructure.ADC_ScanConvMode = DISABLE; // 非扫描模式
    ADC_InitStructure.ADC_ContinuousConvMode = DISABLE; // 关闭连续转换
    ADC_InitStructure.ADC_ExternalTrigConvEdge =
ADC_ExternalTrigConvEdge_None; // 禁止触发检测，使用软件触发
    ADC_InitStructure.ADC_DataAlign = ADC_DataAlign_Right; // 右对齐
    ADC_InitStructure.ADC_NbrOfConversion = 1; // 1 个转换在规则序列中，也就是只转换规则序列 1
    ADC_Init(ADC_ID, &ADC_InitStructure); // 初始化 ADC1 通道参数
    ADC_Cmd(ADC_ID, ENABLE); // 开启 ADC 转换器
}

/**
  * @brief APB2 总线外设时钟控制函数，用于启用或禁用指定外设的时钟供应
  * @param RCC_APB2Periph: 目标外设时钟选择，可用以下值按位或组合：
  *         - RCC_APB2Periph_TIM1 高级定时器 1
  *         - RCC_APB2Periph_USART1 串口 1
  *         - RCC_APB2Periph_SPI1 SPI1 接口
  *         - RCC_APB2Periph_ADC1 模数转换器 1
  *         - RCC_APB2Periph_SYSCFG 系统配置控制器
  *         - RCC_APB2Periph_GPIOA~GPIOK GPIO 端口 A-K
  * @param NewState: 时钟状态
  *         - ENABLE: 激活外设时钟
  *         - DISABLE: 关闭外设时钟
  * @retval 无
  * @note 重要说明：
  *         1. 操作时钟寄存器前必须确保 PLL 已正确配置
  *         2. 关闭时钟会复位外设所有寄存器
  *         3. 典型使用场景：
  *            - 初始化外设前启用时钟
  *            - 进入低功耗模式前关闭未使用外设时钟
  */
void RCC_APB2PeriphClockCmd(uint32_t RCC_APB2Periph, FunctionalState NewState)
{
  /* 双重安全验证 */
  assert_param(IS_RCC_APB2_PERIPH(RCC_APB2Periph)); // 验证外设选择有效性
  assert_param(IS_FUNCTIONAL_STATE(NewState));        // 验证状态参数合法性

  if (NewState != DISABLE)
  {
    /* 启用目标外设时钟：通过 APB2ENR 寄存器置位操作
       - 使能后需要等待 1 个 APB2 时钟周期才能访问外设寄存器
       - 多个外设可同时启用（如
RCC_APB2Periph_USART1|RCC_APB2Periph_GPIOA） */
    RCC->APB2ENR |= RCC_APB2Periph;
  }
  else
  {
    /* 禁用目标外设时钟：通过 APB2ENR 寄存器位清除操作
       - 立即生效，外设寄存器将不可访问
       - 清除时钟前需确保：
         1. 外设已停止工作
         2. 没有正在进行的数据传输 */
    RCC->APB2ENR &= ~RCC_APB2Periph;
  }
}

/**
  * @brief APB2 总线外设复位控制函数，用于强制复位或释放指定外设的硬件复位状态
  * @param RCC_APB2Periph: 目标外设复位选择，可用以下值按位或组合：
  *         - RCC_APB2Periph_TIM1 高级定时器 1
  *         - RCC_APB2Periph_USART1 串口 1
  *         - RCC_APB2Periph_SPI1 SPI1 接口
  *         - RCC_APB2Periph_ADC1 模数转换器 1
  *         - RCC_APB2Periph_SYSCFG 系统配置控制器
  * @param NewState: 复位控制状态
  *         - ENABLE: 触发硬件复位（保持复位状态）
  *         - DISABLE: 释放复位（恢复正常工作）
  * @retval 无
  * @note 重要说明：
  *         1. 复位操作会清除外设所有寄存器至默认值
  *         2. 标准操作流程：
  *            a. 启用外设时钟（RCC_APB2PeriphClockCmd）
  *            b. 执行复位（NewState=ENABLE）
  *            c. 释放复位（NewState=DISABLE）
  *            d. 重新初始化外设配置
  *         3. 复位脉冲宽度至少需要 2 个 APB2 时钟周期
  */
void RCC_APB2PeriphResetCmd(uint32_t RCC_APB2Periph, FunctionalState NewState)
{
  /* 双重安全验证 */
  assert_param(IS_RCC_APB2_RESET_PERIPH(RCC_APB2Periph)); // 验证复位外设有效性
  assert_param(IS_FUNCTIONAL_STATE(NewState));             // 验证状态参数合法性

  if (NewState != DISABLE)
  {
    /* 触发硬件复位：设置 APB2RSTR 寄存器的对应位
       - 会产生至少 2 个时钟周期的有效复位脉冲
       - 多个外设可同时复位（如 USART1+SPI1）
       - 复位期间外设不可访问 */
    RCC->APB2RSTR |= RCC_APB2Periph;
  }
  else
  {
    /* 释放复位状态：清除 APB2RSTR 寄存器对应位
       - 必须在此操作后重新配置外设
       - 建议释放后增加 2 个时钟周期的延迟 */
    RCC->APB2RSTR &= ~RCC_APB2Periph;
  }
}

/**
  * @brief ADC 多模式全局配置
  * @功能配置多 ADC 协同工作参数及共用时钟设置
  * @参数 ADC_CommonInitStruct 包含：
  *         - 多 ADC 工作模式（独立/双/三重交替等）
  *         - ADC 时钟分频系数（PCLK2 的分频）
  *         - DMA 访问模式（多 ADC 场景下的数据流管理）
  *         - 交替采样延迟周期（双 ADC 交替模式使用）
  * @实现通过配置 ADC 通用控制寄存器(CCR)
  * @注意该配置影响所有 ADC 实例，应在各 ADC 独立配置前调用
  */
void ADC_CommonInit(ADC_CommonInitTypeDef* ADC_CommonInitStruct)
{
  uint32_t tmpreg1 = 0;

  /* 参数有效性四重验证 */
  assert_param(IS_ADC_MODE(ADC_CommonInitStruct->ADC_Mode));          // 多模式有效性检查
  assert_param(IS_ADC_PRESCALER(ADC_CommonInitStruct->ADC_Prescaler)); // 时钟分频参数
  assert_param(IS_ADC_DMA_ACCESS_MODE(ADC_CommonInitStruct-
>ADC_DMAAccessMode)); // DMA 模式
  assert_param(IS_ADC_SAMPLING_DELAY(ADC_CommonInitStruct-
>ADC_TwoSamplingDelay)); // 交替延迟

  /*---------------------------- CCR 寄存器配置流程 --------------------*/
  tmpreg1 = ADC->CCR; // 获取当前共用控制寄存器值

  /* 清除多模式相关配置位：
   * MULTI[4:0](bit13-17) | DELAY[3:0](bit8-11)
   * DMA[1:0](bit16-17) | ADCPRE[1:0](bit16-17) */
  tmpreg1 &= CR_CLEAR_MASK; // 使用预定义掩码 0xFFFC30E0

  /* 组合配置参数：
   * - 多 ADC 模式（决定 ADC 协同工作方式）
   * - 时钟预分频（设置 ADC 时钟频率）
   * - DMA 访问模式（控制多 ADC 数据流传输）
   * - 交替采样延迟（双 ADC 交替模式的时间间隔） */
  tmpreg1 |= (uint32_t)(ADC_CommonInitStruct->ADC_Mode |
                      ADC_CommonInitStruct->ADC_Prescaler |
                      ADC_CommonInitStruct->ADC_DMAAccessMode |
                      ADC_CommonInitStruct->ADC_TwoSamplingDelay);

  /* 写入更新后的共用控制寄存器 */
  ADC->CCR = tmpreg1; // 影响所有 ADC 实例的全局配置
}

/**
  * @brief 初始化 ADC 核心工作参数
  * @参数 ADCx: ADC 实例（ADC1/ADC2/ADC3）
  * @参数 ADC_InitStruct: 包含以下配置项的结构体指针：
  *         - 分辨率(12/10/8/6 位)
  *         - 扫描模式使能
  *         - 连续转换模式
  *         - 外部触发边沿及信号源
  *         - 数据对齐方式（左/右对齐）
  *         - 规则通道转换数量(1-16)
  * @实现分三步配置控制寄存器：
  *         1. CR1: 扫描模式与分辨率
  *         2. CR2: 触发模式与数据对齐
  *         3. SQR1: 转换序列长度
  */
void ADC_Init(ADC_TypeDef* ADCx, ADC_InitTypeDef* ADC_InitStruct)
{
  uint32_t tmpreg1 = 0;
  uint8_t tmpreg2 = 0;

  /* 参数有效性验证链 */
  assert_param(IS_ADC_ALL_PERIPH(ADCx));                         // 验证 ADC 实例有效性
  assert_param(IS_ADC_RESOLUTION(ADC_InitStruct->ADC_Resolution)); // 分辨率参数检查
  assert_param(IS_FUNCTIONAL_STATE(ADC_InitStruct->ADC_ScanConvMode)); //扫描模式布尔值
  assert_param(IS_FUNCTIONAL_STATE(ADC_InitStruct-
>ADC_ContinuousConvMode)); // 连续模式
  assert_param(IS_ADC_EXT_TRIG_EDGE(ADC_InitStruct-
>ADC_ExternalTrigConvEdge)); // 触发边沿
  assert_param(IS_ADC_EXT_TRIG(ADC_InitStruct->ADC_ExternalTrigConv));    // 触发源
  assert_param(IS_ADC_DATA_ALIGN(ADC_InitStruct->ADC_DataAlign)); // 数据对齐方式
  assert_param(IS_ADC_REGULAR_LENGTH(ADC_InitStruct-
>ADC_NbrOfConversion)); // 转换次数 1-16

  /*---------------------------- CR1 寄存器配置 ------------------------*/
  /* 操作流程：
   * 1. 读取 CR1 当前值
   * 2. 清除目标配置位（分辨率 RES[1:0] + 扫描模式 SCAN）
   * 3. 写入新配置 */
  tmpreg1 = ADCx->CR1; // 获取当前控制寄存器 1 状态
  tmpreg1 &= CR1_CLEAR_MASK; // 使用预定义掩码清除 RES[1:0](bit24-25)和SCAN(bit8)

  /* 组合扫描模式与分辨率配置位：
   * - 扫描模式 SCAN 位(bit8) 左移 8 位对齐
   * - 分辨率 RES[1:0] 直接写入 bit24-25 */
  tmpreg1 |= (uint32_t)( ((uint32_t)ADC_InitStruct->ADC_ScanConvMode << 8) | \
                                  ADC_InitStruct->ADC_Resolution);
  ADCx->CR1 = tmpreg1; // 写回更新后的 CR1 值

  /*---------------------------- CR2 寄存器配置 ------------------------*/
  tmpreg1 = ADCx->CR2; // 获取当前控制寄存器 2 状态
  tmpreg1 &= CR2_CLEAR_MASK; // 清除
CONT(bit1)/ALIGN(bit11)/EXTEN[1:0](bit28-29)/EXTSEL[3:0](bit24-27)

  /* 组合多配置项：
   * - 数据对齐 ALIGN(bit11)
   * - 外部触发源 EXTSEL[3:0](bit24-27)
   * - 外部触发边沿 EXTEN[1:0](bit28-29)
   * - 连续模式 CONT(bit1) 左移 1 位对齐 */
  tmpreg1 |= (uint32_t)( ADC_InitStruct->ADC_DataAlign | \
                        ADC_InitStruct->ADC_ExternalTrigConv |
                        ADC_InitStruct->ADC_ExternalTrigConvEdge | \
                        ((uint32_t)ADC_InitStruct->ADC_ContinuousConvMode << 1));
  ADCx->CR2 = tmpreg1; // 提交 CR2 配置

  /*---------------------------- SQR1 规则序列配置 ---------------------*/
  tmpreg1 = ADCx->SQR1;     // 获取当前序列寄存器状态
  tmpreg1 &= SQR1_L_RESET; // 清除转换数量配置位 L[3:0](bit20-23)

  /* 计算转换次数配置值：
   * - 实际写入值为转换次数减 1（例：16 次转换写入 0x0F）
   * - 左移 20 位对齐到 L[3:0]位域 */
  tmpreg2 = (uint8_t)(ADC_InitStruct->ADC_NbrOfConversion - (uint8_t)1);
  tmpreg1 |= ((uint32_t)tmpreg2 << 20); // 组合到寄存器值
  ADCx->SQR1 = tmpreg1; // 更新规则通道转换总数
}

/**
  * @brief ADC 硬件使能控制器
  * @功能控制 ADC 模拟电路的电源状态
  * @原理通过 CR2 寄存器的 ADON 位进行电源控制：
  *         - 首次置位 ADON：启动 ADC 电源（唤醒过程）
  *         - 后续置位 ADON：触发转换（需配合其他配置）
  * @注意禁用 ADC 将关闭模拟电路以降低功耗
  */
void ADC_Cmd(ADC_TypeDef* ADCx, FunctionalState NewState)
{
  /* 参数双重验证 */
  assert_param(IS_ADC_ALL_PERIPH(ADCx));          // 验证 ADC 实例有效性
  assert_param(IS_FUNCTIONAL_STATE(NewState));    // 检查使能状态合法性

  if (NewState != DISABLE)
  {
    /* 启用 ADC 电源/触发转换（ADON 位功能复用）
     * 首次设置：启动 ADC 供电（约需要 tSTAB 时间稳定）
     * 后续设置：启动常规转换（需已配置通道） */
    ADCx->CR2 |= (uint32_t)ADC_CR2_ADON; // 位或操作设置 ADON(bit0)
  }
  else
  {
    /* 关闭 ADC 电源（进入低功耗状态）
     * 注意：立即终止进行中的转换 */
    ADCx->CR2 &= (uint32_t)(~ADC_CR2_ADON); // 位与操作清除 ADON(bit0)
  }
}
```

##### 第一层：功能概述

`Adc_Init()` 函数的目标是：

> 完成 ADC1 模数转换器的初始化，配合 PB1 模拟引脚采集电位器（档位）电压。

**此初始化主要用于：**

- 采集电位器的模拟电压值；
- 以便判断旋钮当前档位或设定控制参数（如速度、增益）；
- 可扩展用于电池电压监测、电流采样等模拟量采集任务。

##### 第二层：分步骤初始化流程解析

**✅【步骤 1】GPIO 引脚配置（PB1）**

```c
RCC_AHB1PeriphClockCmd(POTEN_ADC_GPIO_CLK, ENABLE);
RCC_APB2PeriphClockCmd(POTEN_ADC_ADC_CLK, ENABLE);  // 启用 ADC1 时钟
GPIO_InitStructure.GPIO_Pin = POTEN_ADC_PIN;        // PB1
GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AN;
GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_NOPULL;
GPIO_Init(POTEN_ADC_PORT, &GPIO_InitStructure);
```

**说明：**

- 设置 PB1 引脚为模拟输入模式；
- 不使用上下拉，以避免影响电压值；
- PB1 连接至电位器输出，中间滑动端提供模拟电压。

**✅【步骤 2】ADC1 复位**

```c
RCC_APB2PeriphResetCmd(POTEN_ADC_ADC_CLK, ENABLE);     // 强制复位 ADC RCC_APB2PeriphResetCmd(POTEN_ADC_ADC_CLK, DISABLE);    // 解除复位
```

**说明：**

- 强制复位确保 ADC 所有寄存器回到默认值，防止继承旧配置。

**✅【步骤 3】ADC 公共配置（全局设置）**

```c
ADC_CommonInitStructure.ADC_Mode = ADC_Mode_Independent;
ADC_CommonInitStructure.ADC_TwoSamplingDelay = ADC_TwoSamplingDelay_5Cycles;
ADC_CommonInitStructure.ADC_DMAAccessMode = ADC_DMAAccessMode_Disabled;
ADC_CommonInitStructure.ADC_Prescaler = ADC_Prescaler_Div6;
ADC_CommonInit(&ADC_CommonInitStructure);
```

**说明：**

- 设置为独立工作模式，不与 ADC2/ADC3 协同；
- 禁用 DMA 模式；
- 设置预分频为 6 → 若 PCLK2 为 84MHz，则 ADC 时钟为 14MHz（<36MHz 推荐）；
- 提高 ADC 精度与采样稳定性。

**✅【步骤 4】ADC1 配置（采样核心参数）**

```c
ADC_InitStructure.ADC_Resolution = ADC_Resolution_12b;
ADC_InitStructure.ADC_ScanConvMode = DISABLE;
ADC_InitStructure.ADC_ContinuousConvMode = DISABLE;
ADC_InitStructure.ADC_ExternalTrigConvEdge = ADC_ExternalTrigConvEdge_None;
ADC_InitStructure.ADC_DataAlign = ADC_DataAlign_Right;
ADC_InitStructure.ADC_NbrOfConversion = 1;
ADC_Init(ADC_ID, &ADC_InitStructure);
ADC_Cmd(ADC_ID, ENABLE);
```

**说明：**

- 设置分辨率为 12 位 → [0,4095] 对应 0~3.3V；
- 使用单通道/单次转换，软件触发；
- 数据右对齐，便于计算实际电压 Voltage = `ADC_Value` / 4096.0 * Vref；
- 启用 ADC1 转换器（`ADC_Cmd()`）。

##### 第三层：底层原理图解（硬件&寄存器映射）

**ADC 硬件链路：**

```text
[ 电位器 ] --> [ PB1 (ADC_IN9) ] --> [ ADC1 通道 9 ]
```

**PB1 映射到 ADC1 通道 9：**

| GPIO引脚 | ADC通道编号 | 连接模块说明 |
| --- | --- | --- |
| PB1 | ADC_Channel_9 | 电位器滑动端输入 |

**ADC 内部关键配置寄存器：**

| 寄存器 | 配置字段 | 值与含义 |
| --- | --- | --- |
| CR1 | RES[1:0]、SCAN | 分辨率、扫描开关 |
| CR2 | ADON、CONT、EXTEN | 启动转换、连续模式等 |
| CCR | PRESCALER、MODE | 时钟预分频、工作模式 |
| SQR1 | L[3:0] | 转换序列长度 |
| DR | 数据寄存器 | 最终ADC数值存放处 |

##### 第四层：典型应用场景 & 扩展方向

**✅ 当前功能：**

- 读取电位器值（判断旋钮档位）；
- 或者监测模拟信号强度；

**可拓展用法：**

- 配合 DMA + Timer 触发实现周期自动采样；
- 多通道并发采样（ScanConvMode = ENABLE）；
- 自定义中断响应（采样完成 → `ADC_IRQHandler`）；
- 滤波器处理采样值（如 moving average、限幅等）；

#### 1.2.2.10 ADC 电源电压读取初始化

```c
/*----- ADC2 初始化 -----*/
 // 初始化 ADC2 引脚，用于读取电池电压
 Adc_POWER_Init();
```

```c
/**
  * @brief ADC2 初始化函数（用于电源电压采样）
  * @details 本函数完成以下配置：
  *          1. 使能 GPIOB 和 ADC2 的时钟
  *          2. 配置 PB0 引脚为模拟输入模式
  *          3. 复位并初始化 ADC2 外设
  *          4. 配置 ADC 公共参数和通道参数
  *          5. 使能 ADC2 转换器
  * @note 重要说明：
  *       - 使用 ADC2 通道 8（对应 PB0 引脚）
  *       - ADC 时钟配置为 14MHz（基于 84MHz PCLK2 6 分频）
  *       - 单次转换模式，需手动触发采样
  *       - 12 位分辨率，右对齐数据格式
  */
void Adc_POWER_Init(void)
{
    /* 定义初始化结构体 */
    GPIO_InitTypeDef GPIO_InitStructure;            // GPIO 端口配置结构体
    ADC_CommonInitTypeDef ADC_CommonInitStructure;  // ADC 通用配置结构体（影响所有 ADC）
    ADC_InitTypeDef ADC_InitStructure;              // ADC 通道配置结构体

    /* 【时钟使能阶段】 */
    // 使能 GPIOB 时钟（AHB1 总线）
    // PWR_ADC_GPIO_CLK 宏应定义为 RCC_AHB1Periph_GPIOB
    RCC_AHB1PeriphClockCmd(PWR_ADC_GPIO_CLK, ENABLE);

    // 使能 ADC2 时钟（APB2 总线）
    // PWR_ADC_ADC_CLK 宏应定义为 RCC_APB2Periph_ADC2
    RCC_APB2PeriphClockCmd(PWR_ADC_ADC_CLK, ENABLE);

    /* 【GPIO 配置阶段】 */
    // 配置 PB0 引脚（对应 ADC2 通道 8）
    GPIO_InitStructure.GPIO_Pin = PWR_ADC_PIN;        // 选择 PB0 引脚（GPIO_Pin_0）
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AN;      // 模拟输入模式（ADC 专用）
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_NOPULL;  // 禁用上下拉电阻（避免影响采样精度）
    GPIO_Init(PWR_ADC_PORT, &GPIO_InitStructure);     // PWR_ADC_PORT 应定义为 GPIOB

    /* 【ADC 复位阶段】 */
    // 通过复位 ADC2 确保寄存器恢复默认值
    RCC_APB2PeriphResetCmd(PWR_ADC_ADC_CLK, ENABLE);  // 启动复位
    RCC_APB2PeriphResetCmd(PWR_ADC_ADC_CLK,
                           DISABLE);  // 结束复位（复位脉冲需保持至少 2 个时钟周期）

    /* 【ADC 通用参数配置】 */
    ADC_CommonInitStructure.ADC_Mode =
        ADC_Mode_Independent;  // 独立模式（ADC2 独立工作，不与其他 ADC 同步）
    ADC_CommonInitStructure.ADC_TwoSamplingDelay =
        ADC_TwoSamplingDelay_5Cycles;  // 双重模式采样间隔（本配置未使用双重模式）
    ADC_CommonInitStructure.ADC_DMAAccessMode =
        ADC_DMAAccessMode_Disabled;  // 禁用 DMA 传输（单次采样手动读取）
    ADC_CommonInitStructure.ADC_Prescaler =
        ADC_Prescaler_Div6;  // 时钟 6 分频（84MHz/6=14MHz，低于 ADC 最大允许 36MHz）
    ADC_CommonInit(&ADC_CommonInitStructure);  // 应用通用配置（影响整个 ADC模块）

    /* 【ADC2 通道参数配置】 */
    ADC_InitStructure.ADC_Resolution = ADC_Resolution_12b;  // 12 位分辨率（最大精度）
    ADC_InitStructure.ADC_ScanConvMode = DISABLE;           // 禁用扫描模式（单通道采样）
    ADC_InitStructure.ADC_ContinuousConvMode = DISABLE;  // 关闭连续转换（每次采样需手动触发）
    ADC_InitStructure.ADC_ExternalTrigConvEdge =
        ADC_ExternalTrigConvEdge_None;  // 禁用硬件触发（使用软件触发 ADCSTART）
    ADC_InitStructure.ADC_DataAlign = ADC_DataAlign_Right;  // 数据右对齐（便于数值计算）
    ADC_InitStructure.ADC_NbrOfConversion = 1;              // 转换序列长度（仅使用规则通道 1）
    ADC_Init(PWR_ADC_ID, &ADC_InitStructure);               // PWR_ADC_ID 应定义为ADC2

    /* 【使能 ADC】 */
    ADC_Cmd(PWR_ADC_ID, ENABLE);  // 启动 ADC2 转换器
    /* 注意：ADC 首次使能后需要约 10us 的启动时间才能进行校准或采样 */
}
```

##### 第一层：顶层调用意图和作用

**✅ 主要目的**

`Adc_POWER_Init()` 的目标是配置 ADC2 模数转换器，并将其连接至 GPIOB 的 PB0（ADC 通道 8），以用于电源电压的模拟采样。这通常是嵌入式设备对电池或外部电源健康状态的关键监测手段。

**应用背景**

嵌入式系统中电源电压的波动可能引发 MCU 异常或模块工作失常。因此，实时掌握电压状态可实现：

- 电量判断（低电保护）；
- 电池电压曲线绘制；
- 动态功耗管理。

##### 第二层：中层初始化逻辑流程（按步骤分解）

**步骤 1 ：使能 GPIO 与 ADC 外设的时钟**

```c
RCC_AHB1PeriphClockCmd(PWR_ADC_GPIO_CLK, ENABLE); // GPIOB 时钟
RCC_APB2PeriphClockCmd(PWR_ADC_ADC_CLK, ENABLE); // ADC2 时钟
```

➡ 启用外设对应的时钟，是对 MCU 的 RCC 控制器进行操作，让硬件模块可被访问与配置。

**步骤 2 ：配置 PB0 引脚为模拟输入**

```c
GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AN;
GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_NOPULL;
```

➡ 模拟输入模式用于采样电压；禁止上下拉是为了防止引入额外的干扰，确保信号准确。

**步骤 3 ：复位 ADC2 模块**

```c
RCC_APB2PeriphResetCmd(PWR_ADC_ADC_CLK, ENABLE);
RCC_APB2PeriphResetCmd(PWR_ADC_ADC_CLK, DISABLE);
```

➡ 通过 RCC 进行 ADC2 寄存器的全局复位，避免因重启或调试带来的寄存器脏值或配置残留。

**步骤 4 ：配置 ADC 公共参数（CCR）**

```c
ADC_CommonInitStructure.ADC_Mode = ADC_Mode_Independent;
ADC_CommonInitStructure.ADC_Prescaler = ADC_Prescaler_Div6;
```

➡ 指定为独立模式，不与 ADC1 或 ADC3 同步；

➡ 设置 ADC 输入时钟 = 84MHz / 6 = 14MHz，满足 ADC 最大 36MHz 限制要求。

**步骤 5 ：配置 ADC2 专属通道参数**

```c
ADC_InitStructure.ADC_Resolution = ADC_Resolution_12b;
ADC_InitStructure.ADC_ScanConvMode = DISABLE;
ADC_InitStructure.ADC_ContinuousConvMode = DISABLE;
```

**➡ 配置为：**

- 12 位分辨率（0~4095）；
- 单通道非扫描；
- 软件单次触发采样模式（非连续）；
- 数据采用右对齐格式，利于数值处理。

**步骤 6 ：开启 ADC2**

```c
ADC_Cmd(PWR_ADC_ID, ENABLE);
```

➡ 启动 ADC2 模块，使其准备接受采样指令。

##### 第三层：底层寄存器机制详解

**1. RCC 控制器时钟打开**

- AHB1（控制 GPIO）：写入 RCC->AHB1ENR 寄存器使能 GPIOBEN；
- APB2（控制 ADC）：写入 RCC->APB2ENR 寄存器使能 ADC2EN。

**意义：无时钟则无法访问该外设寄存器（无供电），所有配置都无效。**

**2. GPIO 模拟输入配置**

- GPIOx->MODER 设置为 0b11（模拟模式）；
- PUPDR 设置为 0b00（无上下拉）；

**意义：模拟模式避免数字缓冲器干扰，提高精度；不加上下拉避免形成额外偏置电流。**

**3. ADC 公共控制寄存器（ADC->CCR）**

- `ADC_Mode` 设置为独立模式（CCR 的 MULTI[4:0] = 00000）；
- `ADC_Prescaler` 设置为 Div6（CCR 的 ADCPRE[1:0] = 10）；

**意义：选择单 ADC 独立采样，时钟保持 14MHz，提高稳定性和精度。**

**4. ADC 通道参数寄存器**

- CR1 设置扫描模式为禁用，分辨率 12 位（默认）；
- CR2 配置关闭连续采样和外部触发，手动采样；
- SQR1 设置转换序列长度为 1（仅采样通道 8）；

**意义：保证每次采样由主程序显式触发，不依赖中断或硬件触发。**

**5. ADC 启动（CR2 的 ADON 位）**

- ADCx->CR2 |= (1 << 0) 打开 ADC 模拟电源；
- 首次启用后需等待 >10μs 才能启动采样（内部电路稳定时间）；

**意义：开启后 ADC 进入就绪状态，若立即开始采样可能获取到无效数据。**

##### 应用意义（为什么要这样做？）

| 配置项 | 作用 | 技术原因 |
| --- | --- | --- |
| 独立工作模式 | 精简设计，适配单通道电压采样 | 不需与 ADC1 同步采样 |
| 禁用 DMA 和连续采样 | 保证电压读取受主控控制 | 节省资源并利于调试 |
| 单次触发 | 精确控制采样时机 | 可与定时器/电压监控逻辑结合 |
| 12 位分辨率 | 提供 4096 个电压刻度 | 精度约等于 ±0.8mV（3.3V） |

#### 1.2.2.11 CAN 通信接口初始化

```c
/*----- CAN 通信接口初始化 -----*/
// 初始化 CAN 通信接口
CAN_Mode_Init(1, 7, 6, 3, 0);
```

```c
/************************************************************************ **
Function: CAN initialization
Input : tsjw：Resynchronize the jump time unit, Scope: 1 ~ 3;
                tbs2：Time unit of time period 2, range :1~8;
                tbs1：Time unit of time period 1, range :1~16;
                brp ：Baud rate divider, range :1 to 1024;(We're actually going to add 1, which is 1 to 1024) tq=(brp)*tpclk1
                mode：0, normal mode;1. Loop mode;
Output : 0- Initialization successful;Other - initialization failed
Note: none of the entry parameters (except mode) can be 0
函数功能：CAN 初始化
入口参数：tsjw：重新同步跳跃时间单元，范围:1~3;
                tbs2：时间段 2 的时间单元，范围:1~8;
                tbs1：时间段 1 的时间单元，范围:1~16;
                brp ：波特率分频器，范围:1~1024;(实际要加 1,也就是 1~1024)
tq=(brp)*tpclk1
                mode：0,普通模式;1,回环模式;
返回值：0-初始化成功; 其他-初始化失败
注意：入口参数(除了 mode)均不能为 0
波特率/Baud rate=Fpclk1/((tbs1+tbs2+1)*brp)，Fpclk1 为 36M
                =42M/((3+2+1)*6)
                            =1M
************************************************************************* */
u8 CAN_Mode_Init(u8 tsjw, u8 tbs2, u8 tbs1, u16 brp, u8 mode)
{
    GPIO_InitTypeDef GPIO_InitStructure;  // GPIO 初始化结构体
    NVIC_InitTypeDef NVIC_InitStructure;  // NVIC 初始化结构体
    u16 i = 0;                            // 计数器，用于超时检测

    // 检查参数有效性
    if (tsjw == 0 || tbs2 == 0 || tbs1 == 0 || brp == 0)
        return 1;  // 参数无效，返回 1

    // 参数调整（减 1 用于设置）
    tsjw -= 1;  // 先减去 1，再用于设置
    tbs2 -= 1;
    tbs1 -= 1;
    brp -= 1;

    // 使能相关时钟
    RCC_AHB1PeriphClockCmd(CAN_TX_GPIO_CLK, ENABLE);   // 使能 GPIOB 时钟
    RCC_APB1PeriphClockCmd(CAN_TX_USART_CLK, ENABLE);  // 使能 CAN2 时钟

    // 初始化 GPIO
    GPIO_InitStructure.GPIO_Pin = CAN_TX_PIN | CAN_RX_PIN;  // PB12 PB13
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;            // 复用功能
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;          // 推挽输出
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;      // 100MHz
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;            // 上拉
    GPIO_Init(CAN_TX_PORT, &GPIO_InitStructure);            // 初始化 PB12 PB13

    // 引脚复用映射配置
    GPIO_PinAFConfig(CAN_TX_PORT, CAN_TX_PIN_Source, CAN_AF);  //GPIOB13 复用为 CAN2
    GPIO_PinAFConfig(CAN_RX_PORT, CAN_RX_PIN_Source, CAN_AF);  //GPIOB12 复用为 CAN2

    // 退出睡眠模式（同时设置所有位为 0）
    CAN_ID->MCR = 0x0000;
    // 请求 CAN 进入初始化模式
    CAN_ID->MCR |= 1 << 0;
    // 检查是否成功进入初始化模式
    while ((CAN_ID->MSR & 1 << 0) == 0)
    {
        i++;
        if (i > 100)
            return 2;  // 进入初始化模式失败，返回 2
    }

    // 非时间触发通信模式
    CAN_ID->MCR |= 0 << 7;
    // 软件自动离线管理
    CAN_ID->MCR |= 0 << 6;
    // 睡眠模式通过软件唤醒（清除 CAN->MCR 的 SLEEP 位）
    CAN_ID->MCR |= 0 << 5;
    // 禁止报文自动传送
    CAN_ID->MCR |= 1 << 4;
    // 报文不锁定，新的覆盖旧的
    CAN_ID->MCR |= 0 << 3;
    // 优先级由报文标识符决定
    CAN_ID->MCR |= 0 << 2;

    // 清除原来的设置
    CAN_ID->BTR = 0x00000000;
    // 模式设置：0,普通模式; 1,回环模式;
    CAN_ID->BTR |= (mode << 30);
    // 重新同步跳跃宽度(Tsjw)为 tsjw+1 个时间单位
    CAN_ID->BTR |= (tsjw << 24);
    // Tbs2 = Tbs2 + 1 个时间单位
    CAN_ID->BTR |= (tbs2 << 20);
    // Tbs1 = Tbs1 + 1 个时间单位
    CAN_ID->BTR |= (tbs1 << 16);
    // 分频系数(Fdiv)为 brp+1，波特率: Fpclk1 / ((Tbs1 + Tbs2 + 1) * Fdiv)
    CAN_ID->BTR |= (brp << 0);

    // 请求 CAN 退出初始化模式
    CAN_ID->MCR &= ~(1 << 0);
    // 检查是否成功退出初始化模式
    while ((CAN_ID->MSR & 1 << 0) == 1)
    {
        i++;
        if (i > 0XFFF0)
            return 3;  // 退出初始化模式失败，返回 3
    }

    /*** 过滤器初始化 ***/
    // 过滤器组工作在初始化模式（FINIT=1，允许修改过滤器寄存器）
    CAN1->FMR |= 1 << 0;

    // 设置 CAN2SB=0：bit[13:8]清零后写入 0，bank0~27 全部划分给 CAN2
    CAN1->FMR = (CAN1->FMR & ~(0x3F << 8)) | (0 << 8);

    // 去激活过滤器 bank0（修改配置前必须先去激活）
    CAN1->FA1R &= ~(1 << 0);

    // 过滤器 bank0 位宽设为 32 位（FR1+FR2 合成一个 32 位过滤器）
    CAN1->FS1R |= 1 << 0;

    // 过滤器 bank0 工作在屏蔽位模式（FR1=期望 ID，FR2=MASK 掩码）
    CAN1->FM1R &= ~(1 << 0);

    // 过滤器 bank0 关联到 FIFO0（通过过滤的报文存入 FIFO0）
    CAN1->FFA1R &= ~(1 << 0);

    // 期望匹配的 ID 设为 0（配合 MASK 全 0，实现接收所有报文）
    CAN1->sFilterRegister[0].FR1 = 0x00000000;

    // MASK 掩码全 0：所有 ID 位均不参与比较，任意报文均可通过
    CAN1->sFilterRegister[0].FR2 = 0x00000000;

    // 激活过滤器 bank0，使配置正式生效
    CAN1->FA1R |= 1 << 0;

    // 过滤器组退出初始化模式（FINIT=0），进入正常工作模式
    CAN1->FMR &= ~(1 << 0);

#if CAN_RX0_INT_ENABLE
    // 使能中断接收
    CAN_ID->IER |= 1 << 1;  // FIFO0 消息挂号中断允许

    // 配置 CAN 接收中断
    NVIC_InitStructure.NVIC_IRQChannel = CAN_RX0_IRQn;         // CAN_RX0 中断通道
    NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority = 1;  // 抢占优先级 1
    NVIC_InitStructure.NVIC_IRQChannelSubPriority = 3;         // 子优先级 3
    NVIC_InitStructure.NVIC_IRQChannelCmd = ENABLE;            // IRQ 通道使能
    NVIC_Init(&NVIC_InitStructure);             // 根据指定的参数初始化 NVIC 寄存器
    CAN_ITConfig(CAN_ID, CAN_IT_FMP0, ENABLE);  // 使能 FIFO0 满中断
#endif

    return 0;  // 初始化成功，返回 0
}

/**
  * @brief CAN 中断使能/禁用控制函数
  * @param CANx: CAN 外设选择(CAN1/CAN2)
  * @param CAN_IT: 中断类型，可选值：
  * - CAN_IT_TME: 发送邮箱空中断
  * - CAN_IT_FMP0: FIFO0 消息挂起中断
  * - CAN_IT_FMP1: FIFO1 消息挂起中断
  * - CAN_IT_FF0: FIFO0 满中断
  * - CAN_IT_FOV0: FIFO0 溢出中断
  * - CAN_IT_FF1: FIFO1 满中断
  * - CAN_IT_FOV1: FIFO1 溢出中断
  * - CAN_IT_EWG: 错误警告中断（TEC/REC 超过阈值）
  * - CAN_IT_EPV: 错误被动中断（进入错误被动状态）
  * - CAN_IT_BOF: 总线关闭中断
  * - CAN_IT_LEC: 最后错误代码改变中断
  * - CAN_IT_ERR: 错误中断（综合错误）
  * @param NewState: 中断新状态 (ENABLE/DISABLE)
  * @retval 无
  * @detail
  * - 启用中断后需配置 NVIC 控制器
  * - 多个中断类型可通过位或操作组合配置
  * - 清除中断标志需调用 CAN_ClearITPendingBit()
  */
void CAN_ITConfig(CAN_TypeDef *CANx, uint32_t CAN_IT, FunctionalState NewState)
{
    /* 参数合法性检查 */
    assert_param(IS_CAN_ALL_PERIPH(CANx));
    assert_param(IS_CAN_IT(CAN_IT));              // 验证中断类型有效性
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 验证状态有效性

    if (NewState != DISABLE)
    {
        /* 设置 IER 寄存器对应位使能中断 */
        CANx->IER |= CAN_IT;  // 使用位或操作添加中断使能位
    }
    else
    {
        /* 清除 IER 寄存器对应位禁用中断 */
        CANx->IER &= ~CAN_IT;  // 使用位与操作移除中断使能位
    }
}
```

##### 第一层：顶层调用意图和作用

**✅ 主要目标**

该函数用于初始化 STM32 的 CAN 总线通信接口（CAN2），配置包括：

- CAN 时钟与 GPIO 引脚；
- CAN 控制器的波特率、工作模式；
- 过滤器配置；
- 中断启用（可选）。

**使用场景**

CAN（Controller Area Network）广泛应用于车辆控制、电机通信、工业总线等领域，其特点是：

- 多主通信；
- 支持广播；
- 抗干扰性强；
- 实时性高。

本初始化为后续帧收发、错误检测与仲裁机制提供低层支持。

##### 第二层：中层初始化逻辑流程

**步骤 1 ：参数有效性校验与修正**

```c
if(tsjw == 0 || tbs2 == 0 || tbs1 == 0 || brp == 0) return 1;
tsjw--; tbs2--; tbs1--; brp--;
```

➡ 参数需减 1 用于配置位图（因为寄存器定义的是“实际值 - 1”）。

**步骤 2 ：GPIO 与 CAN 控制器时钟初始化**

```c
RCC_AHB1PeriphClockCmd(CAN_TX_GPIO_CLK, ENABLE);
RCC_APB1PeriphClockCmd(CAN_TX_USART_CLK, ENABLE);
```

➡ 打开 CAN2 和 GPIOB 的访问时钟。

**步骤 3 ：配置 CAN 引脚（PB12 RX, PB13 TX）**

```c
GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF; // 复用功能
GPIO_PinAFConfig(...); // 设置为 CAN 复用功能
```

➡ 设置为推挽上拉复用模式，匹配 CAN 总线特性。

**步骤 4 ：进入初始化模式**

```c
CAN_ID->MCR |= 1 << 0; // 请求初始化
while((CAN_ID->MSR & 1 << 0) == 0) ...
```

➡ 只有进入初始化模式，才能安全地配置 BTR、MCR 等控制寄存器。

**步骤 5 ：配置 MCR 控制模式**

```c
CAN_ID->MCR |= (相关位设置);
```

- 禁止自动重发；
- 软件唤醒；
- 报文优先级由 ID 决定。

**步骤 6 ：设置波特率相关参数**

```c
CAN_ID->BTR |= (mode << 30) | (tsjw << 24) | (tbs2 << 20) | (tbs1 << 16) | (brp);
```

➡ 最关键配置段，决定 CAN 总线的通信时序。

**波特率公式：**

BaudRate = Fpclk1 / ((Tbs1 + Tbs2 + 1) * (brp + 1))

例如：= 42MHz / (6 * 7) = 1Mbps。

**步骤 7 ：退出初始化模式**

```c
CAN_ID->MCR &= ~(1 << 0);
```

➡ 完成初始化后进入正常工作状态。

**步骤 8 ：配置过滤器（Filter 0）**

```c
CAN_ID->FMR |= 1 << 0; // 过滤器初始化模式
...
CAN_ID->FA1R |= 1 << 0; // 激活过滤器
```

➡ 设置为 32 位屏蔽模式，接收所有报文（全通配置）。

**步骤 9 ：启用中断（可选）**

```c
CAN_ITConfig(CAN_ID, CAN_IT_FMP0, ENABLE); // FIFO0 消息挂起中断
NVIC_Init(&NVIC_InitStructure);           // NVIC 控制器配置
```

➡ 若启用宏 `CAN_RX0_INT_ENABLE`，则允许使用中断方式处理接收数据，提高实时性。

##### 第三层：底层寄存器机制详解

**1. MCR 控制寄存器**

| 位号 | 含义 | 设置值含义 |
| --- | --- | --- |
| 0 | INRQ 初始化请求 | 1=进入init模式 |
| 1 | SLEEP 睡眠请求 | 0=工作模式 |
| 4 | NART 禁止自动重发 | 1=禁止自动重发 |
| 2 | TXFP 优先级控制 | 0=按ID优先级 |

**2. BTR 位时序寄存器**

用于配置位时序单元（Bit Timing）：

```text
| 31:30 | SILM/Loopback 模式控制      |
| 28:24 | TSJW (同步跳跃宽度)        |
| 23:20 | TBS2 (时段 2)               |
| 19:16 | TBS1 (时段 1)               |
| 9:0 | BRP 预分频器             |
```

**控制信号采样点位置与时间量化单元 tq，有助于抗干扰与时钟同步。**

3. FMR / FA1R / FS1R / FM1R / sFilterRegister 过滤器组寄存器

- 设置接收过滤器为 32 位掩码模式；
- FR1 和 FR2 全部为 `0x00000000` ➜ 接收所有 ID 帧；
- 实用于调试或主设备监听全总线消息场景。

**4. IER & NVIC 中断控制**

- IER 控制中断源；
- NVIC 控制中断优先级；
- 两者协作启用中断响应机制，允许 CPU 异步处理 CAN 接收。

##### 应用意义与配置价值

| 功能模块 | 意义 | 技术目的 |
| --- | --- | --- |
| 位时序配置（BTR） | 控制 CAN 速率与同步精度 | 实现高达 1Mbps 且稳定的通信 |
| 过滤器全通模式 | 调试期或主机监听所有帧 | 不漏接任意节点数据 |
| 禁止自动重发 | 避免死循环或冗余冲突 | 提高总线仲裁效率 |
| 中断机制 | 实现高效响应式通信 | 比轮询省资源、快响应 |
| 软件初始化模式控制 | 确保配置安全与完整 | 防止配置过程混乱或出错 |

#### 1.2.2.12 LCD 初始化

```c
/*----- LCD 初始化 -----*/
// 初始化 LCD 屏幕
ILI9806G_Init();
```

```c
/************************************************************************ **
函数功能：ILI9806G 液晶模组总初始化函数
作用说明：
1. 完成从硬件接口到显示功能的完整初始化流程
2. 包含 GPIO、FSMC、寄存器配置、方向设置等关键步骤
3. 初始化后默认显示黑色背景并开启背光
调用顺序：
GPIO→FSMC→复位→寄存器→方向→清屏→背光
************************************************************************* */
void ILI9806G_Init(void)
{
    /* 步骤 1：配置所有相关 GPIO 引脚 */
    ILI9806G_GPIO_Config();  // 初始化 FSMC 数据/控制线及 RST/BK 引脚

    /* 步骤 2：配置 FSMC 存储器控制器参数 */
    ILI9806G_FSMC_Config();  // 设置 FSMC 时序匹配 8080 接口

    /* 步骤 3：执行硬件复位序列 */
    ILI9806G_Rst();  // 产生>10μs 低电平复位脉冲

    /* 步骤 4：写入初始化寄存器配置 */
    ILI9806G_REG_Config();  // 发送电源/伽马/显示模式等配置命令

    /* 步骤 5：设置 GRAM 扫描方向 */
    ILI9806G_GramScan(LCD_SCAN_MODE);  // 默认使用模式 6（竖屏 270 度）

    /* 步骤 6：清屏为全黑避免闪屏 */
    ILI9806G_Clear(0, 0, LCD_X_LENGTH, LCD_Y_LENGTH);  // 全屏填充黑色

    /* 步骤 7：启用背光照明 */
    ILI9806G_BackLed_Control(ENABLE);  // 拉高 BK 引脚电压开启背光
}

/************************************************************************ **
函数功能：初始化 ILI9806G 液晶屏所有相关 GPIO 引脚配置
作用说明：
1. 配置 FSMC 16 位数据总线接口(D0-D15)及控制信号线(CS/WR/RD/DC)
2. 初始化 LCD 硬件复位(RST)和背光控制(BK)引脚
3. 设置所有 GPIO 为 FSMC 复用功能，满足高速并行通信需求
4. 使能相关 GPIO 组时钟，配置电气特性参数
硬件依赖：
- STM32F4xx 系列 FSMC 控制器
- ILI9806G 液晶模组并行接口
************************************************************************* */
static void ILI9806G_GPIO_Config(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;  // GPIO 配置结构体

    /* 使能所有相关 GPIO 端口时钟（包含数据线+控制线共 20 个引脚）*/
    RCC_AHB1PeriphClockCmd(
        /* 控制信号组时钟 */
        ILI9806G_CS_CLK | ILI9806G_DC_CLK |       // 片选(CS) 数据/命令选择(DC)
            ILI9806G_WR_CLK | ILI9806G_RD_CLK |   // 写使能(WR) 读使能(RD)
            ILI9806G_BK_CLK | ILI9806G_RST_CLK |  // 背光控制(BK) 复位信号(RST)
            /* 16 位数据线时钟 */
            ILI9806G_D0_CLK | ILI9806G_D1_CLK | ILI9806G_D2_CLK | ILI9806G_D3_CLK |
            ILI9806G_D4_CLK | ILI9806G_D5_CLK | ILI9806G_D6_CLK | ILI9806G_D7_CLK |
            ILI9806G_D8_CLK | ILI9806G_D9_CLK | ILI9806G_D10_CLK | ILI9806G_D11_CLK |
            ILI9806G_D12_CLK | ILI9806G_D13_CLK | ILI9806G_D14_CLK | ILI9806G_D15_CLK,
        ENABLE);  // 启用所有相关外设时钟

    /* 配置 FSMC 16 位数据线 D0-D15 参数 */
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;      // 推挽输出模式，增强驱动能力
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;        // 使能上拉电阻，提高噪声容限
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;        // 复用功能模式（连接至FSMC）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 100MHz 高速模式，匹配 FSMC 时序要求

    /* 开始逐个配置数据线引脚及复用功能 */
    // D0 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D0_PIN;     // 选择 D0 引脚（如 PD0）
    GPIO_Init(ILI9806G_D0_PORT, &GPIO_InitStructure);  // 应用配置到 D0 端口（如GPIOD）
    GPIO_PinAFConfig(ILI9806G_D0_PORT, ILI9806G_D0_PinSource, FSMC_AF);  //映射到 AF12(FSMC)

    // D1 线配置（其他数据线配置模式相同，省略重复描述）
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D1_PIN;
    GPIO_Init(ILI9806G_D1_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D1_PORT, ILI9806G_D1_PinSource, FSMC_AF);

    // D2 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D2_PIN;
    GPIO_Init(ILI9806G_D2_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D2_PORT, ILI9806G_D2_PinSource, FSMC_AF);

    // D3 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D3_PIN;
    GPIO_Init(ILI9806G_D3_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D3_PORT, ILI9806G_D3_PinSource, FSMC_AF);
    // D4 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D4_PIN;
    GPIO_Init(ILI9806G_D4_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D4_PORT, ILI9806G_D4_PinSource, FSMC_AF);

    // D5 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D5_PIN;
    GPIO_Init(ILI9806G_D5_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D5_PORT, ILI9806G_D5_PinSource, FSMC_AF);

    // D6 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D6_PIN;
    GPIO_Init(ILI9806G_D6_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D6_PORT, ILI9806G_D6_PinSource, FSMC_AF);

    // D7 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D7_PIN;
    GPIO_Init(ILI9806G_D7_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D7_PORT, ILI9806G_D7_PinSource, FSMC_AF);

    // D8 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D8_PIN;
    GPIO_Init(ILI9806G_D8_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D8_PORT, ILI9806G_D8_PinSource, FSMC_AF);

    // D9 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D9_PIN;
    GPIO_Init(ILI9806G_D9_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D9_PORT, ILI9806G_D9_PinSource, FSMC_AF);

    // D10 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D10_PIN;
    GPIO_Init(ILI9806G_D10_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D10_PORT, ILI9806G_D10_PinSource, FSMC_AF);

    // D11 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D11_PIN;
    GPIO_Init(ILI9806G_D11_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D11_PORT, ILI9806G_D11_PinSource, FSMC_AF);

    // D12 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D12_PIN;
    GPIO_Init(ILI9806G_D12_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D12_PORT, ILI9806G_D12_PinSource, FSMC_AF);
    // D13 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D13_PIN;
    GPIO_Init(ILI9806G_D13_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D13_PORT, ILI9806G_D13_PinSource, FSMC_AF);

    // D14 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D14_PIN;
    GPIO_Init(ILI9806G_D14_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D14_PORT, ILI9806G_D14_PinSource, FSMC_AF);

    // D15 线配置
    GPIO_InitStructure.GPIO_Pin = ILI9806G_D15_PIN;
    GPIO_Init(ILI9806G_D15_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_D15_PORT, ILI9806G_D15_PinSource, FSMC_AF);

    /* 配置 FSMC 控制信号线 */
    // 读使能信号 RD（对应 FSMC_NOE）
    GPIO_InitStructure.GPIO_Pin = ILI9806G_RD_PIN;
    GPIO_Init(ILI9806G_RD_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_RD_PORT, ILI9806G_RD_PinSource, FSMC_AF);

    // 写使能信号 WR（对应 FSMC_NWE）
    GPIO_InitStructure.GPIO_Pin = ILI9806G_WR_PIN;
    GPIO_Init(ILI9806G_WR_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_WR_PORT, ILI9806G_WR_PinSource, FSMC_AF);

    // 片选信号 CS（对应 FSMC_NE1）
    GPIO_InitStructure.GPIO_Pin = ILI9806G_CS_PIN;
    GPIO_Init(ILI9806G_CS_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_CS_PORT, ILI9806G_CS_PinSource, FSMC_AF);

    // 数据/命令选择信号 DC（对应 FSMC_A16 地址线）
    GPIO_InitStructure.GPIO_Pin = ILI9806G_DC_PIN;
    GPIO_Init(ILI9806G_DC_PORT, &GPIO_InitStructure);
    GPIO_PinAFConfig(ILI9806G_DC_PORT, ILI9806G_DC_PinSource, FSMC_AF);

    /* 配置硬件复位引脚 RST */
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_OUT;      // 普通输出模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;     // 推挽输出
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;       // 上拉电阻
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;  // 50MHz 速度
    GPIO_InitStructure.GPIO_Pin = ILI9806G_RST_PIN;
    GPIO_Init(ILI9806G_RST_PORT, &GPIO_InitStructure);

    /* 配置背光控制引脚 BK */
    GPIO_InitStructure.GPIO_Pin = ILI9806G_BK_PIN;
    GPIO_Init(ILI9806G_BK_PORT, &GPIO_InitStructure);
}

/************************************************************************ **
函数功能：配置 FSMC 控制器以驱动 ILI9806G 液晶屏
作用说明：
1. 设置 FSMC 的 NOR/SRAM 控制器参数，匹配 8080 并行接口时序
2. 配置访问模式、数据宽度、时序参数等关键寄存器
3. 使能 FSMC Bank1 存储块，建立与 LCD 的物理连接
硬件依赖：
- STM32F4xx FSMC 控制器
- ILI9806G 的 8080-I 接口时序要求
************************************************************************* */
static void ILI9806G_FSMC_Config(void)
{
    FSMC_NORSRAMInitTypeDef FSMC_NORSRAMInitStructure;  // FSMC 初始化结构体
    FSMC_NORSRAMTimingInitTypeDef readWriteTiming;      // 读写时序结构体

    /* 启用 FSMC 外设时钟（AHB3 总线） */
    RCC_AHB3PeriphClockCmd(RCC_AHB3Periph_FSMC, ENABLE);

    /* 配置 FSMC 时序参数（168MHz 系统时钟下计算） */
    readWriteTiming.FSMC_AddressSetupTime =
        0x04;  // 地址建立时间 4 个 HCLK周期（4*5.95ns=23.8ns）
    readWriteTiming.FSMC_DataSetupTime =
        0x0B;  // 数据建立时间 11 个 HCLK周期（11*5.95ns=65.45ns）
    readWriteTiming.FSMC_AccessMode = FSMC_AccessMode_B;  // 模式 B（异步 NOR 模式）

    /* 以下参数在模式 B 中未使用，保持默认值 */
    readWriteTiming.FSMC_AddressHoldTime = 0x00;        // 地址保持时间（仅模式 A有效）
    readWriteTiming.FSMC_BusTurnAroundDuration = 0x00;  // 总线周转周期（仅复用模式有效）
    readWriteTiming.FSMC_CLKDivision = 0x00;            // 时钟分频（同步模式使用）
    readWriteTiming.FSMC_DataLatency = 0x00;            // 数据延迟（同步模式使用）
    /* FSMC 主结构体配置 */
    FSMC_NORSRAMInitStructure.FSMC_Bank = FSMC_Bank1_NORSRAMx;  // 使用 Bank1 的 SRAM 存储块
    FSMC_NORSRAMInitStructure.FSMC_DataAddressMux =
        FSMC_DataAddressMux_Disable;                                  // 禁用地址/数据复用
    FSMC_NORSRAMInitStructure.FSMC_MemoryType = FSMC_MemoryType_NOR;  // 存储器类型设为 NOR
    FSMC_NORSRAMInitStructure.FSMC_MemoryDataWidth = FSMC_MemoryDataWidth_16b;  // 16 位数据总线
    FSMC_NORSRAMInitStructure.FSMC_BurstAccessMode =
        FSMC_BurstAccessMode_Disable;  // 禁用突发访问
    FSMC_NORSRAMInitStructure.FSMC_WaitSignalPolarity =
        FSMC_WaitSignalPolarity_Low;                                  // 等待信号低有效
    FSMC_NORSRAMInitStructure.FSMC_WrapMode = FSMC_WrapMode_Disable;  // 禁用包裹模式
    FSMC_NORSRAMInitStructure.FSMC_WaitSignalActive =
        FSMC_WaitSignalActive_BeforeWaitState;  // 等待信号激活时机
    FSMC_NORSRAMInitStructure.FSMC_WriteOperation = FSMC_WriteOperation_Enable;  // 启用写操作
    FSMC_NORSRAMInitStructure.FSMC_WaitSignal = FSMC_WaitSignal_Disable;         // 禁用等待信号
    FSMC_NORSRAMInitStructure.FSMC_ExtendedMode = FSMC_ExtendedMode_Disable;     // 禁用扩展模式
    FSMC_NORSRAMInitStructure.FSMC_WriteBurst = FSMC_WriteBurst_Disable;         // 禁用写突发
    FSMC_NORSRAMInitStructure.FSMC_ReadWriteTimingStruct = &readWriteTiming;
    // 读写时序配置
    FSMC_NORSRAMInitStructure.FSMC_WriteTimingStruct = &readWriteTiming;  //写时序复用读时序

    /* 应用 FSMC 配置 */
    FSMC_NORSRAMInit(&FSMC_NORSRAMInitStructure);

    /* 使能 FSMC Bank1 存储块 */
    FSMC_NORSRAMCmd(FSMC_Bank1_NORSRAMx, ENABLE);
}

/************************************************************************ **
函数功能：执行硬件复位序列
复位时序：
1. 拉低 RST 引脚至少 10μs（实际 30000 循环≈18ms@168MHz）
2. 释放 RST 后等待 LCD 内部初始化（再延时 18ms）
设计要点：
- 严格遵循数据手册的复位脉冲宽度要求
- 两次延时间隔保证电容充放电完全
************************************************************************* */
void ILI9806G_Rst(void)
{
    /* 阶段 1：拉低复位引脚 */
    GPIO_ResetBits(ILI9806G_RST_PORT, ILI9806G_RST_PIN);  // 产生低电平
    ILI9806G_Delay(30000);  // 延时约 18ms（168MHz 下 1 循环≈0.6μs）

    /* 阶段 2：释放复位引脚 */
    GPIO_SetBits(ILI9806G_RST_PORT, ILI9806G_RST_PIN);  // 恢复高电平
    ILI9806G_Delay(30000);                              // 等待 LCD 内部初始化完成
}

/**
 * @brief ILI9806G 液晶控制器寄存器初始化序列
 * @param 无
 * @retval 无
 * @note 初始化流程严格按照官方数据手册推荐顺序执行：
 * 1. 扩展命令集使能 → 2. 接口配置 → 3. 栅极驱动参数 → 4. 电压配置
 * 5. 显示时序 → 6. 伽马校正 → 7. 物理参数 → 8. 显示使能
 */
static void ILI9806G_REG_Config(void)
{
    /*=============== 1. 扩展命令集使能 ================*/
    ILI9806G_Write_Cmd(0xFF);   // EXTC 扩展命令集使能命令
    ILI9806G_Write_Data(0xFF);  // 扩展命令集特征码 1（0xFF）
    ILI9806G_Write_Data(0x98);  // 扩展命令集特征码 2（0x98）
    ILI9806G_Write_Data(0x06);  // 扩展命令集特征码 3（0x06）

    /*=============== 2. 接口配置 ================*/
    ILI9806G_Write_Cmd(0xBA);   // SPI 接口设置命令
    ILI9806G_Write_Data(0x60);  // [7:4]RGB 接口模式，0x6=18-bit 接口

    /*=============== 3. 栅极驱动参数配置 ================*/
    /*----- GIP1 时序参数（Gate Integration Pulse）-----*/
    ILI9806G_Write_Cmd(0xBC);   // GIP1 配置命令
    ILI9806G_Write_Data(0x01);  // 起始相位（Phase Start Position）
    ILI9806G_Write_Data(0x0E);  // 上升时间（Rise Time）
    ILI9806G_Write_Data(0x61);  // 下降时间（Fall Time）
    ILI9806G_Write_Data(0xFB);  // 占空比控制（Duty Ratio）
    ILI9806G_Write_Data(0x10);  // 首行前延迟（Pre-Charge Delay）
    ILI9806G_Write_Data(0x10);  // 行周期调整（Line Cycle Adjust）
    ILI9806G_Write_Data(0x0B);  // 栅极关闭延迟（Gate Off Delay）
    ILI9806G_Write_Data(0x0F);  // 栅极开启宽度（Gate On Width）
    ILI9806G_Write_Data(0x2E);  // 时钟极性（CLK Polarity）
    ILI9806G_Write_Data(0x73);  // 栅极驱动能力（Gate Drive Strength）
    ILI9806G_Write_Data(0xFF);  // 保留位 1
    ILI9806G_Write_Data(0xFF);  // 保留位 2
    ILI9806G_Write_Data(0x0E);  // 垂直消隐起始（VBLANK Start）
    ILI9806G_Write_Data(0x0E);  // 垂直消隐结束（VBLANK End）
    ILI9806G_Write_Data(0x00);  // 水平消隐起始（HBLANK Start）
    ILI9806G_Write_Data(0x03);  // 水平消隐结束（HBLANK End）
    ILI9806G_Write_Data(0x66);  // 栅极信号极性（Gate Signal Polarity）
    ILI9806G_Write_Data(0x63);  // 扫描方向控制（Scan Direction）
    ILI9806G_Write_Data(0x01);  // 奇偶行扫描顺序（Odd/Even Line Order）
    ILI9806G_Write_Data(0x00);  // 保留位 3
    ILI9806G_Write_Data(0x00);  // 保留位 4

    /*----- GIP2 扫描序列 -----*/
    ILI9806G_Write_Cmd(0xBD);   // GIP2 配置命令
    ILI9806G_Write_Data(0x01);  // 扫描模式使能（1=Enable）
    ILI9806G_Write_Data(0x23);  // 奇数列扫描顺序（Odd Line Sequence）
    ILI9806G_Write_Data(0x45);  // 偶数列扫描顺序（Even Line Sequence）
    ILI9806G_Write_Data(0x67);  // 扫描间隔周期（Scan Interval）
    ILI9806G_Write_Data(0x01);  // 重复扫描次数（Repeat Count）
    ILI9806G_Write_Data(0x23);  // 备用序列 1
    ILI9806G_Write_Data(0x45);  // 备用序列 2
    ILI9806G_Write_Data(0x67);  // 备用序列 3

    /*----- GIP3 电压参数 -----*/
    ILI9806G_Write_Cmd(0xBE);   // GIP3 配置命令
    ILI9806G_Write_Data(0x00);  // VGH 电压选择（0=15.2V）
    ILI9806G_Write_Data(0x21);  // VGL 电压选择（0x21=-10.4V）
    ILI9806G_Write_Data(0xAB);  // VCOMH 电压（0xAB=3.0V）
    ILI9806G_Write_Data(0x60);  // VCOML 电压（0x60=-1.5V）
    ILI9806G_Write_Data(0x22);  // 行驱动电压等级（Row Drive Level）
    ILI9806G_Write_Data(0x22);  // 列驱动电压等级（Column Drive Level）
    ILI9806G_Write_Data(0x22);  // 冗余驱动电压 1
    ILI9806G_Write_Data(0x22);  // 冗余驱动电压 2
    ILI9806G_Write_Data(0x22);  // 冗余驱动电压 3

    /*=============== 4. 电压配置 ================*/
    ILI9806G_Write_Cmd(0xC7);   // VCOM 电压调整命令
    ILI9806G_Write_Data(0x6F);  // VCOM 值=1.275V（公式：0x6F*0.01875）

    ILI9806G_Write_Cmd(0xED);   // 电压调节器使能
    ILI9806G_Write_Data(0x7F);  // 内部稳压器启用（bit7=1）
    ILI9806G_Write_Data(0x0F);  // AVDD 电压等级（0x0F=5.0V）
    ILI9806G_Write_Data(0x00);  // 保留位

    /*=============== 5. 电源管理 ================*/
    ILI9806G_Write_Cmd(0xC0);   // 电源控制 1
    ILI9806G_Write_Data(0x37);  // BT 电压设置（0x37=3.3V）
    ILI9806G_Write_Data(0x0B);  // VSP 电压（0x0B=6.0V）
    ILI9806G_Write_Data(0x0A);  // VSN 电压（0x0A=-6.0V）

    ILI9806G_Write_Cmd(0xFC);   // LVGL 电压设置
    ILI9806G_Write_Data(0x0A);  // 低电压栅极驱动级别（0x0A=2.4V）

    /*=============== 6. 工程模式配置 ================*/
    ILI9806G_Write_Cmd(0xDF);   // 工程模式设置
    ILI9806G_Write_Data(0x00);  // 测试模式禁用
    ILI9806G_Write_Data(0x00);  // 保留位 1
    ILI9806G_Write_Data(0x00);  // 保留位 2
    ILI9806G_Write_Data(0x00);  // 保留位 3
    ILI9806G_Write_Data(0x00);  // 保留位 4
    ILI9806G_Write_Data(0x20);  // 工厂校准标志（0x20=启用）

    /*=============== 7. 显示时序配置 ================*/
    ILI9806G_Write_Cmd(0xF3);   // DVDD 电压设置
    ILI9806G_Write_Data(0x74);  // 数字电源电压（0x74=1.8V）

    ILI9806G_Write_Cmd(0xB4);   // 显示反转控制
    ILI9806G_Write_Data(0x00);  // 反转模式（0=正常）
    ILI9806G_Write_Data(0x00);  // 反转行数（全屏）
    ILI9806G_Write_Data(0x00);  // 反转间隔周期

    ILI9806G_Write_Cmd(0xF7);   // 分辨率设置
    ILI9806G_Write_Data(0x8A);  // 480x800 分辨率标志（0x8A）
    ILI9806G_Write_Cmd(0xB1);   // 帧率控制
    ILI9806G_Write_Data(0x00);  // 分频器低字节（CLK Divider LSB）
    ILI9806G_Write_Data(0x12);  // 帧周期（0x12+1)*8=152 时钟周期
    ILI9806G_Write_Data(0x13);  // 行周期（0x13+1=20 时钟周期）

    ILI9806G_Write_Cmd(0xF2);   // 面板时序控制
    ILI9806G_Write_Data(0x80);  // HSYNC 前肩（0x80=128 clocks）
    ILI9806G_Write_Data(0x5B);  // HSYNC 脉冲宽度（0x5B=91 clocks）
    ILI9806G_Write_Data(0x40);  // HSYNC 后肩（0x40=64 clocks）
    ILI9806G_Write_Data(0x28);  // VSYNC 时序（0x28=40 lines）

    ILI9806G_Write_Cmd(0xC1);   // 电源控制 2
    ILI9806G_Write_Data(0x17);  // 模拟电路偏置电流（0x17=23uA）
    ILI9806G_Write_Data(0x7D);  // 参考电流校准（0x7D=125%）
    ILI9806G_Write_Data(0x7A);  // 温度补偿系数（0x7A=122）
    ILI9806G_Write_Data(0x20);  // 电源稳定时间（0x20=32ms）

    /*=============== 8. 伽马校正 ================*/
    // 正极性伽马曲线（16 参数）
    ILI9806G_Write_Cmd(0xE0);
    ILI9806G_Write_Data(0x00);  // VP0（0.00V 基准）
    ILI9806G_Write_Data(0x11);  // VP1（Gamma 1 红色分量）
    ILI9806G_Write_Data(0x1C);  // VP2（Gamma 1 绿色分量）
    ILI9806G_Write_Data(0x0E);  // VP3（Gamma 1 蓝色分量）
    ILI9806G_Write_Data(0x0F);  // VP4（Gamma 2 红色分量）
    ILI9806G_Write_Data(0x0C);  // VP5（Gamma 2 绿色分量）
    ILI9806G_Write_Data(0xC7);  // VP6（Gamma 2 蓝色分量）
    ILI9806G_Write_Data(0x06);  // VP7（Gamma 3 红色分量）
    ILI9806G_Write_Data(0x06);  // VP8（Gamma 3 绿色分量）
    ILI9806G_Write_Data(0x0A);  // VP9（Gamma 3 蓝色分量）
    ILI9806G_Write_Data(0x10);  // VP10（Gamma 4 红色分量）
    ILI9806G_Write_Data(0x12);  // VP11（Gamma 4 绿色分量）
    ILI9806G_Write_Data(0x0A);  // VP12（Gamma 4 蓝色分量）
    ILI9806G_Write_Data(0x10);  // VP13（Gamma 5 红色分量）
    ILI9806G_Write_Data(0x02);  // VP14（Gamma 5 绿色分量）
    ILI9806G_Write_Data(0x00);  // VP15（Gamma 5 蓝色分量）

    // 负极性伽马曲线（16 参数）
    ILI9806G_Write_Cmd(0xE1);
    ILI9806G_Write_Data(0x00);  // VN0（0.00V 基准）
    ILI9806G_Write_Data(0x12);  // VN1（Gamma 1 红色分量）
    ILI9806G_Write_Data(0x18);  // VN2（Gamma 1 绿色分量）
    ILI9806G_Write_Data(0x0C);  // VN3（Gamma 1 蓝色分量）
    ILI9806G_Write_Data(0x0F);  // VN4（Gamma 2 红色分量）
    ILI9806G_Write_Data(0x0A);  // VN5（Gamma 2 绿色分量）
    ILI9806G_Write_Data(0x77);  // VN6（Gamma 2 蓝色分量）
    ILI9806G_Write_Data(0x06);  // VN7（Gamma 3 红色分量）
    ILI9806G_Write_Data(0x07);  // VN8（Gamma 3 绿色分量）
    ILI9806G_Write_Data(0x0A);  // VN9（Gamma 3 蓝色分量）
    ILI9806G_Write_Data(0x0E);  // VN10（Gamma 4 红色分量）
    ILI9806G_Write_Data(0x0B);  // VN11（Gamma 4 绿色分量）
    ILI9806G_Write_Data(0x10);  // VN12（Gamma 4 蓝色分量）
    ILI9806G_Write_Data(0x1D);  // VN13（Gamma 5 红色分量）
    ILI9806G_Write_Data(0x17);  // VN14（Gamma 5 绿色分量）
    ILI9806G_Write_Data(0x00);  // VN15（Gamma 5 蓝色分量）

    /*=============== 9. 最终显示控制 ================*/
    ILI9806G_Write_Cmd(0x35);   // 撕裂效应控制
    ILI9806G_Write_Data(0x00);  // 垂直同步模式（0=禁用）

    ILI9806G_Write_Cmd(0x3A);   // 像素格式设置
    ILI9806G_Write_Data(0x55);  // 16 位/像素（RGB565）

    ILI9806G_Write_Cmd(0x11);  // 退出睡眠模式
    DEBUG_DELAY();             // 等待电源稳定（120ms）
    ILI9806G_Write_Cmd(0x29);  // 开启显示
}

/**
 * @brief 设置 ILI9806G 的 GRAM 的扫描方向
 * @param ucOption ：选择 GRAM 的扫描方向
 *     @arg 0-7 :参数可选值为 0-7 这八个方向
 *
 *        ！！！其中 0、3、5、6 模式适合从左至右显示文字，
 *                               不推荐使用其它模式显示文字其它模式显示文字会有镜像效果
 *
 *        其中 0、2、4、6 模式的 X 方向像素为 480，Y 方向像素为 854
 *        其中 1、3、5、7 模式下 X 方向像素为 854，Y 方向像素为 480
 *
 *        其中 6 模式为大部分液晶例程的默认显示方向
 *        其中 3 模式为摄像头例程使用的方向
 *        其中 0 模式为 BMP 图片显示例程使用的方向
 *
 * @retval 无
 * @note 坐标图例：A 表示向上，V 表示向下，<表示向左，>表示向右
                                        X 表示 X 轴，Y 表示 Y 轴

------------------------------------------------------------
模式 0：      .   模式 1：       .   模式 2：    .   模式 3：
        A     .           A      .   A          .   A
        |     .           |      .   |          .   |
        Y     .           X      .   Y          .   X
        0     .           1      .   2          .   3
<--- X0 o     .   <----Y1 o      .   o 2X--->   .   o 3Y--->
------------------------------------------------------------
模式 4：      .   模式 5：       .   模式 6：    .   模式 7：
<--- X4 o     .   <--- Y5 o      .   o 6X--->   .   o 7Y--->
        4     .           5      .   6          .   7
        Y     .           X      .   Y          .   X
        |     .           |      .   |          .   |
        V     .           V      .   V          .   V
 *******************************************************/
void ILI9806G_GramScan(uint8_t ucOption)
{
    //参数检查，只可输入 0-7
    if (ucOption > 7)
        return;

    //根据模式更新 LCD_SCAN_MODE 的值，主要用于触摸屏选择计算参数
    LCD_SCAN_MODE = ucOption;
    //根据模式更新 XY 方向的像素宽度
    if (ucOption % 2 == 0)
    {
        //0 2 4 6 模式下 X 方向像素宽度为 480，Y 方向为 854
        LCD_X_LENGTH = ILI9806G_LESS_PIXEL;
        LCD_Y_LENGTH = ILI9806G_MORE_PIXEL;
    }
    else
    {
        //1 3 5 7 模式下 X 方向像素宽度为 854，Y 方向为 480
        LCD_X_LENGTH = ILI9806G_MORE_PIXEL;
        LCD_Y_LENGTH = ILI9806G_LESS_PIXEL;
    }

    //0x36 命令参数的高 3 位可用于设置 GRAM 扫描方向
    ILI9806G_Write_Cmd(0x36);
    ILI9806G_Write_Data(0x00 |
                        (ucOption << 5));  //根据 ucOption 的值设置 LCD 参数，共 0-7 种模式
    ILI9806G_Write_Cmd(CMD_SetCoordinateX);
    ILI9806G_Write_Data(0x00);                             /* x 起始坐标高 8 位 */
    ILI9806G_Write_Data(0x00);                             /* x 起始坐标低 8 位 */
    ILI9806G_Write_Data(((LCD_X_LENGTH - 1) >> 8) & 0xFF); /* x 结束坐标高 8 位*/
    ILI9806G_Write_Data((LCD_X_LENGTH - 1) & 0xFF);        /* x 结束坐标低 8 位 */

    ILI9806G_Write_Cmd(CMD_SetCoordinateY);
    ILI9806G_Write_Data(0x00);                             /* y 起始坐标高 8 位 */
    ILI9806G_Write_Data(0x00);                             /* y 起始坐标低 8 位 */
    ILI9806G_Write_Data(((LCD_Y_LENGTH - 1) >> 8) & 0xFF); /* y 结束坐标高8 位 */
    ILI9806G_Write_Data((LCD_Y_LENGTH - 1) & 0xFF);        /* y 结束坐标低 8 位 */

    /* write gram start */
    ILI9806G_Write_Cmd(CMD_SetPixel);
}

/************************************************************************ **
函数功能：清空指定窗口区域为背景色
颜色控制：
- 使用 CurrentBackColor 变量，需通过 LCD_SetBackColor()设置
- 典型清屏操作：ILI9806G_Clear(0,0,800,480)
************************************************************************* */
void ILI9806G_Clear(uint16_t usX, uint16_t usY, uint16_t usWidth, uint16_t usHeight)
{
    ILI9806G_OpenWindow(usX, usY, usWidth, usHeight);          // 设置操作窗口
    ILI9806G_FillColor(usWidth * usHeight, CurrentBackColor);  // 填充背景色
}

/************************************************************************ **
函数功能：背光控制（支持 PWM 调光扩展）
参数说明：
enumState - 背光状态
  ENABLE : 3.3V 驱动背光（最大亮度）
  DISABLE: 0V 关闭背光
硬件连接：
- BK 引脚通常连接 MOS 管或驱动 IC 控制背光 LED 电流
- 最大驱动电流需根据背光板参数设计（典型值 100mA）
************************************************************************* */
void ILI9806G_BackLed_Control(FunctionalState enumState)
{
    if (enumState)
        GPIO_SetBits(ILI9806G_BK_PORT, ILI9806G_BK_PIN);  // 高电平开启
    else
        GPIO_ResetBits(ILI9806G_BK_PORT, ILI9806G_BK_PIN);  // 低电平关闭
}
```

##### 第一层：顶层调用意图和作用

**✅ 函数目标**

`ILI9806G_Init()` 是一个完整的 LCD 初始化流程封装函数，其作用为：

- 对 STM32 FSMC 接口与 ILI9806G 显示模组进行配置；
- 使能所有引脚功能、时序接口与寄存器设置；
- 初始化显示方向、清屏、点亮背光。

**应用场景**

适用于图形化嵌入式用户界面系统（GUI） 的屏幕底层驱动初始化，如工业 HMI、人机交互面板、信息显示终端等。

##### 第二层：中层初始化逻辑流程（按步骤分解）

**步骤 1：引脚初始化 `ILI9806G_GPIO_Config()`**

- 初始化 FSMC 16 位数据线 D0-D15；
- 配置控制线：CS、WR、RD、DC、RST、BK；
- 设置为复用功能（AF12）+ 上拉 + 高速模式；
- 复位与背光为普通推挽输出。

**步骤 2：FSMC 控制器配置 `ILI9806G_FSMC_Config()`**

- 启用 FSMC 外设时钟；
- 设置 NOR/SRAM 模式下的时序结构体参数（地址建立/数据保持时间）；
- 配置数据总线宽度为 16 位；
- 启用写操作，禁用突发、包裹、扩展等特性；
- 绑定 `FSMC_Bank1_NORSRAMx`（LCD 所连接的内存块）并使能。

**步骤 3：硬件复位 `ILI9806G_Rst()`**

- 拉低 RST 引脚 ≥10μs → 延时；
- 释放 RST → 延时；
- 避免复位不彻底或初始化失败。

**步骤 4：写入寄存器配置 `ILI9806G_REG_Config()`**

**分为多个寄存器段落配置：**

**1. 扩展命令集激活**

**2. 接口模式设置（18 位 RGB）**

**3. 栅极时序参数（GIP）**

**4. 电源和电压配置（VGH/VGL/VCOM/VSP 等）**

**5. 显示模式/分辨率/帧率**

**6. 伽马校准（正负极性）**

**7. 撕裂效应控制、像素格式、退出睡眠、开启显示**

**步骤 5：扫描方向设置 `ILI9806G_GramScan()`**

- 通过 `0x36` 寄存器设置 GRAM 扫描方向；
- 匹配默认竖屏（模式 6）显示；
- 更新 `LCD_X_LENGTH` 和 `LCD_Y_LENGTH`；
- 设置 GRAM 地址窗口。

**步骤 6：清屏 `ILI9806G_Clear()`**

- 调用 `ILI9806G_OpenWindow()` 定义全屏矩形区域；
- 用当前背景色（默认黑色）填满该区域。

**步骤 7：开启背光 `ILI9806G_BackLed_Control(ENABLE)`**

- 拉高 BK 引脚控制 MOS 管或电流驱动芯片；
- 点亮 LCD 背光灯，完成用户可视化启用。

##### 第三层：底层寄存器机制详解

**FSMC 控制器配置寄存器**

**关键结构体：**

- `FSMC_NORSRAMTimingInitTypeDef` 控制建立/保持/数据时序
- `FSMC_NORSRAMInitTypeDef` 配置数据宽度、写模式、时钟极性等

**相关寄存器映射：**

- `FSMC_BTRx`: 设置 NOR 时序；
- `FSMC_BCRx`: 存储器块控制；
- 映射后，LCD 的数据命令通过 FSMC 接口直接映射为写存储器操作。

**显示控制器寄存器命令**

**常用控制命令：**

| 寄存器命令 | 功能说明 | 示例值 |
| --- | --- | --- |
| 0xFF | 扩展命令启动 | 0xFF 0x98 0x06 |
| 0x36 | 扫描方向控制 | `<<5`方式设定 |
| 0x3A | 像素格式 | 0x55 = RGB565 |
| 0x11 | 退出睡眠 | 无参数 |
| 0x29 | 开启显示 | 无参数 |

伽马调节、时序设置、电源电压等都由一系列命令-数据对组成，顺序严格，部分命令用于匹配 TCON 模块内部驱动特性。

**GPIO 配置寄存器**

- 数据线 D0-D15 → MODER, AFR 设置为 AF12（FSMC）
- 控制线 RST, BK → MODER=输出, PUPDR=上拉, OSPEEDR=高速
- FSMC 控制线 NE1, NOE, NWE → 与 LCD 控制命令同步

##### 应用意义（为什么要这样做）

**显示系统启动的核心步骤**

LCD 是嵌入式系统重要的可视化输出接口，而 ILI9806G 属于并行接口 TFT 屏幕控制器，具有以下特性：

- 8080 接口：高带宽图像数据并行传输；
- 可定制分辨率、方向、颜色深度；
- 兼容 FSMC 硬件外设，提高显示效率。

**为什么用 FSMC + GPIO**

- FSMC 直通并行接口：比 SPI 快一个数量级，适合刷屏需求大；
- GPIO 控制背光、电源、复位，软硬件配合灵活性强；
- 初始化顺序严谨，能确保 LCD 启动稳定、显示无闪烁。

**扫描方向与触摸/图像一致性**

通过 `ILI9806G_GramScan()` 设置方向，可让显示内容与图像处理/触摸坐标系统对齐，支持横屏竖屏灵活切换。

#### 1.2.2.13 机器人型号选择

```c
/*----- 机器人型号选择 -----*/
// 根据电位器的档位判断需要适配的是哪一种型号的机器人，然后进行对应的参数初始化
Robot_Select();
```

```c
/************************************************************************ **
【函数名称】Robot_Select
【功能概述】车型选择及参数初始化主控函数
            - 通过电位器 ADC 值选择当前车型
            - 根据车型初始化运动学参数
            - 设置自检流程阶段参数
【硬件依赖】电位器模拟输入（需接 ADC 通道）
【车型范围】0-2 对应三种车型（麦克纳姆轮/四驱车/履带车）
************************************************************************* */
void Robot_Select(void)
{
    /* 电位器 ADC 值分段处理 */
    // 计算 ADC 分段阈值（2048 对应 12 位 ADC 满量程 4096 的一半）
    Divisor_Mode = 2048 / CAR_NUMBER + 2;  // CAR_NUMBER=6 时得 344

    // 获取电位器 ADC 值并计算车型编号（0-2）
    // 10 次采样取平均增强稳定性
    Car_Mode = (int)(Get_adc_Average(Potentiometer, 10) / Divisor_Mode);

    // 车型编号安全限制（当前最大支持 3 种车型）
    if (Car_Mode > 2)
        Car_Mode = 2;  // 强制限定在 0-2 范围内

    /* 车型参数初始化 */
    switch (Car_Mode)
    {
        case Mec_Car:                      // 麦克纳姆轮全向车型
            Robot_Init(MEC_wheelspacing,   // 轮距（半轮距值）
                       MEC_axlespacing,    // 轴距（半轴距值）
                       0,                  // 全向轮旋转半径（未使用）
                       HALL_60F,           // 霍尔编码器 60 线
                       Photoelectric_500,  // 光电编码 500 线
                       Mecanum_75);        // 麦克纳姆轮直径 75mm
            break;

        case FourWheel_Car:                       // 四驱差速车型
            Robot_Init(Four_Mortor_wheelSpacing,  // 四驱车轮距
                       Four_Mortor__axlespacing,  // 四驱车轴距
                       0,                         // 未使用参数
                       HALL_60F,                  // 霍尔编码器
                       Photoelectric_500,         // 光电编码
                       Black_WheelDiameter);      // 标准轮胎直径
            break;

        case Tank_Car:                     // 履带车型
            Robot_Init(Tank_wheelSpacing,  // 履带轮间距
                       0,                  // 轴距（履带车无轴距概念）
                       0, HALL_60F, Photoelectric_500,
                       Tank_WheelDiameter);  // 履带驱动轮直径
            break;
    }

    /* 自检流程阶段参数配置 */
    switch (Car_Mode)
    {
        case Mec_Car:           // 全向轮车型需要更多检测步骤
            CheckPhrase1 = 8;   // 第一阶段检测项数
            CheckPhrase2 = 14;  // 第二阶段检测项数
            break;
        case FourWheel_Car:  // 四驱车中等复杂度检测
            CheckPhrase1 = 8;
            CheckPhrase2 = 11;
            break;
        case Tank_Car:  // 履带车检测相对简单
            CheckPhrase1 = 4;
            CheckPhrase2 = 7;
            break;
    }
}

/************************************************************************ **
【函数名称】Get_adc_Average
【功能概述】采集多次 ADC 值求平均值函数
            - 根据指定的 ADC 通道采集多次 ADC 值
            - 计算并返回平均值
【输入参数】chn: ADC 通道
            times: 采集次数
【返回值】u16: AD 转换结果的平均值
【关键函数】Get_Adc: 单次 ADC 采样函数
            delay_ms: 毫秒级延时函数
************************************************************************* */
u16 Get_adc_Average(u8 chn, u8 times)
{
    u32 temp_val = 0;  // 累加 ADC 采样值
    u8 t;
    for (t = 0; t < times; t++)
    {
        temp_val += Get_Adc(chn);  // 采集一次 ADC 值并累加
        delay_ms(5);               // 每次采样后延时 5ms
    }
    return temp_val / times;  // 计算并返回平均值
}

/************************************************************************ **
【函数名称】Robot_Init
【功能概述】机器人运动学参数初始化
            - 存储机械结构参数
            - 计算运动控制关键参数
【核心参数】wheelspacing: 轮距（麦轮车为半轮距）
           axlespacing: 轴距（麦轮车为半轴距）
           tyre_diameter: 驱动轮直径（毫米）
************************************************************************* */
void Robot_Init(double wheelspacing,      // 轮距/半轮距(mm)
                float axlespacing,        // 轴距/半轴距(mm)
                float omni_turn_radiaus,  // 全向轮旋转半径(已弃用)
                float gearratio,          // 电机减速比
                float Accuracy,           // 编码器精度(线数)
                float tyre_diameter)      // 轮胎直径(mm)
{
    /* 机械结构参数存储 */
    Robot_Parament.WheelSpacing = wheelspacing;          // 轮距参数
    Robot_Parament.AxleSpacing = axlespacing;            // 轴距参数
    Robot_Parament.OmniTurnRadiaus = omni_turn_radiaus;  // 保留参数
    Robot_Parament.GearRatio = gearratio;                // 减速比(如 30:1=30)
    Robot_Parament.EncoderAccuracy = Accuracy;           // 编码器线数(PPR)
    Robot_Parament.WheelDiameter = tyre_diameter;        // 轮胎直径(mm)

    /* 运动控制关键参数计算 */
    // 编码器总精度 = 编码器倍数×线数×减速比（例：4×13 线×30=1560 脉冲/转）
    Encoder_precision =
        EncoderMultiples * Robot_Parament.EncoderAccuracy * Robot_Parament.GearRatio;

    // 轮胎周长 = π×直径 （转换为米单位需要/1000）
    Wheel_perimeter = Robot_Parament.WheelDiameter * PI;  // 单位：mm

    // 全局变量赋值（供其他模块调用）
    Wheel_spacing = Robot_Parament.WheelSpacing;         // 轮距全局访问
    Axle_spacing = Robot_Parament.AxleSpacing;           // 轴距全局访问
    Omni_turn_radiaus = Robot_Parament.OmniTurnRadiaus;  // 保留参数
}
```

##### 第一层：功能意图与应用场景

**✅ 总体目的**

`Robot_Select()` 的目标是：

- 自动检测机器人硬件型号（麦克纳姆轮、四驱车、履带车）；
- 根据电位器模拟输入（ADC 值）进行车型判断；
- 自动执行对应车型的运动参数初始化；
- 配置后续自检检测项数量（分阶段）。

**应用场景**

**适用于：**

- 通用主控平台支持多种底盘；
- 用一个程序部署多个机器人；
- 产品调试/产线测试/现场识别自动化建模。

##### 第二层：主流程结构图

```text
Robot_Select()
├── 电位器 ADC 分段识别车型（0~2）
├── switch(Car_Mode)
│ ├── 麦轮参数初始化
│ ├── 四驱车参数初始化
│ └── 履带车参数初始化
└── switch(Car_Mode)
    ├── 设置自检检测项数量 CheckPhrase1 & 2
```

##### 第三层：每个步骤详解

**1. 电位器采样与车型编号判定**

```c
Divisor_Mode = 2048 / CAR_NUMBER + 2;
Car_Mode = Get_adc_Average(Potentiometer, 10) / Divisor_Mode;
if(Car_Mode > 2) Car_Mode = 2;
```

- `Get_adc_Average()` 对指定 ADC 通道（电位器）采集 10 次并平均，提高稳定性。
- 12 位 ADC 最大值为 4096，取一半（2048）划分为 6 个分区（`CAR_NUMBER`=6）。

- 所得 ADC 平均值按比例划分得到 `Car_Mode`（0 ~ 2）。
- 限制最大值为 2，防止出现越界车型号。

**2. 车型运动参数初始化**

三种车型的物理结构、轮距轴距、编码器种类、轮胎直径均不同：

**麦克纳姆轮车（Mecanum）**

```c
Robot_Init(MEC_wheelspacing, MEC_axlespacing, 0, HALL_60F, Photoelectric_500, Mecanum_75);
```

- 特点：全向运动、复杂控制、常用于室内 AGV 等。
- 配置：轮距/轴距为半距，使用麦克纳姆轮（直径 75mm）。

**四驱差速车（`FourWheel_Car`）**

```c
Robot_Init(Four_Mortor_wheelSpacing, Four_Mortor__axlespacing, 0, HALL_60F, Photoelectric_500, Black_WheelDiameter);
```

- 特点：四个轮独立驱动，转弯需差速控制。
- 配置：标准轮胎，HALL 和光电双编码器。

**履带车（`Tank_Car`）**

```c
Robot_Init(Tank_wheelSpacing, 0, 0, HALL_60F, Photoelectric_500, Tank_WheelDiameter);
```

- 特点：无轴距，靠左右履带差速转向。
- 配置：仅轮距，轴距设为 0，履带驱动轮。

**3. 检测流程阶段项数设置**

不同车型所需自检内容不同，区分检测项数量：

| 车型 | CheckPhrase1 | CheckPhrase2 | 说明 |
| --- | --- | --- | --- |
| 麦克纳姆轮车 | 8 | 14 | 多维度控制需更多检测 |
| 四驱车 | 8 | 11 | 中等复杂度 |
| 履带车 | 4 | 7 | 简化结构 |

这两个变量用于后续系统自检逻辑，如电机/传感器/通信模块测试等。

##### 第四层：关联底层函数解析

**`Get_adc_Average()`**

```c
u16 Get_adc_Average(u8 chn, u8 times)
{
    u32 temp_val = 0;
    for (t = 0; t < times; t++)
    {
        temp_val += Get_Adc(chn);
        delay_ms(5);
    }
    return temp_val / times;
}
```

- 每次调用 `Get_Adc()` 采集一次 ADC 值；
- 每次延时 5ms 避免采样干扰；
- 平均值用于平滑电位器误差。

**`Robot_Init()`**

负责存储、计算并生成全局运动学参数：

**参数含义：**

- wheelspacing: 两侧轮距（对麦轮为半轮距）；
- axlespacing: 前后轴距（麦轮为半轴距）；
- `tyre_diameter`: 驱动轮直径；
- Accuracy: 编码器线数；
- gearratio: 减速比；
- `omni_turn_radiaus`: 保留字段，暂无使用。

**运控参数计算：**

```text
Encoder_precision = 编码器倍数 × 编码器线数 × 减速比
Wheel_perimeter = π × 轮胎直径
```

并将相关数据写入全局变量供控制器使用。

#### 1.2.2.14 编码器 ABCD 初始化

```c
/*----- 编码器初始化 -----*/
// 初始化编码器 A，用于读取电机 A 的实时速度
Encoder_Init_TIM2();

// 初始化编码器 B，用于读取电机 B 的实时速度
Encoder_Init_TIM3();

// 初始化编码器 C，用于读取电机 C 的实时速度
Encoder_Init_TIM4();

// 初始化编码器 D，用于读取电机 D 的实时速度
Encoder_Init_TIM5();
```

```c
/************************************************************************ **
函数功能：把 TIM2 初始化为编码器接口模式
入口参数：无
返回值：无
描述：本函数完成 TIM2 定时器的编码器接口模式配置，包含 GPIO 复用配置、定时器基本参数设置、
       编码器模式选择及中断使能。适用于 AB 相增量式编码器信号采集。
硬件依赖：PA15 和 PB3 引脚需连接编码器 AB 相输出信号线
配置特性：
- GPIO 复用为 TIM2 通道 1/2
- 无预分频（直接输入脉冲计数）
- 自动重装载值由 ENCODER_TIM_PERIOD 宏定义
- 使用编码器模式 3（TI1 和 TI2 边沿均触发计数）
- 开启定时器更新中断
************************************************************************* */
void Encoder_Init_TIM2(void)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;  // 定时器时基结构体
    TIM_ICInitTypeDef TIM_ICInitStructure;          // 输入捕获结构体
    GPIO_InitTypeDef GPIO_InitStructure;            // GPIO 初始化结构体
    /* 时钟使能配置 */
    RCC_AHB1PeriphClockCmd(MOTORA1_GPIO_CLK | MOTORA2_GPIO_CLK,
                           ENABLE);                   // 使能 GPIOA 和 GPIOB 时钟（PA15 和 PB3）
    RCC_APB1PeriphClockCmd(MOTORA1_ADC_CLK, ENABLE);  // 使能 TIM2 外设时钟（APB1 总线）

    /* PA15 配置（TIM2_CH1） */
    GPIO_InitStructure.GPIO_Pin = MOTORA1_PIN;          // 选择 PA15 引脚
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 高速模式（编码器信号需要快速响应）
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;        // 复用功能模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_OD;      // 开漏输出（兼容不同电平设备）
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;        // 上拉电阻使能（确保无信号时高电平）
    GPIO_Init(MOTORA1_PORT, &GPIO_InitStructure);       // 应用配置到 GPIOA

    /* PB3 配置（TIM2_CH2） */
    GPIO_InitStructure.GPIO_Pin = MOTORA2_PIN;     // 选择 PB3 引脚
    GPIO_Init(MOTORA2_PORT, &GPIO_InitStructure);  // 应用相同配置到 GPIOB

    /* 引脚复用功能配置 */
    GPIO_PinAFConfig(MOTORA1_PORT, MOTORA1_PIN_Source, MOTORA1_AF);
    // PA15 复用为 TIM2_CH1
    GPIO_PinAFConfig(MOTORA2_PORT, MOTORA2_PIN_Source, MOTORA2_AF);
    // PB3 复用为 TIM2_CH2

    /* 定时器时基参数初始化 */
    TIM_TimeBaseStructInit(&TIM_TimeBaseStructure);  // 加载默认时基参数
    TIM_TimeBaseStructure.TIM_Prescaler = 0x0;       // 预分频器清零（不分频）
    TIM_TimeBaseStructure.TIM_Period =
        ENCODER_TIM_PERIOD;  // 自动重装载值（根据编码器分辨率设定）
    TIM_TimeBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;      // 时钟分频因子为 1
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;  // 向上计数模式
    TIM_TimeBaseInit(MOTORA1_ID, &TIM_TimeBaseStructure);        // 初始化 TIM2 时基单元

    /* 编码器接口配置 */
    TIM_EncoderInterfaceConfig(MOTORA1_ID,
                               TIM_EncoderMode_TI12,    // 编码器模式 3（TI1 和 TI2 边沿均触发）
                               TIM_ICPolarity_Rising,   // 通道 1 上升沿有效
                               TIM_ICPolarity_Rising);  // 通道 2 上升沿有效

    /* 输入捕获参数配置 */
    TIM_ICStructInit(&TIM_ICInitStructure);        // 加载默认输入捕获参数
    TIM_ICInitStructure.TIM_ICFilter = 0;          // 输入滤波器关闭（最大响应速度）
    TIM_ICInit(MOTORA1_ID, &TIM_ICInitStructure);  // 应用输入捕获配置

    /* 启动定时器 */
    TIM_SetCounter(MOTORA1_ID, 0);  // 计数器归零（初始位置校准）
    TIM_Cmd(MOTORA1_ID, ENABLE);    // 使能 TIM2 计数器
}

/************************************************************************ **
函数功能：把 TIM3 初始化为编码器接口模式
入口参数：无
返回值：无
描述：本函数配置 TIM3 定时器为编码器接口模式，适用于连接在 PB4/PB5 的编码器
硬件特性：
- 使用 PB4(TIM3_CH1)和 PB5(TIM3_CH2)
- 编码器模式 3（双沿计数）
- 100MHz GPIO 速度
- 上拉输入模式
- 无输入滤波
特殊说明：需确保 MOTORB1_ID 宏定义为 TIM3
************************************************************************* */
void Encoder_Init_TIM3(void)
{
    /* 与 TIM2 初始化结构相同（省略详细注释） */
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;
    TIM_ICInitTypeDef TIM_ICInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;

    RCC_AHB1PeriphClockCmd(MOTORB1_GPIO_CLK, ENABLE);  // 使能 GPIOB 时钟
    RCC_APB1PeriphClockCmd(MOTORB1_ADC_CLK, ENABLE);   // 使能 TIM3 时钟

    GPIO_InitStructure.GPIO_Pin = MOTORB1_PIN | MOTORB2_PIN;  // PB4 和 PB5
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;
    GPIO_InitStructure.GPIO_OType = GPIO_OType_OD;
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;
    GPIO_Init(MOTORB1_PORT, &GPIO_InitStructure);

    GPIO_PinAFConfig(MOTORB1_PORT, MOTORB1_PIN_Source, MOTORB1_AF);
    // PB4 复用为 TIM3_CH1
    GPIO_PinAFConfig(MOTORB2_PORT, MOTORB2_PIN_Source, MOTORB2_AF);
    // PB5 复用为 TIM3_CH2

    TIM_TimeBaseStructInit(&TIM_TimeBaseStructure);
    TIM_TimeBaseStructure.TIM_Prescaler = 0x0;
    TIM_TimeBaseStructure.TIM_Period = ENCODER_TIM_PERIOD;
    TIM_TimeBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;
    TIM_TimeBaseInit(MOTORB1_ID, &TIM_TimeBaseStructure);

    TIM_EncoderInterfaceConfig(MOTORB1_ID, TIM_EncoderMode_TI12, TIM_ICPolarity_Rising,
                               TIM_ICPolarity_Rising);
    TIM_ICStructInit(&TIM_ICInitStructure);
    TIM_ICInitStructure.TIM_ICFilter = 0;
    TIM_ICInit(MOTORB1_ID, &TIM_ICInitStructure);

    TIM_SetCounter(MOTORB1_ID, 0);
    TIM_Cmd(MOTORB1_ID, ENABLE);
}

/************************************************************************ **
函数功能：把 TIM4 初始化为编码器接口模式
入口参数：无
返回值：无
注意事项：
1. 需确认 MOTORC1_PORT 对应正确的 GPIO 组（如 PB6/PB7）
2. ENCODER_TIM_PERIOD 应根据编码器线数设定（例：1000 线编码器建议设为4000）
3. 开漏输出模式可防止总线冲突
4. 上拉电阻确保引脚默认高电平
************************************************************************* */
void Encoder_Init_TIM4(void)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;
    TIM_ICInitTypeDef TIM_ICInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;

    RCC_AHB1PeriphClockCmd(MOTORC1_GPIO_CLK, ENABLE);  // 使能 GPIOB 时钟
    RCC_APB1PeriphClockCmd(MOTORC1_ADC_CLK, ENABLE);   // 使能 TIM4 时钟

    GPIO_InitStructure.GPIO_Pin = MOTORC1_PIN | MOTORC2_PIN;  // PB6 和 PB7
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;
    GPIO_InitStructure.GPIO_OType = GPIO_OType_OD;
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;
    GPIO_Init(MOTORC1_PORT, &GPIO_InitStructure);

    GPIO_PinAFConfig(MOTORC1_PORT, MOTORC1_PIN_Source, MOTORC1_AF);  //PB6 复用为 TIM4_CH1
    GPIO_PinAFConfig(MOTORC2_PORT, MOTORC2_PIN_Source, MOTORC2_AF);  //PB7 复用为 TIM4_CH2

    TIM_TimeBaseStructInit(&TIM_TimeBaseStructure);
    TIM_TimeBaseStructure.TIM_Prescaler = 0x0;
    TIM_TimeBaseStructure.TIM_Period = ENCODER_TIM_PERIOD;
    TIM_TimeBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;
    TIM_TimeBaseInit(MOTORC1_ID, &TIM_TimeBaseStructure);

    TIM_EncoderInterfaceConfig(MOTORC1_ID, TIM_EncoderMode_TI12, TIM_ICPolarity_Rising,
                               TIM_ICPolarity_Rising);
    TIM_ICStructInit(&TIM_ICInitStructure);
    TIM_ICInitStructure.TIM_ICFilter = 0;
    TIM_ICInit(MOTORC1_ID, &TIM_ICInitStructure);

    TIM_SetCounter(MOTORC1_ID, 0);
    TIM_Cmd(MOTORC1_ID, ENABLE);
}

/************************************************************************ **
函数功能：把 TIM5 初始化为编码器接口模式
入口参数：无
返回值：无
硬件配置：
- 使用 TIM5 作为正交编码器接口
- 引脚配置：MOTORD1_PIN 和 MOTORD2_PIN（具体引脚由宏定义决定）
- 工作模式：编码器模式 3（TI1 和 TI2 边沿均计数）
- 计数器周期：ENCODER_TIM_PERIOD
注意事项：
1. GPIO 需预先配置为复用功能模式
2. 需要确保 MOTORD1_ID 宏正确定义为 TIM5
3. 使用前需在头文件定义 ENCODER_TIM_PERIOD 值
************************************************************************* */
void Encoder_Init_TIM5(void)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;  // 定时器时基结构体
    TIM_ICInitTypeDef TIM_ICInitStructure;          // 输入捕获结构体
    GPIO_InitTypeDef GPIO_InitStructure;            // GPIO 配置结构体

    /* 外设时钟使能 */
    RCC_AHB1PeriphClockCmd(MOTORD1_GPIO_CLK, ENABLE);  // 使能 GPIO 端口时钟（PB 组）
    RCC_APB1PeriphClockCmd(MOTORD1_ADC_CLK, ENABLE);   // 使能 TIM5 时钟（APB1 总线）

    /* 引脚复用配置（需在 GPIO 初始化前设置） */
    GPIO_PinAFConfig(MOTORD1_PORT, MOTORD1_PIN_Source,
                     MOTORD1_AF);  //将 MOTORD1_PIN 复用为 TIM5_CH1
    GPIO_PinAFConfig(MOTORD2_PORT, MOTORD2_PIN_Source,
                     MOTORD2_AF);  //将 MOTORD2_PIN 复用为 TIM5_CH2

    /* GPIO 端口配置 */
    GPIO_InitStructure.GPIO_Pin =
        MOTORD1_PIN | MOTORD2_PIN;                     // 同时配置两个编码器输入引脚 PA10,PA1
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;  // 中速模式（满足编码器信号要求）
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;       // 复用功能模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_OD;     // 开漏输出（防止总线冲突）
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;       // 上拉电阻使能（保证默认高电平）
    GPIO_Init(MOTORD1_PORT, &GPIO_InitStructure);      // 应用配置到指定 GPIO端口

    /* 定时器基本参数配置 */
    TIM_TimeBaseStructInit(&TIM_TimeBaseStructure);          // 加载默认时基参数
    TIM_TimeBaseStructure.TIM_Prescaler = 0x0;               // 预分频器清零（直接使用输入频率）
    TIM_TimeBaseStructure.TIM_Period = ENCODER_TIM_PERIOD;   // 自动重装载值（决定计数范围）
    TIM_TimeBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;  // 时钟分频因子为 1（不分频）
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;  // 向上计数模式
    TIM_TimeBaseInit(MOTORD1_ID, &TIM_TimeBaseStructure);        // 初始化 TIM5 时基单元

    /* 编码器接口模式配置 */
    TIM_EncoderInterfaceConfig(
        MOTORD1_ID,              // 选择 TIM5
        TIM_EncoderMode_TI12,    // 编码器模式 3（TI1 和 TI2 边沿均触发计数）
        TIM_ICPolarity_Rising,   // 通道 1 上升沿有效
        TIM_ICPolarity_Rising);  // 通道 2 上升沿有效

    /* 输入捕获参数初始化 */
    TIM_ICStructInit(&TIM_ICInitStructure);        // 加载默认输入捕获参数
    TIM_ICInitStructure.TIM_ICFilter = 0;          // 无输入滤波（最大响应速度）
    TIM_ICInit(MOTORD1_ID, &TIM_ICInitStructure);  // 应用输入捕获配置

    /* 启动计数器 */
    TIM_SetCounter(MOTORD1_ID, 0);  // 计数器归零（初始化位置）
    TIM_Cmd(MOTORD1_ID, ENABLE);    // 使能 TIM5 计数器
}

/**
  * @brief 初始化 TIM 定时器时基单元
  * @param TIMx: 定时器外设指针，范围 TIM1-TIM14
  * @param TIM_TimeBaseInitStruct: 时基配置结构体指针，包含以下配置项：
  *         - TIM_CounterMode: 计数器模式（上/下/中央对齐）
  *         - TIM_ClockDivision: 时钟分频因子
  *         - TIM_Period: 自动重装载值（ARR）
  *         - TIM_Prescaler: 预分频值（PSC）
  *         - TIM_RepetitionCounter: 重复计数器值（仅高级定时器有效）
  * @retval 无
  *
  * @功能说明：
  * 本函数完成定时器的核心配置，包含五部分操作：
  * 1. 配置计数器工作模式（CR1 寄存器）
  * 2. 设置时钟分频（CR1 寄存器）
  * 3. 写入自动重载值（ARR 寄存器）
  * 4. 设置预分频值（PSC 寄存器）
  * 5. 配置重复计数器（高级定时器 RCR 寄存器）
  * 6. 触发立即更新事件（EGR 寄存器）
  *
  * @特别说明：
  * - 基本定时器（TIM6/7）不支持计数器模式配置
  * - 重复计数器仅 TIM1/TIM8 有效
  */
void TIM_TimeBaseInit(TIM_TypeDef *TIMx, TIM_TimeBaseInitTypeDef *TIM_TimeBaseInitStruct)
{
    uint16_t tmpcr1 = 0;  // 临时寄存器，用于批量修改 CR1 设置

    /* Check the parameters */
    /* 三层参数验证确保配置安全 */
    assert_param(IS_TIM_ALL_PERIPH(TIMx));  // 验证定时器实例有效性
    assert_param(
        IS_TIM_COUNTER_MODE(TIM_TimeBaseInitStruct - > TIM_CounterMode));     // 验证计数模式
    assert_param(IS_TIM_CKD_DIV(TIM_TimeBaseInitStruct->TIM_ClockDivision));  //验证时钟分频值

    tmpcr1 = TIMx->CR1;  // 获取当前 CR1 寄存器值

    /* 处理计数器模式配置 */
    /* 仅适用于通用/高级定时器（TIM1-5,8），基本定时器无此功能 */
    if ((TIMx == TIM1) || (TIMx == TIM8) || (TIMx == TIM2) || (TIMx == TIM3) ||
        (TIMx == TIM4) || (TIMx == TIM5))
    {
        /* Select the Counter Mode */
        /* 二进制操作步骤：
       1. 清除方向位(DIR)和中央对齐模式选择位(CMS)
       2. 写入新的计数模式 */
        tmpcr1 &= (uint16_t)(~(TIM_CR1_DIR | TIM_CR1_CMS));           // 清空原模式位
        tmpcr1 |= (uint32_t)TIM_TimeBaseInitStruct->TIM_CounterMode;  // 置入新模式
    }

    /* 配置时钟分频参数 */
    /* 基本定时器（TIM6/7）不包含时钟分频功能 */
    if ((TIMx != TIM6) && (TIMx != TIM7))
    {
        /* Set the clock division */
        /* 操作原理：
       - CKD[1:0]位控制采样频率
       - 清空原分频设置后写入新值 */
        tmpcr1 &= (uint16_t)(~TIM_CR1_CKD);                             // 清除原分频设置
        tmpcr1 |= (uint32_t)TIM_TimeBaseInitStruct->TIM_ClockDivision;  // 设置新分频
    }

    TIMx->CR1 = tmpcr1;  // 将修改后的配置写回 CR1 寄存器

    /* 配置自动重载寄存器 */
    /* ARR 值决定定时周期，与 PSC 配合计算公式：
     定时周期 = (ARR+1)*(PSC+1)/定时器时钟频率 */
    TIMx->ARR = TIM_TimeBaseInitStruct->TIM_Period;  // 写入自动重载值

    /* 配置预分频寄存器 */
    /* PSC 实现时钟分频，有效分频系数= PSC+1 */
    TIMx->PSC = TIM_TimeBaseInitStruct->TIM_Prescaler;  // 设置预分频系数

    /* 配置重复计数器（RCR） */
    /* 高级定时器特有功能，用于控制 PWM 重复更新次数 */
    if ((TIMx == TIM1) || (TIMx == TIM8))  // 仅处理高级定时器
    {
        /* Set the Repetition Counter value */
        TIMx->RCR = TIM_TimeBaseInitStruct->TIM_RepetitionCounter;  // 写入重复计数
    }

    /* Generate an update event to reload the Prescaler
     and the repetition counter(only for TIM1 and TIM8) value immediatly */
    /* 立即更新触发机制：
     通过写 EGR 寄存器的 UG 位，实现参数立即生效
     注意：该操作会生成更新事件，可能触发中断/DMA */
    TIMx->EGR = TIM_PSCReloadMode_Immediate;  // 强制立即更新
}

/**
  * @brief 配置定时器正交编码器接口（支持增量式编码器接入）
  * @param TIMx: 定时器实例，支持 TIM1-TIM5, TIM8,9,12
  * @param TIM_EncoderMode: 编码器模式，可选：
  *            @arg TIM_EncoderMode_TI1: 仅在 TI1 边沿计数
  *            @arg TIM_EncoderMode_TI2: 仅在 TI2 边沿计数
  *            @arg TIM_EncoderMode_TI12: 在 TI1 和 TI2 边沿计数（正交模式）
  * @param TIM_IC1Polarity: 通道 1 输入极性（上升沿/下降沿）
  * @param TIM_IC2Polarity: 通道 2 输入极性（上升沿/下降沿）
  * @retval 无
  * @note 编码器模式下计数器根据编码器信号自动增减
  */
void TIM_EncoderInterfaceConfig(TIM_TypeDef *TIMx, uint16_t TIM_EncoderMode,
                                uint16_t TIM_IC1Polarity, uint16_t TIM_IC2Polarity)
{
    uint16_t tmpsmcr = 0;
    uint16_t tmpccmr1 = 0;
    uint16_t tmpccer = 0;

    /* 四重参数验证 */
    assert_param(IS_TIM_LIST2_PERIPH(TIMx));             // 检查 TIM1-TIM5,8,9,12
    assert_param(IS_TIM_ENCODER_MODE(TIM_EncoderMode));  // 编码模式合法性检查
    assert_param(IS_TIM_IC_POLARITY(TIM_IC1Polarity));   // 通道 1 极性检查
    assert_param(IS_TIM_IC_POLARITY(TIM_IC2Polarity));   // 通道 2 极性检查

    /* 获取相关寄存器原始值用于位操作 */
    tmpsmcr = TIMx->SMCR;    // 从模式控制寄存器
    tmpccmr1 = TIMx->CCMR1;  // 捕获比较模式寄存器 1
    tmpccer = TIMx->CCER;    // 捕获比较使能寄存器

    /* 配置编码器模式（设置 SMCR 的 SMS 位域） */
    tmpsmcr &= (uint16_t)~TIM_SMCR_SMS;  // 清除 SMS 位（BIT[2:0]）
    tmpsmcr |= TIM_EncoderMode;          // 设置新编码模式（例：0x0001 为 TI1 计数）

    /* 配置 CCMR1 寄存器：
     - 通道 1 和通道 2 设置为输入模式
     - CC1S=01（通道 1 映射到 TI1 输入）
     - CC2S=01（通道 2 映射到 TI2 输入） */
    tmpccmr1 &= ((uint16_t)~TIM_CCMR1_CC1S) & ((uint16_t)~TIM_CCMR1_CC2S);  //清除原有配置
    tmpccmr1 |= TIM_CCMR1_CC1S_0 | TIM_CCMR1_CC2S_0;  // 设置 CC1S=01, CC2S=01

    /* 配置输入通道极性（设置 CCER 寄存器）：
     - CC1P 位控制通道 1 极性
     - CC2P 位控制通道 2 极性 */
    tmpccer &= ((uint16_t)~TIM_CCER_CC1P) & ((uint16_t)~TIM_CCER_CC2P);  // 清除原有极性
    tmpccer |= (uint16_t)(TIM_IC1Polarity | (TIM_IC2Polarity << 4));     // 组合极性配置

    /* 将配置写入寄存器 */
    TIMx->SMCR = tmpsmcr;    // 写入编码模式配置
    TIMx->CCMR1 = tmpccmr1;  // 写入输入通道映射配置
    TIMx->CCER = tmpccer;    // 写入输入极性配置
}

/**
  * @brief 初始化输入捕获配置结构体为默认值
  * @note 为 TIM_ICInitTypeDef 结构体提供安全默认配置：
  *         - 通道 1、上升沿触发、直接输入映射、无预分频、无滤波
  * @param TIM_ICInitStruct: 待初始化的输入捕获配置结构体指针
  * @retval 无
  * @warning 在调用 TIM_ICInit 前必须初始化该结构体
  */
void TIM_ICStructInit(TIM_ICInitTypeDef *TIM_ICInitStruct)
{
    /* 设置默认配置 */
    TIM_ICInitStruct->TIM_Channel = TIM_Channel_1;                 // 默认使用通道 1
    TIM_ICInitStruct->TIM_ICPolarity = TIM_ICPolarity_Rising;      // 上升沿触发
    TIM_ICInitStruct->TIM_ICSelection = TIM_ICSelection_DirectTI;  // 直接输入映射
    TIM_ICInitStruct->TIM_ICPrescaler = TIM_ICPSC_DIV1;            // 每个事件都捕获
    TIM_ICInitStruct->TIM_ICFilter = 0x00;                         // 无输入滤波
}

/**
  * @brief 初始化定时器输入捕获通道配置
  * @note 根据 TIM_ICInitTypeDef 结构体参数配置指定通道的输入捕获参数，
  *         包括极性、输入映射、滤波器和预分频器
  * @param TIMx: 定时器外设，支持 TIM1-TIM14（除 TIM6/7）
  * @param TIM_ICInitStruct: 输入捕获配置结构体指针，包含以下字段：
  *         - TIM_Channel: 通道选择（1-4）
  *         - TIM_ICPolarity: 输入极性（上升沿/下降沿/双沿）
  *         - TIM_ICSelection: 输入映射（直接/间接/TRC）
  *         - TIM_ICPrescaler: 捕获预分频（每 N 个事件捕获一次）
  *         - TIM_ICFilter: 输入滤波器值（0x0-0xF）
  * @retval 无
  * @warning 不同通道支持的定时器型号不同，需参考参考手册
  */
void TIM_ICInit(TIM_TypeDef *TIMx, TIM_ICInitTypeDef *TIM_ICInitStruct)
{
    /* 参数有效性验证 */
    assert_param(IS_TIM_LIST1_PERIPH(TIMx));                               // 基础定时器型号验证
    assert_param(IS_TIM_IC_POLARITY(TIM_ICInitStruct->TIM_ICPolarity));    // 输入极性校验
    assert_param(IS_TIM_IC_SELECTION(TIM_ICInitStruct->TIM_ICSelection));  // 输入映射校验
    assert_param(IS_TIM_IC_PRESCALER(TIM_ICInitStruct->TIM_ICPrescaler));  // 预分频系数校验
    assert_param(IS_TIM_IC_FILTER(TIM_ICInitStruct->TIM_ICFilter));        // 滤波器值校验

    /* 根据配置的通道号选择初始化路径 */
    if (TIM_ICInitStruct->TIM_Channel == TIM_Channel_1)
    {
        /* 通道 1 配置流程 */
        TI1_Config(TIMx,
                   TIM_ICInitStruct->TIM_ICPolarity,  // 配置 CCMR1 寄存器的IC1F/IC1PSC/CC1S 位
                   TIM_ICInitStruct->TIM_ICSelection, TIM_ICInitStruct->TIM_ICFilter);
        /* 设置输入捕获预分频器（CCMR1 寄存器的 IC1PSC 位） */
        TIM_SetIC1Prescaler(TIMx, TIM_ICInitStruct->TIM_ICPrescaler);
    }
    else if (TIM_ICInitStruct->TIM_Channel == TIM_Channel_2)
    {
        /* 通道 2 配置流程 */
        assert_param(IS_TIM_LIST2_PERIPH(TIMx));  // 验证 TIMx 是否支持通道 2
        TI2_Config(TIMx,
                   TIM_ICInitStruct->TIM_ICPolarity,  // 配置 CCMR1 寄存器的IC2F/IC2PSC/CC2S 位
                   TIM_ICInitStruct->TIM_ICSelection, TIM_ICInitStruct->TIM_ICFilter);
        /* 设置通道 2 预分频（CCMR1 寄存器的 IC2PSC 位） */
        TIM_SetIC2Prescaler(TIMx, TIM_ICInitStruct->TIM_ICPrescaler);
    }
    else if (TIM_ICInitStruct->TIM_Channel == TIM_Channel_3)
    {
        /* 通道 3 配置流程 */
        assert_param(IS_TIM_LIST3_PERIPH(TIMx));  // 验证 TIMx 是否支持通道 3
        TI3_Config(TIMx,
                   TIM_ICInitStruct->TIM_ICPolarity,  // 配置 CCMR2 寄存器的IC3F/IC3PSC/CC3S 位
                   TIM_ICInitStruct->TIM_ICSelection, TIM_ICInitStruct->TIM_ICFilter);
        /* 设置通道 3 预分频（CCMR2 寄存器的 IC3PSC 位） */
        TIM_SetIC3Prescaler(TIMx, TIM_ICInitStruct->TIM_ICPrescaler);
    }
    else
    {
        /* 通道 4 配置流程 */
        assert_param(IS_TIM_LIST3_PERIPH(TIMx));  // 验证 TIMx 是否支持通道 4
        TI4_Config(TIMx,
                   TIM_ICInitStruct->TIM_ICPolarity,  // 配置 CCMR2 寄存器的IC4F/IC4PSC/CC4S 位
                   TIM_ICInitStruct->TIM_ICSelection, TIM_ICInitStruct->TIM_ICFilter);
        /* 设置通道 4 预分频（CCMR2 寄存器的 IC4PSC 位） */
        TIM_SetIC4Prescaler(TIMx, TIM_ICInitStruct->TIM_ICPrescaler);
    }
}

/**
  * @brief 清除定时器状态标志位（硬件事件确认后清除）
  * @param TIMx: 定时器实例，支持 TIM1-TIM14 全系列
  * @param TIM_FLAG: 待清除的标志位组合，可同时清除多个标志
  * @retval 无
  * @warning SR 寄存器采用写 0 清除机制，必须使用位取反操作
  */
void TIM_ClearFlag(TIM_TypeDef *TIMx, uint16_t TIM_FLAG)
{
    /* 参数有效性验证 */
    assert_param(IS_TIM_ALL_PERIPH(TIMx));  // 检查 TIMx 是否合法定时器实例

    /* SR 寄存器写操作特性：
     - 写 1 无效果
     - 写 0 清除对应标志位
     - 必须使用位取反方式生成掩码 */
    TIMx->SR = (uint16_t)~TIM_FLAG;  // 示例：清除 Update 标志 TIM_FLAG=0x0001→ 写入 0xFFFE
}

/**
  * @brief 定时器中断源配置（控制特定事件的中断触发）
  * @param TIMx: 定时器实例，支持 TIM1-TIM14 全系列
  * @param TIM_IT: 中断类型，可选值：
  *            @arg TIM_IT_Update 更新中断
  *            @arg TIM_IT_CC1/2/3/4 捕获比较通道中断
  *            @arg TIM_IT_Trigger 触发中断
  *            @arg TIM_IT_Break 刹车中断(仅 TIM1/8)
  * @param NewState: 中断使能状态(ENABLE/DISABLE)
  * @retval 无
  * @note 实际中断使能需要配合 NVIC 配置
  * @warning 高频率中断可能引发系统负载问题
  */
void TIM_ITConfig(TIM_TypeDef *TIMx, uint16_t TIM_IT, FunctionalState NewState)
{
    /* 三重参数验证 */
    assert_param(IS_TIM_ALL_PERIPH(TIMx));        // 验证 TIM1-TIM14 有效性
    assert_param(IS_TIM_IT(TIM_IT));              // 检查中断类型合法性
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 状态参数校验

    if (NewState != DISABLE)
    {
        /* 使能指定中断源：置位 DIER 寄存器对应位 */
        TIMx->DIER |= TIM_IT;  // 位或操作，不影响其他中断使能状态
    }
    else
    {
        /* 禁用中断源：清除 DIER 寄存器对应位 */
        TIMx->DIER &= (uint16_t)~TIM_IT;  // 位与取反操作实现位清除
    }
}

/**
  * @brief 设置定时器计数器当前值
  * @param TIMx: 定时器实例（TIM1-TIM14）
  * @param Counter: 新的计数值（32 位范围）
  * @retval 无
  *
  * @注意：
  * - 直接写入 CNT 寄存器可能触发 UEV 事件
  * - 运行时修改需要同步考虑 ARR/PSC 配置
  */
void TIM_SetCounter(TIM_TypeDef *TIMx, uint32_t Counter)
{
    assert_param(IS_TIM_ALL_PERIPH(TIMx));  // 参数有效性验证

    /* 原子操作直接写入计数寄存器 */
    TIMx->CNT = Counter;  // 重置计数器为指定值
}

/**
  * @brief 使能/禁用定时器计数器
  * @param TIMx: 定时器实例（TIM1-TIM14）
  * @param NewState: 定时器工作状态（ENABLE-启动，DISABLE-停止）
  * @retval 无
  *
  * @控制逻辑：
  * - 使能时：立即开始计数，CNT 值从当前值开始变化
  * - 禁用时：停止计数，保持当前 CNT 值
  * - 状态切换不影响其他配置（ARR/PSC 等保持原值）
  *
  * @注意事项：
  * 重复调用使能不会重置计数器，需配合 TIM_SetCounter 使用
  */
void TIM_Cmd(TIM_TypeDef *TIMx, FunctionalState NewState)
{
    /* Check the parameters */
    assert_param(IS_TIM_ALL_PERIPH(TIMx));        // 校验设备实例
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 状态参数检查

    if (NewState != DISABLE)
    {
        /* 启动定时器计数器 */
        TIMx->CR1 |= TIM_CR1_CEN;  // 设置 CR1[0]位
                                   /* 计数器从当前 CNT 值开始递增/递减 */
    }
    else
    {
        /* 停止定时器计数器 */
        TIMx->CR1 &= (uint16_t)~TIM_CR1_CEN;  // 清除 CR1[0]位
                                              /* CNT 值保持最后状态，外设时钟保持供电 */
    }
}
```

##### 第一层：顶层调用意图和作用

**目标功能**

将 TIM2~TIM5 定时器配置为正交编码器接口模式，用于采集电机 A~D 的实时速度与方向信息。

**应用场景**

此初始化广泛用于多轮式机器人、麦克纳姆轮车、差速车等系统，通过读取电机编码器的 AB 相脉冲：

- 实现精确速度控制（闭环调速）；
- 支撑位置估计（里程计）；
- 作为 PID 控制系统的输入信号。

##### 第二层：中层初始化逻辑流程（按步骤分解）

每个函数（如 `Encoder_Init_TIM2()`）的初始化流程如下：

**步骤概述：**

| 步骤 | 操作内容 | 说明 |
| --- | --- | --- |
| ① | 开启 GPIO & TIM 时钟 | 使用 RCC_AHB1PeriphClockCmd()、RCC_APB1PeriphClockCmd() 开启 GPIO 和 TIM 外设时钟 |
| ② | 配置 GPIO 引脚 | 将编码器 A/B 相引脚设置为复用模式 + 开漏 + 上拉 |
| ③ | 配置引脚复用功能 | 使用 GPIO_PinAFConfig() 将引脚映射为 TIMx 通道 |
| ④ | 设置定时器基础参数 | 配置 TIMx，无预分频、计数模式及周期 ENCODER_TIM_PERIOD |
| ⑤ | 配置编码器模式 | 使用 TIM_EncoderMode_TI12，A/B 相均参与编码器计数 |
| ⑥ | 初始化输入捕获参数 | 配置输入捕获参数，当前关闭数字滤波器，采用直接输入 |
| ⑦ | 启动定时器 | 使用 TIM_SetCounter() 将计数器归零，再通过 TIM_Cmd() 启动定时器 |

##### 第三层：底层寄存器机制详解

每个初始化函数的配置最终体现在 STM32 的定时器与 GPIO 寄存器中。

**编码器模式相关寄存器配置**

| 寄存器 | 关键位 | 配置说明 |
| --- | --- | --- |
| TIMx->SMCR | SMS=011 | 启用编码器接口模式3（TI1和TI2） |
| TIMx->CCMR1 | CC1S=01, CC2S=01 | 通道1/2设为输入模式 |
| TIMx->CCER | CC1P=0, CC2P=0 | 上升沿有效（也可改为下降沿） |
| TIMx->PSC | 0 | 无预分频，最大分辨率响应 |
| TIMx->ARR | ENCODER_TIM_PERIOD | 设置最大计数范围 |
| TIMx->CNT | 0 | 初始化计数值 |
| TIMx->DIER | UIE=1 | 允许更新中断 |
| TIMx->CR1 | CEN=1 | 启动计数器 |

**GPIO 寄存器控制**

- GPIOx->MODER: 设置为 AF 模式
- GPIOx->OTYPER: 设置为 Open-Drain，增强兼容性
- GPIOx->PUPDR: 设置为 Pull-Up，避免悬空
- GPIOx->AFR: 配置复用映射，如 `TIM2_CH1`、CH2

##### 应用意义（为什么要这样做？）

**✅ 精确采样脉冲数和方向**

- 正交编码器输出 A/B 两路信号，具有 90° 相位差；
- 利用定时器硬件自动解析旋转方向与速度；
- 提高控制精度，避免软件轮询误差。

**✅ 降低 CPU 负担**

- 所有信号处理由硬件定时器完成；
- 主控仅需定时读取 CNT 值即可获知运动状态；
- 配合中断机制可实现非阻塞式读取。

**✅ 支持多电机同步检测**

- 4 路编码器接入分别绑定 TIM2~TIM5；
- 可实现机器人四轮独立测速与控制；
- 核心基础数据支撑运动学解算与控制策略。

#### 1.2.2.15 读取 Flash 舵机校准数据+创新点 3:支持单扇区空间内循环存储少量参数与结果，减少扇区擦除次数。

```c
/*----- 读取 Flash 中的舵机校准数据 -----*/
// 读取 Flash 中存储的舵机上电微调位置
Flash_Read();
```

```c
/************************************************************************ **
函数功能：从 Flash 读取机械臂关节参数数据
@details 本函数完成以下操作：
    1. 查找最后有效存储地址
    2. 从 Flash 读取参数结构体
    3. 检测首次启动标志（全 0xFFFF）
    4. 初始化或加载关节参数
    5. LCD 显示调试信息
@note 重要说明：
    - 使用 Flash 参数结构体 Flash_Parameter 存储关节角度
    - 65535（0xFFFF）表示初始未编程状态
    - 需配合 Search_DS2745_Flash_address_mark 地址查找函数使用
    - LCD 显示坐标系统：Y 轴以 550 为基准，每行间隔 50 像素
************************************************************************* */
void Flash_Read(void)
{
    // LCD 显示缓存（50 字符容量足够显示 32 位数值）
    char pStr[50];

    /*------------------------------------------------
    历史调试代码块（已禁用）：
    - 用于强制擦除指定扇区（FLASH_Sector 需定义）
    - 测试 Flash 擦写耐久性（压力测试循环）
    - 预设初始关节角度参数（开发阶段使用）
    -------------------------------------------------*/
    /* 历史调试代码（已注释）：
    // 用于强制初始化 Flash 的测试代码
    FLASH_Unlock();
    FLASH_EraseSector(FLASH_Sector, VoltageRange_3);
    FLASH_Unlock();
    // 测试用初始值设置
    Moveit_Angle1_init=29155;
    Moveit_Angle2_init=27010;
    Moveit_Angle3_init=27010;
    Moveit_Angle4_init=24898;
    // 压力测试循环（已注释）
    for(int i=0;i<10000;i++) {
        Flash_Write(flash_parameter.flash_address_mark,sizeof(Flash_Parameter));
        if(i%1000 == 0)
        {
            Delay(0x100);//暂停处,看 Flash 对应地址结果
        }
    }*/

    /* 【核心操作 1：获取有效存储地址】
    - FLASH_SAVE_ADDR: 参数存储起始地址（需根据实际 Flash 布局定义）
    - sizeof(Flash_Parameter): 确保搜索步长与结构体大小一致 */
    flash_parameter.flash_address_mark =
        Search_DS2745_Flash_address_mark(FLASH_SAVE_ADDR, sizeof(Flash_Parameter));

    /* 【核心操作 2：Flash 数据读取】
    - Read_ST_Flash32: 32 位对齐读取函数（需确保实现）
    - 参数说明：
      (1) flash_address_mark: 有效参数存储地址
      (2) &flash_parameter: 结构体指针强制转换为 uint32_t*（需内存对齐）
      (3) sizeof(Flash_Parameter): 按 4 字节倍数读取 */
    Read_ST_Flash32(flash_parameter.flash_address_mark, (uint32_t *)&flash_parameter,
                    sizeof(Flash_Parameter));

    /* 【首次运行检测】
    - 判断标准：所有关节参数均为 0xFFFF（Flash 擦除后状态）
    - 初始化策略：将关节角度归零（根据实际需求可修改） */
    if (flash_parameter.Flash_Moveit_Angle1_init == 65535 &&
        flash_parameter.Flash_Moveit_Angle2_init == 65535 &&
        flash_parameter.Flash_Moveit_Angle3_init == 65535 &&
        flash_parameter.Flash_Moveit_Angle4_init == 65535)
    {
        // 关节角度初始化（开发阶段可设置非零默认值）
        Moveit_Angle1_init = 0;  // 关节 1 初始角度
        Moveit_Angle2_init = 0;  // 关节 2 初始角度
        Moveit_Angle3_init = 0;  // 关节 3 初始角度
        Moveit_Angle4_init = 0;  // 关节 4 初始角度

        // LCD 显示当前存储地址（调试用，正式版可删除）
        sprintf(pStr, "Addr:%08X", flash_parameter.flash_address_mark);
        ILI9806G_DispString_EN_CH(200, 550, pStr);  // X=200,Y=550 基准线
    }
    else  // 正常读取模式
    {
        /* 【参数加载】从结构体到工作变量
        - Moveit_AngleX_init: 全局关节角度变量（用于运动控制）
        - Flash_前缀参数：Flash 存储的持久化版本 */
        Moveit_Angle1_init = flash_parameter.Flash_Moveit_Angle1_init;
        Moveit_Angle2_init = flash_parameter.Flash_Moveit_Angle2_init;
        Moveit_Angle3_init = flash_parameter.Flash_Moveit_Angle3_init;
        Moveit_Angle4_init = flash_parameter.Flash_Moveit_Angle4_init;

        /* 【调试信息显示系统】
        - 显示层级：地址标记 -> 各关节参数
        - 坐标布局：Y 轴以 50 像素为间隔向下排列 */
        // 地址显示（十六进制格式）
        sprintf(pStr, "Addr:%08X", flash_parameter.flash_address_mark);
        ILI9806G_DispString_EN_CH(200, 550, pStr);
        // 关节 1 参数显示（十进制）
        sprintf(pStr, "J1:%05d", (int)Moveit_Angle1_init);
        ILI9806G_DispString_EN_CH(200, 600, pStr);  // Y=600

        // 关节 2 参数显示
        sprintf(pStr, "J2:%05d", (int)Moveit_Angle2_init);
        ILI9806G_DispString_EN_CH(200, 650, pStr);  // Y=650

        // 关节 3 参数显示
        sprintf(pStr, "J3:%05d", (int)Moveit_Angle3_init);
        ILI9806G_DispString_EN_CH(200, 700, pStr);  // Y=700

        // 关节 4 参数显示
        sprintf(pStr, "J4:%05d", (int)Moveit_Angle4_init);
        ILI9806G_DispString_EN_CH(200, 750, pStr);  // Y=750
    }
}

/**
 * 函数功能：查找最后一次有效写入地址
 * 作用：在 FLASH 存储区域中循环查找最后有效数据位置
 * 参数：
 * begin_adress - 搜索起始地址
 * nbyte        - 单次写入数据块的大小
 * 返回值：
 * 找到的有效地址标记
 */
uint32_t Search_DS2745_Flash_address_mark(uint32_t begin_adress, uint32_t nbyte)
{
    // 初始化地址标记为 FLASH 保存区域的起始地址
    uint32_t address_mark = FLASH_SAVE_ADDR;

    // 字节对齐处理（与写入函数保持一致）
    // STM32 F4 系列 Flash 操作要求 4 字节对齐
    if (nbyte % 4 != 0)
    {
        // 计算方式：取整后补足 4 字节对齐
        // 例如：nbyte=5 → 5/4=1 → 1*4=4 → 4+4=8
        nbyte = nbyte / 4 * 4 + 4;
    }

    /* 循环搜索策略说明：
     * 遍历范围：从起始地址到扇区末尾-1 的地址空间
     * 步进单位：数据块大小 + 地址保留空间
     * 设计目的：为每个数据块保留地址标记空间 */
    for (int i = 0; i < FLASH_SAVE_ADDR + FLASH_SECTOR_SIZE - begin_adress - 1;
         i += nbyte + Reserved_Address_Number)
    {
        // 读取当前块的地址标记（从 begin_address+i 位置读取 4 字节）
        Read_ST_Flash32(begin_adress + i, &address_mark, sizeof(address_mark));

        // 情况 1：首次烧写处理（全 FF 状态）
        if (address_mark == 0XFFFFFFFF && i == 0)
        {
            // 初始化地址标记到起始位置
            address_mark = begin_adress;

            // Flash 操作准备
            FLASH_Unlock();  // 第一次解锁（准备擦除）

            // 擦除整个扇区（确保起始状态干净）
            // VoltageRange_3 表示操作电压范围 3（具体根据芯片手册定义）
            FLASH_EraseSector(FLASH_Sector, VoltageRange_3);

            FLASH_Unlock();  // 第二次解锁（准备写入）

            // 写入初始地址标记
            Write_ST_Flash_address_mark(address_mark, (uint8_t *)&flash_parameter, nbyte);
            break;  // 退出循环
        }
        // 情况 2：后续发现未使用区域（FF 状态）
        else if (address_mark == 0XFFFFFFFF)
        {
            /* 地址计算说明：
             * 当前地址 i 位置是未使用区域
             * 有效地址应该回退到：当前地址 - 数据块大小 - 地址保留空间
             * 这样得到的地址是前一个有效块的结束位置 */
            address_mark = begin_adress + i - nbyte - Reserved_Address_Number;
            break;
        }
        // 情况 3：地址异常处理（超出合法范围）
        else if (address_mark < begin_adress ||
                 address_mark > (FLASH_SAVE_ADDR + FLASH_SECTOR_SIZE - 1))
        {
            // 重置到预设的安全起始地址
            address_mark = FLASH_SAVE_ADDR;

            // Flash 操作流程
            FLASH_Unlock();
            FLASH_EraseSector(FLASH_Sector, VoltageRange_3);  // 全扇区擦除
            FLASH_Unlock();

            // 写入初始标记
            Write_ST_Flash_address_mark(address_mark, (uint8_t *)&flash_parameter, nbyte);
            break;
        }
        // 情况 4：存储空间耗尽处理（到达扇区末尾）
        // 判断条件：当前地址+数据块+保留空间 >= 扇区末尾地址
        if ((i + nbyte + Reserved_Address_Number) >= (FLASH_SAVE_ADDR + FLASH_SECTOR_SIZE - 1))
        {
            // 重置地址到扇区起始
            address_mark = FLASH_SAVE_ADDR;

            // 执行全扇区擦除
            FLASH_Unlock();
            FLASH_EraseSector(FLASH_Sector, VoltageRange_3);
            FLASH_Unlock();

            // 重新写入初始标记
            Write_ST_Flash_address_mark(address_mark, (uint8_t *)&flash_parameter, nbyte);
            break;
        }
    }
    // 返回最终找到的有效地址
    return address_mark;
}

/************************************************************************ **
函数功能：从指定地址读取 32 位数据
入口参数：
  addr - 起始地址（必须为 4 的倍数）
  ptr - 数据指针
  nword - 32 位数据个数
返回值：无
说明：从指定地址读取指定数量的 32 位数据，并存储到缓冲区
************************************************************************* */
void Read_ST_Flash32(uint32_t addr, uint32_t *ptr, uint16_t nword)
{
    for (uint16_t i = 0; i < nword; i++)
    {
        ptr[i] = *(__IO uint32_t *)addr;  // 读取 32 位数据
        addr += 4;                        // 偏移 4 个字节
    }
}

/**
  * @brief 擦除指定 FLASH 存储扇区
  * @param FLASH_Sector 要擦除的扇区编号，具体取值范围根据芯片型号定义
  *         @arg 对于 STM32F42xxx/43xxx 系列，取值范围为 Sector_0~Sector_11
  * @param VoltageRange 擦除操作的电压范围，决定编程位宽：
  *         @arg VoltageRange_1: 2.7-3.6V (8 位字节操作)
  *         @arg VoltageRange_2: 2.4-2.7V (16 位半字操作)
  *         @arg VoltageRange_3: 2.1-2.4V (32 位字操作)
  *         @arg VoltageRange_4: 1.8-2.1V (64 位双字操作)
  * @retval FLASH 状态，可能返回值包括：
  *         @arg FLASH_COMPLETE: 操作成功完成
  *         @arg FLASH_BUSY:     FLASH 忙状态
  *         @arg FLASH_ERROR_XXX: 各种错误状态（编程错误/写保护错误/操作错误）
  * @note 操作前必须调用 FLASH_Unlock 解锁，擦除时间取决于扇区大小和系统时钟
  */
FLASH_Status FLASH_EraseSector(uint32_t FLASH_Sector, uint8_t VoltageRange)
{
    uint32_t tmp_psize = 0x0;
    FLASH_Status status = FLASH_COMPLETE;

    /* 验证输入参数合法性：
   * IS_FLASH_SECTOR 检查扇区编号有效性
   * IS_VOLTAGERANGE 检查电压范围有效性 */
    assert_param(IS_FLASH_SECTOR(FLASH_Sector));
    assert_param(IS_VOLTAGERANGE(VoltageRange));

    /* 根据电压范围设置编程位宽：
   * 不同电压范围对应不同的物理擦除单元大小 */
    if (VoltageRange == VoltageRange_1)
    {
        tmp_psize = FLASH_PSIZE_BYTE;  // 8 位字节操作
    }
    else if (VoltageRange == VoltageRange_2)
    {
        tmp_psize = FLASH_PSIZE_HALF_WORD;  // 16 位半字操作
    }
    else if (VoltageRange == VoltageRange_3)
    {
        tmp_psize = FLASH_PSIZE_WORD;  // 32 位字操作
    }
    else
    {
        tmp_psize = FLASH_PSIZE_DOUBLE_WORD;  // 64 位双字操作
    }

    /* 等待先前操作完成（如正在进行的编程/擦除操作）：
   * 该函数会轮询状态寄存器直到操作完成或超时 */
    status = FLASH_WaitForLastOperation();

    if (status == FLASH_COMPLETE)
    {
        /* 配置控制寄存器(CR)进行扇区擦除：
     * 1. 清除编程位宽设置(PSIZE) */
        FLASH->CR &= CR_PSIZE_MASK;

        /* 2. 设置新的编程位宽 */
        FLASH->CR |= tmp_psize;

        /* 3. 清除当前扇区选择设置 */
        FLASH->CR &= SECTOR_MASK;

        /* 4. 设置扇区擦除模式(SER)并指定目标扇区 */
        FLASH->CR |= FLASH_CR_SER | FLASH_Sector;

        /* 5. 触发擦除操作（STRT 位自动清除） */
        FLASH->CR |= FLASH_CR_STRT;

        /* 等待擦除操作完成 */
        status = FLASH_WaitForLastOperation();
        /* 擦除完成后清理控制寄存器：
     * 1. 禁用扇区擦除模式 */
        FLASH->CR &= (~FLASH_CR_SER);

        /* 2. 清除扇区选择设置 */
        FLASH->CR &= SECTOR_MASK;
    }

    /* 返回最终操作状态 */
    return status;
}

/**
  * @brief 解锁 FLASH 控制寄存器访问权限
  * @note 在执行擦除/编程操作前必须调用此函数
  * @param None
  * @retval None
  * @detail 通过连续写入两个特定密钥值解除 FLASH_CR 寄存器的写保护，
  *         解锁后允许执行擦除、编程等敏感操作。硬件设计要求两个密钥必须
  *         按顺序连续写入才会生效
  */
void FLASH_Unlock(void)
{
    /* 检查 LOCK 位状态（bit7），当 LOCK=1 时表示寄存器处于锁定状态 */
    if ((FLASH->CR & FLASH_CR_LOCK) != RESET)
    {
        /* 第一步解锁密钥：0x45670123（具体值由 FLASH_KEY1 定义）
     * 写入密钥寄存器会触发硬件解锁机制 */
        FLASH->KEYR = FLASH_KEY1;

        /* 第二步解锁密钥：0xCDEF89AB（具体值由 FLASH_KEY2 定义）
     * 必须在第一步之后立即写入才会生效 */
        FLASH->KEYR = FLASH_KEY2;
    }
}

/**
 * 函数功能：带地址标记的 Flash 写入操作
 * 作用：在 STM32 FLASH 的指定地址写入数据，实现循环存储管理
 * 参数：
 * address - 写入起始地址（需双字对齐）
 * ptr     - 数据缓冲区指针（按 uint8_t 类型处理）
 * nbyte - 要写入的字节数
 * 返回值：
 * 1 - 写入失败（参数错误或操作失败）
 * 2 - 写入成功（注意返回值与常规定义不同）
 */
uint8_t Write_ST_Flash_address_mark(uint32_t address, uint8_t *ptr, uint32_t nbyte)
{
    uint32_t sector = 0;  // 存储当前操作扇区号
    uint32_t i = 0;       // 循环计数器
    uint32_t data32;      // 临时存储 32 位数据

    // 字节对齐处理：STM32 F4 系列按字(32 位)写入，必须 4 字节对齐
    if (nbyte % 4 != 0)
    {
        // 计算补齐后的字节数（向上取整到最近的 4 倍数）
        nbyte = nbyte / 4 * 4 + 4;
    }

    // 安全保护：单次写入不能超过 FLASH 扇区大小
    if (nbyte > FLASH_SECTOR_SIZE)
        return 1;

    // Flash 操作准备
    FLASH_Unlock();  // 解除 Flash 写保护

    // 清除所有状态标志，防止之前操作的状态影响
    FLASH_ClearFlag(FLASH_FLAG_EOP | FLASH_FLAG_OPERR | FLASH_FLAG_WRPERR | FLASH_FLAG_PGAERR |
                    FLASH_FLAG_PGPERR | FLASH_FLAG_PGSERR);

    // 获取当前地址对应的 FLASH 扇区
    sector = STMFLASH_GetFlashSector(address);

    /* 扇区空间检查策略：
     * 1. 剩余空间不足 3 倍(数据大小+地址保留空间)
     * 2. 当前地址不在预设操作扇区
     * 满足任一条件则擦除扇区 */
    if ((FLASH_SAVE_ADDR + FLASH_SECTOR_SIZE - address) <
            (unsigned int)(3 * (nbyte + Reserved_Address_Number)) ||
        sector != FLASH_Sector)
    {
        // 执行扇区擦除操作
        if (FLASH_EraseSector(sector, VoltageRange_3) != FLASH_COMPLETE)
        {
            FLASH_Lock();  // 擦除失败后重新锁定 Flash
            return 1;
        }
        // 重置指针标识和操作地址到扇区起始
        *(uint32_t *)(ptr) = FLASH_SAVE_ADDR;  // 更新指针到起始地址
        address = FLASH_SAVE_ADDR;             // 重置当前写入地址
    }
    else
    {
        // 正常更新指针标识到当前地址
        *(uint32_t *)(ptr) = (uint32_t)address;
    }

    // 数据写入阶段：按 32 位字进行循环写入
    for (i = 0; i < nbyte; i += 4)  // 每次递增 4 字节
    {
        data32 = *(uint32_t *)(ptr + i);  // 从缓冲区获取 32 位数据
        // 执行 Flash 编程操作
        if (FLASH_ProgramWord(address + i, data32) != FLASH_COMPLETE)
        {
            FLASH_Lock();  // 写入失败后锁定 Flash
            return 1;
        }
    }
    FLASH_Lock();  // 写入完成后锁定 Flash
    return 2;      // 注意：返回码与常规定义不符（建议检查业务逻辑）
}
```

##### 第一层：顶层调用意图和作用

**核心目的**

`Flash_Read()` 用于从 MCU 的 Flash 中读取舵机（关节）微调校准数据，并初始化当前系统关节变量。其设计意图是：

- 保留机械臂的校准数据，实现掉电保存；
- 首次启动自动识别，并初始化默认值；
- 为后续舵机控制和校准逻辑提供基础角度数据；
- 提供用户调试可视化信息（LCD 显示）。

这一步骤常用于机器人上电自检阶段，确保系统处于上一次设定的状态，防止电机剧烈抖动或“冲击启动”。

##### 第二层：中层初始化逻辑流程（按步骤分解）

void `Flash_Read(void)`

**步骤流程分解：**

| 步骤 | 操作内容 | 说明 |
| --- | --- | --- |
| ① | 获取有效存储地址 | 使用 Search_DS2745_Flash_address_mark() 查找最新有效数据块 |
| ② | 读取Flash参数 | 使用 Read_ST_Flash32() 将数据读入 flash_parameter 结构体 |
| ③ | 检测首次上电 | 若四个关节值全为 0xFFFF，则判定为首次运行 |
| ④ | 初始化关节角度 | 设定默认角度（如全为0），避免未定义值 |
| ⑤ | 否则加载旧参数 | 将 Flash_Moveit_AngleX_init 拷贝至对应控制变量 |
| ⑥ | 显示调试信息 | 使用 ILI9806G_DispString_EN_CH() 输出地址与参数值 |

##### 第三层：底层寄存器机制详解

**Flash 数据读取机制**

**1. Flash 查找机制**

```c
flash_parameter.flash_address_mark = Search_DS2745_Flash_address_mark(...);
```

- 在 Flash 区间中逐页扫描标志位；
- 判断最近有效数据地址，防止覆盖或读取垃圾数据。

**2. Flash 读取机制**

```c
Read_ST_Flash32(addr, (uint32_t*)&struct, size);
```

- 强制类型转换为 `uint32_t`* 实现 32 位对齐；
- Flash 通常只能以字或半字为单位访问；
- 要求结构体内字段也按 4 字节对齐。

**3. 首次启动识别**

```c
if (val1 == 0xFFFF && val2 == 0xFFFF ...)
```

- Flash 擦除后的默认状态为全 `0xFF`；
- 用于判断是否为初次使用或数据未写入。

**4. LCD 显示接口**

```c
ILI9806G_DispString_EN_CH(x, y, str);
```

- 字符串输出函数；
- 提供调试信息可视化（地址、参数）；
- 每行间隔固定（50 像素），防止文字重叠。

##### 应用意义（为什么要这样做？）

**✅ 解决掉电数据丢失问题**

- 微调角度一旦设定，应长期保留；
- Flash 作为非易失性存储器，提供可靠持久化机制。

**✅ 系统自检与安全启动保障**

- 避免因关节参数为随机值导致电机误动；
- 自动判定是否为首次上电，为校准逻辑提供入口。

**✅ 对结构体存储优化**

- 将所有关节角度统一存储在结构体中；
- 可拓展性强，后期加入关节 5、6、校准标志等无需改动接口。

##### 创新点 3 实际写入测试

```c
/*------------------------------------------------
    历史调试代码块（已禁用）：
    - 用于强制擦除指定扇区（FLASH_Sector 需定义）
    - 测试 Flash 擦写耐久性（压力测试循环）
    - 预设初始关节角度参数（开发阶段使用）
    -------------------------------------------------*/
//历史调试代码（已注释）：
// 用于强制初始化 Flash 的测试代码
FLASH_Unlock();
FLASH_EraseSector(FLASH_Sector, VoltageRange_3);
FLASH_Unlock();
// 测试用初始值设置
Moveit_Angle1_init = 29155;
Moveit_Angle2_init = 27010;
Moveit_Angle3_init = 27010;
Moveit_Angle4_init = 24898;
// 压力测试循环（已注释）
for (int i = 0; i < 10000; i++)
{
    Flash_Write(flash_parameter.flash_address_mark, sizeof(Flash_Parameter));
    if (i % 1000 == 0)
    {
        Delay(0x100);  //暂停处,看 Flash 对应地址结果
    }
}

/************************************************************************ **
函数功能：向 Flash 写入指定数据
入口参数：无
返回值：无
************************************************************************* */
void Flash_Write(uint32_t begin_adress, uint32_t nbyte)
{
    // 参数格式转换与存储（关键操作）
    flash_parameter.Flash_Moveit_Angle1_init = (u16)Moveit_Angle1_init;  // 浮点转定点存储
    flash_parameter.Flash_Moveit_Angle2_init = (u16)Moveit_Angle2_init;
    flash_parameter.Flash_Moveit_Angle3_init = (u16)Moveit_Angle3_init;
    flash_parameter.Flash_Moveit_Angle4_init = (u16)Moveit_Angle4_init;

    // Flash 写入操作（核心功能）
    Write_ST_Flash_address_mark(begin_adress, (uint8_t *)&flash_parameter,
                                sizeof(Flash_Parameter));

    // 地址指针更新（为下次写入准备）
    flash_parameter.flash_address_mark = (begin_adress + nbyte + Reserved_Address_Number -
                                          ADDR_FLASH_SECTOR_5) < FLASH_SECTOR_SIZE
                                             ? begin_adress + nbyte + Reserved_Address_Number
                                             : ADDR_FLASH_SECTOR_5;
}
```

> 温馨提示:在 debug 或者烧录时，可将 `configUSE_TICKLESS_IDLE` 置 0 防止在debug/烧录时自动休眠，不置 0 的话也可以按着复位键烧录。

**阶段一：初始状态（未写入前）**

- 说明：
    - Flash 地址区域 `0x08020000` 开始处（对应扇区 5）全为 `0xFF`，表示未被写入。
    - `flash_parameter.flash_address_mark` 初始设定为扇区起始地址。
    - 所有数据仍未写入。
- 截图对应：第一张图，Memory 1 中全为 FF。

![[05main-fig-300-155.png]]

**阶段二：第一次写入（i=0）**

- 说明：
    - i=0 时，第一次进入循环，写入结构体 `Flash_Parameter`。
    - 数据被写入 `0x08020000` 起始处。
    - 每隔 1000 次写入调用 `Delay(0x100)` 暂停，便于观察写入效果。
    - 观察到 Memory 1 中对应地址有数据变动。
- 截图对应：第二张图，可以看到地址 `0x08020000` 附近已写入数据。

![[05main-fig-300-984.png]]

**阶段三：接近满扇区（约 8000 次写入）**

- 说明：
    - 写入接近 8000 次，Flash 扇区 5 快写满。
    - 内部使用环形存储机制，下一次将会从头部重新开始写入。
    - 显示末尾位置数据区已经被写满。
- 截图对应：第三张图中，地址 `0x0803FFF0` 开始的区域，数据已写入直至扇区末尾。

![[05main-fig-301-291.png]]

**阶段四：完成循环写入（约 9000 次）**

- 说明：
    - 达到 9000 次写入时，写入逻辑已触发回绕机制，从扇区头部重新写入。
    - 说明循环写入策略正常工作，系统避免了擦除整个扇区。
    - 间接验证了 Flash 写入函数 `Flash_Write()` 中地址指针更新逻辑生效。
- 截图对应：第四张图，地址 `0x08023200` 区域出现新的数据块。

![[05main-fig-301-1064.png]]

**阶段五：完成 10000 次写入，最终状态确认**

- 说明：
    - 成功写入 10000 次后，`flash_address_mark` 标记定位到了最新存储地址。
    - 此处是写入数据的最终落点，验证整个循环链式存储机制的收尾。
    - 整个过程中未见明显的扇区擦除操作（如 EraseSector），表明循环写入逻辑优先工作。
- 截图对应：第五张图，地址 `0x08027000` 处出现了最终写入数据。

![[05main-fig-302-390.png]]

##### 结论与亮点总结

- ✅ 创新点验证成功：Flash 循环存储机制在一个扇区内完成`(128*1024-3*(12+4))/(12+4)`个写入周期，避免频繁擦除。
- ✅ 资源高效利用：通过 `flash_address_mark` 标记管理写入位置，实现对扇区空间的充分利用。

**✅ 嵌入式友好：代码结构清晰，注释明确，便于调试与扩展。**

#### 1.2.2.16 舵机接口初始化

```c
/*----- 舵机接口初始化 -----*/
// 初始化舵机接口，使用 TIM8 高级定时器，时钟频率为 100Hz
TIM8_SERVO_Init(9999, 168-1);
```

```c
/************************************************************************ **
函数功能：TIM8 舵机 PWM 输出初始化
入口参数：arr - 自动重装载值（决定 PWM 周期）
         psc - 预分频系数（168MHz/(psc+1)）
返回值：无
说明：配置 TIM8 的 4 个通道为 PWM 输出模式
       PWM 分辨率 = 定时器时钟/(arr+1)
       典型配置：arr=9999, psc=167 → 10ms 周期（168MHz/(168*(10000))=100Hz）
************************************************************************* */
void TIM8_SERVO_Init(u16 arr, u16 psc)
{
    GPIO_InitTypeDef GPIO_InitStructure;            // GPIO 配置结构体
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;  // 定时器基础配置
    TIM_OCInitTypeDef TIM_OCInitStructure;          // PWM 输出配置

    // 使能 GPIOC 时钟（假设 STEER_PORT 为 GPIOC）
    RCC_AHB1PeriphClockCmd(STEER_GPIO_CLK, ENABLE);
    // 使能 TIM8 时钟（APB2 总线）
    RCC_APB2PeriphClockCmd(STEER_TIM_CLK, ENABLE);

    // 配置 PC6/7/8/9 为复用功能（TIM8 通道 1-4）
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;  // 复用模式
    GPIO_InitStructure.GPIO_Pin = STEER1_PIN | STEER2_PIN | STEER3_PIN | STEER4_PIN;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 100MHz 速率
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;      // 推挽输出
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;        // 上拉电阻（确保默认高电平）
    GPIO_Init(STEER_PORT, &GPIO_InitStructure);

    // 引脚复用映射（将 GPIO 连接到 TIM8 通道）
    GPIO_PinAFConfig(STEER1_PORT, STEER1_PIN_Source, STEER_AF);  // PC6 ->TIM8_CH1
    GPIO_PinAFConfig(STEER2_PORT, STEER2_PIN_Source, STEER_AF);  // PC7 ->TIM8_CH2
    GPIO_PinAFConfig(STEER3_PORT, STEER3_PIN_Source, STEER_AF);  // PC8 ->TIM8_CH3
    GPIO_PinAFConfig(STEER4_PORT, STEER4_PIN_Source, STEER_AF);  // PC9 ->TIM8_CH4

    /****** 定时器基础配置 ******/
    TIM_TimeBaseStructure.TIM_Period = arr;     // 自动重装载值（周期=arr+1）
    TIM_TimeBaseStructure.TIM_Prescaler = psc;  // 预分频系数（分频后时钟
    = 72MHz / (psc + 1)） TIM_TimeBaseStructure.TIM_ClockDivision =
          TIM_CKD_DIV1;                                          // 时钟分割（与PWM 无关）
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;  // 向上计数模式
    TIM_TimeBaseInit(STEER_ID, &TIM_TimeBaseStructure);

    /****** PWM 输出配置 ******/
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;  // PWM 模式 1（CNT<CCR 时输出有效电平）
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;  // 使能输出
    TIM_OCInitStructure.TIM_Pulse = 0;                             // 初始占空比为 0
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;      // 有效电平为高
    TIM_OCInitStructure.TIM_OCIdleState = TIM_OCIdleState_Reset;   // 空闲状态低电平

    // 初始化四个通道（CH1-CH4）
    TIM_OC1Init(STEER_ID, &TIM_OCInitStructure);
    TIM_OC2Init(STEER_ID, &TIM_OCInitStructure);
    TIM_OC3Init(STEER_ID, &TIM_OCInitStructure);
    TIM_OC4Init(STEER_ID, &TIM_OCInitStructure);

    // 使能通道预装载（保证占空比更新无抖动）
    TIM_OC1PreloadConfig(STEER_ID, TIM_OCPreload_Enable);
    TIM_OC2PreloadConfig(STEER_ID, TIM_OCPreload_Enable);
    TIM_OC3PreloadConfig(STEER_ID, TIM_OCPreload_Enable);
    TIM_OC4PreloadConfig(STEER_ID, TIM_OCPreload_Enable);

    // 高级定时器必须启用主输出
    TIM_CtrlPWMOutputs(STEER_ID, ENABLE);
    // 启动定时器
    TIM_Cmd(STEER_ID, ENABLE);

    /****** 舵机初始位置设置 ******/
    Servo_PWM1 = SERVO_INIT + Moveit_Angle1_init;  // 通道 1 初始位置（SERVO_INIT 通常为 1500）
    Servo_PWM2 = SERVO_INIT + Moveit_Angle2_init;  // 通道 2 初始位置
    Servo_PWM3 = SERVO_INIT + Moveit_Angle3_init;  // 通道 3 初始位置
    Servo_PWM4 = SERVO_INIT + Moveit_Angle4_init;  // 通道 4 初始位置
}

/**
  * @brief 初始化定时器输出比较通道 1
  * @param TIMx: 定时器实例（TIM1-TIM5,TIM8-TIM14）
  * @param TIM_OCInitStruct: 输出比较配置结构体指针，包含：
  *         - TIM_OCMode: 输出比较模式（PWM/翻转/强制等）
  *         - TIM_OutputState: 主输出使能状态
  *         - TIM_OCPolarity: 输出极性
  *         - TIM_Pulse: 比较匹配值（CCR1 寄存器值）
  *         - 高级定时器特有参数：互补通道配置
  * @retval 无
  *
  * @实现流程：
  * 1. 禁用通道防止配置过程中误触发
  * 2. 配置通道模式寄存器（CCMR1）
  * 3. 配置通道使能/极性寄存器（CCER）
  * 4. 高级定时器特有配置（互补通道/刹车功能）
  * 5. 写入比较寄存器（CCR1）
  *
  * @注意：
  * - 基本定时器（TIM6/7）不支持此功能
  * - 高级定时器需要额外配置刹车和死区时间
  */
void TIM_OC1Init(TIM_TypeDef *TIMx, TIM_OCInitTypeDef *TIM_OCInitStruct)
{
    uint16_t tmpccmrx = 0, tmpccer = 0, tmpcr2 = 0;

    /* 参数四层校验确保配置安全 */
    assert_param(IS_TIM_LIST1_PERIPH(TIMx));                               // 排除 TIM6/7
    assert_param(IS_TIM_OC_MODE(TIM_OCInitStruct->TIM_OCMode));            // 校验 8种 OC 模式
    assert_param(IS_TIM_OUTPUT_STATE(TIM_OCInitStruct->TIM_OutputState));  // 输出使能状态
    assert_param(IS_TIM_OC_POLARITY(TIM_OCInitStruct->TIM_OCPolarity));    // 极性校验

    /* 安全禁用通道输出 */
    TIMx->CCER &= (uint16_t)~TIM_CCER_CC1E;  // 清除 CC1E 位（bit0）

    /* 获取当前寄存器状态（读-改-写模式） */
    tmpccer = TIMx->CCER;    // 暂存 CCER（通道使能/极性）
    tmpcr2 = TIMx->CR2;      // 暂存 CR2（主模式/输出空闲状态）
    tmpccmrx = TIMx->CCMR1;  // 暂存 CCMR1（通道模式/预装载）

    /* 配置 CCMR1 寄存器（通道模式部分） */
    tmpccmrx &= (uint16_t)~TIM_CCMR1_OC1M;     // 清除 OC1M[2:0]位（bit6-4）
    tmpccmrx &= (uint16_t)~TIM_CCMR1_CC1S;     // 清除 CC1S[1:0]位（bit1-0）
    tmpccmrx |= TIM_OCInitStruct->TIM_OCMode;  // 设置输出比较模式（如 PWM 模式1）

    /* 配置 CCER 寄存器（输出极性） */
    tmpccer &= (uint16_t)~TIM_CCER_CC1P;          // 清除 CC1P 位（bit1）
    tmpccer |= TIM_OCInitStruct->TIM_OCPolarity;  // 设置输出极性（高有效/低有效）

    /* 配置输出使能状态 */
    tmpccer |= TIM_OCInitStruct->TIM_OutputState;  // 设置 CC1E 位（使能输出）

    /* 高级定时器（TIM1/TIM8）互补通道配置 */
    if ((TIMx == TIM1) || (TIMx == TIM8))  // 检测是否高级定时器
    {
        /* 互补通道参数校验 */
        assert_param(IS_TIM_OUTPUTN_STATE(TIM_OCInitStruct->TIM_OutputNState));
        assert_param(IS_TIM_OCN_POLARITY(TIM_OCInitStruct->TIM_OCNPolarity));
        assert_param(IS_TIM_OCNIDLE_STATE(TIM_OCInitStruct->TIM_OCNIdleState));
        assert_param(IS_TIM_OCIDLE_STATE(TIM_OCInitStruct->TIM_OCIdleState));

        /* 配置互补通道极性（CC1NP 位） */
        tmpccer &= (uint16_t)~TIM_CCER_CC1NP;          // 清除 CC1NP 位（bit3）
        tmpccer |= TIM_OCInitStruct->TIM_OCNPolarity;  // 设置互补通道极性

        /* 配置互补通道使能（CC1NE 位） */
        tmpccer &= (uint16_t)~TIM_CCER_CC1NE;           // 清除 CC1NE 位（bit2）
        tmpccer |= TIM_OCInitStruct->TIM_OutputNState;  // 使能互补输出

        /* 配置空闲状态（CR2 寄存器） */
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS1;             // 清除 OIS1 位（bit8）
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS1N;            // 清除 OIS1N 位（bit9）
        tmpcr2 |= TIM_OCInitStruct->TIM_OCIdleState;   // 主通道空闲状态
        tmpcr2 |= TIM_OCInitStruct->TIM_OCNIdleState;  // 互补通道空闲状态
    }

    /* 批量写入寄存器（保证配置原子性） */
    TIMx->CR2 = tmpcr2;                        // 先写 CR2（高级定时器特性配置）
    TIMx->CCMR1 = tmpccmrx;                    // 写通道模式寄存器
    TIMx->CCR1 = TIM_OCInitStruct->TIM_Pulse;  // 设置比较值（占空比计算依据）
    TIMx->CCER = tmpccer;                      // 最后写 CCER（使能输出）
}

/**
  * @brief 初始化定时器输出比较通道 2
  * @param TIMx: 定时器实例（TIM1-5,8,9,12）
  * @param TIM_OCInitStruct: 输出比较配置结构体指针，包含：
  *         - TIM_OCMode: 输出比较模式（PWM/翻转/强制等）
  *         - TIM_OutputState: 主输出使能状态
  *         - TIM_OCPolarity: 输出极性
  *         - TIM_Pulse: 比较匹配值（CCR2 寄存器值）
  *         - 高级定时器特有参数：互补通道配置
  * @retval 无
  *
  * @实现要点：
  * 1. 通道 2 使用 CCMR1 寄存器的高 8 位配置
  * 2. 所有通道相关位需进行 4 位偏移操作（相比通道 1）
  * 3. 高级定时器需配置互补通道的刹车和死区
  *
  * @硬件差异：
  * - TIM9/12 等基础型号无互补通道功能
  */
void TIM_OC2Init(TIM_TypeDef *TIMx, TIM_OCInitTypeDef *TIM_OCInitStruct)
{
    uint16_t tmpccmrx = 0, tmpccer = 0, tmpcr2 = 0;

    /* 四层参数校验体系 */
    assert_param(IS_TIM_LIST2_PERIPH(TIMx));  // 校验支持通道 2 的定时器
    assert_param(IS_TIM_OC_MODE(TIM_OCInitStruct->TIM_OCMode));
    assert_param(IS_TIM_OUTPUT_STATE(TIM_OCInitStruct->TIM_OutputState));
    assert_param(IS_TIM_OC_POLARITY(TIM_OCInitStruct->TIM_OCPolarity));

    /* 安全关闭通道输出 */
    TIMx->CCER &= (uint16_t)~TIM_CCER_CC2E;  // 清除 CC2E 位（bit4）

    /* 获取寄存器当前状态 */
    tmpccer = TIMx->CCER;    // 暂存 CCER（通道使能/极性）
    tmpcr2 = TIMx->CR2;      // 暂存 CR2（主模式/空闲状态）
    tmpccmrx = TIMx->CCMR1;  // 暂存 CCMR1（通道模式）

    /* 配置 CCMR1 寄存器（通道 2 部分） */
    tmpccmrx &= (uint16_t)~TIM_CCMR1_OC2M;                      // 清除 OC2M[10:8]位（bit10-8）
    tmpccmrx &= (uint16_t)~TIM_CCMR1_CC2S;                      // 清除 CC2S[9:8]位（bit9-8）
    tmpccmrx |= (uint16_t)(TIM_OCInitStruct->TIM_OCMode << 8);  // 模式左移 8 位对齐
    /* 配置 CCER 寄存器（通道 2 极性） */
    tmpccer &= (uint16_t)~TIM_CCER_CC2P;                           // 清除 CC2P 位（bit5）
    tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OCPolarity << 4);  // 极性左移 4 位

    /* 配置输出使能状态 */
    tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OutputState << 4);  // 使能位左移 4 位

    /* 高级定时器特殊配置（TIM1/TIM8） */
    if ((TIMx == TIM1) || (TIMx == TIM8))
    {
        /* 互补通道参数校验 */
        assert_param(IS_TIM_OUTPUTN_STATE(TIM_OCInitStruct->TIM_OutputNState));
        assert_param(IS_TIM_OCN_POLARITY(TIM_OCInitStruct->TIM_OCNPolarity));
        assert_param(IS_TIM_OCNIDLE_STATE(TIM_OCInitStruct->TIM_OCNIdleState));
        assert_param(IS_TIM_OCIDLE_STATE(TIM_OCInitStruct->TIM_OCIdleState));

        /* 配置互补通道极性（CC2NP 位=bit7） */
        tmpccer &= (uint16_t)~TIM_CCER_CC2NP;
        tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OCNPolarity << 4);  // 左移 4 位对齐

        /* 配置互补通道使能（CC2NE 位=bit6） */
        tmpccer &= (uint16_t)~TIM_CCER_CC2NE;
        tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OutputNState << 4);  // 左移 4 位

        /* 配置空闲状态（CR2 寄存器） */
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS2;                              // 清除 OIS2（bit10）
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS2N;                             // 清除 OIS2N（bit11）
        tmpcr2 |= (uint16_t)(TIM_OCInitStruct->TIM_OCIdleState << 2);   // 左移 2 位对齐
        tmpcr2 |= (uint16_t)(TIM_OCInitStruct->TIM_OCNIdleState << 2);  // 左移 2 位
    }

    /* 原子化写入配置 */
    TIMx->CR2 = tmpcr2;                        // 先写 CR2（高级功能配置）
    TIMx->CCMR1 = tmpccmrx;                    // 写通道模式寄存器
    TIMx->CCR2 = TIM_OCInitStruct->TIM_Pulse;  // 设置比较值（占空比基数）
    TIMx->CCER = tmpccer;                      // 最后使能输出（避免中间状态）
}

/**
  * @brief 初始化定时器输出比较通道 3
  * @param TIMx: 定时器实例（TIM1-5,8）
  * @param TIM_OCInitStruct: 输出比较配置结构体指针，包含：
  *         - TIM_OCMode: 输出比较模式（PWM/翻转/强制等）
  *         - TIM_OutputState: 主输出使能状态
  *         - TIM_OCPolarity: 输出极性
  *         - TIM_Pulse: 比较匹配值（CCR3 寄存器值）
  *         - 高级定时器特有参数：互补通道配置
  * @retval 无
  *
  * @核心差异：
  * 1. 使用 CCMR2 寄存器配置通道 3（bit0-7:OC3FE/OC3PE, bit8-15:OC3M/CC3S）
  * 2. CCER 寄存器通道 3 控制位偏移 8 位（CC3E=bit8, CC3P=bit9, CC3NP=bit11）
  * 3. 高级定时器空闲状态位在 CR2 寄存器的 bit12-13
  */
void TIM_OC3Init(TIM_TypeDef *TIMx, TIM_OCInitTypeDef *TIM_OCInitStruct)
{
    uint16_t tmpccmrx = 0, tmpccer = 0, tmpcr2 = 0;

    /* 五层安全校验机制 */
    assert_param(IS_TIM_LIST3_PERIPH(TIMx));  // 校验支持通道 3 的定时器
    assert_param(IS_TIM_OC_MODE(TIM_OCInitStruct->TIM_OCMode));
    assert_param(IS_TIM_OUTPUT_STATE(TIM_OCInitStruct->TIM_OutputState));
    assert_param(IS_TIM_OC_POLARITY(TIM_OCInitStruct->TIM_OCPolarity));

    /* 禁用通道防止配置干扰 */
    TIMx->CCER &= (uint16_t)~TIM_CCER_CC3E;  // 清除 CC3E 位（bit8）

    /* 获取寄存器当前状态 */
    tmpccer = TIMx->CCER;    // 暂存 CCER（通道使能/极性）
    tmpcr2 = TIMx->CR2;      // 暂存 CR2（空闲状态配置）
    tmpccmrx = TIMx->CCMR2;  // 暂存 CCMR2（通道 3 模式）

    /* 配置 CCMR2 寄存器（通道 3 模式） */
    tmpccmrx &= (uint16_t)~TIM_CCMR2_OC3M;     // 清除 OC3M[2:0]位（bit6-4）
    tmpccmrx &= (uint16_t)~TIM_CCMR2_CC3S;     // 清除 CC3S[1:0]位（bit1-0）
    tmpccmrx |= TIM_OCInitStruct->TIM_OCMode;  // 直接写入模式（无需位移）

    /* 配置 CCER 寄存器（通道 3 特性） */
    tmpccer &= (uint16_t)~TIM_CCER_CC3P;                           // 清除 CC3P 位（bit9）
    tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OCPolarity << 8);  // 左移 8 位对齐

    /* 配置输出使能状态 */
    tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OutputState << 8);  // 左移 8 位
    /* 高级定时器互补通道配置 */
    if ((TIMx == TIM1) || (TIMx == TIM8))
    {
        /* 互补通道参数四重校验 */
        assert_param(IS_TIM_OUTPUTN_STATE(TIM_OCInitStruct->TIM_OutputNState));
        assert_param(IS_TIM_OCN_POLARITY(TIM_OCInitStruct->TIM_OCNPolarity));
        assert_param(IS_TIM_OCNIDLE_STATE(TIM_OCInitStruct->TIM_OCNIdleState));
        assert_param(IS_TIM_OCIDLE_STATE(TIM_OCInitStruct->TIM_OCIdleState));

        /* 配置互补通道极性（CC3NP=bit11） */
        tmpccer &= (uint16_t)~TIM_CCER_CC3NP;
        tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OCNPolarity << 8);  // 左移 8 位

        /* 配置互补通道使能（CC3NE=bit10） */
        tmpccer &= (uint16_t)~TIM_CCER_CC3NE;
        tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OutputNState << 8);  // 左移 8 位

        /* 配置空闲状态（CR2 寄存器 bit12-13） */
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS3;                              // 清除 OIS3（bit12）
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS3N;                             // 清除 OIS3N（bit13）
        tmpcr2 |= (uint16_t)(TIM_OCInitStruct->TIM_OCIdleState << 4);   // 左移 4 位对齐
        tmpcr2 |= (uint16_t)(TIM_OCInitStruct->TIM_OCNIdleState << 4);  // 左移 4 位
    }

    /* 批量写入顺序优化 */
    TIMx->CR2 = tmpcr2;                        // 先写 CR2（高级功能配置）
    TIMx->CCMR2 = tmpccmrx;                    // 写通道模式寄存器
    TIMx->CCR3 = TIM_OCInitStruct->TIM_Pulse;  // 设置比较值（占空比基数）
    TIMx->CCER = tmpccer;                      // 最后使能输出（避免毛刺）
}

/**
  * @brief 初始化定时器输出比较通道 4
  * @param TIMx: 定时器实例（TIM1-5,8）
  * @param TIM_OCInitStruct: 输出比较配置结构体指针，包含：
  *         - TIM_OCMode: 输出比较模式（PWM/翻转/强制等）
  *         - TIM_OutputState: 主输出使能状态
  *         - TIM_OCPolarity: 输出极性
  *         - TIM_Pulse: 比较匹配值（CCR4 寄存器值）
  *         - 高级定时器特有参数：空闲状态配置
  * @retval 无
  *
  * @硬件特性说明：
  * 1. 通道 4 使用 CCMR2 寄存器的高 8 位（OC4M[14:12], CC4S[11:10]）
  * 2. CCER 寄存器通道 4 控制位偏移 12 位（CC4E=bit12, CC4P=bit13）
  * 3. 高级定时器空闲状态位 OIS4 在 CR2 寄存器的 bit14
  */
void TIM_OC4Init(TIM_TypeDef *TIMx, TIM_OCInitTypeDef *TIM_OCInitStruct)
{
    uint16_t tmpccmrx = 0, tmpccer = 0, tmpcr2 = 0;

    /* 四层参数校验防护 */
    assert_param(IS_TIM_LIST3_PERIPH(TIMx));  // 校验支持通道 4 的定时器
    assert_param(IS_TIM_OC_MODE(TIM_OCInitStruct->TIM_OCMode));
    assert_param(IS_TIM_OUTPUT_STATE(TIM_OCInitStruct->TIM_OutputState));
    assert_param(IS_TIM_OC_POLARITY(TIM_OCInitStruct->TIM_OCPolarity));

    /* 安全禁用通道输出 */
    TIMx->CCER &= (uint16_t)~TIM_CCER_CC4E;  // 清除 CC4E 位（bit12）

    /* 获取寄存器当前状态 */
    tmpccer = TIMx->CCER;    // CCER 当前值（通道使能/极性）
    tmpcr2 = TIMx->CR2;      // CR2 当前值（高级功能配置）
    tmpccmrx = TIMx->CCMR2;  // CCMR2 当前值（通道 4 模式）

    /* 配置 CCMR2 寄存器（通道 4 模式） */
    tmpccmrx &= (uint16_t)~TIM_CCMR2_OC4M;                      // 清除 OC4M[14:12]位
    tmpccmrx &= (uint16_t)~TIM_CCMR2_CC4S;                      // 清除 CC4S[11:10]位
    tmpccmrx |= (uint16_t)(TIM_OCInitStruct->TIM_OCMode << 8);  // 模式左移 8 位对齐

    /* 配置 CCER 寄存器（通道 4 特性） */
    tmpccer &= (uint16_t)~TIM_CCER_CC4P;                            // 清除 CC4P 位（bit13）
    tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OCPolarity << 12);  // 左移 12 位对齐

    /* 配置输出使能状态 */
    tmpccer |= (uint16_t)(TIM_OCInitStruct->TIM_OutputState << 12);  // 左移 12 位

    /* 高级定时器空闲状态配置 */
    if ((TIMx == TIM1) || (TIMx == TIM8))
    {
        assert_param(IS_TIM_OCIDLE_STATE(TIM_OCInitStruct->TIM_OCIdleState));
        /* 清除原空闲状态配置 */
        tmpcr2 &= (uint16_t)~TIM_CR2_OIS4;  // 清除 OIS4 位（bit14）
        /* 设置新的空闲状态 */
        tmpcr2 |= (uint16_t)(TIM_OCInitStruct->TIM_OCIdleState << 6);  // 左移 6 位对齐
    }

    /* 原子化写入顺序 */
    TIMx->CR2 = tmpcr2;                        // 先写 CR2（高级功能配置）
    TIMx->CCMR2 = tmpccmrx;                    // 写通道模式寄存器
    TIMx->CCR4 = TIM_OCInitStruct->TIM_Pulse;  // 设置比较值（占空比基数）
    TIMx->CCER = tmpccer;                      // 最后使能输出（防止中间状态）
}

/**
  * @brief 配置通道 1 比较寄存器预装载功能
  * @param TIMx: 定时器实例（TIM1-5,8）
  * @param TIM_OCPreload: 预装载使能状态
  *         TIM_OCPreload_Enable: CCR1 使用预装载缓冲
  *         TIM_OCPreload_Disable: CCR1 直接写入生效
  * @retval 无
  *
  * @功能说明：
  * 启用预装载后，CCR1 的修改将在下一个更新事件生效
  * 避免 PWM 周期中修改占空比导致波形撕裂
  */
void TIM_OC1PreloadConfig(TIM_TypeDef *TIMx, uint16_t TIM_OCPreload)
{
    uint16_t tmpccmr1 = 0;

    /* 参数校验 */
    assert_param(IS_TIM_LIST1_PERIPH(TIMx));  // 支持通道 1 的定时器
    assert_param(IS_TIM_OCPRELOAD_STATE(TIM_OCPreload));

    tmpccmr1 = TIMx->CCMR1;  // 获取当前 CCMR1 配置

    /* 清除预装载使能位（OC1PE=bit3） */
    tmpccmr1 &= (uint16_t)(~TIM_CCMR1_OC1PE);  // 掩码 0xFFF7

    /* 设置预装载状态 */
    tmpccmr1 |= TIM_OCPreload;  // 写入 0x0008 或 0x0000

    /* 写回寄存器 */
    TIMx->CCMR1 = tmpccmr1;  // 配置立即生效，但 CCR1 需更新事件同步
}

/**
  * @brief 配置通道 2 比较寄存器预装载功能
  * @param TIMx: 定时器实例（TIM1-5,8,9,12）
  * @param TIM_OCPreload: 预装载使能状态
  *         TIM_OCPreload_Enable: CCR2 使用预装载缓冲
  *         TIM_OCPreload_Disable: CCR2 直接写入生效
  * @retval 无
  *
  * @位域操作：
  * 通道 2 预装载位 OC2PE 位于 CCMR1[11]，需左移 8 位对齐
  * 实际配置值：0x0800（Enable）或 0x0000（Disable）
  */
void TIM_OC2PreloadConfig(TIM_TypeDef *TIMx, uint16_t TIM_OCPreload)
{
    uint16_t tmpccmr1 = 0;

    /* 参数校验 */
    assert_param(IS_TIM_LIST2_PERIPH(TIMx));  // 支持通道 2 的定时器
    assert_param(IS_TIM_OCPRELOAD_STATE(TIM_OCPreload));

    tmpccmr1 = TIMx->CCMR1;

    /* 清除预装载使能位（OC2PE=bit11） */
    tmpccmr1 &= (uint16_t)(~TIM_CCMR1_OC2PE);  // 掩码 0xF7FF

    /* 设置预装载并移位 */
    tmpccmr1 |= (uint16_t)(TIM_OCPreload << 8);  // 左移 8 位到 bit11

    /* 写回配置 */
    TIMx->CCMR1 = tmpccmr1;  // 修改立即生效，CCR2 值需 ARR 更新同步
}

/**
  * @brief 配置通道 3 比较寄存器预装载功能
  * @param TIMx: 定时器实例（TIM1-5,8）
  * @param TIM_OCPreload: 预装载使能状态
  *         TIM_OCPreload_Enable: CCR3 使用预装载缓冲
  *         TIM_OCPreload_Disable: CCR3 直接写入生效
  * @retval 无
  *
  * @实现原理：
  * 通过 CCMR2 寄存器的 OC3PE 位（bit2）控制预装载
  * 启用后 CCR3 的修改将在下一个更新事件生效，确保波形完整性
  */
void TIM_OC3PreloadConfig(TIM_TypeDef *TIMx, uint16_t TIM_OCPreload)
{
    uint16_t tmpccmr2 = 0;

    /* 参数校验 */
    assert_param(IS_TIM_LIST3_PERIPH(TIMx));  // 仅支持 TIM1-5,8
    assert_param(IS_TIM_OCPRELOAD_STATE(TIM_OCPreload));

    tmpccmr2 = TIMx->CCMR2;

    /* 清除 OC3PE 位（bit2）保留其他配置 */
    tmpccmr2 &= (uint16_t)(~TIM_CCMR2_OC3PE);  // 掩码 0xFFFB（1111 1111 1111
    1011）

        /* 注入新的预装载配置 */
        tmpccmr2 |= TIM_OCPreload;  // 0x0004 启用/0x0000 禁用

    TIMx->CCMR2 = tmpccmr2;  // 配置生效后 CCR3 更新需等待 UEV 事件
}

/**
  * @brief 配置通道 4 比较寄存器预装载功能
  * @param TIMx: 定时器实例（TIM1-5,8）
  * @param TIM_OCPreload: 预装载使能状态
  *         TIM_OCPreload_Enable: CCR4 使用预装载缓冲
  *         TIM_OCPreload_Disable: CCR4 直接写入生效
  * @retval 无
  *
  * @位域操作：
  * OC4PE 位在 CCMR2[10]，需将配置值左移 8 位对齐
  * 0x0400 表示启用，0x0000 表示禁用
  */
void TIM_OC4PreloadConfig(TIM_TypeDef *TIMx, uint16_t TIM_OCPreload)
{
    uint16_t tmpccmr2 = 0;

    /* 校验定时器支持通道 4 */
    assert_param(IS_TIM_LIST3_PERIPH(TIMx));
    assert_param(IS_TIM_OCPRELOAD_STATE(TIM_OCPreload));

    tmpccmr2 = TIMx->CCMR2;

    /* 清除 OC4PE 位（bit10） */
    tmpccmr2 &= (uint16_t)(~TIM_CCMR2_OC4PE);  // 掩码 0xFBFF（1111 1011 1111
    1111）

        /* 配置值移位并写入 */
        tmpccmr2 |= (uint16_t)(TIM_OCPreload << 8);  // 左移 8 位到 bit10

    TIMx->CCMR2 = tmpccmr2;  // 修改立即生效，CCR4 需 ARR 更新同步
}

/**
  * @brief 使能/禁用 PWM 主输出（控制功率器件的关键开关）
  * @param TIMx: 定时器指针，仅限 TIM1/TIM8
  * @param NewState: 新状态（ENABLE/DISABLE）
  * @retval 无
  * @warning MOE 位会在以下情况自动清零：
  *         - 刹车事件发生
  *         - 锁电平错误
  *         - 系统复位
  */
void TIM_CtrlPWMOutputs(TIM_TypeDef *TIMx, FunctionalState NewState)
{
    /* 高级定时器有效性验证 */
    assert_param(IS_TIM_LIST4_PERIPH(TIMx));      // 仅允许 TIM1/TIM8
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 参数有效性检查

    if (NewState != DISABLE)
    {
        /* 使能主输出：置位 BDTR 寄存器 MOE 位（BIT[15]） */
        TIMx->BDTR |= TIM_BDTR_MOE;  // 0x8000，使能所有 PWM 通道输出
    }
    else
    {
        /* 紧急关闭输出：清除 MOE 位（硬件级快速关断） */
        TIMx->BDTR &= (uint16_t)~TIM_BDTR_MOE;  // 强制所有输出进入无效状态
    }
}
```

##### 第一层：顶层调用意图和作用

**调用意图**

`TIM8_SERVO_Init(9999, 168-1)` 是用于初始化舵机控制 PWM 信号的核心函数，具体功能包括：

- 启动高级定时器 TIM8 的 PWM 输出模式；
- 将 TIM8 的 4 个输出通道（CH1CH4）映射到 GPIOC 的 PC6PC9；
- 产生标准的 100Hz PWM 波形，供舵机控制使用；
- 配合 `Moveit_AngleX_init` 实现舵机的上电初始角度配置。

**✅ 最终目的是：**

为 4 个机械臂舵机提供精确、稳定的 PWM 控制信号，并保证波形在控制系统中的安全性、同步性和可配置性。

##### 第二层：中层初始化逻辑流程（按步骤分解）

| 步骤 | 内容 | 说明 |
| --- | --- | --- |
| ① | 使能 TIM8 和 GPIOC 的时钟 | 确保外设正常工作，避免无效配置 |
| ② | 配置 GPIO（PC6~PC9）为复用模式 | 与 TIM8 输出通道绑定，实现 PWM 输出 |
| ③ | 设置定时器时基参数（ARR、PSC） | 决定 PWM 的频率和分辨率 |
| ④ | 初始化 4 个输出通道为 PWM 模式 | 配置通道1~4，设置初始占空比为 0 |
| ⑤ | 启用比较通道的预装载功能 | 避免波形撕裂，提高动态更新稳定性 |
| ⑥ | 启动 PWM 主输出（MOE） | 高级定时器需要开启 MOE 才会输出有效电平 |
| ⑦ | 启动定时器（计数器） | 正式开始 PWM 信号输出 |
| ⑧ | 设置舵机初始位置（PWM占空比） | 用于上电时舵机自动调整至目标位置 |

##### 第三层：底层寄存器机制详解

**PWM 输出基础设置（时基部分）**

| 参数 | 描述 |
| --- | --- |
| ARR=9999 | 自动重装载值，决定 PWM 周期（ARR+1） |
| PSC=167 | 预分频值，决定计数频率 =168MHz/(PSC+1)=1MHz |
| PWM周期 = (ARR+1)/计数频率 = 10000 / 1MHz = 10ms → 实际为 100Hz 输出 |  |

**输出比较寄存器配置（PWM 生成）**

TIMx 的每个通道具有独立的 CCRx 寄存器来设定占空比：

- PWM 模式 1：当 CNT < CCRx 时输出有效电平；
- CCR=1500 → 对应 1.5ms 脉宽，即舵机中位；
- CCR=1000~2000 → 对应舵机旋转范围（0°~180°）。

**高级定时器特殊控制**

- `TIM_CtrlPWMOutputs()`：设置 BDTR.MOE 位，控制所有 PWM 输出主使能；
- `TIM_OCxPreloadConfig()`：配置 CCRx 的缓冲区（即写入值在更新事件后才生效），防止电平抖动；
- 所有寄存器设置均遵循：读改写（Read-Modify-Write），确保配置的完整性和原子性。

##### 应用意义（为什么要这样做？）

**✅ 1. 提供高精度舵机控制信号**

使用 TIM8 提供稳定 50Hz PWM 输出（舵机控制标准），兼容各种型号舵机。

**✅ 2. 支持多通道同步驱动**

一次性初始化 TIM8 的 4 个通道，可以同时控制 4 个舵机，适用于 4 轴机械臂。

**✅ 3. 利用高级定时器保障控制质量**

- 高级定时器支持死区、刹车控制、互补输出、主输出控制（MOE），可提供更稳定、安全的 PWM 输出；
- 多种寄存器预装载机制，提升运行中占空比更新的安全性。

**✅ 4. 可扩展、易调试**

- 初始角度来源于 `Moveit_AngleX_init`，与 Flash 读写联动；
- 支持动态调节 CCR 值实现精细控制；
- PWM 配置透明清晰，便于后期二次开发、调参或故障诊断。

#### 1.2.2.17 电机 ABCD-PWM 波初始化

```c
/*----- 电机 PWM 初始化 -----*/
// 初始化电机速度控制，使用 PWM 频率为 10kHz
// 电机 A PWM 初始化
TIM10_PWM_Init(16799, 0);
TIM11_PWM_Init(16799, 0);

// 电机 B PWM 初始化
TIM9_PWM_Init(16799, 0);

// 电机 C 和 D PWM 初始化
TIM1_PWM_Init(16799, 0);
```

```c
/************************************************************************ **
函数功能：电机 A 驱动 PWM 初始化（TIM10 通道）
硬件配置：
- 使用 TIM10 基本定时器
- 单通道 PWM 输出（DRIVE_A1_PIN）
- 支持电机 A 的单方向速度控制
参数说明：
- arr：自动重装载值（决定 PWM 频率）
- psc：预分频系数
频率公式：
PWM 频率 = 定时器时钟 / [(arr+1)*(psc+1)]
典型配置：
@84MHz 时钟，arr=8399，psc=0 → 10kHz PWM
************************************************************************* */
void TIM10_PWM_Init(u16 arr, u16 psc)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    /* 时钟使能 */
    RCC_AHB1PeriphClockCmd(DRIVE_A1_GPIO_CLK,
                           ENABLE);  // 使能 GPIO 端口时钟（假设 DRIVE_A1_PORT 为 GPIOF）
    RCC_APB2PeriphClockCmd(DRIVE_A1_TIM_CLK, ENABLE);  // 使能 TIM10 时钟（APB2 总线）

    /* 引脚复用配置 */
    GPIO_PinAFConfig(DRIVE_A1_PORT, DRIVE_A1_PIN_Source, DRIVE_A1_AF);
    // 将 PF6 复用为 TIM10_CH1

    /* GPIO 参数初始化 */
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;        // 复用功能模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;      // 推挽输出（增强驱动能力）
    GPIO_InitStructure.GPIO_Pin = DRIVE_A1_PIN;         // 选择 PF6 引脚
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;        // 上拉电阻（防止悬空）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 高速模式（确保 PWM边沿质量）
    GPIO_Init(DRIVE_A1_PORT, &GPIO_InitStructure);      // 应用配置到 GPIOF
    /* 定时器时基配置 */
    TIM_TimeBaseInitStructure.TIM_Period = arr;     // 自动重装载值（决定 PWM 周期）
    TIM_TimeBaseInitStructure.TIM_Prescaler = psc;  // 预分频系数（时钟分频）
    TIM_TimeBaseInitStructure.TIM_ClockDivision = TIM_CKD_DIV1;  // 时钟分割（与输入捕获相关）
    TIM_TimeBaseInitStructure.TIM_CounterMode = TIM_CounterMode_Up;  // 向上计数模式
    TIM_TimeBaseInit(DRIVE_A1_ID, &TIM_TimeBaseInitStructure);       // 初始化 TIM10

    /* PWM 通道配置 */
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;  // PWM 模式 1（CNT<CCR 时有效）
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;  // 使能输出
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;      // 高电平有效
    TIM_OC1Init(DRIVE_A1_ID, &TIM_OCInitStructure);                // 初始化通道 1

    /* 预装载配置 */
    TIM_OC1PreloadConfig(DRIVE_A1_ID, TIM_OCPreload_Enable);  // 使能通道 1 预装载

    /* 特别注意：TIM10 作为基本定时器无需以下配置 */
    // TIM_CtrlPWMOutputs(TIM10,ENABLE); // 该配置仅高级定时器需要（TIM1/TIM8）

    TIM_ARRPreloadConfig(DRIVE_A1_ID, ENABLE);  // 使能 ARR 预装载

    /* 启动定时器 */
    TIM_Cmd(DRIVE_A1_ID, ENABLE);  // 使能 TIM10 计数器
}

/************************************************************************ **
函数功能：电机 A 辅助驱动 PWM 初始化（TIM11 通道）
硬件特性：
- 使用 TIM11 基本定时器
- 单通道 PWM 输出（DRIVE_A2_PIN）
- 用于电机 A 的制动或辅助控制
特殊说明：
- 需配合 TIM10 使用实现 H 桥控制
- 注意死区时间设置（需硬件或软件实现）
************************************************************************* */
void TIM11_PWM_Init(u16 arr, u16 psc)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    /* 时钟使能 */
    RCC_AHB1PeriphClockCmd(DRIVE_A2_GPIO_CLK,
                           ENABLE);  // 使能 GPIO 端口时钟（假设 DRIVE_A2_PORT 为 GPIOF）
    RCC_APB2PeriphClockCmd(DRIVE_A2_TIM_CLK, ENABLE);  // 使能 TIM11 时钟

    /* 引脚复用配置 */
    GPIO_PinAFConfig(DRIVE_A2_PORT, DRIVE_A2_PIN, DRIVE_A2_AF);  // PF7 复用为 TIM11_CH1

    /* GPIO 参数配置 */
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;
    GPIO_InitStructure.GPIO_Pin = DRIVE_A2_PIN;  // PF7 引脚
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;
    GPIO_Init(DRIVE_A2_PORT, &GPIO_InitStructure);  // 应用配置

    /* 定时器时基配置 */
    TIM_TimeBaseInitStructure.TIM_Period = arr;
    TIM_TimeBaseInitStructure.TIM_Prescaler = psc;
    TIM_TimeBaseInitStructure.TIM_ClockDivision = TIM_CKD_DIV1;
    TIM_TimeBaseInitStructure.TIM_CounterMode = TIM_CounterMode_Up;
    TIM_TimeBaseInit(DRIVE_A2_ID, &TIM_TimeBaseInitStructure);  // 初始化 TIM11

    /* PWM 通道配置 */
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;
    TIM_OC1Init(DRIVE_A2_ID, &TIM_OCInitStructure);  // 通道 1 初始化

    /* 预装载配置 */
    TIM_OC1PreloadConfig(DRIVE_A2_ID, TIM_OCPreload_Enable);
    //TIM_CtrlPWMOutputs(DRIVE_A2_ID, ENABLE);             // （仅高级定时器需要）

    TIM_ARRPreloadConfig(DRIVE_A2_ID, ENABLE);

    /* 启动定时器 */
    TIM_Cmd(DRIVE_A2_ID, ENABLE);  // 使能 TIM11
}

/************************************************************************ **
函数功能：电机驱动 PWM 初始化（TIM9 通道，驱动电机 B）
设计特点：
- 使用 TIM9 基本定时器
- 双通道 PWM 输出
- 支持电机 B 的正反转控制
参数说明同 TIM1_PWM_Init
硬件连接：
- 电机 B 使用 TIM9_CH1 和 TIM9_CH2
- 需确保 DRIVE_B1_ID 宏定义为 TIM9
************************************************************************* */
void TIM9_PWM_Init(u16 arr, u16 psc)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    /* 时钟使能 */
    RCC_AHB1PeriphClockCmd(DRIVE_B1_GPIO_CLK, ENABLE);  // GPIO 时钟
    RCC_APB2PeriphClockCmd(DRIVE_B1_TIM_CLK, ENABLE);   // TIM9 时钟

    /* 引脚复用配置 */
    GPIO_PinAFConfig(DRIVE_B1_PORT, DRIVE_B1_PIN_Source, DRIVE_B1_AF);  //TIM9_CH1
    GPIO_PinAFConfig(DRIVE_B1_PORT, DRIVE_B2_PIN_Source, DRIVE_B2_AF);  //TIM9_CH2

    /* GPIO 参数配置 */
    GPIO_InitStructure.GPIO_Pin = DRIVE_B1_PIN | DRIVE_B2_PIN;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;
    GPIO_Init(DRIVE_B1_PORT, &GPIO_InitStructure);  // 应用配置

    /* 定时器时基配置 */
    TIM_TimeBaseInitStructure.TIM_Period = arr;                  // PWM 周期
    TIM_TimeBaseInitStructure.TIM_Prescaler = psc;               // 预分频
    TIM_TimeBaseInitStructure.TIM_ClockDivision = TIM_CKD_DIV1;  // 时钟分频
    TIM_TimeBaseInitStructure.TIM_CounterMode = TIM_CounterMode_Up;
    TIM_TimeBaseInit(DRIVE_B1_ID, &TIM_TimeBaseInitStructure);  // 初始化 TIM9

    /* PWM 通道配置 */
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;

    TIM_OC1Init(DRIVE_B1_ID, &TIM_OCInitStructure);  // 通道 1
    TIM_OC2Init(DRIVE_B2_ID, &TIM_OCInitStructure);  // 通道 2

    /* 预装载配置 */
    TIM_OC1PreloadConfig(DRIVE_B1_ID, TIM_OCPreload_Enable);
    TIM_OC2PreloadConfig(DRIVE_B2_ID, TIM_OCPreload_Enable);

    TIM_ARRPreloadConfig(DRIVE_B1_ID, ENABLE);  // ARR 预装载

    /* 启动定时器 */
    TIM_Cmd(DRIVE_B1_ID, ENABLE);  // 使能 TIM9
}

/************************************************************************ **
函数功能：电机 A 驱动 PWM 初始化（TIM10 通道）
硬件配置：
- 使用 TIM10 基本定时器
- 单通道 PWM 输出（DRIVE_A1_PIN）
- 支持电机 A 的单方向速度控制
参数说明：
- arr：自动重装载值（决定 PWM 频率）
- psc：预分频系数
频率公式：
PWM 频率 = 定时器时钟 / [(arr+1)*(psc+1)]
典型配置：
@84MHz 时钟，arr=16799，psc=0 → 10kHz PWM
************************************************************************* */
void TIM10_PWM_Init(u16 arr, u16 psc)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    /* 时钟使能 */
    RCC_AHB1PeriphClockCmd(DRIVE_A1_GPIO_CLK,
                           ENABLE);  // 使能 GPIO 端口时钟（假设 DRIVE_A1_PORT 为 GPIOF）
    RCC_APB2PeriphClockCmd(DRIVE_A1_TIM_CLK, ENABLE);  // 使能 TIM10 时钟（APB2 总线）

    /* 引脚复用配置 */
    GPIO_PinAFConfig(DRIVE_A1_PORT, DRIVE_A1_PIN_Source, DRIVE_A1_AF);
    // 将 PF6 复用为 TIM10_CH1

    /* GPIO 参数初始化 */
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;        // 复用功能模式
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;      // 推挽输出（增强驱动能力）
    GPIO_InitStructure.GPIO_Pin = DRIVE_A1_PIN;         // 选择 PF6 引脚
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;        // 上拉电阻（防止悬空）
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 高速模式（确保 PWM边沿质量）
    GPIO_Init(DRIVE_A1_PORT, &GPIO_InitStructure);      // 应用配置到 GPIOF

    /* 定时器时基配置 */
    TIM_TimeBaseInitStructure.TIM_Period = arr;     // 自动重装载值（决定 PWM 周期）
    TIM_TimeBaseInitStructure.TIM_Prescaler = psc;  // 预分频系数（时钟分频）
    TIM_TimeBaseInitStructure.TIM_ClockDivision = TIM_CKD_DIV1;  // 时钟分割（与输入捕获相关）
    TIM_TimeBaseInitStructure.TIM_CounterMode = TIM_CounterMode_Up;  // 向上计数模式
    TIM_TimeBaseInit(DRIVE_A1_ID, &TIM_TimeBaseInitStructure);       // 初始化 TIM10

    /* PWM 通道配置 */
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;  // PWM 模式 1（CNT<CCR 时有效）
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;  // 使能输出
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;      // 高电平有效
    TIM_OC1Init(DRIVE_A1_ID, &TIM_OCInitStructure);                // 初始化通道 1

    /* 预装载配置 */
    TIM_OC1PreloadConfig(DRIVE_A1_ID, TIM_OCPreload_Enable);  // 使能通道 1 预装载

    /* 特别注意：TIM10 作为基本定时器无需以下配置 */
    // TIM_CtrlPWMOutputs(TIM10,ENABLE); // 该配置仅高级定时器需要（TIM1/TIM8）

    TIM_ARRPreloadConfig(DRIVE_A1_ID, ENABLE);  // 使能 ARR 预装载

    /* 启动定时器 */
    TIM_Cmd(DRIVE_A1_ID, ENABLE);  // 使能 TIM10 计数器
}

/************************************************************************ **
函数功能：电机 A 辅助驱动 PWM 初始化（TIM11 通道）
硬件特性：
- 使用 TIM11 基本定时器
- 单通道 PWM 输出（DRIVE_A2_PIN）
- 用于电机 A 的制动或辅助控制
特殊说明：
- 需配合 TIM10 使用实现 H 桥控制
- 注意死区时间设置（需硬件或软件实现）
************************************************************************* */
void TIM11_PWM_Init(u16 arr, u16 psc)
{
    TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStructure;
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    /* 时钟使能 */
    RCC_AHB1PeriphClockCmd(DRIVE_A2_GPIO_CLK,
                           ENABLE);  // 使能 GPIO 端口时钟（假设 DRIVE_A2_PORT 为 GPIOF）
    RCC_APB2PeriphClockCmd(DRIVE_A2_TIM_CLK, ENABLE);  // 使能 TIM11 时钟
    /* 引脚复用配置 */
    GPIO_PinAFConfig(DRIVE_A2_PORT, DRIVE_A2_PIN, DRIVE_A2_AF);  // PF7 复用为 TIM11_CH1

    /* GPIO 参数配置 */
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;
    GPIO_InitStructure.GPIO_Pin = DRIVE_A2_PIN;  // PF7 引脚
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;
    GPIO_Init(DRIVE_A2_PORT, &GPIO_InitStructure);  // 应用配置

    /* 定时器时基配置 */
    TIM_TimeBaseInitStructure.TIM_Period = arr;
    TIM_TimeBaseInitStructure.TIM_Prescaler = psc;
    TIM_TimeBaseInitStructure.TIM_ClockDivision = TIM_CKD_DIV1;
    TIM_TimeBaseInitStructure.TIM_CounterMode = TIM_CounterMode_Up;
    TIM_TimeBaseInit(DRIVE_A2_ID, &TIM_TimeBaseInitStructure);  // 初始化 TIM11

    /* PWM 通道配置 */
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;
    TIM_OC1Init(DRIVE_A2_ID, &TIM_OCInitStructure);  // 通道 1 初始化

    /* 预装载配置 */
    TIM_OC1PreloadConfig(DRIVE_A2_ID, TIM_OCPreload_Enable);

    //TIM_CtrlPWMOutputs(DRIVE_A2_ID, ENABLE);             // （仅高级定时器需要）

    TIM_ARRPreloadConfig(DRIVE_A2_ID, ENABLE);

    /* 启动定时器 */
    TIM_Cmd(DRIVE_A2_ID, ENABLE);  // 使能 TIM11
}

/************************************************************************ **
函数功能：电机驱动 PWM 初始化（TIM1 通道，驱动电机 C/D）
硬件配置：
- 使用 TIM1 高级定时器产生 4 路 PWM
- 驱动电机 C 和 D 的正反转控制
- 支持 PWM 模式 1，推挽输出模式
参数说明：
- arr：自动重装载值（决定 PWM 频率）
- psc：预分频系数（时钟分频）
计算公式：
PWM 频率 = 定时器时钟 / [(arr+1)*(psc+1)]
典型配置：
@72MHz 主频，arr=7199，psc=0 → 10kHz PWM
************************************************************************* */
void TIM1_PWM_Init(u16 arr, u16 psc)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    TIM_TimeBaseInitTypeDef TIM_TimeBaseStructure;
    TIM_OCInitTypeDef TIM_OCInitStructure;

    /* 外设时钟使能 */
    RCC_AHB1PeriphClockCmd(DRIVE_C1_GPIO_CLK, ENABLE);  // 使能 GPIO 端口时钟
    RCC_APB2PeriphClockCmd(DRIVE_C1_TIM_CLK, ENABLE);   // 使能 TIM1 时钟（APB2 总线）

    /* GPIO 复用配置 */
    GPIO_PinAFConfig(DRIVE_C1_PORT, DRIVE_C1_PIN_Source, DRIVE_C1_AF);
    // 电机 C1 引脚复用为 TIM1_CH1——PA8
    GPIO_PinAFConfig(DRIVE_C2_PORT, DRIVE_C2_PIN_Source, DRIVE_C2_AF);
    // 电机 C2 引脚复用为 TIM1_CH2——PA9
    GPIO_PinAFConfig(DRIVE_D1_PORT, DRIVE_D1_PIN_Source, DRIVE_D1_AF);
    // 电机 D1 引脚复用为 TIM1_CH3——PA10
    GPIO_PinAFConfig(DRIVE_D2_PORT, DRIVE_D2_PIN_Source, DRIVE_D2_AF);
    // 电机 D2 引脚复用为 TIM1_CH4——PA11

    /* GPIO 参数配置 */
    GPIO_InitStructure.GPIO_Pin = DRIVE_C1_PIN | DRIVE_C2_PIN | DRIVE_D1_PIN | DRIVE_D2_PIN;
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_AF;        // 复用功能模式
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;  // 高速模式（确保 PWM波形质量）
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;      // 推挽输出（增强驱动能力）
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;        // 上拉电阻（防止悬空状态）
    GPIO_Init(DRIVE_C1_PORT, &GPIO_InitStructure);      // 应用配置到 GPIO 端口

    /* 定时器时基配置 */
    TIM_TimeBaseStructure.TIM_Period = arr;                  // 自动重装载值（决定 PWM 周期）
    TIM_TimeBaseStructure.TIM_Prescaler = psc;               // 预分频系数（时钟分频）
    TIM_TimeBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;  // 时钟分割（与外部触发相关）
    TIM_TimeBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;  // 向上计数模式
    TIM_TimeBaseInit(DRIVE_C1_ID, &TIM_TimeBaseStructure);       // 初始化 TIM1 时基

    /* PWM 输出通道配置 */
    TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;  // PWM 模式 1（CNT<CCR 时有效）
    TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;  // 使能输出
    TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;      // 高电平有效

    // 初始化四个通道（CH1-CH4）
    TIM_OC1Init(DRIVE_C1_ID, &TIM_OCInitStructure);  // 电机 C1 通道
    TIM_OC2Init(DRIVE_C2_ID, &TIM_OCInitStructure);  // 电机 C2 通道
    TIM_OC3Init(DRIVE_D1_ID, &TIM_OCInitStructure);  // 电机 D1 通道
    TIM_OC4Init(DRIVE_D2_ID, &TIM_OCInitStructure);  // 电机 D2 通道

    /* 高级定时器特殊配置 */
    TIM_CtrlPWMOutputs(DRIVE_C1_ID, ENABLE);  // 必须使能 PWM 主输出（MOE）

    /* 预装载使能配置 */
    TIM_OC1PreloadConfig(DRIVE_C1_ID, TIM_OCPreload_Enable);  // 通道 1 预装载
    TIM_OC2PreloadConfig(DRIVE_C1_ID, TIM_OCPreload_Enable);  // 通道 2 预装载
    TIM_OC3PreloadConfig(DRIVE_C1_ID, TIM_OCPreload_Enable);  // 通道 3 预装载
    TIM_OC4PreloadConfig(DRIVE_C1_ID, TIM_OCPreload_Enable);  // 通道 4 预装载

    TIM_ARRPreloadConfig(DRIVE_C1_ID, ENABLE);  // 自动重装载预装载使能

    /* 启动定时器 */
    TIM_Cmd(DRIVE_C1_ID, ENABLE);  // 使能 TIM1 计数器
}

/**
  * @brief 配置自动重载预装载功能
  * @param TIMx: 定时器实例（TIM1-TIM14）
  * @param NewState: 预装载使能状态（ENABLE/DISABLE）
  * @retval 无
  *
  * @ARPE 功能说明：
  * - 启用时（ARPE=1）：ARR 修改写入预装载寄存器，在下个周期生效
  * - 禁用时（ARPE=0）：ARR 直接写入活动寄存器，立即生效
  * - 推荐运行时修改 ARR 值时启用该功能以保证时序稳定性
  */
void TIM_ARRPreloadConfig(TIM_TypeDef *TIMx, FunctionalState NewState)
{
    /* Check the parameters */
    assert_param(IS_TIM_ALL_PERIPH(TIMx));
    assert_param(IS_FUNCTIONAL_STATE(NewState));

    if (NewState != DISABLE)
    {
        /* 启用 ARR 预装载缓冲 */
        TIMx->CR1 |= TIM_CR1_ARPE;  // 设置 ARPE 位
                                    /* 此时修改 ARR 不会立即影响当前计数周期 */
    }
    else
    {
        /* 禁用预装载缓冲 */
        TIMx->CR1 &= (uint16_t)~TIM_CR1_ARPE;  // 清除 ARPE 位
                                               /* ARR 修改将直接作用于当前周期 */
    }
}
```

##### 第一层：顶层调用意图与作用

**总体目的**

电机 ABCD-PWM 初始化的核心目标是：

- 为 4 个电机 A、B、C、D 生成可控的 PWM 调速信号；
- 采用多个定时器（TIM10/11/9/1）分别驱动每个电机的正反向控制通道；
- 支持 H 桥方式驱动，每个电机配备 1~2 个 PWM 通道；
- 以 10kHz 频率输出稳定 PWM 波形，满足高速电机响应需求。

**功能归纳**

| 电机 | 驱动通道 | 使用定时器 | 通道配置 | 控制特性 |
| --- | --- | --- | --- | --- |
| A | A1 / A2 | TIM10 / TIM11 | CH1 | 双向PWM控制 |
| B | B1 / B2 | TIM9 | CH1 / CH2 | 双向PWM控制 |
| C | C1 / C2 | TIM1 | CH1 / CH2 | 双向PWM控制 |
| D | D1 / D2 | TIM1 | CH3 / CH4 | 双向PWM控制 |

##### 第二层：中层初始化流程逻辑

**步骤通用流程（以 TIM10 为例）**

**1. 外设时钟使能：**

- 启用对应 GPIO 和 TIM 时钟，如：`RCC_APB2PeriphClockCmd(TIM10, ENABLE)`;

**2. GPIO 配置为复用输出：**

- 设置为 `GPIO_Mode_AF`，使 `TIMx_CHy` 输出引脚连接到 PWM 功能；
- 设置为推挽+上拉+高速，以保证 PWM 边沿清晰、驱动能力强；

**3. 定时器时基配置（PWM 周期）：**

- 设置 ARR = 16799，PSC = 0；
- 频率计算：

$$
f_{\mathrm{PWM}}=\frac{168\,\mathrm{MHz}}{(16799+1)(0+1)}=10\,\mathrm{kHz}
$$

**4. PWM 通道配置：**

- 使用 PWM 模式 1：当 CNT < CCRx 输出有效电平；
- 默认占空比 = 0，需后续写 CCRx 修改；
- 设置输出极性为高电平有效。

**5. 使能预装载：**

- 对 CCRx 和 ARR 使能预装载，避免更新过程引起输出抖动或毛刺。

**6. 启动定时器：**

- 调用 `TIM_Cmd(TIMx, ENABLE)` 启动 PWM 输出。

##### 第三层：底层寄存器机制详解

**⏱ PWM 生成原理**

PWM 控制核心依赖定时器寄存器组：

| 寄存器 | 功能 | 说明 |
| --- | --- | --- |
| ARR | 自动重装载寄存器 | 控制PWM周期 |
| PSC | 预分频寄存器 | 控制计数器时钟频率 |
| CCR1~CCR4 | 比较匹配寄存器 | 控制输出占空比 |
| CCMRx | 输出比较模式配置 | 配置PWM1模式、预装载等 |
| CCER | 输出使能与极性控制 | 设置CHx输出有效/失能、高/低极性 |

**特殊处理逻辑**

- TIM1 作为高级定时器，需使用 BDTR.MOE 开启 PWM 输出主使能；
- TIM10/11/9 为基本/通用定时器，无需配置 MOE；
- 所有通道需启用 OCxPE（预装载），保证占空比改变在更新事件后生效；
- ARRPreload 控制周期参数是否在下次周期起效。

##### 应用意义（为什么这样做？）

**✅ 1. 独立定时器架构增强控制精度**

使用多个定时器分别控制不同电机/通道：

- 互不干扰，避免通道竞争；
- 可独立设置 PWM 频率、占空比、相位；
- 更灵活实现速度、方向、制动控制策略。

**✅ 2. 满足多种电机控制需求**

- A 电机采用两个 PWM 通道（TIM10+11） 配合控制，用于正转+刹车；
- B 电机使用 TIM9 双通道支持全 H 桥驱动（可双向旋转）；
- C/D 电机共用 TIM1 高级定时器，支持同步控制，利于机械臂或轮式驱动。

**✅ 3. 高速控制，适配中高频响应电机**

- 10kHz PWM 频率可有效防止电机发热与抖动；
- 高频率下占空比调整更平滑，转速线性度更好。

**✅ 4. 寄存器预装载增强系统稳定性**

- 避免“PWM 撕裂”现象；
- 确保在下一个周期整体生效，无跳变/毛刺。

#### 1.2.2.18 IIC 初始化

```c
/*----- IIC 初始化 -----*/
// 初始化 IIC 总线，用于 MPU6050 通信
I2C_GPIOInit();
```

```c
/************************************************************************ **
函数功能：I2C 总线 GPIO 初始化（用于 MPU6050 通信）
@details 本函数完成以下配置：
    1. 使能 GPIOB 时钟（SCL/SDA 所在端口）
    2. 配置 PB6(SCL)和 PB7(SDA)为推挽输出模式
    3. 设置 GPIO 高速模式（100MHz）
    4. 启用内部上拉电阻
    5. 初始化总线为高电平（I2C 空闲状态）
@note 重要说明：
    - 采用软件模拟 I2C 时序（GPIO 电平手动控制）
    - 总线空闲时 SCL 和 SDA 必须保持高电平
    - 推挽输出+上拉实现准双向 IO 特性
    - 适用于标准模式（100kHz）和快速模式（400kHz）
************************************************************************* */
void I2C_GPIOInit(void)
{
    /* GPIO 配置结构体声明 */
    GPIO_InitTypeDef GPIO_InitStructure;  // STM32 GPIO 初始化结构体

    /* 【时钟使能阶段】 */
    // 使能 GPIOB 时钟（SCL_PIN 和 SDA_PIN 所在的端口）
    // SCL_GPIO_CLK 应定义为 RCC_AHB1Periph_GPIOB
    RCC_AHB1PeriphClockCmd(SCL_GPIO_CLK, ENABLE);

    /* 【GPIO 参数配置】 */
    // 同时配置 SCL 和 SDA 引脚（PB8 和 PB9）
    GPIO_InitStructure.GPIO_Pin = SCL_PIN | SDA_PIN;  // 使用位或操作组合引脚

    // 配置为通用输出模式（软件完全控制电平变化）
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_OUT;

    /* 推挽输出配置说明：
       - 输出 0 时：强下拉（直接接地）
       - 输出 1 时：弱上拉（通过内部上拉电阻）*/
    GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;

    /* 高速模式选择：
       - 100MHz 驱动能力：确保快速上升沿
       - 实际通信速率由软件延时决定 */
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;

    /* 上拉电阻启用：
       - 补偿总线电容，确保快速上升沿
       - 当引脚输出高电平时呈现约 40KΩ上拉 */
    GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;

    // 应用配置到 GPIOB 端口（SCL_PORT 应定义为 GPIOB）
    GPIO_Init(SCL_PORT, &GPIO_InitStructure);

    /* 【总线初始化】 */
    // 设置 SCL 和 SDA 为高电平（总线空闲状态）
    // IIC_SCL/IIC_SDA 应为引脚宏定义，例如：
    // #define IIC_SCL GPIOB->BSRRH = GPIO_Pin_6
    // #define IIC_SDA GPIOB->BSRRH = GPIO_Pin_7
    IIC_SCL = 1;  // 等同于 GPIO_SetBits(GPIOB, GPIO_Pin_6)
    IIC_SDA = 1;  // 等同于 GPIO_SetBits(GPIOB, GPIO_Pin_7)
}
```

##### 第一层：顶层调用意图与作用

**主要目的**

该函数旨在初始化 I2C 通信总线的 GPIO 引脚（SCL 与 SDA），为 MPU6050 传感器通信做好物理层准备。该初始化为**软件模拟 I2C（bit-banging）**方式设计，并非使用硬件 I2C 控制器。

**应用场景**

- 面向 MPU6050（六轴陀螺仪+加速度计）的通信初始化；
- 使用 GPIO 软件控制时序而非 STM32 的 I2C 外设（兼容性更强）；
- 实现在启动阶段手动设置 SCL/SDA 的初始状态，避免传感器误识别。

##### 第二层：中层初始化逻辑流程（按步骤分解）

**Step-by-step 初始化过程**

**① GPIO 时钟使能**

```c
RCC_AHB1PeriphClockCmd(SCL_GPIO_CLK, ENABLE);
```

- 启用 GPIOB 所在的时钟，为后续引脚配置提供基础。

**② 引脚功能配置（PB6/SCL 与 PB7/SDA）**

```c
GPIO_InitStructure.GPIO_Pin = SCL_PIN | SDA_PIN;
GPIO_InitStructure.GPIO_Mode = GPIO_Mode_OUT;
GPIO_InitStructure.GPIO_OType = GPIO_OType_PP;
GPIO_InitStructure.GPIO_Speed = GPIO_Speed_100MHz;
GPIO_InitStructure.GPIO_PuPd = GPIO_PuPd_UP;
GPIO_Init(SCL_PORT, &GPIO_InitStructure);
```

- 设置为通用推挽输出模式，以便软件通过写高/低电平模拟 I2C 协议；
- 启用上拉电阻，确保空闲时 SCL/SDA 为高电平；
- 采用高速 IO 驱动能力以适应 I2C 快速/标准模式。

**③ 设置初始电平（I2C 空闲状态）**

```c
IIC_SCL = 1;
IIC_SDA = 1;
```

- 设置 SCL/SDA 线为高电平，即 I2C 总线空闲状态；
- 避免上电时传感器误判为起始/停止条件。

##### 第三层：底层寄存器机制详解

**GPIO 配置本质**

`I2C_GPIOInit` 的所有操作本质上是对如下寄存器的配置：

| 寄存器 | 位段 | 说明 |
| --- | --- | --- |
| RCC_AHB1ENR | GPIOBEN | 打开GPIOB端口时钟 |
| GPIOx_MODER | MODER6/7 = 01 | 设置为通用输出模式 |
| GPIOx_OTYPER | OTyper6/7 = 0 | 设置为推挽输出 |
| GPIOx_OSPEEDR | OSPEED6/7 = 10 | 设置为高速（100MHz） |
| GPIOx_PUPDR | PUPDR6/7 = 01 | 使能上拉 |
| GPIOx_ODR 或 BSRR | Bit 6/7 | 设置SCL/SDA初始高电平 |

⚙ 软件模拟 I2C 机制

- 通过控制 GPIO 的电平上升/下降，软件模拟 I2C 的起始、数据、应答、停止等序列；
- 每一次 `GPIO_SetBits` / `GPIO_ResetBits` 调用相当于时钟脉冲或数据位变化；
- 与硬件 I2C 相比自由度更高，但 CPU 占用率更高，适合控制节奏可控的场合。

##### 应用意义（为什么要这样做？）

**✅ 1. 软件 I2C 的灵活性**

- 不依赖硬件 I2C 外设资源，便于任意引脚复用；
- 在 STM32 资源紧张或需兼容多类型传感器时更具适应性。

**✅ 2. 引脚电气特性优化**

- 使用推挽输出 + 内部上拉确保信号边沿清晰；
- 即便在电气干扰或线缆电容较大的情况下，也能稳定传输 I2C 时序。

**✅ 3. 通信安全起始**

- `IIC_SCL`/SDA 初始置高符合 I2C 协议“空闲态”定义（SCL=1, SDA=1）；
- 避免上电瞬间误产生 START 条件引发通信混乱或锁死。

**✅ 4. 可控的软件延时策略**

- 因为使用 GPIO 模拟，因此通信速率完全由 `delay_us` 决定；
- 可按需配置为标准模式（100kHz）或快速模式（400kHz）。

#### 1.2.2.19 MP6050 初始化

```c
/*----- MPU6050 初始化 -----*/
// 初始化 MPU6050，用于读取车辆的三轴姿态、三轴角速度和三轴加速度信息
MPU6050_initialize();
```

```c
/**************************** MPU6050 初始化函数
**************************/
/**
 * @brief 初始化 MPU6050 传感器进入工作状态
 * @return 0-成功 1-设备 ID 校验失败
 * @note 执行流程：
 * 1. 硬件复位 → 2. 基础配置 → 3. 采样率设置 → 4. 设备验证
 */
u8 MPU6050_initialize(void)
{
    u8 res;
    /*----- 硬件复位 -----*/
    I2C_WriteOneByte(devAddr, MPU6050_RA_PWR_MGMT_1, 0X80);  // 发送复位命令（bit7=1）
    delay_ms(200);  // 等待复位完成（数据手册要求至少 100ms）

    /*----- 基础功能配置 -----*/
    I2C_WriteOneByte(devAddr, MPU6050_RA_PWR_MGMT_1, 0X00);  // 退出睡眠模式

    // 传感器量程配置
    MPU6050_setFullScaleGyroRange(MPU6050_GYRO_FS_500);  // 陀螺仪±500dps
    MPU6050_setFullScaleAccelRange(MPU6050_ACCEL_FS_2);  // 加速度计±2g

    /*----- 接口配置 -----*/
    I2C_WriteOneByte(devAddr, MPU6050_RA_INT_ENABLE, 0X00);  // 禁用所有中断
    I2C_WriteOneByte(devAddr, MPU6050_RA_USER_CTRL, 0X00);   // 禁用 I2C 主模式
    I2C_WriteOneByte(devAddr, MPU6050_RA_FIFO_EN, 0X00);     // 关闭 FIFO

    /*----- INT 引脚配置 -----*/
    I2C_WriteOneByte(devAddr, MPU6050_RA_INT_PIN_CFG,
                     0X80);  // INT 引脚配置成低电平有效（bit7=1）

    /*----- 设备验证 -----*/
    res = I2C_ReadOneByte(devAddr, MPU6050_RA_WHO_AM_I);  // 读取设备 ID
    if (res == MPU6050_DEFAULT_ADDRESS)
    {  // 验证 ID 是否为 0x68
        // 时钟与电源配置
        I2C_WriteOneByte(devAddr, MPU6050_RA_PWR_MGMT_1, 0X01);  // 使用 X 轴陀螺 PLL 作为时钟源
        I2C_WriteOneByte(devAddr, MPU6050_RA_PWR_MGMT_2, 0X00);  // 启用所有传感器
        MPU6050_Set_Rate(50);                                    // 设置 50Hz 采样率
        return 0;
    }
    else
    {
        return 1;  // ID 校验失败
    }
}

/************************************************************************ **
函数功能：通过 I2C 总线向指定设备的指定寄存器写入一个字节的数据
入口参数：
    DevAddr：目标设备的 I2C 地址
    RegAddr：目标寄存器地址
    Data：要写入的字节数据
返回值：
    成功写入时返回 1
************************************************************************* */
u8 I2C_WriteOneByte(uint8_t DevAddr, uint8_t RegAddr, uint8_t Data)
{
    I2C_Start();                                         // 发送 I2C 起始信号
    I2C_WriteByte(DevAddr | I2C_Direction_Transmitter);  // 发送设备地址和写入方向位
    I2C_WaiteForAck();                                   // 等待从设备的 ACK 响应
    I2C_WriteByte(RegAddr);                              // 发送寄存器地址
    I2C_WaiteForAck();                                   // 等待从设备的 ACK 响应
    I2C_WriteByte(Data);                                 // 发送数据字节
    I2C_WaiteForAck();                                   // 等待从设备的 ACK 响应
    I2C_Stop();                                          // 发送 I2C 停止信号

    return 1;  // 返回 1 表示成功写入
}

/**
 * 函数功能：生成 I2C 起始条件信号
 * 协议时序：
 * ┌───┐     ┌───┐
 * SCL ───┘ └───┘
 * SDA ─────────┐
 *                └───
 *                ↑ 起始条件
 * 时序要求：
 * 1. tSU;STA（起始条件建立时间）≥4.7us（标准模式）
 * 2. tHD;STA（起始条件保持时间）≥4us
 * 错误检测：
 * - 总线占用检测（SDA 未释放时中止操作）
 * - 起始信号有效性验证
 */
void I2C_Start(void)
{
    /* 阶段 0：总线初始化 */
    SDA_OUT();    // 配置 SDA 为推挽输出（例：GPIOB_CRL 寄存器配置）
    IIC_SDA = 1;  // 释放 SDA 线（高电平表示总线空闲）

    /* 总线状态检测（防止多主冲突） */
    if (!READ_SDA)  // 检测到 SDA 被拉低（总线被占用）
        return;     // 中止起始信号生成（实际工程应增加重试机制）
    /* 阶段 1：建立起始条件 */
    IIC_SCL = 1;  // 时钟线置高（准备生成起始条件）
    delay_us(1);  // 保持 tHIGH 时钟高电平时间（≥4us）

    /* 阶段 2：生成起始条件（SCL 高时 SDA↓） */
    IIC_SDA = 0;   // 产生下降沿（起始条件核心时序）
    if (READ_SDA)  // 验证 SDA 是否成功拉低（检测总线竞争）
        return;    // 如果 SDA 仍为高，说明总线控制失败

    /* 阶段 3：保持起始条件 */
    delay_us(1);  // 保持 tHD;STA 时间（≥4us）
    IIC_SCL = 0;  // 时钟线拉低，进入数据传输阶段

    /* 此时总线状态：
     - SCL 低电平（允许数据变化）
     - SDA 低电平（保持起始状态）
     后续可开始发送地址字节 */
}

/************************************************************************ **
函数功能：通过 I2C 总线发送一个字节的数据
入口参数：
    Data：要发送的字节数据
返回值：
    无
************************************************************************* */
void I2C_WriteByte(uint8_t Data)
{
    u8 t;
    SDA_OUT();    // 设置 SDA 为输出模式
    IIC_SCL = 0;  // 拉低时钟开始数据传输
    for (t = 0; t < 8; t++)
    {
        IIC_SDA = (Data & 0x80) >> 7;  // 发送当前字节的最高位
        Data <<= 1;                    // 左移 Data，以便发送下一个位
        delay_us(1);                   // 延时 1 微秒
        IIC_SCL = 1;                   // 设置时钟为高电平，通知从设备读取数据
        delay_us(1);
        IIC_SCL = 0;  // 设置时钟为低电平，准备发送下一个位
        delay_us(1);
    }
}

/**
 * 函数功能：I2C 总线应答等待检测
 * 返回值：
 * - true(1): 成功接收到从设备应答
 * - false(0): 应答超时或总线错误
 * 协议时序：
 * 1. SDA 切换为输入模式
 * 2. 主设备释放 SDA 线（置高）
 * 3. 产生时钟脉冲
 * 4. 检测 SDA 线电平状态
 * 注意事项：
 * - 超时后会主动发送停止信号复位总线
 * - 典型超时时间：50*(1us+1us)=100us（实际包含循环开销）
 */
bool I2C_WaiteForAck(void)
{
    u8 ucErrTime = 0;  // 超时计数器（8 位无符号，范围 0-255）

    /* 配置 SDA 线为输入模式 */
    SDA_IN();  // 调用硬件层 GPIO 模式配置（通常设置为浮空输入）

    /* 主设备释放 SDA 线（高电平）*/
    IIC_SDA = 1;  // 设置输出寄存器为高，结合输入模式实现总线释放

    /* 建立时序-保持 t_VD;DAT 数据有效时间 */
    delay_us(1);  // 满足 I2C 协议 t_SU;DAT ≥ 250ns 的要求

    /* 产生时钟脉冲（SCL 上升沿）*/
    IIC_SCL = 1;  // 时钟线置高，从设备应在此时钟高电平期间读取 SDA
    delay_us(1);  // 保持时钟高电平时间满足 t_HIGH ≥ 4us（标准模式）

    /* 检测应答窗口（SCL 高电平期间）*/
    while (READ_SDA)  // 持续检测 SDA 线电平状态（0 表示收到 ACK）
    {
        ucErrTime++;
        if (ucErrTime > 50)  // 超时阈值（约 50us+）
        {
            /* 总线异常处理 */
            I2C_Stop();    // 发送停止条件复位总线：SCL↑→SDA↑
            return false;  // 返回错误码（可能原因：从设备无响应/总线冲突）
        }
        delay_us(1);  // 检测间隔周期（降低 CPU 占用率）
    }

    /* 完成应答检测 */
    IIC_SCL = 0;  // 时钟线置低，准备后续操作（保持总线有效状态）
    return true;  // 成功标志（检测到 SDA 被从设备拉低）
}

/**
 * 函数功能：生成 I2C 停止条件信号
 * 协议时序：
 * ┌───┐     ┌───┐
 * SCL ───┘ └───┘
 * SDA ──┐         ┌───
 *         └───┬─────┘
 *             ↑ 停止条件
 * 时序要求：
 * 1. SCL 高电平期间 SDA 产生上升沿
 * 2. tSU:STO（停止条件建立时间）≥4us（标准模式）
 * 作用效果：
 * - 终止当前通信会话
 * - 释放总线控制权
 */
void I2C_Stop(void)
{
    /* 配置 SDA 线为输出模式（主设备控制） */
    SDA_OUT();  // 宏展开：GPIOx->CRL &= 0X0FFFFFFF; GPIOx-
    > CRL |= 0X30000000;

    /* 阶段 1：准备停止条件 */
    IIC_SCL = 0;  // 确保时钟线为低，允许改变数据线
    IIC_SDA = 0;  // 预置数据线低电平（为上升沿做准备）
    delay_us(1);  // 保持 tVD;DAT 数据有效时间（≥0us）

    /* 阶段 2：生成停止条件时序 */
    IIC_SCL = 1;  // 时钟线先置高（满足停止条件时序要求）
    delay_us(1);  // 保持 tSU;STO 停止条件建立时间（标准模式≥4us）

    /* 阶段 3：产生停止条件（SCL 高电平期间 SDA↑）*/
    IIC_SDA = 1;  // 在 SCL 高电平期间产生上升沿→停止条件
    delay_us(1);  // 保持 tBUF 总线空闲时间（≥4.7us）
    /* 总线状态：
    此时 SCL 和 SDA 均为高电平，进入总线空闲状态
    其他主设备可检测到总线空闲后发起通信 */
}
```

##### 第一层：顶层调用意图和作用

**总体目标**

`MPU6050_initialize` 函数用于初始化 MPU6050 传感器，确保其具备稳定输出：

- 三轴加速度
- 三轴角速度（陀螺仪）
- 以及后续姿态解算所需的数据基础

此初始化确保 MPU6050 从上电状态进入工作状态，通信通道畅通，输出配置正确。

##### 第二层：中层初始化逻辑流程（按步骤分解）

**步骤结构梳理**

| 步骤编号 | 操作 | 说明 |
| --- | --- | --- |
| ① | 硬件复位 | 向 PWR_MGMT_1 写 0x80，将MPU重置（bit7=1） |
| ② | 退出睡眠状态 | 写 0x00 到 PWR_MGMT_1 寄存器 |
| ③ | 配置陀螺仪量程 | 写入 GYRO_CONFIG，设置为 ±500°/s |
| ④ | 配置加速度计量程 | 写入 ACCEL_CONFIG，设置为 ±2g |
| ⑤ | 禁用中断、FIFO | 确保无多余功能干扰主控读取 |
| ⑥ | 设置INT引脚 | 写入 INT_PIN_CFG，低电平有效 |
| ⑦ | 读取WHO_AM_I寄存器 | 校验设备ID是否为 0x68，确保通信正常 |
| ⑧ | 配置时钟源与采样率 | 设定为使用X轴陀螺仪PLL作为时钟源，采样频率50Hz |

##### 第三层：底层寄存器机制详解

**寄存器级配置说明**

| 寄存器地址（宏） | 操作内容 | 位说明 |
| --- | --- | --- |
| MPU6050_RA_PWR_MGMT_1 | 0x80 → 复位 | bit7=1表示复位MPU6050 |
| MPU6050_RA_PWR_MGMT_1 | 0x00 → 启动 | 退出睡眠，使用内部时钟 |
| MPU6050_RA_GYRO_CONFIG | 配置为±500°/s | bit4:3设置陀螺仪全量程范围 |
| MPU6050_RA_ACCEL_CONFIG | 配置为±2g | bit4:3设置加速度计全量程范围 |
| MPU6050_RA_INT_ENABLE | 0x00 | 禁用所有中断 |
| MPU6050_RA_FIFO_EN | 0x00 | 禁止FIFO |
| MPU6050_RA_USER_CTRL | 0x00 | 禁用I2C主模式 |
| MPU6050_RA_INT_PIN_CFG | 0x80 | 低电平有效 |
| MPU6050_RA_WHO_AM_I | 读取期望值 0x68 | 设备识别码，确认MPU6050在线 |
| MPU6050_RA_PWR_MGMT_1 | 0x01 | 使用X轴陀螺仪PLL作为时钟源 |
| MPU6050_RA_PWR_MGMT_2 | 0x00 | 启用所有传感器 |

##### 应用意义（为什么要这样做？）

**✅ 1. 确保传感器稳定工作**

> MPU6050 上电后默认为睡眠状态，只有在明确初始化之后才能进行数据采集。复位、退出睡眠和设备 ID 验证是标准的上电初始化流程。

**✅ 2. 采样精度与带宽的平衡配置**

> 选择±500°/s、±2g 是为了兼顾分辨率与测量范围的需求，使陀螺仪与加速度计对常规移动和旋转具备良好的解析度。

**✅ 3. 采样率设定与系统同步**

> 设置 50Hz 采样率能与主控任务周期对齐，避免数据失步或抖动问题。

**✅ 4. 旁路模式提高兼容性**

> 启用旁路模式，主控可以在 I2C 总线上与多个设备（如 MPU6050+磁力计）共享通信通道，而不需额外 I2C 切换。

**✅ 5. 全面禁用冗余功能（FIFO/中断）**

> 在主控主动采样模式下，中断和 FIFO 会干扰控制逻辑，需禁用以确保“读到即最新”。

### 1.2.3 电源管理（低功耗恢复）

```c
/* 电源状态检测与恢复 */
if (PWR_GetFlagStatus(PWR_FLAG_SB) != RESET)
{
    // 从待机模式唤醒后的处理
    PWR_ClearFlag(PWR_FLAG_SB);  // 清除待机标志位
    // 可在此添加状态恢复代码（如外设重初始化）
}
```

```c
/**
  * @brief 获取电源控制模块(PWR)的状态标志位
  * @param PWR_FLAG: 需要查询的状态标志，支持以下值：
  *            @arg PWR_FLAG_WU:    唤醒事件标志（从低功耗模式唤醒）
  *            @arg PWR_FLAG_SB:    待机模式标志
  *            @arg PWR_FLAG_PVDO: 可编程电压检测输出标志
  *            @arg PWR_FLAG_BRR: 备份稳压器就绪标志
  *            @arg PWR_FLAG_VOSRDY: 电压调节器就绪标志
  *            @arg PWR_FLAG_ODRDY: 过驱动模式就绪标志（仅 F42x/43x）
  *            @arg PWR_FLAG_ODSWRDY: 过驱动切换就绪标志（仅 F42x/43x）
  *            @arg PWR_FLAG_UDRDY: 欠驱动模式就绪标志（仅 F42x/43x）
  * @retval FlagStatus 标志位状态：
  *         SET - 标志位已置位（条件成立）
  *         RESET - 标志位未置位（条件不成立）
  * @note 典型应用场景：
  *        - 检测是否发生唤醒事件
  *        - 验证低功耗模式切换状态
  *        - 监控电压调节器工作状态
  */
FlagStatus PWR_GetFlagStatus(uint32_t PWR_FLAG)
{
    FlagStatus bitstatus = RESET;  // 初始化返回值为未置位状态

    /* 验证输入参数的有效性 */
    assert_param(IS_PWR_GET_FLAG(PWR_FLAG));  // 检查标志位参数是否在允许范围内

    /* 通过位与操作检测指定标志位状态：
     - 读取 PWR 控制/状态寄存器(CSR)
     - 与输入标志位掩码进行按位与运算
     - 结果非零表示标志位已置位 */
    if ((PWR->CSR & PWR_FLAG) != (uint32_t)RESET)
    {
        bitstatus = SET;  // 标志位有效，返回置位状态
    }
    else
    {
        bitstatus = RESET;  // 标志位无效，保持复位状态
    }

    /* 返回最终检测结果 */
    return bitstatus;  // 返回标志位的实时状态
}

/**
  * @brief 清除电源控制模块(PWR)的状态标志位
  * @param PWR_FLAG: 需要清除的标志位，支持以下值：
  *            @arg PWR_FLAG_WU: 唤醒事件标志（从低功耗模式唤醒）
  *            @arg PWR_FLAG_SB: 待机模式进入标志
  *            @arg PWR_FLAG_UDRDY: 欠压驱动就绪标志（仅 STM32F42xxx/43xxx系列）
  * @note 实现原理：
  * - 通过写控制寄存器(CR)或控制状态寄存器(CSR)的特定位置位来清除标志
  * - 不同芯片型号采用不同的寄存器操作策略
  * - 标志位清除机制：通过置位控制寄存器对应标志偏移位实现
  * @warning 操作前必须确保 PWR_FLAG 参数合法性
  * @retval 无
  */
void PWR_ClearFlag(uint32_t PWR_FLAG)
{
    /* 参数有效性校验 */
    // 使用断言验证标志位参数是否在允许范围内
    // IS_PWR_CLEAR_FLAG 宏定义验证 PWR_FLAG 的有效组合
    assert_param(IS_PWR_CLEAR_FLAG(PWR_FLAG));

/* 针对 F42x/43x 系列的处理 (包含 UDRDY 标志的特殊处理) */
// 该系列芯片新增了低功耗模式相关标志
#if defined(STM32F427_437xx) || defined(STM32F429_439xx)
    // 非 UDRDY 标志处理流程
    if (PWR_FLAG != PWR_FLAG_UDRDY)
    {
        /* 标准标志清除方式：
     * 将标志位左移 2 位后写入 CR 寄存器
     * 原因为 CR 寄存器标志位偏移地址=标志位值+2
     * 例如：PWR_FLAG_WU(0x01)对应 CR 寄存器 bit3 位置位 */
        PWR->CR |= PWR_FLAG << 2;
    }
    // UDRDY 特殊标志处理
    else
    {
        /* 低功耗模式就绪标志特殊处理：
     * 直接设置 CSR 寄存器的 UDRDY 位（第 3 位）
     * 该标志位在控制/状态寄存器中直接对应 */
        PWR->CSR |= PWR_FLAG_UDRDY;
    }
#endif /* STM32F427_437xx || STM32F429_439xx */

/* 针对 F40x/41x/F401/F411 系列的处理 */
// 这些系列没有 UDRDY 标志，统一处理方式
#if defined(STM32F40_41xxx) || defined(STM32F401xx) || defined(STM32F411xE)
    /* 通用标志清除方式：
   * 所有标志位统一左移 2 位写入 CR 寄存器
   * 例如：清除唤醒标志时，PWR_FLAG_WU(0x01)左移 2 位后对应 CR 寄存器 bit3*/
    PWR->CR |= PWR_FLAG << 2;
#endif /* STM32F40_41xxx || STM32F401xx || STM32F411xE */
}
```

- 目的：检测系统是否从待机（Standby）模式中唤醒。
- `PWR_FLAG_SB` 表示待机唤醒标志，如果设置，则说明是从低功耗模式返回。
- `PWR_ClearFlag()` 清除该标志，为下一次进入低功耗状态做准备。
- 可在此插入重建外设状态、恢复中断、清空缓存等操作。

#### 第一层：顶层调用意图和作用

**功能目标**

该部分代码的目的是检测系统是否从待机模式唤醒，并进行必要的状态清除与恢复处理。这是典型的低功耗恢复流程的第一步，用于确保系统在从“待机模式（Standby）”恢复后能够重新进入正常运行状态。

**顶层意图**

- 检查 `PWR_FLAG_SB` 标志：判断系统是否处于“待机唤醒”状态。
- 如果是，则清除该标志，并可选地恢复相关外设或系统参数。

#### 第二层：中层初始化逻辑流程（按步骤分解）

**步骤结构**

| 步骤编号 | 操作 | 说明 |
| --- | --- | --- |
| ① | 调用 PWR_GetFlagStatus() | 检查 PWR_FLAG_SB 是否被置位，确认是否从待机唤醒 |
| ② | 如果标志置位，调用 PWR_ClearFlag() | 清除待机标志位，避免重复进入恢复流程 |
| ③ | （可选）恢复系统状态 | 如外设重初始化、LCD恢复、时钟重新配置等操作，可在该结构体内扩展执行 |

#### 第三层：底层寄存器机制详解

**1. `PWR_GetFlagStatus()` 实现机制**

```c
bitstatus = (PWR->CSR & PWR_FLAG) ? SET : RESET;
```

**工作逻辑**

- PWR->CSR 为电源控制状态寄存器，包含多个电源相关标志位。
- `PWR_FLAG_SB` 表示待机模式标志。
- 当 MCU 从 Standby 模式唤醒后，硬件自动将该位置 1。

**✅ 应用意义**

- 通过该函数读取 CSR 寄存器特定位的状态，判断系统是否经历了待机唤醒。
- 有助于在 `main()` 函数内分支执行初始化路径（如跳过一些步骤）。

**2. `PWR_ClearFlag()` 实现机制**

```c
PWR->CR |= PWR_FLAG << 2;
```

**原理详解**

- 电源标志清除采用“位左移写入 CR 控制寄存器”的方式实现。
- 例如：`PWR_FLAG_SB` 的值为 `0x02`，左移两位后变成 `0x08`，正好对应 CR 寄存器中的 SBCLR 位（bit3）。

**不同芯片处理差异（预处理宏）**

- F42x/43x 处理 UDRDY 标志特殊（写 CSR 而不是 CR）。
- F40x/41x/401/411 系列通用，统一左移两位写 CR。

**✅ 应用意义**

- 在恢复系统之前，必须清除标志位，以避免进入无限恢复循环或错误状态判断。
- 是进入主系统流程前的重要“重置一步”。

#### 应用意义（为什么要这样做？）

| 应用角度 | 意义 |
| --- | --- |
| ✅ 功能安全 | 防止从待机模式唤醒后进入异常状态或误判断当前工作模式 |
| ✅ 节能控制 | 结合待机模式使用，可实现真正的 MCU 低功耗运行 + 快速恢复机制 |
| ✅ 系统鲁棒性 | 在中断/唤醒/掉电恢复场景下，实现有序重启、最小化启动路径 |
| ✅ 结构扩展 | 预留恢复外设初始化的接口位置，便于系统后期功能升级 |

### 1.2.4 创建启动任务

```cpp
/* 创建启动任务 */
xTaskCreate((TaskFunction_t)start_task,         // 任务函数指针
            (const char *)"start_task",         // 任务名称（调试用）
            (uint16_t)START_STK_SIZE,           // 堆栈深度（256*4=1024 字节）
            (void *)NULL,                       // 任务参数（无）
            (UBaseType_t)START_TASK_PRIO,       // 任务优先级
            (TaskHandle_t *)&StartTask_Handler  // 任务句柄存储地址
);
```

```c
/*----------------------------------------------------------------------------*/
/* 启动任务函数说明：
   功能：系统初始化后首个执行任务，负责创建所有应用任务并自我删除
   作用：
   1. 在临界区内完成关键任务创建，确保初始化过程不被中断
   2. 根据系统需求创建不同优先级的功能任务
   3. 自身作为临时任务，完成任务创建后立即删除释放资源
   4. 管理任务间优先级分配和资源协调
----------------------------------------------------------------------------*/
void start_task(void *pvParameters)
{
    /* 进入临界区（关闭全局中断）*/
    taskENTER_CRITICAL();  // 保护任务创建过程，防止任务切换导致的不一致

    /*----------------------- 核心任务创建流程 ------------------------*/
    // 创建平衡控制任务（关键实时任务）
    xTaskCreate(Balance_task,       // 任务函数指针：平衡算法控制
                "Balance_task",     // 任务名称（用于调试识别）
                BALANCE_STK_SIZE,   // 堆栈大小：128 字（128*4=512 字节）
                NULL,               // 任务参数：无
                BALANCE_TASK_PRIO,  // 优先级：5（较高优先级）
                NULL);              // 任务句柄：不保留句柄

    // 创建 MPU6050 传感器数据采集任务
    xTaskCreate(MPU6050_task,       // 任务函数：多轴传感器数据读取
                "MPU6050_task",     // 任务名称
                MPU6050_STK_SIZE,   // 堆栈：128 字
                NULL,               // 参数
                MPU6050_TASK_PRIO,  // 优先级：5（与平衡任务同级，时间片轮转）
                NULL);

    // 创建显示刷新任务（低优先级）
    xTaskCreate(Show_task,       // 显示内容更新函数
                "Show_task",     // 任务名称
                SHOW_STK_SIZE,   // 堆栈：64 字（256 字节）
                NULL,            // 参数
                SHOW_TASK_PRIO,  // 优先级：2（低优先级）
                NULL);           // 仅在系统空闲时运行

    // 创建 LED 状态指示任务
    xTaskCreate(Led_task,       // LED 控制函数
                "Led_task",     // 任务名称
                LED_STK_SIZE,   // 堆栈：64 字
                NULL,           // 参数
                LED_TASK_PRIO,  // 优先级：3（中等）
                NULL);          // 用于系统状态指示

#if (Test_NUM == 0)
    {
        // 创建串口数据发送任务
        xTaskCreate(TX_data_task,       // 数据打包发送函数
                    "TX_DATA_task",     // 任务名称
                    TX_DATA_TASK_SIZE,  // 堆栈：128 字
                    NULL,               // 参数
                    TX_DATA_TASK_PRIO,  // 优先级：4
                    NULL);              // 20Hz 周期发送

        // 创建串口数据接收任务（事件驱动）
        xTaskCreate(Rx_data_task,       // 数据接收解析函数
                    "RX_DATA_task",     // 任务名称
                    RX_DATA_TASK_SIZE,  // 堆栈：128 字
                    NULL,               // 参数
                    RX_DATA_TASK_PRIO,  // 优先级：4（与发送任务同级）
                    NULL);              // 基于中断事件触发
    }
#elif (Test_NUM == 1)
    {
        /* 关闭推迟合并功能 */
        vPortSetDeferredCoalescing(
            pdFALSE);  //让 start_task 任务不影响测试结果(vTaskDelete 函数会调用 vPortFree 函数)
                       // 主控制任务（保留扩展接口）
        xTaskCreate(prvInnovation_Point_2_Test_Task, "Innovation_Point_2_Test_Task",
                    Innovation_Point_2_Test_STK_SIZE, NULL, Innovation_Point_2_Test_Task_PRIO,
                    (TaskHandle_t *)&MainControlTask_Handler);  // 使用句柄便于任务管理
    }
#endif
    /*--------------------- 保留功能（当前注释禁用） --------------------*/

    // PS2 手柄控制任务（备用输入）
    // xTaskCreate(pstwo_task,
    //             "PSTWO_task",
    //             PS2_STK_SIZE,
    //             NULL,
    //             PS2_TASK_PRIO,
    //             NULL);    // 优先级 4，用于扩展控制输入

    /*----------------------- 任务创建完成 ------------------------*/
    // 删除启动任务自身（参数：当前任务句柄）
    vTaskDelete(StartTask_Handler);  // 释放 TCB 和堆栈资源

    /* 退出临界区（恢复全局中断）*/
    taskEXIT_CRITICAL();  // 所有关键任务已创建，恢复系统正常中断
}

BaseType_t
xTaskCreate(TaskFunction_t pxTaskCode,                              // 任务函数指针
            const char *const pcName,                               // 任务名称（最大长度
            configMAX_TASK_NAME_LEN） const uint16_t usStackDepth,  // 栈深度（以字为单位）
            void *const pvParameters,                               // 任务参数指针
            UBaseType_t uxPriority,            // 任务优先级（0 ~ configMAX_PRIORITIES-1）
            TaskHandle_t *const pxCreatedTask  // 输出参数：创建的任务句柄
)
{
    TCB_t *pxNewTCB = NULL;  // 新任务控制块指针
    BaseType_t xReturn;      // 函数返回值

/* 根据栈增长方向决定内存分配顺序 */
#if (portSTACK_GROWTH > 0) /* 栈向上增长（如 ARM Cortex-M） */
    {
        /* 先分配 TCB 再分配栈，防止栈覆盖 TCB */
        pxNewTCB = (TCB_t *)pvPortMalloc(sizeof(TCB_t));  // 分配 TCB 内存

        if (pxNewTCB != NULL)
        {
            /* 分配任务栈空间（字节数 = 字数 * 字大小） */
            pxNewTCB->pxStack =
                (StackType_t *)pvPortMalloc(((size_t)usStackDepth) * sizeof(StackType_t));

            if (pxNewTCB->pxStack == NULL)  // 栈分配失败处理
            {
                vPortFree(pxNewTCB);  // 释放已分配的 TCB
                pxNewTCB = NULL;      // 重置指针防止野指针
            }
        }
    }
#else  /* 栈向下增长（如 x86 架构） */
    {
        StackType_t *pxStack;

        /* 先分配栈再分配 TCB */
        pxStack = (StackType_t *)pvPortMalloc(((size_t)usStackDepth) * sizeof(StackType_t));

        if (pxStack != NULL)
        {
            pxNewTCB = (TCB_t *)pvPortMalloc(sizeof(TCB_t));  // 分配 TCB
            if (pxNewTCB != NULL)
            {
                pxNewTCB->pxStack = pxStack;  // 关联栈空间
            }
            else  // TCB 分配失败处理
            {
                vPortFree(pxStack);  // 释放已分配的栈空间
            }
        }
    }
#endif /* portSTACK_GROWTH */

    if (pxNewTCB != NULL)
    {
#if (tskSTATIC_AND_DYNAMIC_ALLOCATION_POSSIBLE != 0)
        {
            /* 标记完全动态分配（后续删除时释放内存） */
            pxNewTCB->ucStaticallyAllocated = tskDYNAMICALLY_ALLOCATED_STACK_AND_TCB;  // 0x00
        }
#endif

        /* 执行深层初始化（配置栈、任务名、优先级等） */
        prvInitialiseNewTask(pxTaskCode,              // 任务入口函数
                             pcName,                  // 任务名称
                             (uint32_t)usStackDepth,  // 转换类型保证兼容性
                             pvParameters,            // 任务参数
                             uxPriority,              // 优先级
                             pxCreatedTask,           // 输出句柄
                             pxNewTCB,                // TCB 指针
                             NULL                     // MPU 区域（未使用）
        );

        /* 将任务加入就绪队列 */
        prvAddNewTaskToReadyList(pxNewTCB);
        xReturn = pdPASS;  // 返回成功状态
    }
    else
    {
        xReturn = errCOULD_NOT_ALLOCATE_REQUIRED_MEMORY;  // 内存不足错误
    }

    return xReturn;
}
#define taskENTER_CRITICAL() portENTER_CRITICAL()
#define portENTER_CRITICAL() vPortEnterCritical()
#define taskEXIT_CRITICAL() portEXIT_CRITICAL()
#define portEXIT_CRITICAL() vPortExitCritical()
/* 进入临界区函数（非中断安全版） */
void vPortEnterCritical(void)
{
    portDISABLE_INTERRUPTS();  // 关闭可屏蔽中断
    uxCriticalNesting++;       // 递增嵌套计数器

    /* 检查是否在中断上下文中错误调用（仅在首次进入时检测） */
    if (uxCriticalNesting == 1)
    {
        /* 通过检查 VECTACTIVE 字段确认是否处于中断中 */
        configASSERT((portNVIC_INT_CTRL_REG & portVECTACTIVE_MASK) == 0);
    }
}

/* 退出临界区函数 */
void vPortExitCritical(void)
{
    configASSERT(uxCriticalNesting);  // 防止过多次退出
    uxCriticalNesting--;

    /* 当嵌套归零时恢复中断 */
    if (uxCriticalNesting == 0)
    {
        portENABLE_INTERRUPTS();
    }
}

/*-----------------------------------------------------------*/
// 函数名称: vTaskDelete
// 功能描述:
// 删除指定任务的系统级操作函数，完成：
// 1. 任务资源回收链式操作
// 2. 动态任务列表维护
// 3. 自删除任务的特殊处理
// 4. 调度器协同工作
// 参数说明:
// xTaskToDelete - 要删除的任务句柄（NULL 表示删除自身）
// 异常处理:
// - 自删除任务需要立即触发上下文切换
// - 确保关键数据结构完整性
/*-----------------------------------------------------------*/
void vTaskDelete(TaskHandle_t xTaskToDelete)
{
    TCB_t *pxTCB;  // 任务控制块指针

    taskENTER_CRITICAL();  // 进入临界区（保护任务列表操作）
    {
        /* 任务句柄转换：
               NULL 参数时自动获取当前任务 TCB */
        pxTCB = prvGetTCBFromHandle(xTaskToDelete);  // 句柄转 TCB 核心方法

        /* 从就绪列表移除：
               操作结果判断是否最后一个该优先级任务 */
        if (uxListRemove(&(pxTCB->xStateListItem)) == (UBaseType_t)0)
        {
            /* 优先级位图更新：
                   当该优先级无就绪任务时清除对应 bit */
            taskRESET_READY_PRIORITY(pxTCB->uxPriority);  // 更新优先级位图
        }
        else
        {
            mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记（非空分支）
        }

        /* 事件等待状态检测：
               检查任务是否在事件等待列表 */
        if (listLIST_ITEM_CONTAINER(&(pxTCB->xEventListItem)) != NULL)
        {
            /* 强制移出事件列表：
                   确保任务不处于任何事件等待状态 */
            (void)uxListRemove(&(pxTCB->xEventListItem));  // 无返回值检查
        }
        else
        {
            mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
        }

        /* 任务序列号递增策略：
               辅助调试器检测任务列表变更需求 */
        uxTaskNumber++;  // 使所有调试器知道需要刷新任务列表
        /* 自删除判断：
               检测是否为当前运行任务自删除 */
        if (pxTCB == pxCurrentTCB)
        {
            /* 延迟删除机制：
                   将 TCB 插入终止列表由空闲任务回收 */
            vListInsertEnd(&xTasksWaitingTermination, &(pxTCB->xStateListItem));

            /* 清理计数器递增：
                   通知空闲任务有资源待回收 */
            ++uxDeletedTasksWaitingCleanUp;  // 原子操作递增

            /* 预删除钩子函数：
                   执行平台特定清理操作（如 Windows 仿真器线程回收） */
            portPRE_TASK_DELETE_HOOK(pxTCB, &xYieldPending);  // 注意：某些端口此宏不返回
        }
        else
        {
            /* 直接删除流程：
                   递减当前任务计数器并立即释放资源 */
            --uxCurrentNumberOfTasks;  // 原子操作递减
            prvDeleteTCB(pxTCB);       // 释放 TCB 和堆栈内存

            /* 时间管理修正：
                   重新计算下一个任务唤醒时间 */
            prvResetNextTaskUnblockTime();  // 防止已删任务影响唤醒队列
        }

        /* 追踪系统通知：
               记录任务删除事件 */
        traceTASK_DELETE(pxTCB);  // 追踪系统回调接口
    }
    taskEXIT_CRITICAL();  // 退出临界区

    /* 调度器协同处理：
           仅在调度器运行时需要特殊处理 */
    if (xSchedulerRunning != pdFALSE)  // 防止在调度器未启动时操作
    {
        if (pxTCB == pxCurrentTCB)  // 确认是否自删除情景
        {
            /* 内核状态验证：
                   确保删除操作不在挂起的调度器中执行 */
            configASSERT(uxSchedulerSuspended == 0);  // 若触发断言则系统状态错误

            /* 强制上下文切换：
                   立即让出 CPU 控制权 */
            portYIELD_WITHIN_API();  // 产生 PendSV 中断触发任务切换
        }
        else
        {
            mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
        }
    }
}
```

- FreeRTOS 提供的任务创建函数。
- 创建一个名为 "`start_task`" 的任务，通常作为系统的“起始任务”，在其中完成更多任务的创建或系统初始化流程的延续。
- 参数说明：
    - `start_task`: 实际任务执行函数（用户自定义）
    - "`start_task`": 任务名称
    - `START_STK_SIZE`: 堆栈大小（单位为 word，如 256 * 4 = 1024 字节）
    - NULL: 不传递参数
    - `START_TASK_PRIO`: 任务优先级
    - &`StartTask_Handler`: 任务句柄，用于后续管理（挂起、删除、恢复等）

#### 第一层：顶层调用意图和作用

**目的**

通过创建一个名为 `start_task` 的“启动任务”，完成系统中其他所有功能任务的集中创建。此任务仅在系统初始化阶段运行一次，之后便自动删除，扮演了“系统任务调度器启动器”的角色。

**顶层功能**

- 初始化所有应用层任务：如平衡控制、传感器读取、LED 指示等；
- 提高系统启动的一致性与时序控制；
- 利用临界区保护任务创建，避免中断或调度切换干扰；
- 减少空占资源，完成创建后立即自我删除。

#### 第二层：中层逻辑流程分析（任务创建顺序 + 调度逻辑）

| 步骤 | 操作 | 说明 |
| --- | --- | --- |
| ① | taskENTER_CRITICAL() | 进入临界区，关闭中断，避免任务切换干扰 |
| ② | 创建 Balance_task | 核心控制任务，优先级高，实时性要求强 |
| ③ | 创建 MPU6050_task | 传感器采集任务，与平衡任务平级，轮流调度 |
| ④ | 创建 Show_task | 显示任务，低优先级，仅在空闲时间运行 |
| ⑤ | 创建 Led_task | 指示灯任务，中等优先级 |
| ⑥ | 根据条件编译 Test_NUM | 决定是否进入调试模式或主控模式任务结构 |
| ⑦ | 删除自身：vTaskDelete(...) | 创建完毕，释放自己占用的堆栈和控制块资源 |
| ⑧ | taskEXIT_CRITICAL() | 退出临界区，恢复中断允许调度器自由切换 |

#### 第三层：底层原理（FreeRTOS 任务管理与创建机制）

**✳ 1. `xTaskCreate(...)` 函数核心流程**

- 分配任务控制块（TCB）与栈内存；
- 调用 `prvInitialiseNewTask()` 设置任务属性（优先级、栈顶、入口函数等）；
- 将任务插入就绪列表；
- 若 pxCreatedTask 非空，则返回任务句柄，用于后续挂起/恢复/删除。

✳ 2. 临界区控制：`taskENTER_CRITICAL()` & `taskEXIT_CRITICAL()`

- 使用 `vPortEnterCritical()` / `vPortExitCritical()` 实现；
- 通过关闭中断 + 嵌套计数器机制确保多层调用安全；
- 在多任务环境中避免并发访问冲突和资源竞争。

**✳ 3. `vTaskDelete(...)` 自删除逻辑**

- 若删除的是当前任务，将 TCB 插入 xTasksWaitingTermination；
- 触发上下文切换，让其他任务接管 CPU；
- 实际内存释放由空闲任务统一处理。

#### 应用意义：为什么采用这种结构设计？

| 模块 | 应用意义 |
| --- | --- |
| ✅ 启动任务独立创建 | 保证所有子任务在受控状态下初始化，提高系统稳定性与可维护性 |
| ✅ 临界区保护 | 避免任务切换打断创建流程，防止竞争条件和部分初始化 |
| ✅ 自删除设计 | 减少系统资源占用，使得TCB/堆栈回收更高效 |
| ✅ 条件任务创建 | 提供测试与主控分支（Test_NUM），增强系统调试灵活性 |
| ✅ 调度灵活性 | 不同任务分配不同优先级，实现按需抢占或轮转调度 |

### 1.2.5 启动调度器

```c
/* 启动 FreeRTOS 任务调度器 */
vTaskStartScheduler(); // 永不返回，除非发生异常
```

```c
/*-----------------------------------------------------------*/
/*-----------------------------------------------------------*/
// 函数名称: vTaskStartScheduler
// 功能描述:
// 启动 RTOS 内核调度器，完成以下核心操作：
// 1. 创建空闲任务（最低优先级）
// 2. 可选创建定时器服务任务
// 3. 初始化系统节拍定时器
// 4. 启动任务调度
// 注意事项:
// - 通常不会返回，除非调用 xTaskEndScheduler()
// - 必须在硬件初始化完成后调用
// - 会接管 CPU 控制权，后续代码仅在异常情况下执行
/*-----------------------------------------------------------*/
void vTaskStartScheduler(void)
{
    BaseType_t xReturn;  // 操作结果状态

/* 创建空闲任务（系统最低优先级任务） */
#if (configSUPPORT_STATIC_ALLOCATION == 1)  // 静态内存分配模式
    {
        StaticTask_t *pxIdleTaskTCBBuffer = NULL;   // 静态分配的 TCB 内存指针
        StackType_t *pxIdleTaskStackBuffer = NULL;  // 静态分配的堆栈内存指针
        uint32_t ulIdleTaskStackSize;               // 堆栈大小

        /* 获取用户提供的空闲任务内存区域 */
        vApplicationGetIdleTaskMemory(&pxIdleTaskTCBBuffer, &pxIdleTaskStackBuffer,
                                      &ulIdleTaskStackSize);

        /* 创建静态分配的空闲任务 */
        xIdleTaskHandle =
            xTaskCreateStatic(prvIdleTask,                             // 任务函数
                              "IDLE",                                  // 任务名称
                              ulIdleTaskStackSize,                     // 堆栈深度
                              (void *)NULL,                            // 任务参数
                              (tskIDLE_PRIORITY | portPRIVILEGE_BIT),  // 优先级+特权位
                              pxIdleTaskStackBuffer,                   // 堆栈内存指针
                              pxIdleTaskTCBBuffer                      // TCB 内存指针
            );

        /* 验证空闲任务创建结果 */
        if (xIdleTaskHandle != NULL)
        {
            xReturn = pdPASS;  // 创建成功
        }
        else
        {
            xReturn = pdFAIL;  // 内存分配失败
        }
    }
#else  // 动态内存分配模式
    {
        /* 使用动态内存分配创建空闲任务 */
        xReturn = xTaskCreate(prvIdleTask,                             // 任务函数
                              "IDLE",                                  // 任务名称
                              configMINIMAL_STACK_SIZE,                // 默认最小堆栈
                              (void *)NULL,                            // 任务参数
                              (tskIDLE_PRIORITY | portPRIVILEGE_BIT),  // 优先级+特权位
                              &xIdleTaskHandle                         // 返回任务句柄
        );
    }
#endif /* configSUPPORT_STATIC_ALLOCATION */

/* 软件定时器任务创建（条件编译） */
#if (configUSE_TIMERS == 1)
    {
        if (xReturn == pdPASS)  // 空闲任务创建成功时继续
        {
            xReturn = xTimerCreateTimerTask();  // 创建定时器服务任务
        }
    }
#endif /* configUSE_TIMERS */
    /* 调度器启动准备 */
    if (xReturn == pdPASS)  // 所有前置任务创建成功
    {
        /* 关闭全局中断：
           确保在初始化完成前不发生上下文切换 */
        portDISABLE_INTERRUPTS();

#if (configUSE_NEWLIB_REENTRANT == 1)  // Newlib 可重入支持
        {
            /* 切换 Newlib 的全局_impure_ptr 指针：
               指向当前任务的 reent 结构 */
            _impure_ptr = &(pxCurrentTCB->xNewLib_reent);
        }
#endif

        /* 初始化调度器核心变量 */
        xNextTaskUnblockTime = portMAX_DELAY;  // 初始化最近唤醒时间为最大值
        xSchedulerRunning = pdTRUE;            // 标记调度器为运行状态
        xTickCount = (TickType_t)0U;           // 系统节拍计数器清零

        /* 运行时统计定时器配置：
           需要用户实现 portCONFIGURE_TIMER_FOR_RUN_TIME_STATS 宏 */
        portCONFIGURE_TIMER_FOR_RUN_TIME_STATS();

        /* 启动硬件相关调度器组件：
           - 初始化系统节拍定时器
           - 执行架构特定的启动代码
           - 该函数通常不会返回 */
        if (xPortStartScheduler() != pdFALSE)  // 启动成功（理论上不会进入）
        {
            /* 此处代码不应被执行，调度器运行后不会返回 */
        }
    }
    else  // 任务创建失败处理
    {
        /* 内存分配失败断言：
           通常由于堆空间不足导致 */
        configASSERT(xReturn != errCOULD_NOT_ALLOCATE_REQUIRED_MEMORY);
    }
    /* 消除编译器警告（当 INCLUDE_xTaskGetIdleTaskHandle=0 时） */
    (void)xIdleTaskHandle;  // 显式使用避免未使用变量警告
}
```

- 启动 FreeRTOS 内核。
- 一旦调用此函数，RTOS 将开始调度已创建的任务并永不返回（除非失败）。
- 如果 heap 不足或任务创建失败，该函数可能无法启动，系统会陷入错误处理流程（需用户自行定义）。

#### 第一层：顶层调用意图和作用

**核心目标**

`vTaskStartScheduler()` 是 FreeRTOS 的启动入口，正式启动内核调度机制，实现多任务并发执行的关键步。

**主要功能**

- 创建系统空闲任务（IDLE）；
- 根据配置创建软件定时器服务任务；
- 初始化调度器内核变量与系统节拍定时器；
- 启动调度器核心：从单线程过渡为多任务调度系统。

> ⛔调用成功后，不再返回。除非发生错误或调用 `xTaskEndScheduler()`。

#### 第二层：中层初始化逻辑流程（按步骤分解）

**步骤流程概览**

| 步骤 | 操作描述 | 关键内容 |
| --- | --- | --- |
| ① | 创建空闲任务 | 通过静态或动态内存模式，创建 IDLE 任务，优先级最低，持续运行 |
| ② | 创建定时器服务任务（可选） | 若启用 configUSE_TIMERS=1，则初始化定时器守护任务 |
| ③ | 初始化系统变量 | 初始化调度核心变量，如 xSchedulerRunning、xTickCount |
| ④ | 关闭中断 | 防止上下文切换干扰初始化流程 |
| ⑤ | 初始化 Newlib 重入支持（可选） | 若开启 configUSE_NEWLIB_REENTRANT，则配置 _impure_ptr |
| ⑥ | 配置运行时统计定时器（可选） | 如果启用 portCONFIGURE_TIMER_FOR_RUN_TIME_STATS 宏 |
| ⑦ | 启动硬件调度器 | 调用底层接口 xPortStartScheduler()，控制权转交内核 |

#### 第三层：底层寄存器机制详解

**1. 空闲任务创建：xTaskCreate / xTaskCreateStatic**

- 空闲任务作用：
    - 保证 CPU 在没有其他任务时仍有工作（节能管理、资源回收）；
    - 若使用动态分配，调用 `pvPortMalloc()` 为 TCB 和堆栈分配空间；
    - 最终插入最低优先级就绪列表，不会被抢占，但始终可执行。

**2. 定时器服务任务：xTimerCreateTimerTask**

- 用于处理软件定时器的回调执行；
- 通常以中等优先级存在，调度延迟任务；
- 若创建失败，调度器无法启动。

**3. 系统调度启动：xPortStartScheduler**

**内部关键实现：**

- 配置 SysTick 或硬件定时器，定期触发 `SysTick_Handler`；
- 加载第一个任务上下文（SP、PSR、PC...）；
- 启用 PendSV 中断，实现任务切换机制；
- 设置 NVIC（中断控制器）优先级，确保 PendSV、SysTick 为最低优先级。

**4. 中断管理机制**

- `portDISABLE_INTERRUPTS()`：
    - 在 Cortex-M 内核中，对应 `__disable_irq()`；
    - 屏蔽所有可屏蔽中断（PRIMASK 设置为 1）；
- 确保在关键时刻不会被抢占或切换，保证调度器启动过程一致性。

#### 应用意义（为什么要这样做？）

| 模块 | 应用意义 |
| --- | --- |
| ✅ 启动空闲任务 | 保证内核持续运行，占用 CPU 空闲时间，执行如资源回收、低功耗等操作 |
| ✅ 多任务调度入口 | 将主程序切入调度状态，转换为“内核控制”运行模式 |
| ✅ 延迟任务与软件定时器支持 | 实现基于 Tick 的任务延迟、软件定时器管理 |
| ✅ 确保系统一致性 | 临界区与中断控制避免初始化时任务切换混乱 |
| ✅ 硬件级支持 | 使用 SysTick/PendSV 提供周期中断与调度上下文切换支撑 |
| ✅ 嵌入式可预测性 | 启动后任务运行结构明确，适合做精密控制与周期性任务系统 |

### 1.2.6 死循环容错

```c
/* 理论上不会执行到这里 */
while(1);
```

- 理论上永远不会执行到这里。
- 如果 `vTaskStartScheduler()` 返回（出错），系统进入死循环，防止程序跑飞。

## 1.3 总结

这段代码结构清晰、条理严谨，体现了嵌入式 RTOS 应用的典型启动流程：

- 初始化系统硬件资源；
- 检测上电状态，执行恢复操作；
- 创建第一个任务；
- 启动任务调度器，进入任务管理运行状态；
- 设置容错防护，防止系统奔溃或越界。
