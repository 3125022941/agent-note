# 8. TICKLESS_IDLE 模式+创新点 6：支持不同场下的自适应低功耗休眠策略

## 8.1 vApplicationIdleHook 函数整体代码预览

```c
/**
 * FreeRTOS 空闲任务钩子函数（关键低功耗入口）
 * 行为逻辑：
 * - 根据标志位选择低功耗模式
 * - isReadyForStandby=1 时进入 Standby 模式（深度睡眠）
 * - 默认进入 Sleep 模式（普通睡眠）
 */
void vApplicationIdleHook(void)
{
    if (isReadyForStandby)  // 待机模式触发条件
    {
        vPortProcessPendingBlocks();  // FreeRTOS 内存管理：处理待合并内存块

        LowPower_DisableAllPeripherals();  // 关闭非必要外设

        // 配置 RTC 唤醒定时器
        RTC_SetWakeup_HMS(Hour, Minute, Second);  // 设置唤醒时间

        // 清除唤醒标志位
        PWR_ClearFlag(PWR_FLAG_WU);         // 清除唤醒标志
        PWR_ClearFlag(PWR_FLAG_SB);         // 清除待机标志
        RTC_ClearITPendingBit(RTC_IT_WUT);  // 再次确认清除 RTC 标志

        // 进入待机模式（将导致系统复位）
        PWR_EnterSTANDBYMode();  // 此函数不会返回
    }
    else  // 普通睡眠模式
    {
        SCB->SCR &= ~((uint32_t)SCB_SCR_SLEEPDEEP_Msk);  // 清除深度睡眠位
        __WFI();  // 进入 Sleep 模式，等待中断唤醒（唤醒后继续运行）
    }
}
```

`vApplicationIdleHook()` 里面写了自适应低功耗策略，等价替换了原

`vPortSuppressTicksAndSleep()`中`__wfi()`的位置，用于判别当前机器人所处状态，然后执行对应的低功耗策略。

**目前该自写函数，具备以下关键功能：**

- 状态感知自适应调度：根据 isReadyForStandby 状态，自动选择 Sleep 或 Standby模式；
- 深度节能控制：支持 RTC 定时唤醒 + 外设关闭，进入 Standby 模式实现极低功耗；
- 快速恢复运行：默认通过 WFI 指令进入轻量级 Sleep 模式，支持中断唤醒后无感恢复；
- Tickless 兼容：配合 FreeRTOS Idle Tickless 模式，显著降低系统空闲功耗；
- 创新点体现：可按应用状态、系统负载、任务行为等多因素切换低功耗模式，支持 不同运行场景下的智能节能策略。

## 8.2 代码分段解析

### 8.2.1 判断是否进入深度睡眠（Standby）

```c
if (isReadyForStandby)  // 待机模式触发条件
{
    ......
}
else  // 普通睡眠模式
{
    SCB->SCR &= ~((uint32_t)SCB_SCR_SLEEPDEEP_Msk);  // 清除深度睡眠位
    __WFI();  // 进入 Sleep 模式，等待中断唤醒（唤醒后继续运行）
}
```

该判断语句是整个低功耗管理机制中的分流决策逻辑核心，决定系统当前空闲期间是：

- 进入轻量级、快速唤醒的 Sleep 模式（低功耗）；
- 还是进入完全断电、深度节能的 Standby 模式（极低功耗，但需复位）。

这是一个 能耗 vs. 唤醒速度 的权衡点。

isReadyForStandby 变量作用：

- 表示系统是否处于“可进入深度待机”的状态（如任务全部挂起、无外设活跃、RTC 唤醒配置完成等）；
- 是 Standby 模式触发的“开关”。

**逻辑分支：**

- ✅ true → 将进入深度睡眠配置流程（通常后面接 SCB->SCR |= `SLEEPDEEP_Msk`+ `__WFI()`）；
- ❌ false → 进入普通 Sleep（用于临时空闲状态）。

### 8.2.2 释放合并空闲内存块（FreeRTOS 内存清理）

```c
vPortProcessPendingBlocks(); // FreeRTOS PLUS 内存管理：处理待合并内存块
```

