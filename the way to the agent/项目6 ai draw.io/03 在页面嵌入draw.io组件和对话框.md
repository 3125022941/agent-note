## 一、本章诉求

在 React 前端工程中，嵌入 draw.io 组件。以及在整个页面的右侧放入一个对话框，用于后续与服务端的 ai 接口进行对话。

这部分的实现，会使用到 ai ide 工具来处理，你常用的任何一款工具都可以。

## 二、流程设计

如图，前端页面交互的流程设计；

![ai-agent-scaffold-4-2-01.png](https://article-images.zsxq.com/FhNyk4oev3fSkJDUsMrlN5esUpUg)  

- 这是一个简单的交互，引入 react-drawio 到初始页面，并在右侧设置一个对话框。
    

## 三、功能实现

![ai-agent-scaffold-4-2-02.png](https://article-images.zsxq.com/FoyOxKOppmX1zfzqehWuHK0-Fxjl)  

- 这部分可以参考视频的操作，以及使用下面的提示词来完成功能开发。
    

- 每个人的AI操作，可能会有一些差异，不过这个不是坏事。
    

### 1. 引入 draw.io

**prompt提示词**

> react-drawio.md 参考文档说明，在当前工程中添加 react-drawio 引入使用。

### 2. 添加对话框

**prompt提示词**

> 开发如下功能；
> 
> - 1.
>     
>     在页面的右侧，增加一个对话页面，可以点击收起和展开。
>     
> 
> - 2.
>     
>     对话页，分为用户发送信息和系统agent智能体回复的信息。
>     
> 
> - 3.
>     
>     对话页，下面，是输入框和发送按钮。
>     

### 3. 配色优化

**prompt提示词**

> 功能有了，但希望在优化下效果。更优雅，美观，使用方便，配色一致。

## 四、效果演示

![ai-agent-scaffold-4-2-03.png](https://article-images.zsxq.com/FrCdq_EXb-vbi9JW7TOL1WToqeLM)  

- 启动前端工程，访问地址； [https://localhost:3001](https://localhost:3001/)