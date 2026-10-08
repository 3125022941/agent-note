
# 01 写数据到 Flash

> 工程：`F:\stm32\ota\P02_bootloader_hal`  
> 芯片：STM32F103ZET6；HAL：STM32Cube FW_F1 V1.8.7。  
> 源码核对日期：2026-10-08；本课状态：已展开。本文按磁盘中的源码整理，未编译、未上板验证。

## 一、先记住这条主线

**串口收到固件字节 → 确定 APP 写入地址 → 解锁 Flash → 按页擦除 → 按半字写入 → 校验 → 推进偏移 → 加锁 → 准备接收下一包。**

复习时先分清三个不同的大小：

| 概念 | 本工程中的值 | 含义 |
| --- | --- | --- |
| 串口接收缓冲区 | 512 字节 | RAM 中最多暂存多少数据，不是 Flash 页大小 |
| 发送端分包 | 原图建议 256 字节 | 发送工具的约定，当前代码没有保证每次回调都是 256 字节 |
| Flash 页大小 | 2048 字节，即 `0x800` | 这颗芯片按页擦除；不要套用其他 F103 型号的 1 KB 页大小 |
| 半字编程大小 | 2 字节，即 16 bit | 每两个字节拼成一个 `uint16_t` 写入 |

> [!important] 当前工程还没有完成“写入”
> `Int_bootloader.c` 已写出接收初始化、接收回调、检查目标内容和单页擦除逻辑；但没有调用 `HAL_FLASH_Program()`，也没有更新 `flash_write_offset`。此外，当前 `main()` 没有调用 `Int_bootloader_init()`。因此不能把下面的完整学习流程当成当前工程已经能运行的功能。

## 二、地址和分区先算清楚

### 2.1 注释中的分区设想

`Int_bootloader.h` 的注释提出：Bootloader 占 16 KB，APP 占其余 496 KB。按这个设想计算：

```text
Flash 总大小：512 × 1024 = 0x80000 字节
Flash 范围：  0x08000000 ～ 0x0807FFFF

Bootloader：  0x08000000 ～ 0x08003FFF    16 KB = 0x4000
APP：         0x08004000 ～ 0x0807FFFF   496 KB = 0x7C000
APP 末端：    0x08080000                不包含这个地址
```

这里的分区是**软件约定**，不是硬件自动分出来的两个 Bank。不要把注释里的 A 区/B 区和 `FLASH_BANK_1` 混为一谈，也不能据此认定已经有双固件备份。

按此设想，应该有类似下面的地址定义；**这是说明用的定义，当前项目中未找到 `APP_START_ADDR` 的定义**：

```c
#define APP_START_ADDR  0x08004000U
#define APP_END_ADDR    0x08080000U  // 末端地址，不包含
```

`FLASH_PAGE_SIZE` 不属于缺失宏：本项目的 HAL 已针对 `STM32F103xE` 定义为 `0x800U`。

> [!warning] 写入地址和链接地址是两回事
> 把固件写到 `0x08004000`，不会自动让编译器把 APP 按该地址链接。Bootloader 与 APP 都需要各自正确的链接配置。当前生成的 `.sct` 仍允许程序使用从 `0x08000000` 开始的整个 `0x80000` 字节，并未体现 16 KB 的 Bootloader 限制；不能仅凭头文件注释认为分区已经落实。

### 2.2 三个最常用公式

```c
// 本次数据从哪里开始写
write_addr = APP_START_ADDR + flash_write_offset;

// 当前地址属于哪一页：向下对齐到页首
page_addr = write_addr - write_addr % FLASH_PAGE_SIZE;

// 每成功写入一个半字，地址增加两个字节
next_addr = write_addr + 2;
```

例子：`write_addr = 0x08004320`，`FLASH_PAGE_SIZE = 0x800`。

```text
页内偏移 = 0x320
页首地址 = 0x08004320 - 0x320 = 0x08004000
整页范围 = 0x08004000 ～ 0x080047FF
下一页首 = 0x08004800
```