```c
/*----------------------------------------------------------------------------*/
/**
 * @brief 强制处理待合并内存块的外部接口函数
 *
 * 本函数提供紧急内存整理能力，用于立即执行待合并内存块的处理流程。
 * 主要功能：
 * 1. 通过挂起调度器进入临界区保证线程安全
 * 2. 检查待合并块计数器有效性
 * 3. 调用底层处理函数执行强制合并操作
 * 4. 恢复调度器运行环境
 * 适用场景：系统出现内存碎片紧急情况时主动触发内存整理
 */
/*----------------------------------------------------------------------------*/
void vPortProcessPendingBlocks(void)
{
    /* 挂起所有任务调度器：禁止任务切换，确保内存操作原子性 */
    vTaskSuspendAll();  // 进入临界区

    /* 显式代码块：限定临界区操作范围，为后续可能的扩展保持结构清晰 */
    {
        /* 有效性验证：仅在存在待合并块时执行操作 */
        if (xPendingBlockCount > 0)  // 安全检查（防止空操作）
        {
            /* 调用底层处理函数：参数 pdTRUE 表示强制立即执行合并操作
               跳过常规的延迟合并策略 */
            prvProcessPendingBlocks(pdTRUE);  // 强制模式处理
        }
    }

    /* 恢复任务调度器：解除调度锁定，恢复系统正常运行
       (void)强制转换用于显式忽略返回值，强调此处不处理恢复结果 */
    (void)xTaskResumeAll();  // 退出临界区
}

/**
 * @brief 待处理块处理函数 - 延迟合并策略执行器
 *
 * 本函数根据以下条件处理延迟合并队列：
 * 1. 强制合并标志触发
 * 2. 块滞留时间超过阈值
 * 3. 系统进入低功耗模式
 * 4. 队列达到处理阈值
 *
 * @param xForceCoalescing 强制合并标志：
 *                       - pdTRUE: 忽略条件立即合并
 *                       - pdFALSE: 按策略条件处理
 *
 * @note 处理流程：
 * - 遍历队列检查处理条件
 * - 清除待处理标记
 * - 执行实际合并操作
 * - 更新队列状态与统计信息
 */
static void prvProcessPendingBlocks(BaseType_t xForceCoalescing)
{
    if (xPendingBlockCount == 0)
        return;  // 空队列快速返回（优化性能）

    TickType_t xCurrentTime = xTaskGetTickCount();  // 获取当前系统时钟
    BaseType_t xAnyProcessed = pdFALSE;             // 操作成功标志

    /* 遍历整个待处理队列 */
    for (size_t i = 0; i < heapMAX_PENDING_BLOCKS; i++)
    {
        if (xPendingBlocks[i].pxBlock != NULL)  // 有效槽位检查
        {
            BaseType_t xShouldProcess = xForceCoalescing;  // 初始化处理标志

            /* 非强制模式时检查条件 */
            if (!xShouldProcess)
            {
                /* 条件 1：超过延迟时间（默认 500ms） */
                if ((xCurrentTime - xPendingBlocks[i].xTimeStamp) >=
                    pdMS_TO_TICKS(heapCOALESCE_DELAY_MS))
                {
                    xShouldProcess = pdTRUE;  // 超时触发合并
                }
                /* 条件 2：低功耗模式准备 */
                else if (prvIsSystemInLowPowerMode() == pdTRUE)
                {
                    xShouldProcess = pdTRUE;  // 趁低功耗窗口合并
                }
                /* 条件 3：队列达到处理阈值 */
                else if (xPendingBlockCount >= heapPENDING_THRESHOLD)
                {
                    xShouldProcess = pdTRUE;  // 防止队列溢出
                }
            }

            /* 执行合并操作 */
            if (xShouldProcess)
            {
                /* 清除待处理标记（恢复 NULL 指针状态） */
                xPendingBlocks[i].pxBlock->pxNextFreeBlock = NULL;
                /* 实际合并到空闲链表 */
                prvInsertBlockIntoFreeList(xPendingBlocks[i].pxBlock);

                /* 清空队列项 */
                xPendingBlocks[i].pxBlock = NULL;  // 释放槽位
                xPendingBlocks[i].xTimeStamp = 0;  // 重置时间戳
                xPendingBlockCount--;              // 更新计数器
                xAnyProcessed = pdTRUE;            // 标记有操作
            }
        }
    }

    /* 更新最后合并时间（如有操作） */
    if (xAnyProcessed)
    {
        xLastCoalescingTime = xCurrentTime;
    }
}
/*----------------------------------------------------------------------------*/
/* 低功耗模式检测函数：
   判断系统是否处于适合延迟合并的低功耗状态 */
/*----------------------------------------------------------------------------*/
static BaseType_t prvIsSystemInLowPowerMode(void)
{
    /* 基础检测：外部低功耗标志 */
    if (isReadyForStandby == pdTRUE)  // 检查全局变量
    {
        return pdTRUE;  // 系统准备进入待机模式
    }

    /* 项目提升点 2：扩展检测预留位（示例逻辑）：
       可添加更多检测条件，例如：
       - CPU 利用率低于阈值
       - 所有任务处于阻塞状态
       - 外设进入低功耗模式 */

    return pdFALSE;  // 默认返回正常模式
}

/*----------------------------------------------------------------------------*/
/**
 * @brief 空闲链表插入函数 - 智能合并内存块
 *
 * 本函数实现以下核心功能：
 * 1. 将释放的内存块插入空闲链表
 * 2. 前向/后向合并相邻空闲块
 * 3. 维护空闲内存统计信息
 * 4. 优化内存碎片
 *
 * @param pxBlockToInsert 待插入的空闲块指针（必须已清除分配标记）
 *
 * @note 算法特性：
 * - 前向合并：与物理地址连续的前驱块合并
 * - 后向合并：与物理地址连续的后继块合并
 * - 统计更新：实时跟踪可用空间变化
 */
static void prvInsertBlockIntoFreeList(BlockLink_t *pxBlockToInsert)
{
    BlockLink_t *pxIterator;  // 链表遍历指针（当前节点）
    uint8_t *puc;             // 地址计算临时指针（字节级操作）

    /* 更新全局统计信息 */
    xFreeBytesRemaining += pxBlockToInsert->xBlockSize;  // 增加可用空间
    xNumberOfSuccessfulFrees++;                          // 递增释放成功计数器

    /* 遍历寻找插入位置（升序地址排列） */
    for (pxIterator = &xStart;                           // 从哨兵节点开始
         pxIterator->pxNextFreeBlock < pxBlockToInsert;  // 比较地址大小
         pxIterator = pxIterator->pxNextFreeBlock)       // 移动至下一个节点
    {
        /* 空循环体：仅通过条件判断推进迭代器 */
    }

    /*-------------------- 前向合并检查 --------------------*/
    puc = (uint8_t *)pxIterator;  // 当前节点地址
    /* 检查当前节点末尾是否与待插入块起始地址连续 */
    if ((puc + pxIterator->xBlockSize) == (uint8_t *)pxBlockToInsert)
    {
        /* 合并到前驱块：扩大前驱块尺寸 */
        pxIterator->xBlockSize += pxBlockToInsert->xBlockSize;
        pxBlockToInsert = pxIterator;  // 将插入块指向前驱块（已合并）
    }

    /*-------------------- 后向合并检查 --------------------*/
    puc = (uint8_t *)pxBlockToInsert;  // 待插入块地址
    /* 检查待插入块末尾是否与后继块起始地址连续 */
    if ((puc + pxBlockToInsert->xBlockSize) == (uint8_t *)pxIterator - > pxNextFreeBlock)
    {
        /* 处理后继块非尾节点的情况 */
        if (pxIterator->pxNextFreeBlock != pxEnd)
        {
            /* 合并后继块：扩大当前块尺寸 */
            pxBlockToInsert->xBlockSize += pxIterator->pxNextFreeBlock->xBlockSize;
            /* 跳过被合并的后继节点 */
            pxBlockToInsert->pxNextFreeBlock = pxIterator->pxNextFreeBlock->pxNextFreeBlock;
        }
        else  // 处理后继为尾节点的边界情况
        {
            pxBlockToInsert->pxNextFreeBlock = pxEnd;  // 直接连接尾节点
        }
    }
    else  // 无后向合并可能
    {
        /* 正常连接后继节点 */
        pxBlockToInsert->pxNextFreeBlock = pxIterator->pxNextFreeBlock;
    }

    /* 更新前驱节点链接（排除前向合并后的自引用情况） */
    if (pxIterator != pxBlockToInsert)
    {
        pxIterator->pxNextFreeBlock = pxBlockToInsert;  // 建立前驱到当前块的链接
    }
}
```

#### 第一层：顶层调用意图和作用

**核心目的：**

`vPortProcessPendingBlocks()` 是 FreeRTOS 内存管理中的主动式内存碎片整理接口。它用于立即强制处理并合并等待释放的内存块，从而优化内存使用率、缓解碎片问题，尤其适用于以下情境：

- 系统检测到内存紧张或碎片严重；
- 空闲钩子周期性调用，配合 Tickless Idle，系统进入低功耗模式前清理内存池；；
- 内存释放使用延迟合并机制。

该函数用于 FreeRTOS PLUS 管理器中的优化内存释放逻辑。

#### 第二层：中层初始化逻辑流程（按步骤分解）

**函数结构流程图解：**

```c
void vPortProcessPendingBlocks(void)
{
    vTaskSuspendAll();  // ➤ 1. 挂起调度器，进入临界区
    {
        if (xPendingBlockCount > 0)  // ➤ 2. 有待处理块
        {
            prvProcessPendingBlocks(pdTRUE);  // ➤ 3. 强制立即执行合并
        }
    }
    (void)xTaskResumeAll();  // ➤ 4. 恢复调度器，退出临界区
}
```

**各步骤解读：**

| 步骤 | 内容 | 说明 |
| --- | --- | --- |
| 1 | vTaskSuspendAll() | 禁止任务切换，保障临界区内内存安全 |
| 2 | xPendingBlockCount 检查 | 确认是否有内存块等待合并（避免空操作） |
| 3 | prvProcessPendingBlocks(pdTRUE) | 强制立即遍历队列执行合并，忽略延迟策略 |
| 4 | xTaskResumeAll() | 解锁调度器，恢复正常任务调度运行 |

#### 第三层：底层寄存器机制与合并逻辑详解

**1. `prvProcessPendingBlocks()`（合并执行器）**

此函数根据 xForceCoalescing 判断是否立即合并，或者仅在满足策略条件时合并：

**条件判断逻辑：**

| 条件 | 含义 | 场景 |
| --- | --- | --- |
| pdTRUE | 强制合并（忽略一切限制） | vPortProcessPendingBlocks() 手动触发 |
| pdFALSE | 以下策略之一满足即可合并： | 用于 Tickless Idle 等自动触发情况 |
| 条件1 | 延迟时间 > 阈值（如500ms） | 常规内存碎片逐步清理 |
| 条件2 | isReadyForStandby = true | 系统准备进入低功耗状态前 |
| 条件3 | xPendingBlockCount >= 阈值 | 避免延迟队列溢出，主动清理 |

**合并处理逻辑：**

```c
if (xShouldProcess)
{
    pxBlock->pxNextFreeBlock = NULL;      // 清空链接标记
    prvInsertBlockIntoFreeList(pxBlock);  // 插入并执行前后向合并
    清空槽位信息，更新计数器、时间戳等状态
}
```

**2. `prvIsSystemInLowPowerMode()`（低功耗判断）**

用于动态检测系统是否处于“适合清理”的空闲期：

- 检查 isReadyForStandby 全局变量；
- 预留更多判定条件接口（如 CPU 利用率、外设状态等）；
- 与 `vApplicationIdleHook()` 节能策略联动，节能与内存清理协同运行。

**3. `prvInsertBlockIntoFreeList()`（智能链表合并）**

**这是底层实际合并算法，处理如下：**

**✅ 合并操作分两阶段：**

| 阶段 | 逻辑 |
| --- | --- |
| 前向合并 | 如果当前插入块的前驱块与其地址连续，合并为一个更大的块 |
| 后向合并 | 如果当前插入块与其后继块地址连续，同样合并 |
| 链表维护 | 确保链表结构完整、指针关系正确 |

