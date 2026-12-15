# 5. LED 状态指示任务（Led_task 任务）

## 5.1 Led_task 函数整体代码预览

```c
/**************************************************************************
函数功能：LED 闪烁任务（FreeRTOS 任务函数）
运行机制：
- 周期性切换 LED 状态
- 使用系统延时保证时序精度
- 任务优先级应设为较低级别
参数说明：
- pvParameters：任务参数（本例未使用）
注意事项：
1. 需在 FreeRTOSConfig.h 中配置正确的时间片大小
2. Led_Count 变量应在其他任务中修改以实现动态频率控制
**************************************************************************/
void Led_task(void *pvParameters)
{
    while (1)
    {
        // 翻转 LED 状态（硬件相关操作）
        LED = ~LED;  // 等效于 GPIO_ToggleBits(LED_PORT, LED_PIN)

        // 系统延时（单位：FreeRTOS 心跳节拍）
        vTaskDelay(Led_Count);  // 使用系统延时保证任务调度
    }
}
```

任务功能：LED 状态闪烁指示

**运行机制：**

- 周期性翻转 LED 状态，实现闪烁效果；
- 使用 FreeRTOS 提供的延时函数 `vTaskDelay()` 控制闪烁周期；
- 任务运行频率由外部变量 `Led_Count` 动态调整；
- 本任务不涉及复杂计算或资源竞争，优先级应设定为较低。

无限循环结构：标准的 FreeRTOS 任务体；

**LED 状态翻转：**

- LED = ~LED：按位取反；
- 等效于调用 `GPIO_ToggleBits()` 以控制外部 LED 灯；

**周期延时：**

- `vTaskDelay(Led_Count)` 实现任务挂起指定时间片；
- 延时单位由 `configTICK_RATE_HZ` 决定。

**系统时间基准说明：**

- `configTICK_RATE_HZ` = 1000（在 FreeRTOSConfig.h 中配置）；
- 每个时间片为 1ms；
- 若 `Led_Count` = 500，则实际延时为 500ms；
- 使用 相对延时 即 `vTaskDelay()`，不需精确对齐系统时间，仅保证闪烁频率稳定即可。

## 5.2 代码分段解析

### 5.2.1 LED 相对间隔 1S 闪烁——系统心跳灯(500ms*2=1S)

```c
// 系统延时（单位：FreeRTOS 心跳节拍）
vTaskDelay(Led_Count); // 使用系统延时保证任务调度
```

