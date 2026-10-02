
![[Pasted image 20261002161914.png]]

![[Pasted image 20261001175420.png]]

![[Pasted image 20261001185813.png]]

![[Pasted image 20261001191156.png]]

![[Pasted image 20261002131254.png]]
```c
//#1.配置时基单元
	//1.1开启定时器1的时钟
	RCC_APB2PeriphClockCmd(RCC_APB2Periph_TIM1,ENABLE);
	//1.2
	TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStruct={0};
	TIM_TimeBaseInitStruct.TIM_CounterMode=TIM_CounterMode_Up;
	TIM_TimeBaseInitStruct.TIM_Period=65535;
	TIM_TimeBaseInitStruct.TIM_RepetitionCounter=0;
	TIM_TimeBaseInit(TIM1,&TIM_TimeBaseInitStruct);
	//1.3 开启ARR的预加载
	TIM_ARRPreloadConfig(TIM1,ENABLE);
	//1.4 闭合时基单元的总开关
	TIM_Cmd(TIM1,ENABLE);
```
![[Pasted image 20261002131330.png]]

![[Pasted image 20261002131455.png]]

![[Pasted image 20261002160524.png]]

![[Pasted image 20261002160614.png]]