**同时更新：**

- xFreeBytesRemaining：当前空闲内存总数；
- xNumberOfSuccessfulFrees：释放统计值。

#### 应用意义（为什么要这样做？）

**✅ 1. 动态内存整理机制**

通过将部分释放操作“挂起”，再统一批处理合并，提高合并效率、降低碎片风险。

**✅ 2. 延迟策略提升系统性能**

合并操作本身开销较大。采用延迟合并 + 条件判断方式，在系统最空闲、最合适时再清理，性能更优。

**✅ 3. 系统低功耗协同设计**

结合 isReadyForStandby 与空闲钩子函数 `vApplicationIdleHook()`，内存清理可在系统“深度待机前”执行，减少资源遗留，防止 Standby 唤醒失败或资源污染。

**✅ 4. 安全保障机制**

- 所有操作执行于临界区，确保任务切换不会中断内存结构；
- 队列槽检查、空操作优化、防止重复合并。

### 8.2.3 关闭非必要外设以降低功耗

```c
LowPower_DisableAllPeripherals(); // 关闭非必要外设
```

```c
/**
 * 函数功能：关闭所有外设以降低功耗
 * 设计要点：
 * - 将所有 GPIO 设为模拟模式（最低功耗）
 * - 禁用所有外设时钟（除必要外设）
 */
void LowPower_DisableAllPeripherals(void)
{
    // 步骤 1：启用所有 GPIO 组的时钟以配置引脚
    RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_GPIOA | RCC_AHB1Periph_GPIOB | RCC_AHB1Periph_GPIOC |
                               RCC_AHB1Periph_GPIOD | RCC_AHB1Periph_GPIOE |
                               RCC_AHB1Periph_GPIOH,
                           ENABLE);

    // 步骤 2：配置所有 GPIO 为模拟模式+无上拉/下拉
    GPIO_InitTypeDef gpio;
    gpio.GPIO_Mode = GPIO_Mode_AN;      // 模拟模式（最低功耗）
    gpio.GPIO_PuPd = GPIO_PuPd_NOPULL;  // 禁用上下拉电阻
    gpio.GPIO_Speed = GPIO_Speed_2MHz;  // 低速模式
    gpio.GPIO_Pin = GPIO_Pin_All;       // 所有引脚

    // 批量初始化所有 GPIO 端口
    GPIO_Init(GPIOA, &gpio);
    GPIO_Init(GPIOB, &gpio);
    GPIO_Init(GPIOC, &gpio);
    GPIO_Init(GPIOD, &gpio);
    GPIO_Init(GPIOE, &gpio);
    GPIO_Init(GPIOH, &gpio);
    /* 步骤 3：关闭所有外设时钟（保留必要外设）*/
    // APB1 总线外设（低速率外设）
    RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM2 | RCC_APB1Periph_TIM3 | RCC_APB1Periph_TIM4 |
                               RCC_APB1Periph_TIM5 | RCC_APB1Periph_CAN1 | RCC_APB1Periph_I2C1 |
                               RCC_APB1Periph_I2C2 | RCC_APB1Periph_USART2 |
                               RCC_APB1Periph_USART3 | RCC_APB1Periph_UART4 |
                               RCC_APB1Periph_UART5,
                           DISABLE);

    // APB2 总线外设（高速外设）
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_ADC1 | RCC_APB2Periph_ADC2 | RCC_APB2Periph_ADC3 |
                               RCC_APB2Periph_TIM1 | RCC_APB2Periph_TIM8 | RCC_APB2Periph_TIM9 |
                               RCC_APB2Periph_TIM10 | RCC_APB2Periph_TIM11 |
                               RCC_APB2Periph_SPI1 | RCC_APB2Periph_USART1,
                           DISABLE);

    // AHB1 总线外设（DMA 等）
    RCC_AHB1PeriphClockCmd(RCC_AHB1Periph_DMA1 | RCC_AHB1Periph_DMA2, DISABLE);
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
    assert_param(IS_FUNCTIONAL_STATE(NewState));  // 必须为
    ENABLE / DISABLE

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
  * RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM2 |
RCC_APB1Periph_USART2, ENABLE);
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
/* 注：寄存器操作后不需要手动插入延迟，硬件会自动处理时钟切换 */ }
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
    assert_param(IS_RCC_APB2_PERIPH(RCC_APB2Periph));  // 验证外设选择有效性
    assert_param(IS_FUNCTIONAL_STATE(NewState));       // 验证状态参数合法性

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
```

#### 第一层：顶层调用意图和作用

**功能定位：**

`LowPower_DisableAllPeripherals()` 是一个集中式节能优化函数，用于在进入低功耗（Sleep / Standby）状态前，主动关闭所有非关键外设的时钟供应，并将 GPIO 引脚设置为最低功耗模式。

**使用场景：**

- 配合 `vApplicationIdleHook()` 使用，在系统空闲时调用；
- 进入 Standby 模式前进行外围电源断开；
- 配合 Tickless Idle 模式，减少运行电流消耗。

#### 第二层：中层初始化逻辑流程（按步骤分解）

```c
void LowPower_DisableAllPeripherals(void)
```

| 步骤 | 操作 | 目的 |
| --- | --- | --- |
| 1 | 启用所有 GPIO 组时钟 | 为 GPIO 模式配置做准备 |
| 2 | 将所有 GPIO 引脚配置为模拟输入模式 | 降低静态电流，避免浮空、抖动 |
| 3 | 关闭 AHB1 外设（如 DMA） | 禁用非必需高速设备 |
| 4 | 关闭 APB1 外设（如 TIMx、USARTx） | 禁用低速外设，减少漏电功耗 |
| 5 | 关闭 APB2 外设（如 ADC、SPI、TIMx） | 禁用高速模块，进入“休眠态” |

**特别强调：**

- 所有时钟控制函数皆是原子级寄存器操作；
- 所有资源需先使能时钟再访问（如 GPIO 配置）；
- 所有外设需确保未在运行中或传输中再禁用时钟。

#### 第三层：底层寄存器机制详解

**寄存器控制原理：**

| 总线类型 | 控制寄存器 | 控制函数 | 作用范围 |
| --- | --- | --- | --- |
| AHB1 | RCC->AHB1ENR | RCC_AHB1PeriphClockCmd() | GPIO、DMA、ETH 等 |
| APB1 | RCC->APB1ENR | RCC_APB1PeriphClockCmd() | USART2-5、I2C、TIM2-5 等 |
| APB2 | RCC->APB2ENR | RCC_APB2PeriphClockCmd() | USART1、SPI1、ADC、TIM1/8 等 |

**⛓ GPIO 模拟模式设置机制：**

- `GPIO_Mode_AN`：模拟模式，关闭输入缓冲，禁用数字功能；
- `GPIO_PuPd_NOPULL`：无上/下拉电阻，防止持续电流；
- `GPIO_Speed_2MHz`：降低内部切换功耗；
- 整体效果 ➜ 每个引脚电流从μA 级降至 nA 级。

**注意事项：**

- 禁用外设前必须确保：

a. 外设未在运行中（如 DMA 正在传输）；

b. 未访问被禁用模块的寄存器，否则会触发硬件异常；

- 某些唤醒源（如 RTC、EXTI）需要在关闭前保留时钟。

#### 应用意义（为什么要这样做？）

**✅ 深度节能保障**

- 许多外设默认启动后会保持激活，即便 MCU 空闲也在漏电；
- 禁用外设时钟后，相关模块完全断电，静态电流急剧下降。

**✅ 配合休眠机制**

- 与 `__WFI()` 和 SCB->SCR 配合使用，实现：
    - Sleep（低速模块可保留）
    - Stop（大部分外设断电）
    - Standby（几乎所有模块关闭，仅留唤醒通道）

**✅ 支持灵活配置**

- 可根据实际应用情况保留部分外设（如 UART 作为唤醒源）；
- 支持动态调整哪些模块参与断电。

### 8.2.4 配置 RTC 唤醒定时器