```c
/*-----------------------------------------------------------*/
// 函数名称: vTaskDelay
// 功能描述:
// 实现相对时间的任务延迟，使任务进入阻塞状态指定 tick 数
// 典型应用:
// - 非周期性的简单延时
// - 等待外部事件时的超时机制
// 参数说明:
// xTicksToDelay - 要延迟的系统 tick 数
// 注意:
// 传入 0 将强制触发一次任务切换
/*-----------------------------------------------------------*/
void vTaskDelay(const TickType_t xTicksToDelay)
{
    BaseType_t xAlreadyYielded = pdFALSE;  // 调度恢复触发标记

    /* 延迟有效性检查 */
    if (xTicksToDelay > (TickType_t)0U)  // 有效延迟请求
    {
        configASSERT(uxSchedulerSuspended == 0);  // 禁止在调度挂起时调用
        vTaskSuspendAll();                        // 挂起任务调度
        {
            traceTASK_DELAY();  // 追踪系统记录事件

            /* 将当前任务加入延迟列表：
                           第二个参数 pdFALSE 表示非无限等待 */
            prvAddCurrentTaskToDelayedList(xTicksToDelay, pdFALSE);
        }
        xAlreadyYielded = xTaskResumeAll();  // 恢复调度并获取切换状态
    }
    else  // 零延迟请求（特殊处理）
    {
        mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
    }

    /* 强制上下文切换（如果需要） */
    if (xAlreadyYielded == pdFALSE)  // 未触发切换时
    {
        portYIELD_WITHIN_API();  // 架构相关的切换指令
    }
    else  // 已由调度恢复处理
    {
        mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
    }
}

/**
 * @brief 将当前任务添加到延时或挂起任务列表
 * @param xTicksToWait 等待的时钟节拍数
 * @param xCanBlockIndefinitely 是否允许无限期阻塞标志
 *
 * 功能说明：
 * 1. 管理当前任务从就绪态到阻塞态的转换
 * 2. 处理无限阻塞情况下的挂起列表管理
 * 3. 自动处理系统节拍计数器溢出情况
 * 4. 维护下一个任务唤醒时间的优化检测点
 */
static void prvAddCurrentTaskToDelayedList(TickType_t xTicksToWait,
                                           const BaseType_t xCanBlockIndefinitely)
{
    TickType_t xTimeToWake;                         // 任务预期唤醒时间
    const TickType_t xConstTickCount = xTickCount;  // 获取当前系统节拍快照
/* 任务中止延迟功能支持 */
#if (INCLUDE_xTaskAbortDelay == 1)
    {
        /* 准备进入延迟状态前重置中止标志
           确保能从阻塞状态正确检测到中止请求 */
        pxCurrentTCB->ucDelayAborted = pdFALSE;
    }
#endif

    /* 从就绪列表移除当前任务（状态列表项复用机制）*/
    if (uxListRemove(&(pxCurrentTCB->xStateListItem)) == (UBaseType_t)0)
    {
        /* 当任务从非空就绪列表移除时，重置就绪优先级位图 */
        portRESET_READY_PRIORITY(pxCurrentTCB->uxPriority, uxTopReadyPriority);
    }
    else
    {
        /* 测试覆盖率标记：表示该分支在测试中不需要执行 */
        mtCOVERAGE_TEST_MARKER();
    }

/* 任务挂起功能支持 */
#if (INCLUDE_vTaskSuspend == 1)
    {
        /* 处理无限期阻塞情况 */
        if ((xTicksToWait == portMAX_DELAY) && (xCanBlockIndefinitely != pdFALSE))
        {
            /* 将任务添加到挂起任务列表（不受时钟事件唤醒）*/
            vListInsertEnd(&xSuspendedTaskList, &(pxCurrentTCB->xStateListItem));
        }
        else /* 有限时间阻塞处理 */
        {
            /* 计算绝对唤醒时间（考虑节拍计数器溢出）*/
            xTimeToWake = xConstTickCount + xTicksToWait;

            /* 设置列表项排序依据值 */
            listSET_LIST_ITEM_VALUE(&(pxCurrentTCB->xStateListItem), xTimeToWake);

            /* 处理节拍计数器溢出情况 */
            if (xTimeToWake < xConstTickCount)  // 发生溢出
            {
                /* 插入溢出延迟列表（系统节拍高位不同）*/
                vListInsert(pxOverflowDelayedTaskList, &(pxCurrentTCB - > xStateListItem));
            }
            else  // 正常延迟处理
            {
                /* 插入常规延迟列表（按唤醒时间排序）*/
                vListInsert(pxDelayedTaskList, &(pxCurrentTCB->xStateListItem));

                /* 更新最近唤醒时间优化点 */
                if (xTimeToWake < xNextTaskUnblockTime)
                {
                    xNextTaskUnblockTime = xTimeToWake;  // 刷新最近唤醒时间
                }
                else
                {
                    mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
                }
            }
        }
    }
#else  /* 无任务挂起功能版本 */
    {
        /* 计算绝对唤醒时间（强制有限阻塞）*/
        xTimeToWake = xConstTickCount + xTicksToWait;
        listSET_LIST_ITEM_VALUE(&(pxCurrentTCB->xStateListItem), xTimeToWake);

        /* 溢出处理 */
        if (xTimeToWake < xConstTickCount)
        {
            vListInsert(pxOverflowDelayedTaskList, &(pxCurrentTCB->xStateListItem));
        }
        else
        {
            vListInsert(pxDelayedTaskList, &(pxCurrentTCB->xStateListItem));

            /* 更新最近唤醒时间 */
            if (xTimeToWake < xNextTaskUnblockTime)
            {
                xNextTaskUnblockTime = xTimeToWake;
            }
            else
            {
                mtCOVERAGE_TEST_MARKER();
            }
        }

        /* 消除未使用参数警告（兼容不同配置）*/
        (void)xCanBlockIndefinitely;
    }
#endif /* INCLUDE_vTaskSuspend */
}
```