因此，**目标地址不是页首也可以定位它所属的页，但擦除会影响整页，绝不是只擦除当前接收的那几个字节。**

## 三、串口数据怎样进入回调

### 3.1 串口配置

当前 `Core/Src/usart.c` 的配置是：

- USART1：PA9 为 TX，PA10 为 RX。
- 115200 波特率，8 位数据，1 位停止位，无校验，无硬件流控，即常说的 115200、8N1。
- USART1 中断优先级为 5；当前系统时钟使用 HSI 8 MHz，没有开启 PLL。
- `fputc()` 将输出重定向到阻塞式 `HAL_UART_Transmit()`，每次发送一个字符。

### 3.2 首次接收必须主动启动

项目里已有这个函数：

```c
void Int_bootloader_init(void)
{
    __HAL_UART_CLEAR_OREFLAG(&huart1);
    __HAL_UART_CLEAR_IDLEFLAG(&huart1);
    HAL_UARTEx_ReceiveToIdle_IT(
        &huart1, uart_rec_buff, BOOTLOADER_UART_REC_BUFF_LEN);
}
```

逐句理解：

1. 清理 ORE 溢出标志和 IDLE 空闲标志。
2. 告诉 HAL：从现在开始，把 USART1 收到的数据放入 `uart_rec_buff`。
3. 最大接收量为 512 字节，采用**中断接收**，不是 DMA。
4. 该函数发起接收后就返回，不会一直等完整文件。

**当前缺口：**`main()` 只完成 HAL、时钟、GPIO 和 USART 初始化，随后进入空循环；没有调用这个接收初始化函数。仅仅定义回调函数，不会自动启动串口接收。

### 3.3 真正的事件调用链

在补上首次接收调用、且工程可以正常编译的前提下，链路才会是：

```text
main()
 ├─ HAL_Init()
 ├─ SystemClock_Config()
 ├─ MX_GPIO_Init()
 ├─ MX_USART1_UART_Init()
 └─ Int_bootloader_init()               ← 当前 main 中缺少这一步
      └─ HAL_UARTEx_ReceiveToIdle_IT()
           └─ 返回，等待串口中断

串口收到字节，最终出现空闲事件或接收满 512 字节
 └─ USART1_IRQHandler()
      └─ HAL_UART_IRQHandler(&huart1)
           └─ HAL_UARTEx_RxEventCallback(huart, Size)
                ├─ 处理这批数据
                └─ 再次启动 ReceiveToIdle_IT()
```

回调不是 `main()` 直接调用的，而是 HAL 在中断处理中调用的。当前关闭了动态回调注册，项目里的同名实现覆盖 HAL 的弱定义。

### 3.4 `Size` 到底是什么

```c
uart_rec_len = Size;
uart_rec_full_len += uart_rec_len;
```

- 在本工程的 8 位、非 DMA、每次重新启动的接收模式下，`Size` 是这轮实际收到的字节数。
- `Size` 不一定是 256，也不一定是 512。
- 尚未收满就发生 IDLE，会回调；收满 512 字节也会回调，不能理解成“只有空闲才回调”。
- **IDLE 只是串口暂时没数据，不代表整个固件发送结束。**最后一包、文件总长度，需要另外的协议或明确约定。

| 变量 | 当前类型 | 含义与问题 |
| --- | --- | --- |
| `uart_rec_buff` | `uint8_t[512]` | 保存这一轮收到的原始字节 |
| `uart_rec_len` | `uint16_t` | 本次长度，容纳 512 字节足够 |
| `uart_rec_full_len` | `uint16_t` | 累计接收量；达到 65536 字节会回绕，不适合统计整个 APP |
| `flash_write_offset` | `uint32_t` | 相对 APP 起始地址的写入偏移；当前仅初始化为 0，没有推进 |

**累计收到多少字节，不等于已经成功写入多少字节。**当前累计量在擦写之前就增加，即便后续失败，它也不会自动回退。

## 四、沿着现有代码理解擦除流程

### 4.1 解锁和加锁