```c
// 配置 RTC 唤醒定时器
RTC_SetWakeup_HMS(Hour, Minute, Second); // 设置唤醒时间
```

```c
/**
 * 函数功能：配置 RTC 唤醒参数
 * 参数说明：
 * hour    - 唤醒时间小时（0-18，超限自动设最大值）
 * minute - 唤醒时间分钟
 * second - 唤醒时间秒
 * 注意：
 * - 使用 RTC WakeUp 定时器，最大支持 18 小时
 * - 唤醒后系统会复位重启
 */
void RTC_SetWakeup_HMS(uint16_t hour, uint16_t minute, uint16_t second)
{
    // 将时间转换为总秒数（防止溢出）
    uint32_t total_seconds = hour * 3600 + minute * 60 + second;
    if (total_seconds > 65535)  // RTC WakeUp 计数器的最大值
        total_seconds = 65535;  // 对应约 18 小时 12 分钟

    // 清除之前的中断标志
    EXTI_ClearITPendingBit(EXTI_Line22);  // 清除 EXTI 线 22 中断标志
    RTC_ClearITPendingBit(RTC_IT_WUT);    // 清除 RTC WakeUp 中断标志
    RTC_WakeUpCmd(DISABLE);               // 先禁用 WakeUp 功能

    // 配置 WakeUp 时钟源和计数值
    RTC_WakeUpClockConfig(RTC_WakeUpClock_CK_SPRE_16bits);  // 1Hz 时钟
    RTC_SetWakeUpCounter(total_seconds);                    // 设置唤醒时间

    // 启用中断通道
    RTC_ITConfig(RTC_IT_WUT, ENABLE);  // 使能 RTC WakeUp 中断
    RTC_WakeUpCmd(ENABLE);             // 使能 WakeUp 功能

    // 配置 EXTI 线 22 连接至 RTC WakeUp 事件
    EXTI_InitTypeDef exti;
    exti.EXTI_Line = EXTI_Line22;             // 对应 RTC WakeUp 事件
    exti.EXTI_Mode = EXTI_Mode_Interrupt;     // 中断模式
    exti.EXTI_Trigger = EXTI_Trigger_Rising;  // 上升沿触发
    exti.EXTI_LineCmd = ENABLE;               // 使能中断线
    EXTI_Init(&exti);                         // 应用配置

    // 使能 NVIC 中断
    NVIC_EnableIRQ(RTC_WKUP_IRQn);  // 使能 RTC WakeUp 中断通道
}
/**
  * @brief EXTI 中断挂起位清除函数
  * @功能 清除指定 EXTI 线路的中断挂起标志
  * @注意 - 必须在中断服务程序中调用
  *         - 清除操作应在中断处理完成后执行
  * @param EXTI_Line 要清除的中断线路（支持多线组合）
  * @retval None
  */
void EXTI_ClearITPendingBit(uint32_t EXTI_Line)
{
    /* 验证线路参数有效性 */
    assert_param(IS_EXTI_LINE(EXTI_Line));

    /* 写 PR 寄存器清除中断标志（防止重复进入中断） */
    EXTI->PR = EXTI_Line;  // 同时清除多个中断标志
}

/**
  * @brief 清除 RTC 模块的中断挂起状态标志
  * @param RTC_IT: 需要清除的中断标志组合，支持以下值的按位或：
  *            @arg RTC_IT_TS: 时间戳检测中断（EXTI 线 21）
  *            @arg RTC_IT_WUT: 唤醒定时器溢出中断
  *            @arg RTC_IT_ALRB: 闹钟 B 触发中断
  *            @arg RTC_IT_ALRA: 闹钟 A 触发中断
  *            @arg RTC_IT_TAMP1: 防篡改检测中断（TAMPER1 引脚事件）
  * @note 实现原理：
  * - 根据中断标志位在 ISR 寄存器的实际位置进行位掩码操作
  * - 通过位操作同时保留寄存器初始化状态(RTC_ISR_INIT)
  * - 中断标志位地址映射：参数值右移 4 位对应 ISR 寄存器位偏移
  * @warning 操作前必须确保 RTC 处于初始化模式或配置保护已解除
  * @retval 无
  */
void RTC_ClearITPendingBit(uint32_t RTC_IT)
{
    uint32_t tmpreg = 0;  // 临时变量用于构建中断位掩码

    /* 参数有效性验证 */
    // 使用断言检查中断标志组合的合法性
    // IS_RTC_CLEAR_IT 宏验证参数是否包含有效标志组合
    assert_param(IS_RTC_CLEAR_IT(RTC_IT));

    /* 生成中断位掩码 */
    // 将输入参数右移 4 位获取实际 ISR 寄存器位偏移：
    // 例如 RTC_IT_TS(0x00000008)右移 4 位得 0x00000008，对应 ISR[3]
    tmpreg = (uint32_t)(RTC_IT >> 4);

    /* 清除中断标志位操作 */
    // 复合位操作表达式分解说明：
    // 1. (tmpreg | RTC_ISR_INIT) → 合并中断掩码和初始化标志位
    // 2. & 0x0000FFFF → 保持低 16 位有效（ISR 寄存器有效位段）
    // 3. ~取反操作 → 生成清除掩码（0 表示需要清除的位）
    // 4. | (RTC->ISR & RTC_ISR_INIT) → 保持初始化状态位不变
    RTC->ISR = (uint32_t)((uint32_t)(~((tmpreg | RTC_ISR_INIT) & 0x0000FFFF) |
                                     (uint32_t)(RTC->ISR & RTC_ISR_INIT)));
}

/**
  * @brief 获取当前唤醒计数器值
  * @param None
  * @retval 唤醒计数器当前值
  * @details 注意：
  *          - 返回值为实时递减的计数值
  *          - 若使用 17 位模式，需结合 CR 寄存器的 WUCKSEL 配置解析
  */
uint32_t RTC_GetWakeUpCounter(void)
{
    /* 读取并返回计数器值（自动屏蔽保留位） */
    return ((uint32_t)(RTC->WUTR & RTC_WUTR_WUT));  // WUT[15:0]或 WUT[16:0]}

    /**
  * @brief 启用/禁用 RTC 唤醒定时器
  * @param NewState: 新状态(ENABLE/DISABLE)
  * @retval 操作状态:
  *          - SUCCESS: 状态切换成功
  *          - ERROR: 禁用操作超时失败
  * @details 低功耗应用：
  *          - 唤醒定时器用于周期性地退出低功耗模式
  *          - 需配合 RTC 中断和 NVIC 配置使用
  */
    ErrorStatus RTC_WakeUpCmd(FunctionalState NewState)
    {
        __IO uint32_t wutcounter = 0x00;  // 超时计数器
        uint32_t wutwfstatus = 0x00;      // 状态标志
        ErrorStatus status = ERROR;       // 返回状态

        /* 校验状态参数合法性 */
        assert_param(IS_FUNCTIONAL_STATE(NewState));

        /* 解除 RTC 寄存器写保护 */
        RTC->WPR = 0xCA;
        RTC->WPR = 0x53;
        if (NewState != DISABLE)
        {
            /* 启用唤醒定时器：设置 CR 寄存器的 WUTE 位 */
            RTC->CR |= (uint32_t)RTC_CR_WUTE;  // 使能唤醒定时器
            status = SUCCESS;                  // 启用操作无需等待
        }
        else
        {
            /* 禁用唤醒定时器：清除 CR 寄存器的 WUTE 位 */
            RTC->CR &= (uint32_t)~RTC_CR_WUTE;

            /* 等待 WUTWF 标志置位（最大等待 INITMODE_TIMEOUT 次） */
            do
            {
                wutwfstatus = RTC->ISR & RTC_ISR_WUTWF;  // 检查配置就绪标志
                wutcounter++;
            } while ((wutcounter != INITMODE_TIMEOUT) && (wutwfstatus == 0x00));

            /* 校验同步状态 */
            if ((RTC->ISR & RTC_ISR_WUTWF) == RESET)
            {
                status = ERROR;  // 超时未完成
            }
            else
            {
                status = SUCCESS;  // 同步完成
            }
        }

        /* 重新启用写保护 */
        RTC->WPR = 0xFF;

        return status;
    }
    /**
  * @brief 配置 RTC 唤醒时钟源
  * @param RTC_WakeUpClock: 唤醒时钟源选择
  *         可选值：
  *           RTC_WakeUpClock_RTCCLK_Div16    RTCCLK/16 分频
  *           RTC_WakeUpClock_RTCCLK_Div8     RTCCLK/8 分频
  *           RTC_WakeUpClock_RTCCLK_Div4     RTCCLK/4 分频
  *           RTC_WakeUpClock_RTCCLK_Div2     RTCCLK/2 分频
  *           RTC_WakeUpClock_CK_SPRE_16bits 1Hz CK_SPRE 时钟(16 位计数器)
  *           RTC_WakeUpClock_CK_SPRE_17bits 1Hz CK_SPRE 时钟(17 位计数器)
  * @retval None
  * @details 注意事项：
  *          - 修改前需确保唤醒定时器已禁用
  *          - CK_SPRE 时钟通常由异步预分频器生成 1Hz 信号
  */
    void RTC_WakeUpClockConfig(uint32_t RTC_WakeUpClock)
    {
        /* 校验时钟源参数合法性 */
        assert_param(IS_RTC_WAKEUP_CLOCK(RTC_WakeUpClock));

        /* 解除 RTC 寄存器写保护 */
        RTC->WPR = 0xCA;  // 第一解锁密钥
        RTC->WPR = 0x53;  // 第二解锁密钥

        /* 清除 CR 寄存器中现有的时钟源配置 */
        RTC->CR &= (uint32_t)~RTC_CR_WUCKSEL;  // WUCKSEL[2:0]清零

        /* 写入新的时钟源配置 */
        RTC->CR |= (uint32_t)RTC_WakeUpClock;  // 设置 WUCKSEL 位

        /* 重新启用写保护 */
        RTC->WPR = 0xFF;
    }

    /**
  * @brief 设置 RTC 唤醒计数器值
  * @param RTC_WakeUpCounter: 唤醒计数值(0x0000-0xFFFF)
  * @retval None
  * @details 硬件特性：
  *          - 当使用 CK_SPRE 时钟时，实际范围为 0-0x1FFFF（17 位）
  *          - 计数器递减到 0 时触发唤醒事件
  */
    void RTC_SetWakeUpCounter(uint32_t RTC_WakeUpCounter)
    {
        /* 校验计数值范围 */
        assert_param(IS_RTC_WAKEUP_COUNTER(RTC_WakeUpCounter));

        /* 解除 RTC 寄存器写保护 */
        RTC->WPR = 0xCA;
        RTC->WPR = 0x53;

        /* 写入唤醒定时器寄存器 */
        RTC->WUTR = (uint32_t)RTC_WakeUpCounter;  // WUT[15:0]或 WUT[16:0]
        /* 重新启用写保护 */
        RTC->WPR = 0xFF;
    }
    /**
  * @brief RTC 中断源使能配置
  * @param RTC_IT: 中断类型组合（位或操作）：
  *         - RTC_IT_ALRA: 闹钟 A 中断
  *         - RTC_IT_ALRB: 闹钟 B 中断
  *         - RTC_IT_WUT: 唤醒定时器中断
  *         - RTC_IT_TS: 时间戳中断
  *         - RTC_IT_TAMP: 侵入检测中断
  * @param NewState: 中断开关状态（ENABLE/DISABLE）
  * @detail 硬件机制：
  *         - 常规中断通过 CR 寄存器控制
  *         - 侵入中断通过 TAFCR 寄存器控制
  * @warning 需配合 NVIC 配置中断优先级
  */
    void RTC_ITConfig(uint32_t RTC_IT, FunctionalState NewState)
    {
        /* 双参数合法性检查 */
        assert_param(IS_RTC_CONFIG_IT(RTC_IT));       // 验证中断类型组合有效性
        assert_param(IS_FUNCTIONAL_STATE(NewState));  // 检查状态参数

        /* 解除 RTC 寄存器写保护 */
        RTC->WPR = 0xCA;  // 第一阶段解锁
        RTC->WPR = 0x53;  // 第二阶段解锁

        if (NewState != DISABLE)
        {
            /* 常规中断配置（CR 寄存器） */
            RTC->CR |= (uint32_t)(RTC_IT & ~RTC_TAFCR_TAMPIE);  // 排除侵入中断位
            /* 侵入中断特殊处理（TAFCR 寄存器） */
            RTC->TAFCR |= (uint32_t)(RTC_IT & RTC_TAFCR_TAMPIE);  // 0x00000001
        }
        else
        {
            /* 常规中断关闭 */
            RTC->CR &= (uint32_t)~(RTC_IT & ~RTC_TAFCR_TAMPIE);
            /* 侵入中断关闭 */
            RTC->TAFCR &= (uint32_t)~(RTC_IT & RTC_TAFCR_TAMPIE);
        }
        /* 恢复写保护 */
        RTC->WPR = 0xFF;
    }
    /**
  * @brief EXTI 外设初始化函数
  * @功能 根据配置结构体参数初始化外部中断/事件控制器
  * @操作 配置 EXTI 线路的工作模式、触发方式和使能状态
  * @流程 参数检查 → 寄存器原子操作 → 触发模式配置
  * @param EXTI_InitStruct 指向 EXTI 配置结构体的指针，包含：
  *         - EXTI_Line: 要配置的 EXTI 线路位掩码（EXTI_Line0~Line22）
  *         - EXTI_Mode: 工作模式（中断/事件）
  *         - EXTI_Trigger:触发方式（上升沿/下降沿/双边沿）
  *         - EXTI_LineCmd:使能状态（ENABLE/DISABLE）
  * @retval None
  */
    void EXTI_Init(EXTI_InitTypeDef * EXTI_InitStruct)
    {
        uint32_t tmp = 0;

        /* 参数合法性验证（使用标准外设库的断言机制） */
        assert_param(IS_EXTI_MODE(EXTI_InitStruct->EXTI_Mode));            // 验证模式参数
        assert_param(IS_EXTI_TRIGGER(EXTI_InitStruct->EXTI_Trigger));      // 验证触发方式
        assert_param(IS_EXTI_LINE(EXTI_InitStruct->EXTI_Line));            // 验证线路范围
        assert_param(IS_FUNCTIONAL_STATE(EXTI_InitStruct->EXTI_LineCmd));  // 验证使能状态

        tmp = (uint32_t)EXTI_BASE;  // 获取 EXTI 寄存器基地址（0x40013C00）

        if (EXTI_InitStruct->EXTI_LineCmd != DISABLE)  // 启用线路配置模式
        {
            /* 清除目标线路的原有配置（原子操作保证线程安全） */
            EXTI->IMR &= ~EXTI_InitStruct->EXTI_Line;  // 中断屏蔽寄存器清除目标位
            EXTI->EMR &= ~EXTI_InitStruct->EXTI_Line;  // 事件屏蔽寄存器清除目标位

            tmp += EXTI_InitStruct->EXTI_Mode;  // 计算模式寄存器偏移量：
                                                // EXTI_Mode_Interrupt → IMR(0x00)
                                                // EXTI_Mode_Event → EMR(0x04)

            /* 设置目标线路到指定模式寄存器 */
            *(__IO uint32_t *)tmp |= EXTI_InitStruct->EXTI_Line;  // 通过指针运算访问
            IMR / EMR
                      /* 清除原有的触发边沿配置 */
                      EXTI->RTSR &= ~EXTI_InitStruct->EXTI_Line;  // 清除上升沿触发配置
            EXTI->FTSR &= ~EXTI_InitStruct->EXTI_Line;            // 清除下降沿触发配置

            /* 配置触发边沿检测 */
            if (EXTI_InitStruct->EXTI_Trigger == EXTI_Trigger_Rising_Falling)  // 双边沿触发
            {
                EXTI->RTSR |= EXTI_InitStruct->EXTI_Line;  // 使能上升沿检测
                EXTI->FTSR |= EXTI_InitStruct->EXTI_Line;  // 使能下降沿检测
            }
            else  // 单边沿触发模式
            {
                tmp = (uint32_t)EXTI_BASE;             // 重置基地址
                tmp += EXTI_InitStruct->EXTI_Trigger;  // 计算触发寄存器偏移量：
                                                       // EXTI_Trigger_Rising → RTSR(0x08)
                                                       // EXTI_Trigger_Falling → FTSR(0x0C)

                *(__IO uint32_t *)tmp |= EXTI_InitStruct->EXTI_Line;  // 设置单边沿触发
            }
        }
        else  // 禁用线路配置模式
        {
            tmp += EXTI_InitStruct->EXTI_Mode;  // 计算模式寄存器偏移量

            /* 在对应模式寄存器中清除目标线路 */
            *(__IO uint32_t *)tmp &= ~EXTI_InitStruct->EXTI_Line;  // 禁用中断/事件
        }
    }
```