#### 第一层：顶层调用意图与作用 —— 心跳灯控制

这段代码的核心目的是通过调用 `vTaskDelay(Led_Count)` 使任务延时运行，从而每500ms 闪烁一次 LED，构成系统的 “心跳灯” 机制，表征系统正常运行。

**✅ 设计目的：**

- 系统运行可视化反馈：LED 周期闪烁作为主控状态的直观指示；
- 调度控制非阻塞式延时：利用 RTOS 调度器延迟，而非阻塞延时；
- 任务调度节奏调控：为周期性任务提供精准的节拍控制。

#### 第二层：中层调度控制流程

**✅ 步骤 1：任务延时调用**

```c
vTaskDelay(Led_Count); // 如 Led_Count = 500，表示延迟 500 个 tick
```

- 使用 FreeRTOS 内核提供的非阻塞式延迟函数；
- 在该延迟期间，当前任务挂起，其他任务可调度运行；
- 系统 tick 配置为 1ms，此延迟为 500ms。

**✅ 步骤 2：内部处理流程 vTaskDelay**

```c
if (xTicksToDelay > 0)
{
    vTaskSuspendAll();                                       // 暂停调度
    prvAddCurrentTaskToDelayedList(xTicksToDelay, pdFALSE);  // 加入延时列表
    xTaskResumeAll();                                        // 恢复调度
}
```

- 系统将当前任务从“就绪态”移入“延时态”；
- 在延时时间结束后，该任务将重新加入就绪队列并等待再次调度；
- 采用这种方法可实现低 CPU 占用率的周期性行为（如心跳灯）。

#### 第三层：底层与任务链表机制详解

**延时任务挂入流程：prvAddCurrentTaskToDelayedList**

**✅ 延时任务执行机制**

- 从当前任务的“就绪列表”中移除；
- 根据 xTickCount 计算唤醒时间 xTimeToWake；
- 插入到延时链表（pxDelayedTaskList 或 pxOverflowDelayedTaskList）中；
- 若设置为永久阻塞（如 `portMAX_DELAY`），则进入 xSuspendedTaskList。

**✅ 唤醒机制**

- 系统时钟中断周期性触发（通常 1ms），tick 计数器自增；
- 延迟列表中的任务由调度器检查是否满足唤醒时间；
- 到达唤醒时间后，任务重新被移入“就绪列表”。

**✅ 节拍溢出处理（Tick Count Overflow）**

- 若延时任务的唤醒时间超出了当前 tick 计数值范围，则放入溢出链表；
- 调度器自动管理溢出处理，保障唤醒准确性。

**✅ 调度恢复与上下文切换**

```c
if (xAlreadyYielded == pdFALSE)
    portYIELD_WITHIN_API(); // 硬件层触发任务切换
```

确保任务在满足延迟后被及时调度运行。

#### 应用意义：为什么要这样设计？

| 功能 | 说明 |
| --- | --- |
| ✅ 非阻塞延时 | vTaskDelay() 不会占用CPU资源，允许其他任务并发运行 |
| ✅ 精确控制 | tick计数方式延迟具有高精度，适合周期任务调度 |
| ✅ 任务同步机制 | 可用于协调多任务节奏，如 LED、传感器、通讯任务等 |
| ✅ 心跳监控 | LED闪烁频率恒定，方便监控系统是否卡死或调度异常 |

**✅ 总结归纳**

