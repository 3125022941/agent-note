## 一、本章诉求

在云服务器（2c4g）部署 ai-draw-io 前后端项目，后端提供智能体能力，前端提供绘图操作。本次构建的镜像，小傅哥提供了动态更换前端访问服务的IP配置，在不进行构建镜像时，也可以直接使用。

> 注意，ai-draw-io 绘图操作，模型配置的越好，效果也越好。gpt-5.1 比 gpt-4.1 绘制的效果更好。

## 二、部署过程

如图，部署过程步骤流程；

![ai-agent-scaffold-4-5-01.png](https://article-images.zsxq.com/Fi4BWZToehRra6yZ9uo1T18IMkHO)  

- 首先，你需要一台2c4g云服务器（安装 Ubuntu 24），推荐购买 [https://618.gaga.plus](https://618.gaga.plus/) - 腾讯云暂时有买1年送3个月，可以配和 [https://bugstack.cn/md/road-map/ssl-httpsok.html](https://bugstack.cn/md/road-map/ssl-httpsok.html) 申请免费 ssl（自动续期）适合后续有域名的时候使用。
    

- 之后，在你购买了一台云服务器后，你可以使用小傅哥提供的一键安装脚本，把云服务器部署好 Docker 环境 + Portainer 管理面板。安装脚本：[https://gitcode.com/Yao__Shun__Yu/xfg-dev-tech-docker-install](https://gitcode.com/Yao__Shun__Yu/xfg-dev-tech-docker-install)
    

- 然后，这里还有项目的部署教程，这里是小傅哥录制好的视频，教你如何部署项目。教程：[https://t.zsxq.com/iDuCt](https://t.zsxq.com/iDuCt) - `你可以做为补充学习，本课程也会带着你部署项目。`
    

- 另外，这里还有一个本地对项目构建好镜像后推送到阿里云docker镜像库，方便大家上传和拉取。其实也可以推送到官网 docker hub，但会需要代理。教程（阿里云docker镜像使用）：[https://t.zsxq.com/XdoWr](https://t.zsxq.com/XdoWr) 阿里云镜像库地址：[https://cr.console.aliyun.com/cn-hangzhou/instance/credentials](https://cr.console.aliyun.com/cn-hangzhou/instance/credentials)
    

- 注意，提前在云服务器安全组开放端口；`9000-docker 管理面板`、`8091-后端接口`、`3000-前端页面`
    

> 综上，所有的云服务器操作，在星球「码农会锁」都提供好了学习教程，可以参考总地址：[https://t.zsxq.com/19osWS4qj](https://t.zsxq.com/19osWS4qj)

## 三、自己部署

### 1. 前置准备

- [https://618.gaga.plus](https://618.gaga.plus/) - 推荐购买2c4g云服务器，Ubuntu 24 买1年送3个月。注意，腾讯云一般账号不是默认 root，而是 ubuntu。
    

- [SSH 客户端，连接云服务器使用](https://bugstack.cn/md/road-map/tool.html) - 推荐使用 [termius](https://termius.com/) 免费版即可。SSH 连接云服务器教程：[https://t.zsxq.com/kGVgm](https://t.zsxq.com/kGVgm)
    

- 云服务器 Docker 环境安装，推荐使用一键安装脚本。地址：[https://gitcode.com/Yao__Shun__Yu/xfg-dev-tech-docker-install](https://gitcode.com/Yao__Shun__Yu/xfg-dev-tech-docker-install)
    

- 阿里云 Docker 镜像仓库，用于把本地镜像推送到镜像库，方便在云服务器拉取使用。教程(可以提前申请好账号，下面要使用)：[https://t.zsxq.com/XdoWr](https://t.zsxq.com/XdoWr) 当然你也可以在云服务器构建项目，可以参考教程：[https://bugstack.cn/md/road-map/docker-deploy-project.html](https://bugstack.cn/md/road-map/docker-deploy-project.html)
    

### 2. 直接部署

通过 sftp 上传 docker-compose-app.yml 文件到云服务器上，通过命令 `docker-compose -f docker-compose-app.yml up -d` 即可

云服务器项目部署脚本（可以直接部署使用）；

![ai-agent-scaffold-4-5-02.png](https://article-images.zsxq.com/FmprXNEupAinMK0-jTZ3II4FxZIe)  

![ai-agent-scaffold-4-5-03.png](https://article-images.zsxq.com/FmhHbl9sWvjH3CWDUwGfPrnpgG-f)  

- 首先，要修改下 docker-compose-app.yml 配置信息，主要是 LLM 大模型（base_url、api_key、model），以及百度搜索sse的配置，申请 key [https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list](https://console.bce.baidu.com/iam/?_=1753597622044#/iam/apikey/list)。此外还包括前端镜像的 IP 配置为你的云服务器IP，端口 8091 也要在云服务器安装组开放。
    

- 之后，通过 sftp 工具，把 docker-compose-app.yml 上传到云服务器上（确保已经完成基础环境配置），执行命令 `docker-compose -f docker-compose-app.yml up -d` 执行项目部署操作。
    

- 最后，部署完成后可以查看运行日志，检查项目启动是否有报错，如果有报错也可以调整下（一般可能是配置错误）。
    

### 3. 构建镜像

#### 3.1 后端镜像

![ai-agent-scaffold-4-5-04.png](https://article-images.zsxq.com/FvxueHK-AqwlkM6aTRUSxcdGSgGN)  

- 参考如图步骤说明，进行镜像构建。这个操作过程，需要本地有安装 docker，如果本地没有安装 docker，可以把本地的 jar 放到云服务器上执行 `sudo ./build.sh` 进行构建。
    

- 可以参考教程：[https://bugstack.cn/md/road-map/docker-deploy-project.html](https://bugstack.cn/md/road-map/docker-deploy-project.html)
    

#### 3.2 前端镜像

![ai-agent-scaffold-4-5-05.png](https://article-images.zsxq.com/Fni58HI5TF1JfA6-GNelidsHY5Vk)  

- 参考如图步骤说明，进行镜像构建。这个操作过程，需要本地有安装 docker，如果本地没有安装 docker，可以把本地的 jar 放到云服务器上执行 `sudo ./build.sh` 进行构建。- `前后端是一样的操作。`
    

- 可以参考教程：[https://bugstack.cn/md/road-map/docker-deploy-project.html](https://bugstack.cn/md/road-map/docker-deploy-project.html)
    

> 这部分操作，课程视频有演示，小白伙伴可以参考视频。如果是更小白的伙伴，对 docker 不是太理解，可以看下 [《手把手云服务器操作视频课》—— 让小伙伴更加轻松的使用云服务器。](https://t.zsxq.com/19osWS4qj)

## 四、运行效果

### 1. 执行部署

![ai-agent-scaffold-4-5-06.png](https://article-images.zsxq.com/FkuzrHpBOSS3y69zGv3O41Rk3zv-)  

- 部署脚本：`sudo docker-compose -f docker-compose-app.yml up -d`
    

### 2. 访问验证

![ai-agent-scaffold-4-5-07.png](https://article-images.zsxq.com/FibkecwA1a1QM8-jh-6qg97yp1Ue)  

- 访问地址：`云服务器公网IP:3000` 如果你有域名，可以 80:3000 之后云服务器IP配置到域名里，就可以通过域名访问了。另外更专业的方式是使用 Nginx 访问。可参考教程：[https://bugstack.cn/md/road-map/nginx.html](https://bugstack.cn/md/road-map/nginx.html)