#### 第一层：顶层调用意图和作用

**主要目的：**

在系统准备进入 Standby 等深度低功耗模式时，通过配置 RTC 唤醒定时器，使 MCU在指定时间后 自动被唤醒并重启运行，解决低功耗模式下外设不可用、常规定时器失效等问题。

**使用背景：**

- FreeRTOS 启用 Tickless Idle 模式；
- 应用需要系统在长时间空闲后定时唤醒，唤醒后可重新初始化系统、执行任务；
- RTC 是低功耗唯一可保持运行的时钟源，适用于 超低功耗定时唤醒任务。

**中层初始化逻辑流程（按步骤分解）**

**✅ 步骤 1：转换唤醒时间为秒数总和**

```c
uint32_t total_seconds = hour * 3600 + minute * 60 + second;
if (total_seconds > 65535)
    total_seconds = 65535;
```

- 逻辑说明：
    - RTC 唤醒计数器是 16 位（最大值 65535），使用 1Hz 时钟时，每次计数间隔 1 秒，对应最大唤醒时长约 18 小时 12 分钟。
    - 该步骤将传入的（时、分、秒）转化为标准的“总秒数”。
- 防护措施：
    - 超过最大可计数范围时自动修正为 65535，防止硬件溢出。

**✅ 步骤 2：清除旧中断标志位**

