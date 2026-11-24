## 0. ADC 原理速览

ADC 就是把引脚上的模拟电压切成 0~4095 的数字。F411 的 ADC 是 12 位逐次逼近型，参考电压就是 VDDA（板子上是 3.3V），所以：

- 1 个 LSB = 3.3V / 4096 ≈ 0.806mV
- 实际电压 = raw × 3.3 / 4095

一次转换分两段：采样保持（内部采样电容充电）+ 12 个时钟的逐次比较。所以

**转换时间 =（采样周期 + 12）/ ADC 时钟**

F411 的 ADC 时钟最大 36MHz，APB2 跑 100MHz，CubeMX 里只能选 4 分频 → 25MHz。按 84 个采样周期算：(84+12)/25MHz = 3.84us，也就是单通道最快 260ksps 左右，对手表采电池电压这种活绰绰有余。

![[ADC-采样转换时序.svg]]

两个容易忽略的点：

1. 源阻抗越大，采样电容越充不满，读数偏低。电位器、电池分压电阻都是大阻抗源，采样时间要给够（84 起步，480 最稳）。
2. 参考电压就是 VDDA，VDDA 不准测出来就不准。所以后面要用内部基准 Vrefint 反推真实 VDDA，再做补偿。

## 1. 工程创建

在之前工程的基础上加 ADC，CubeMX 里这样设：

1. 先看时钟树，确认 APB2 = 100MHz，ADC 预分频选 `PCLK2/4`，即 25MHz。
2. ADC1 打开 IN1 通道，对应引脚 PA1（用开发板上的电位器或者电池分压都接这里）。
3. Resolution 选 12 bits，Scan Conversion 关，Continuous Conversion 关，External Trigger 选 Software，也就是手动启动一次转一次。
4. Rank 1 里 Channel 选 ADC_CHANNEL_1，Sampling Time 选 84 Cycles。
5. 生成代码。

关键参数就这几项：

| 参数 | 设置 | 原因 |
| --- | --- | --- |
| Clock Prescaler | PCLK2/4 = 25MHz | 不能超过 36MHz |
| Resolution | 12 bits | 0~4095 |
| Scan / Continuous | Disable | 单通道、单次 |
| Sampling Time | 84 Cycles | 3.84us 一次，兼顾速度和精度 |
| Trigger | Software | `HAL_ADC_Start` 触发 |

%%配图：CubeMX 里 ADC1 IN1 的参数页%%
%%配图：引脚图，PA1 被标成 ADC1_IN1%%

## 2. 代码细节

### 2.1 单次采样：读一个电压

上电先校准一次，F4 的 ADC 不校准会有几十 mV 的固定偏差，这一步别省：

```c
HAL_ADCEx_Calibration_Start(&hadc1);
```

然后启动、等转换完成、取结果：

```c
uint32_t raw = 0;
float voltage = 0;

HAL_ADC_Start(&hadc1);
if (HAL_ADC_PollForConversion(&hadc1, 10) == HAL_OK)
{
    raw = HAL_ADC_GetValue(&hadc1);
}
HAL_ADC_Stop(&hadc1);

voltage = raw * 3.3f / 4095.0f;
printf("raw=%lu, v=%.3fV\r\n", raw, voltage);
HAL_Delay(500);
```

测试时把电位器两端接 3V3 和 GND，中间抽头接 PA1，烧录后拧电位器，串口助手里就能看到 raw 从 0 走到 4095 附近。

![[ADC-电位器接线.svg]]
%%配图：串口打印的 raw / 电压值%%

注意：手表的电池是 3.7V 锂电，满电 4.2V，直接进 ADC 会超量程。板子上是先用两个电阻分压再进引脚的，代码里要把分压比乘回去：

```c
// 100k / 100k 分压，实际电压要乘 2
voltage = raw * 3.3f / 4095.0f * 2.0f;
```

分压电阻别选太大，100k 对 100k 并联后源阻抗 50k，采样时间最好拉到 480 cycles，不然读数会偏小。

### 2.2 多通道 + DMA：一次搬走一组数

单通道轮询够用，但只要开了 Scan 扫多个通道，读 DR 的动作慢一点，前一个通道的值就被后一个覆盖了，所以多通道必须配 DMA。

![[ADC-Scan-DMA.svg]]

CubeMX 改动：

1. Scan Conversion 改成 Enable，Number of Conversion 改成 2。
2. Continuous Conversion 打开，DMA Continuous Requests 打开，让 ADC 自己一轮一轮扫。
3. Rank 1：IN1，84 Cycles；Rank 2：Vrefint（内部基准通道），480 Cycles。
4. DMA 页添加 ADC1 请求：Circular 模式，Half Word / Half Word，Memory 自增。

代码里开一次就不用管了：

```c
#define ADC_CH_NUM 2
volatile uint16_t adc_buf[ADC_CH_NUM];   // [0]=PA1, [1]=Vrefint

HAL_ADCEx_Calibration_Start(&hadc1);
HAL_ADC_Start_DMA(&hadc1, (uint32_t *)adc_buf, ADC_CH_NUM);
```

while(1) 里直接读缓冲区，顺便用 Vrefint 修正 VDDA：

```c
uint16_t vref_raw = adc_buf[1];

// 出厂校准值存在 0x1FFF7A2A，是 3.3V 供电下测的
float vdda = 3.3f * (*VREFINT_CAL_ADDR) / vref_raw;

// 用真实 VDDA 去算，比直接拿 3.3 算准
float vbat = adc_buf[0] * vdda / 4095.0f * 2.0f;

printf("vdda=%.3fV, vbat=%.3fV\r\n", vdda, vbat);
HAL_Delay(500);
```

思路和之前 FreeRTOS 数字万用表那篇「用内部参考源改善测量结果」是一样的：Vrefint 出厂校准过，VDDA 飘了它的读数也按比例飘，反过来就能把真实的 VDDA 解出来。

%%配图：CubeMX 的 Scan + DMA 配置%%
%%配图：串口打印的 vdda 和 vbat，拧电位器时的变化%%

读数上下跳几个 LSB 是正常的（电源纹波、杜邦线干扰都会影响）。要更稳就在软件里做 8 次滑动平均，或者一次采 16 个点排序取中值，比在硬件上堆电容省事。

### 2.3 踩坑记录

- 引脚不能复用：PA1 配成 ADC 后就不能再当普通 GPIO 输出用，否则读数一直是 0 或者满量程。
- 忘了校准：读数整体偏高几十 mV，查半天以为是分压电阻精度问题。
- Vrefint 采样时间给太短：手册要求采样时间不少于 10us，25MHz 下 480 cycles 才 19.2us，选 12 cycles 读出来会明显偏小。
- 在 DMA 中断回调里 printf：和串口那篇说的一样，中断里打印容易卡死或者丢数据，统一放到任务里发。

## 3. 课后作业

1. 用 ADC 采电池分压，当电压低于 3.5V 时串口打印 `low battery`，同时让 LED 慢闪。
2. 把采样时间分别设成 12 / 84 / 480 cycles，各采 100 次，记录最大值和最小值的差，解释为什么源阻抗大的时候差得更多。
3. 把 2.2 的 DMA 采样挪进一个 FreeRTOS 任务，每 100ms 打印一次，思考为什么不在 DMA 回调里直接打印。
4. 选做：用定时器触发 ADC（External Trigger 选 TIMx_TRGO），实现固定 1kHz 采样，再用 VOFA 看波形。
