## 0. PWM生成原理

这里仅做简单的示意，CNT他可以是直角三角形也可以是等腰三角形的，即可以up或者down或者up+down计数。

以PWM2低电平有效模式+向上计数模式为例，CNT为直角梯形，当 CNT < CCR 时，输出低电平；而当 CNT > CCR 时输出高电平。
![[Pasted image 20261124145844.png]]

## 1. 示例一: PWM_base例程

### 1.1 CubeMX初始化设置

cubemx的设置如下，这里设置了TIM2 PWM CH3输出, 对应了引脚PA2, 然后解释一下CubeMX的设置参数：
![[Pasted image 20261124145937.png]]

1. 分频和计数, 上一讲说过了;
    
2. mode1和mode2, 分别是不同的比较模式
    
    ![](https://no-chicken.com/images/FryPi/2.7/pwm_mode.png)
    
3. pulse为载波值，即上图PWM原理中的红色的比较线的值，可以动态的调整它来调节占空比.
    
4. CH Polarity指的是通道输出的极性，它决定了PWM波形的有效电平。例如，当CH Polarity设置为High（高电平）时，PWM信号在计数器达到比较值之前会输出高电平。
    

### 1.2. 代码测试
设置完后生成代码，然后打开TIM，参考仓库中示例的程序，然后烧录后测试，我们拿到逻辑分析仪进行分析。

![](https://no-chicken.com/images/FryPi/2.7/logic.png)

pulse设置为300时, 波形如下图
```c
sConfigOC.Pulse = 300;
```
![[Pasted image 20261124150111.png]]
pulse设置为800时, 波形如下图
```c
sConfigOC.Pulse = 800;
```
![[Pasted image 20261124150135.png]]
## 2. 示例二: PWM互补输出带死区例程

PWM的死区是指在PWM信号的上下半桥开关之间插入的延迟时间，以避免功率元件在开关过程中同时导通，从而防止设备损坏。这里多用于数字电源中的MOS管桥臂的GS端的信号给定，上下管需要互补且带死区防止直通。

![](https://no-chicken.com/images/FryPi/2.7/full_bridge.png)

![](https://no-chicken.com/images/FryPi/2.7/dead_time.png)

可以拿到仓库的例程自行摸索，因为深入的东西需要自行摸索了，这里我只带一下大致的。最终生成的波形如下图所示。

![](https://no-chicken.com/images/FryPi/2.7/22.jpg)






