```c
EXTI_ClearITPendingBit(EXTI_Line22);
RTC_ClearITPendingBit(RTC_IT_WUT);
RTC_WakeUpCmd(DISABLE);
```

- 清除 EXTI Line22 的挂起标志，避免中断重复触发。
- 清除 RTC 唤醒中断标志（WUTF）。
- 禁用唤醒定时器（WUTE），为后续重新配置提供空闲窗口。

⛳ 这些清除操作必须在配置前进行，否则新设置可能无效或干扰旧状态。

**✅ 步骤 3：配置唤醒时钟源**

```c
RTC_WakeUpClockConfig(RTC_WakeUpClock_CK_SPRE_16bits);
```

- 配置为 `CK_SPRE` 分频（1Hz），即：
    - 由 RTC 内部异步预分频器提供 1Hz 的稳定脉冲；
    - 1Hz 配置下，RTC 唤醒计数器以“秒”为单位计数。
- `RTC_WakeUpClock_CK_SPRE_16bits` 表示使用 16 位计数器模式。

**可选模式还包括 RTCCLK/2、RTCCLK/4 等（高频场景下），但在低功耗唤醒中一般选择 1Hz。**

**✅ 步骤 4：设置唤醒计数器**

```c
RTC_SetWakeUpCounter(total_seconds);
```

- 传入前一步计算出的 `total_seconds`，将其设置到 WUTR 寄存器中；
- RTC 会开始从该值倒计时，直到归零触发唤醒事件。

**✅ 步骤 5：开启 RTC 唤醒中断功能**

```c
RTC_ITConfig(RTC_IT_WUT, ENABLE);
RTC_WakeUpCmd(ENABLE);
```

- 通过 CR 寄存器开启 WUT 中断；
- 启用 WUTE，使能唤醒计数器，倒计时开始。

**此步骤确保 中断事件能被正确捕捉，并让定时器生效。**

**✅ 步骤 6：配置 EXTI 外部中断线路**

```c
EXTI_InitTypeDef exti;
exti.EXTI_Line = EXTI_Line22;
exti.EXTI_Mode = EXTI_Mode_Interrupt;
exti.EXTI_Trigger = EXTI_Trigger_Rising;
exti.EXTI_LineCmd = ENABLE;
EXTI_Init(&exti);
```

- RTC 唤醒事件对应的外部中断线路为 `EXTI_Line22`；
- 设置为上升沿触发；
- 启用中断线路，并使能相关触发。

**将 RTC 的内部事件导出到 Cortex-M NVIC 系统的中断管理框架。**

**✅ 步骤 7：使能 NVIC 中断**

```c
NVIC_EnableIRQ(RTC_WKUP_IRQn);
```

- 启用 `RTC_WKUP_IRQn` 中断请求；
- 使系统能够在唤醒事件发生时，跳转至对应的中断服务程序。

#### 第三层：底层寄存器机制详解

**RTC 唤醒的核心寄存器结构：**

| 寄存器 | 位名 | 功能 |
| --- | --- | --- |
| RTC_WUTR | WUT[15:0] | 唤醒计数器（设置计数值） |
| RTC_CR | WUTE | 唤醒定时器启用位 |
|  | WUCKSEL[2:0] | 唤醒时钟源选择 |
|  | WUTIE | 唤醒中断使能 |
| RTC_ISR | WUTF | 唤醒中断标志 |
|  | WUTWF | 唤醒配置写入使能（写保护状态） |
| EXTI_PR | PR22 | 外部中断线路22（挂起标志） |
| EXTI_IMR | MR22 | 中断屏蔽寄存器（开启通道） |
| NVIC | RTC_WKUP_IRQn | 中断请求入口 |

**寄存器操作说明：**

**寄存器写保护机制：**

```c
RTC->WPR = 0xCA;
RTC->WPR = 0x53;// 解锁写保护，解除对 CR/WUTR 的写屏蔽
RTC->WPR = 0xFF;// 写保护重新启用
```

> 所有对 RTC 配置寄存器的写操作都必须在解锁状态下完成。

**⏲ 计数器配置与时钟源设置：**

```c
RTC->CR &= ~RTC_CR_WUCKSEL;      // 清除旧的时钟源
RTC->CR |= RTC_WakeUpClock_CK_SPRE_16bits; // 设置为 1Hz
RTC->WUTR = total_seconds;       // 设置倒计时秒数
```

- 设置为 `CK_SPRE` 可由外部 32.768kHz 晶振分频获得 1Hz；
- 每秒减 1，易于时间换算；
- 若使用 17 位模式，最大支持约 36 小时（未在本例启用）。

⚡ 唤醒触发过程（RTC → EXTI → NVIC）：

**1. WUT 倒计时到 0 → 设置 `RTC_ISR`.WUTF = 1；**

**2. `EXTI_Line22` 感知该事件 → `EXTI_PR`.PR22 = 1；**

**3. NVIC 收到 `RTC_WKUP_IRQn` 中断请求；**

**4. 中断向量跳转到 ISR，执行唤醒逻辑；**

**5. 用户可在 ISR 中清除 WUTF 和 PR22，重启唤醒逻辑。**

#### 应用意义（为什么要这样做？）

**✅ 节能与唤醒协同：**

- 进入 Standby 模式时 CPU、SRAM、Flash 等全部断电；
- 只有 RTC 模块保持运行，因此需要 RTC 唤醒事件恢复系统；
- RTC 唤醒 ➜ 触发 `RTC_WKUP_IRQn` ➜ MCU 复位重新执行 `main()`。

**✅ 独立于系统时钟运行：**

- RTC 使用低速内部或外部时钟（LSE/LSI），不依赖主时钟；
- 保证系统即便所有外设关闭，仍能通过 RTC 唤醒。

**✅ 安全性与可控性：**

- EXTI + NVIC + `RTC_WUT` 多层中断控制；
- 必须清除中断标志才能配置新时间；
- 使用写保护机制确保误操作不会破坏 RTC 状态。

### 8.2.5 清除相关标志位（确保唤醒流程正常）