`vTaskDelay()` 是 FreeRTOS 提供的基础任务调度延迟函数，它通过将任务加入延迟任务链表，实现任务的挂起与定时唤醒机制。通过该函数实现了每 500ms 闪烁一次的 LED心跳灯控制功能。该机制既节省资源，又提供系统运行状态的可视化反馈，是嵌入式系统中常见且重要的设计范式。配合底层 `prvAddCurrentTaskToDelayedList()` 的链表与溢出处理机制，确保了延迟控制的准确性与鲁棒性。

### 5.2.2 小知识(面试考点)——FreeRTOS 中相对延时 vTaskDelay()与绝对延时 vTaskDelayUntil()的相同点与区别

```c
/*-----------------------------------------------------------*/
// 函数名称: vTaskDelayUntil
// 功能描述:
// 实现固定周期的精准任务延迟，确保任务以严格周期执行
// 关键特性:
// - 自动补偿任务执行时间波动
// - 处理 tick 计数器溢出场景
// - 维持稳定的时间间隔
// 参数说明:
// pxPreviousWakeTime - 指向上次唤醒时间的指针（需持久化存储）
// xTimeIncrement      - 期望的任务执行周期（单位：tick）
// 特殊说明:
// 必须与 vTaskDelay 区分使用，适用于周期性定时任务
/*-----------------------------------------------------------*/
void vTaskDelayUntil(TickType_t *const pxPreviousWakeTime, const TickType_t xTimeIncrement)
{
    TickType_t xTimeToWake;      // 计算得出的下次唤醒时间点
    BaseType_t xAlreadyYielded,  // 标记调度恢复是否已触发切换
        xShouldDelay = pdFALSE;  // 延迟必要性标志

    /* 前置校验（开发阶段捕获错误） */
    configASSERT(pxPreviousWakeTime);         // 确保时间指针有效
    configASSERT((xTimeIncrement > 0U));      // 周期必须大于 0
    configASSERT(uxSchedulerSuspended == 0);  // 禁止在调度挂起时调用

    /* 调度挂起（保护时间计算原子性） */
    vTaskSuspendAll();  // 挂起任务调度
    {
        /* 时间基准固化：
                   获取当前 tick 快照防止后续计算中值变化 */
        const TickType_t xConstTickCount = xTickCount;  // 固化当前时间基准

        /* 绝对时间计算：
                   基于上次唤醒时间+周期得到理论唤醒点 */
        xTimeToWake = *pxPreviousWakeTime + xTimeIncrement;  // 绝对时间点计算

        /* 时间溢出场景处理：
                   检测到 tick 计数器发生溢出时的特殊处理 */
        if (xConstTickCount < *pxPreviousWakeTime)  // 当前 tick 小于上次时间（发生溢出）
        {
            /* 溢出后有效延迟条件：
                           唤醒时间必须同时满足：
                           1. 已溢出（xTimeToWake < *pxPreviousWakeTime）
                           2. 大于当前 tick（xTimeToWake > xConstTickCount） */
            if ((xTimeToWake < *pxPreviousWakeTime) && (xTimeToWake > xConstTickCount))
            {
                xShouldDelay = pdTRUE;  // 标记需要延迟
            }
            else
            {
                mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记（非触发分支）
            }
        }
        else  // 常规场景（无 tick 溢出）
        {
            /* 常规有效延迟条件：
                           唤醒时间溢出 或 大于当前 tick */
            if ((xTimeToWake < *pxPreviousWakeTime) || (xTimeToWake > xConstTickCount))
            {
                xShouldDelay = pdTRUE;  // 标记需要延迟
            }
            else
            {
                mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
            }
        }
        /* 持久化存储更新：
                   记录下次唤醒时间点（为下个周期准备） */
        *pxPreviousWakeTime = xTimeToWake;  // 更新外部存储的时间基准

        /* 延迟执行决策 */
        if (xShouldDelay != pdFALSE)  // 需要执行延迟
        {
            traceTASK_DELAY_UNTIL(xTimeToWake);  // 追踪系统记录事件

            /* 转换为相对延迟时间：
                           将绝对时间转换为需要等待的 tick 数 */
            prvAddCurrentTaskToDelayedList(xTimeToWake - xConstTickCount,  // 计算相对等待时间
                                           pdFALSE);                       // 非无限等待模式
        }
        else  // 无需延迟（唤醒时间已过）
        {
            mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
        }
    }
    /* 调度恢复及切换决策：
           获取恢复调度时是否已触发切换 */
    xAlreadyYielded = xTaskResumeAll();  // 恢复调度并获取切换状态

    /* 二次切换检查：
           确保延迟操作后正确让出 CPU */
    if (xAlreadyYielded == pdFALSE)  // 若调度恢复未触发切换
    {
        portYIELD_WITHIN_API();  // 主动触发上下文切换
    }
    else  // 已由调度恢复过程处理切换
    {
        mtCOVERAGE_TEST_MARKER();  // 测试覆盖率标记
    }
}
```