```c
HAL_FLASH_Unlock();
// 在这里执行擦除、编程
HAL_FLASH_Lock();
```

解锁允许进行 Flash 擦写；加锁用于防止后续误操作。**加锁不会禁止 CPU 正常读取 Flash，也不会把数据清空。**

记忆顺序：**先解锁 → 再擦写 → 最后加锁。**即使中途失败，也应考虑加锁收尾；当前代码尚未检查这些函数的返回状态。

### 4.2 为什么检查 `0xFF`

擦除后的字节为 `0xFF`，按半字读取就是 `0xFFFF`。本芯片常规编程应面向已擦除的半字，不能把它当 RAM 任意覆盖。硬件以 16 位半字编程，而擦除粒度是整页。[ST PM0075，2.3.3 与 2.3.4 节](https://www.st.com.cn/resource/en/programming_manual/pm0075-stm32f10xxx-flash-memory-microcontrollers-stmicroelectronics.pdf)

工程中的核心检查如下，省略了不影响理解的排版：

```c
uint8_t is_erase = 0;
uint32_t page_addr = 0;

for (uint16_t i = 0; i < uart_rec_len; i++)
{
    uint32_t addr = APP_START_ADDR + i + flash_write_offset;
    uint8_t data = *(volatile uint8_t *)addr;

    if (data != 0xFF)
    {
        is_erase = 1;
        page_addr = addr - addr % FLASH_PAGE_SIZE;
        break;
    }
}
```

`*(volatile uint8_t *)addr` 分三层看：

1. `addr` 是一个整数地址。
2. `(volatile uint8_t *)addr` 把地址视为指向字节的指针，要求编译器实际进行该内存访问。
3. 最外层 `*` 取出这个地址中的一个字节。

这段代码读的是 **Flash 里原来的内容**，不是比较接收缓冲区中的新数据。

- 扫描范围内全是 `0xFF`：本次不擦除。
- 找到第一个非 `0xFF` 字节：记录其所在页并退出扫描，随后仅擦除这一页。

> [!warning] “目标片段全是 FF”不等于“整页已处理完”
> 这里扫描的只是本次准备覆盖的片段，不是整页，也不是“本次升级是否已经擦过该页”的可靠记录。

### 4.3 单页擦除的参数

当前代码设置的含义如下：

```c
FLASH_EraseInitTypeDef erase_init;
erase_init.TypeErase   = FLASH_TYPEERASE_PAGES;
erase_init.Banks       = FLASH_BANK_1;
erase_init.PageAddress = page_addr;
erase_init.NbPages     = 1;

uint32_t page_error = 0;
HAL_FLASHEx_Erase(&erase_init, &page_error);
```

| 参数 | 含义 |
| --- | --- |
| `FLASH_TYPEERASE_PAGES` | 按页擦除，不是整片擦除 |
| `PageAddress` | 从哪一页的起始地址开始擦 |
| `NbPages = 1` | 只擦一页，即本型号的 2 KB |
| `Banks` | 当前代码填 Bank 1；该型号 HAL 的页擦除路径主要由地址决定，不是选择软件 APP 分区 |
| `page_error` | 输出参数，用于报告出错页地址，不是“错误个数” |

必须先看 `HAL_FLASHEx_Erase()` 的返回值是不是 `HAL_OK`。在 HAL 正常进入逐页擦除流程后，无页错误时会将 `page_error` 设为 `0xFFFFFFFF`；不能只凭它的初值判断成功。

### 4.4 现有擦除判断有什么边界

**问题一：一包可能跨页，但当前最多擦一页。**

例如从 `0x08004780` 开始接收 256 字节，最后一个目标地址是 `0x0800487F`。这同时覆盖页首为 `0x08004000` 和 `0x08004800` 的两页。当前找到第一个非 `0xFF` 就 `break`，不能保证第二页也已擦除。

**问题二：扫描片段可能漏掉“本页后面仍有旧数据”的情况。**

假设旧页前 256 字节恰好全是 `0xFF`，后 256 字节有旧内容：

1. 第一包检查前 256 字节，认为不必擦除。
2. 如果随后补上编程，就会把新数据写入这段区域。
3. 第二包检查后 256 字节，发现旧内容，于是擦除整页。
4. 第一包刚写好的新数据也被擦掉。

**问题三：重发旧包不能简单当作新数据继续处理。**重复包如果写回原地址，可能触发整页重擦；如果继续写到下一个地址，又会使镜像多出重复内容。需要包号、偏移和确认规则，当前尚未实现。

更明确的后续设计是：在一次升级开始时，按固件总长度预擦除目标 APP 页；或者按“本次升级是否已擦过这一页”管理页状态。无论哪种方式，都必须限制在 APP 范围内，不能擦掉 Bootloader。

## 五、怎样把收到的字节真正写进去

> [!note] 本节是补全原理，不是已有实现
> 当前回调在擦除之后直接加锁，然后清空接收缓冲区。下面用于说明缺少的编程步骤，不是已经编译验证的完整升级代码。

### 5.1 HAL 的 16、32、64 位分别是什么意思

| HAL 类型 | 一次 API 调用的数据量 | 本项目 HAL 内部实现 |
| --- | --- | --- |
| `FLASH_TYPEPROGRAM_HALFWORD` | 16 bit，2 字节 | 编程 1 个半字 |
| `FLASH_TYPEPROGRAM_WORD` | 32 bit，4 字节 | 连续编程 2 个半字 |
| `FLASH_TYPEPROGRAM_DOUBLEWORD` | 64 bit，8 字节 | 连续编程 4 个半字 |

因此，原图里的“支持 16/32/64 位写入”更准确地说是 **HAL 提供这三种调用形式，底层仍按半字操作**。32/64 位调用不意味着整个数据块具备掉电原子性。

### 5.2 两个字节怎样拼成半字

```c
uint16_t halfword = (uint16_t)uart_rec_buff[i]
                  | ((uint16_t)uart_rec_buff[i + 1] << 8);
```

假设接收到：

```text
缓冲区：12 34 56 78
```

小端布局要求低地址保存低 8 位，所以应该拼成：

```text
第一个半字 = 0x3412 → 低地址存 12，高地址存 34
第二个半字 = 0x7856 → 低地址存 56，高地址存 78

地址         字节
0x08004000   12
0x08004001   34
0x08004002   56
0x08004003   78
```

记忆法：**先收到的字节放低 8 位，后收到的字节左移 8 位。**

### 5.3 编程的最小片段

在 Flash 已解锁、目标半字已擦除、地址按 2 字节对齐、`i + 1` 未越界且地址属于 APP 区的前提下：

```c
uint32_t addr = APP_START_ADDR + flash_write_offset + i;
uint16_t halfword = (uint16_t)uart_rec_buff[i]
                  | ((uint16_t)uart_rec_buff[i + 1] << 8);

HAL_StatusTypeDef status = HAL_FLASH_Program(
    FLASH_TYPEPROGRAM_HALFWORD, addr, halfword);
```

每次处理两个字节，循环中的 `i` 应增加 2，而不是 1。

写入后还应读回同一地址比较：

```c
uint16_t actual = *(volatile uint16_t *)addr;
// status == HAL_OK 且 actual == halfword，才算这一半字通过检查
```

对于完整成功写入的偶数字节包，才可以按本包长度推进整体偏移：

```c
flash_write_offset += uart_rec_len;
```

如果中途失败，前面某些半字可能已经写入，不能盲目从包首再次编程，更不能把整包当成功并推进偏移。失败地址、已完成长度、恢复方式，需要另行设计。

### 5.4 奇数字节怎么办

假设本次只收到 `12 34 56`：前两个字节能组成半字，最后的 `56` 缺少搭档。

- **后面还有数据：**暂存 `56`，等下一批第一个字节到来后拼成半字。
- **确认整个文件已经结束：**才可以按约定补 `0xFF`，写入 `0xFF56`；同时检查补齐后的写入范围仍合法。
- 文件有效长度仍是 3 字节，物理占用为 4 字节，二者不要混淆。

不能每次看到奇数 `Size` 就补 `0xFF`，否则分包边界会把额外字节插进固件中。**因为 IDLE 不代表文件结束，奇数尾字节处理也依赖明确的结束协议。**

## 六、为什么大文件容易丢字节

当前回调顺序是：处理长度 → 解锁 → 扫描 Flash → 可能擦除 → 加锁 → 清空缓冲区 → 清标志 → 重新启动接收。

这意味着回调处理期间还没有准备好下一轮接收。若发送端继续连续发送，就可能来不及收取数据。

还要注意：

- 回调运行在 USART 中断上下文中；大量扫描、擦除和打印都会延长处理时间。
- 本项目的 `printf` 最终走阻塞发送，因此不要在接收回调中大量打印。
- Flash 擦写期间，对 Flash 的读取可能停顿；程序取指也会受影响。不能认为“换个函数执行擦写”就一定消除了接收风险。[ST PM0075，第 2 节](https://www.st.com.cn/resource/en/programming_manual/pm0075-stm32f10xxx-flash-memory-microcontrollers-stmicroelectronics.pdf)
- 清除 ORE 只能清理状态，**不能把已经丢失的字节恢复回来**。

按当前 8N1 配置计算，115200 波特率发送一个字节约需 `10 / 115200 ≈ 86.8 μs`，连续发送 256 字节约需 22.2 ms。这只是传输时间，**不是擦写完成所需的安全等待时间**。

原图建议“分 256 字节发送、包间延时”，适合用于理解教学实验；但固定延时不是可靠协议。更明确的方式是发送端等待设备处理完成的 ACK，再发下一包，并加入长度、包号、校验与超时重传。它们目前都未实现。

> [!tip] 不要把波特率注释当成结论
> 源码注释提到了 115200/9600，但当前实际配置是 115200。提高波特率并不会天然提升可靠性，反而缩短接收处理的时间余量；实际是否丢包需要测试。

## 七、用一组数据把完整过程串起来

下面是**补全写入逻辑后的理想示例**，不是当前工程的实测结果。假设 APP 起始为 `0x08004000`，发送端每次确实提供 256 字节，按顺序发送且没有重传。

| 包序号 | 包开始时偏移 | 写入地址范围 | 页处理 |
| --- | --- | --- | --- |
| 第 1 包 | `0x000` | `0x08004000～0x080040FF` | 在写任何新数据前，准备好第一页 |
| 第 2 包 | `0x100` | `0x08004100～0x080041FF` | 继续写同一页，不能重擦 |
| 第 8 包 | `0x700` | `0x08004700～0x080047FF` | 完成第一页 |
| 第 9 包 | `0x800` | `0x08004800～0x080048FF` | 开始第二页，先准备好该页 |

一页 `2048 / 256 = 8` 包；一包 `256 / 2 = 128` 个半字。

以第 1 包为例：

1. 收到 256 字节，保存本次长度。
2. 检查长度、写入范围和页状态。
3. 解锁，按既定页管理规则擦除需要准备的页。
4. 每两字节拼成一个半字，调用编程 API，并检查返回值、读回结果。
5. 全包成功后，偏移从 `0x000` 推进到 `0x100`。
6. 加锁，准备下一轮接收；若有协议，再通知发送端可以发下一包。

注意，**8 包一页只在每包实际正好 256 字节且顺序连续时成立**。当前 `Size` 没有这种保证，所以通用逻辑应按地址和实际长度算边界，不能只按包数擦页。

## 八、当前源码缺口和复习易错点

| 当前事实或边界 | 对理解的影响 |
| --- | --- |
| `Int_bootloader.h` 包含 `"stdilib.h"` | 疑似将标准头文件 `stdlib.h` 拼错；当前工程文件中未找到该头文件，可能阻碍编译 |
| 未找到 `APP_START_ADDR` 定义 | 写入区起点还没有在当前源码中落实 |
| `main()` 未调用 `Int_bootloader_init()` | 接收流程没有从入口启动 |
| 没有 `HAL_FLASH_Program()` 调用 | 擦除不等于把接收到的数据写进去 |
| `flash_write_offset` 从未增加 | 目标地址始终以 APP 起点为基准，无法连续保存固件 |
| 累计接收量使用 `uint16_t` | 大文件计数会回绕；与单包长度需要的位宽不同 |
| 只擦第一个非 FF 字节所在的页 | 跨页、局部空白、重传场景不完整 |
| 擦写和接收启动的返回值均未处理 | 无法可靠区分成功、忙、失败或超时 |
| 未做 APP 地址范围检查 | 非法偏移可能碰到 Bootloader 或超出 Flash；不能依赖 HAL 自动保护软件分区 |
| 没有完成标志、镜像校验、跳转或掉电恢复 | 这只是 OTA 的接收/存储基础步骤，不是完整 OTA 系统 |

本次只整理笔记，没有修改工程。已有 `.axf`、`.hex` 或历史编译产物，也不能证明当前磁盘上的源文件能够直接编译运行。

## 九、源码索引

复习正文即可；下面只用于以后需要核对时快速定位，路径均相对工程根目录。

| 文件 | 重点符号或配置 | 作用 |
| --- | --- | --- |
| `MDK-ARM/interface/Int_bootloader.h` | `BOOTLOADER_UART_REC_BUFF_LEN` | 512 字节缓冲区、分区设想、函数声明 |
| `MDK-ARM/interface/Int_bootloader.c` | `Int_bootloader_init()`、`HAL_UARTEx_RxEventCallback()` | 接收、长度统计、扫描和擦页主逻辑 |
| `Core/Src/main.c` | `main()`、`SystemClock_Config()` | 检查调用入口和 8 MHz HSI 时钟 |
| `Core/Src/usart.c` | `MX_USART1_UART_Init()`、`fputc()` | 串口参数、引脚、中断及阻塞打印 |
| `Core/Src/stm32f1xx_it.c` | `USART1_IRQHandler()` | USART 中断转交给 HAL |
| `Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_uart.c` | `HAL_UARTEx_ReceiveToIdle_IT()`、`HAL_UART_IRQHandler()`、`UART_Receive_IT()` | 接收启动、IDLE 与接收满事件如何回调 |
| `Drivers/STM32F1xx_HAL_Driver/Inc/stm32f1xx_hal_flash_ex.h` | `FLASH_PAGE_SIZE` | 本型号页大小 `0x800` |
| `Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_flash_ex.c` | `HAL_FLASHEx_Erase()` | 页擦除和错误页输出 |
| `Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_flash.c` | `HAL_FLASH_Program()` | 16/32/64 位 API 最终拆成半字编程 |
| `MDK-ARM/P02_bootloader_hal.uvprojx` | 文件列表、`STM32F103xE` | 确认实际加入的源码与目标型号 |
| `MDK-ARM/P02_bootloader_hal/P02_bootloader_hal.sct` | `LR_IROM1`、`ER_IROM1` | 当前生成文件的 Flash 链接范围 |

## 十、保留的原始图

两张图用于回忆课程思路；其中“16/32/64 位”“每次 256 字节”“判断 FF 即可避免重擦”等简化说法，应结合上面的适用条件理解。

![[Pasted image 20261008110012.png]]

![[Pasted image 20261008143710.png]]

## 十一、一分钟复述

**512 是接收缓冲区大小，256 是图中的发送分包约定，2048 是本芯片的擦除页大小，2 是半字编程的字节数。**接收只是把数据放进 RAM；保存到 Flash 还要处理目标地址、页状态、编程、校验和成功后的偏移推进。IDLE 不代表文件结束，清溢出也不能恢复丢失的数据。

合上工程后，试着自己讲清楚这一个问题：

> 从收到 `12 34 56 78` 开始，怎样把它放进 `0x08004000` 起始的 Flash？需要检查什么、擦多大范围、拼出哪两个半字、什么时候推进偏移？如果下一包跨页或只收到 3 字节，又该在哪一步处理？







