```c
// 清除唤醒标志位
PWR_ClearFlag(PWR_FLAG_WU);         // 清除唤醒标志
PWR_ClearFlag(PWR_FLAG_SB);         // 清除待机标志
RTC_ClearITPendingBit(RTC_IT_WUT);  // 再次确认清除 RTC 标志
```

```c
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

/**
  * @brief 清除 RTC 模块的中断挂起状态标志
  * @param RTC_IT: 需要清除的中断标志组合，支持以下值的按位或：
  *            @arg RTC_IT_TS: 时间戳检测中断（EXTI 线 21）
  *            @arg RTC_IT_WUT: 唤醒定时器溢出中断
  *            @arg RTC_IT_ALRB: 闹钟 B 触发中断
  *            @arg RTC_IT_ALRA: 闹钟 A 触发中断
  *            @arg RTC_IT_TAMP1: 防篡改检测中断（TAMPER1 引脚事件）
  * @note 实现原理：
  * - 根据中断标志位在 ISR 寄存器的实际位置进行位掩码操作
  * - 通过位操作同时保留寄存器初始化状态(RTC_ISR_INIT)
  * - 中断标志位地址映射：参数值右移 4 位对应 ISR 寄存器位偏移
  * @warning 操作前必须确保 RTC 处于初始化模式或配置保护已解除
  * @retval 无
  */
void RTC_ClearITPendingBit(uint32_t RTC_IT)
{
    uint32_t tmpreg = 0;  // 临时变量用于构建中断位掩码

    /* 参数有效性验证 */
    // 使用断言检查中断标志组合的合法性
    // IS_RTC_CLEAR_IT 宏验证参数是否包含有效标志组合
    assert_param(IS_RTC_CLEAR_IT(RTC_IT));

    /* 生成中断位掩码 */
    // 将输入参数右移 4 位获取实际 ISR 寄存器位偏移：
    // 例如 RTC_IT_TS(0x00000008)右移 4 位得 0x00000008，对应 ISR[3]
    tmpreg = (uint32_t)(RTC_IT >> 4);

    /* 清除中断标志位操作 */
    // 复合位操作表达式分解说明：
    // 1. (tmpreg | RTC_ISR_INIT) → 合并中断掩码和初始化标志位
    // 2. & 0x0000FFFF → 保持低 16 位有效（ISR 寄存器有效位段）
    // 3. ~取反操作 → 生成清除掩码（0 表示需要清除的位）
    // 4. | (RTC->ISR & RTC_ISR_INIT) → 保持初始化状态位不变
    RTC->ISR = (uint32_t)((uint32_t)(~((tmpreg | RTC_ISR_INIT) & 0x0000FFFF) |
                                     (uint32_t)(RTC->ISR & RTC_ISR_INIT)));
}
```

#### 第一层：顶层调用意图和作用

**调用目的：**

在 MCU 从低功耗模式（如 Standby 或 Stop）唤醒后，必须清除系统电源和 RTC 相关的标志位，确保：

- 唤醒标志不会阻塞后续进入低功耗模式；
- RTC 中断标志被清除，不再误触发；
- 系统进入干净状态，准备下一轮休眠与唤醒流程。

**涉及的关键调用：**

```c
PWR_ClearFlag(PWR_FLAG_WU);    // 清除唤醒事件标志
PWR_ClearFlag(PWR_FLAG_SB);    // 清除进入待机标志
RTC_ClearITPendingBit(RTC_IT_WUT); // 清除 RTC 唤醒定时器中断标志
```

#### 第二层：中层初始化逻辑流程（按步骤分解）

**✅ 步骤 1：清除 PWR 唤醒标志位（`PWR_FLAG_WU`）**

```c
PWR_ClearFlag(PWR_FLAG_WU);
```

- 该标志表示 MCU 是由 唤醒源（如 RTC、外部引脚）触发而苏醒；
- 如果不清除，将禁止再次进入 Standby，防止系统重复休眠失败。

**✅ 步骤 2：清除 PWR 待机标志位（`PWR_FLAG_SB`）**

```c
PWR_ClearFlag(PWR_FLAG_SB);
```

- 表示上次进入了 Standby 模式；
- 清除该标志可避免引导逻辑或应用层错误判断 “当前仍处于低功耗状态”。

**✅ 步骤 3：清除 RTC 唤醒中断标志（`RTC_IT_WUT`）**

```c
RTC_ClearITPendingBit(RTC_IT_WUT);
```

- RTC 触发唤醒事件后会置位 WUTF 标志；
- 若不清除该标志：
    - 后续唤醒配置将失效；
    - 定时器无法重新启用；
    - 中断可能持续触发，造成死循环。

#### 第三层：底层寄存器机制详解

**1. `PWR_ClearFlag()` 的底层实现逻辑**

**寄存器结构：**

| 标志 | 意义 | 对应寄存器 | 位位置 | 清除方式 |
| --- | --- | --- | --- | --- |
| PWR_FLAG_WU | 唤醒标志 | PWR->CR | Bit3 (CWUF) | 通过写 1 置位清除 |
| PWR_FLAG_SB | 待机标志 | PWR->CR | Bit1 (CSBF) | 同上，Bit2 左移后为 Bit4 |
| PWR_FLAG_UDRDY（可选） | 欠压驱动就绪 | PWR->CSR | Bit3 | 直接置位清除 |

**核心操作逻辑：**

```c
PWR->CR |= PWR_FLAG << 2; // 通用方式，标志位左移 2 位后写入 CR
```

- 写 1 清除机制：STM32 采用将“写 1”写入特定位来清除状态标志位；
- 例如：
    - `PWR_FLAG_WU` (`0x01`) → 左移两位后为 `0x04` → 清除 CR 寄存器 Bit3；
    - `PWR_FLAG_SB` (`0x02`) → 左移两位为 `0x08` → 对应 Bit4。

**2. `RTC_ClearITPendingBit()` 的底层实现逻辑**

**相关寄存器：**

| 寄存器 | 位 | 意义 |
| --- | --- | --- |
| RTC->ISR | Bit10 (WUTF) | RTC 唤醒中断标志 |
|  | Bit7 (INIT) | 初始化模式保护位 |

**清除过程核心逻辑：**

```c
tmpreg = RTC_IT >> 4; // 获取 ISR 中对应位位置
RTC->ISR = ~((tmpreg | RTC_ISR_INIT) & 0xFFFF) |
           (RTC->ISR & RTC_ISR_INIT);
```

**操作步骤解析：**

**1. `RTC_IT` >> 4：**

- 例如 `RTC_IT_WUT` = `0x40`，右移 4 位后为 `0x04` → 表示 ISR Bit10；

**2. 构建掩码并反向取反 → 得到需要清除的位为 0，其它位为 1 的掩码；**

**3. 最终写入 ISR：**

- 既清除了目标中断标志；
    - 又保持了 INIT 位不变，防止误触进入 RTC 初始化状态。

#### 应用意义（为什么要这样做？）

**✅ 唤醒状态清零，重启流程保障：**

- 系统从低功耗中唤醒后，PWR 和 RTC 会保留中断触发和状态信息；
- 若不及时清除这些标志位：
    - 会影响下次低功耗进入；
    - 会阻止 RTC 正常重新启用；
    - 可能造成系统反复中断，运行不稳定。

**✅ 多源中断安全保障：**

- 特别是 `RTC_WKUP` 中断往往与 `EXTI_Line22` 一起使用；
- 清除 RTC->ISR 与 EXTI->PR22 是互补行为；
- 统一通过此函数完成全流程恢复。

### 8.2.6 进入 Standby 深度睡眠模式

```c
// 进入待机模式（将导致系统复位）
PWR_EnterSTANDBYMode(); // 此函数不会返回
```