**✅ 一、相同点**

| 方面 | 说明 |
| --- | --- |
| 功能定位 | 两者都用于让任务进入“阻塞态”以控制运行时序 |
| FreeRTOS 调度机制支持 | 都必须在任务调度未挂起时调用（否则触发断言） |
| 阻塞行为 | 调用后，任务将从就绪态转为延时态，等待时间到达再唤醒 |
| 可能发生上下文切换 | 若调用导致高优先级任务就绪，可能发生上下文切换（由 portYIELD_WITHIN_API() 控制） |

❗ 二、核心区别

| 项目 | vTaskDelay() | vTaskDelayUntil() |
| --- | --- | --- |
| 延时类型 | 相对延时：从调用时刻开始计算 | 绝对延时：从上次“唤醒时间”开始，周期性递推 |
| 使用场景 | 一次性延时、非周期性任务、超时等待 | 固定频率执行任务（如传感器采样、控制刷新） |
| 是否补偿执行时间 | ❌ 不补偿：执行时间越长延时越晚，可能导致抖动或漂移 | ✅ 补偿：保证周期间隔恒定 |
| 时间基准要求 | 无需记录基准 | 需要传入上次唤醒时间指针 pxPreviousWakeTime，外部维护 |
| tick 溢出处理 | 简单延时，自动处理，不依赖历史 | 复杂溢出判断逻辑，确保溢出后仍能稳定工作 |
| 常见用法 | vTaskDelay(100) 延时100ms | vTaskDelayUntil(&lastWake, 100) 每100ms精准触发一次 |
| 对 jitter（抖动）敏感度 | 高 | 低，适合控制任务等高实时要求 |

**三、实例对比**

**示例 1：LED 闪烁（使用 vTaskDelay）**

```c
while (1)
{
    Toggle_LED();
    vTaskDelay(500);  // 延时 500ms，抖动不敏感
}
```

⚙ 示例 2：100Hz 控制任务（使用 vTaskDelayUntil）

```c
TickType_t lastWake = xTaskGetTickCount();
while (1)
{
    Control_Update();
    vTaskDelayUntil(&lastWake, 10);  // 每 10ms 执行一次（100Hz）
}
```

**四、面试加分点**

- `vTaskDelayUntil()` 是 实时性任务首选，如机器人控制回路；
- `vTaskDelay()` 更适合 LED 指示、非实时逻辑；
- 若任务执行时间 > 周期，会导致任务 “任务堆积”或“延迟错位”，使用`vTaskDelayUntil()` 更安全；
- 如果不需要精准周期性，`vTaskDelay()` 更轻量简洁。

**✅ 五、总结表格（速记）**

| 特性 | vTaskDelay | vTaskDelayUntil |
| --- | --- | --- |
| 延时类型 | 相对 | 绝对（带补偿） |
| 实现周期精度 | ❌ 不保证 | ✅ 保证 |
| 延时基准 | 当前tick | 上次唤醒tick |
| 场景适配 | 非周期性延时任务 | 精准周期性任务 |
| 实现复杂度 | 低 | 中（需额外时间管理） |