```c
/**
  * @brief 使系统进入待机模式（最低功耗模式）
  * @note 进入条件与系统行为：
  * - 所有 IO 引脚进入高阻态（除特殊功能引脚外）
  * - 保留功能引脚：
  * > NRST 复位引脚（保持有效）
  * > PC13(RTC_AF1)：当配置为防篡改/时间戳/闹钟输出/校准输出时
  * > PI8(RTC_AF2)：当配置为防篡改/时间戳时
  * > PA0(WKUP1)：当唤醒引脚使能时
  * @note 重要操作前提：
  * - 必须预先清除唤醒标志(WUF)，否则会立即唤醒
  * - 退出待机模式将导致系统复位（程序从 main 重新执行）
  * @param 无
  * @retval 无
  */
void PWR_EnterSTANDBYMode(void)
{
    /* 配置电源控制寄存器进入待机模式 */
    // 设置 PWR_CR_PDDS 位（Power Down DeepSleep）
    // 该位为 1 时，执行 WFI/WFE 指令后进入待机模式
    PWR->CR |= PWR_CR_PDDS;

    /* 配置 Cortex-M4 系统控制寄存器 */
    // 设置 SLEEPDEEP 位使能深度睡眠模式
    // 该位为 1 时，系统将进入深度睡眠而非普通睡眠
    SCB->SCR |= SCB_SCR_SLEEPDEEP_Msk;

    /* 确保存储器写操作完成（仅 ARM 编译器需要） */
    // __CC_ARM 宏检测是否使用 ARM Compiler
    // __force_stores()保证所有存储操作完成，防止数据丢失
#if defined(__CC_ARM)
    __force_stores();
#endif

    /* 触发等待中断指令进入低功耗状态 */
    // 执行 WFI(Wait For Interrupt)指令后：
    // - 时钟停止
    // - 内核停止运行
    // - 根据 PDDS 位设置进入待机模式
    __WFI();
}
```

#### 第一层：顶层调用意图和作用

**函数目的：**

`PWR_EnterSTANDBYMode()` 用于让 MCU 进入 待机模式（Standby），这是 STM32系列芯片中 功耗最低的运行模式，能将系统功耗降至 nA 级。其特征是：

- 关闭主时钟、内部电压调节器；
- SRAM 和外设电源全部断电；
- 唤醒后将 执行系统复位（从 `main()` 开始）；
- 唯一唤醒源：RTC 唤醒定时器、唤醒引脚（如 PA0）等。

**场景用途：**

- 长时间不活动；
- 需超长续航电池供电应用；
- 系统完成一次性任务后进入休眠等待外部事件唤醒。

#### 第二层：中层初始化逻辑流程（按步骤分解）

```c
void PWR_EnterSTANDBYMode(void)
```

**✅ 步骤详解：**

| 步骤 | 操作 | 说明 |
| --- | --- | --- |
| 1 | PWR->CR | = PWR_CR_PDDS |
| 2 | SCB->SCR | = SCB_SCR_SLEEPDEEP_Msk |
| 3 | __force_stores()（可选） | ARM 编译器下确保所有存储操作完成，防止数据丢失（内存同步屏障） |
| 4 | __WFI() | 执行 Wait For Interrupt 指令，触发进入低功耗模式，系统将在唤醒后复位 |

**⚠ 注意事项（必须事先完成）：**

- 必须提前清除唤醒标志 WUF（调用 `PWR_ClearFlag(PWR_FLAG_WU)`），否则 MCU 在执行 WFI 后立即唤醒，无法进入 Standby；
- RTC 唤醒/唤醒引脚等唤醒源需配置完成，否则 MCU 将无法被唤醒。

#### 第三层：底层寄存器机制详解

**1. PWR 控制寄存器（PWR->CR）**

| 位名 | 位置 | 说明 |
| --- | --- | --- |
| PDDS | Bit1 | Power Down Deep Sleep：为 1 表示待机模式（Standby），否则为 Stop |
| CWUF | Bit2 | 写 1 清除唤醒标志（必须预先调用） |
| CSBF | Bit3 | 写 1 清除 Standby 标志 |

```c
PWR->CR |= PWR_CR_PDDS; // 置位：进入待机模式
```

**2. 系统控制寄存器（SCB->SCR）**

| 位名 | 位置 | 说明 |
| --- | --- | --- |
| SLEEPDEEP | Bit2 | 使能深度睡眠（Stop/Standby）模式的前置条件 |

```c
SCB->SCR |= SCB_SCR_SLEEPDEEP_Msk;
```

**3. WFI 指令（`__WFI()`）**

- Wait For Interrupt 指令使 CPU 停止运行，等待中断；
- 当 PDDS=1 且 SLEEPDEEP=1 时，执行 `__WFI()` 后：
    - 主调系统电源被关闭；
    - 所有时钟关闭；
    - 唯一存活模块为 RTC 和唤醒电路；
    - MCU 进入极低功耗 Standby 模式。

**4. 特殊指令（可选）：**

```c
#if defined ( __CC_ARM )
  __force_stores();
#endif
```

- 该宏为 ARM 编译器专用：
    - 防止优化器延迟执行内存写入指令；
    - 确保所有寄存器/内存数据已写入后再进入低功耗；
    - 避免数据丢失、异常行为。

#### 应用意义（为什么要这样做？）

**✅ 极致功耗优化：**

- Standby 是 STM32 最深层低功耗模式；
- 系统几乎完全断电，仅保留 RTC 唤醒、唤醒引脚等最低限度功能；
- 电流可低至微安级别，适合超长续航场景。

**✅ 系统简化与可靠性：**

- 唤醒后系统自动复位启动：
    - 无需保存系统上下文；
    - 程序流程从 `main()` 开始，适用于周期性任务；
    - 降低因系统异常导致睡眠失败的风险。

**✅ 与 RTC 配合实现周期性工作：**

- 配合 `RTC_SetWakeup_HMS()` 实现：
    - 周期性采集 → 上报数据 → Standby；
    - 典型用法如远程无线传感器、LoRa 节点等。

**✅ 总结归纳**

| 层级 | 内容 |
| --- | --- |
| 顶层意图 | 强制 MCU 进入 Standby 模式，实现最低功耗睡眠 |
| 中层流程 | 设置 PDDS 位 → 启用 SLEEPDEEP → 确保存储完成 → __WFI() |
| 底层机制 | 控制 PWR->CR 与 SCB->SCR 寄存器 + ARM Cortex-M4 WFI 指令 |
| 应用价值 | 降低系统静态功耗（至 uA 级），延长设备续航，实现自动周期性任务调度 |
| 注意要点 | 唤醒标志需预清；唤醒源必须配置完毕；唤醒后系统复位运行 |

### 8.2.7 真实数据下的 Standby 深度睡眠模式

在嵌入式产品中，低功耗往往是核心竞争力的关键指标。尤其是电池供电或超长待机类产品，待机功耗水平直接决定产品的续航时间与应用场景可行性。下面套用自身曾经做过的其他项目低功耗数据(同样的休眠处理方法，STM32F407 与其实际低功耗差不多)。

![[ros-rtos-659-157.png]]

正常工作功耗　　　　　　　　　Standby 待机功耗

| 所增加器件 | 理论STANDBY模式下单功耗/uA | 实测STANDBY模式下单功耗/uA |
| --- | --- | --- |
| STM32L431CCU6 | 0.51 | 0.68 |
| TPS72733(MCU开启) | 7.9 | 8.1 |
| DS2745U+ | 1 | 1.08 |
| TPS72733(PSRAM关断) | 0.12 | 0.13 |
| APS1604M-3SQR-SN | 1 | 0 |
| TPS72733(ADC关断) | 0.12 | 0.15 |
| REF1933AIDDCR(REF关断) | 1.8 | 1.95 |
| ADS127L01IPBSR | 0.6 | 0 |
| TPS73733(LoraWAN关断) | 0.02 | 0.08 |
| E78-470LN22S | 2.5 | 0 |
| 整机待机功耗 | 11.47 | 12.17 |

**低功耗设计的工程意义**

**1. 显著提升续航能力**

将待机功耗降低到微安级别，在相同电池容量下，设备待机寿命提升至年级别，极大延长维护周期。

**2. 工程方案复用**

相同休眠处理方法（分电源域关闭、MCU 深睡眠、外设隔离）可无缝迁移到其他STM32 平台（如 F4、L4 系列）。

**3. 验证成本降低**

通过理论功耗估算与实测比对，快速确认低功耗策略有效性，避免重复调试。

**4. 项目交付质量保证**

严谨的功耗分层验证，确保产品在用户实际使用场景中能满足待机时间指标，提升竞争力。
