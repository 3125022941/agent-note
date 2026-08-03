## 一、本章诉求

发布脚手架工程 Jar 包到阿里云 Maven 私有制品库。  
   
在公司里，这块的目的在于，我们设计一款通用的脚手架，让公司里的伙伴都可以使用。那么公司里会把这样的脚手架jar，推送到公司内的私服仓库，之后公司内的用户配置了私服 Maven 地址，就可以使用了。  
   
注意，可以检索下 Maven 私服搭建，面试也可能会问，企业里应该怎么做。

## 二、流程设计

如图，把 jar 发布到 maven 私服仓库；

![ai-agent-scaffold-3-2-01.png](https://article-images.zsxq.com/FjGHA_lQM3eUZlGjnk2U18cknf6W)  

- 在整个大流程中，我们要上传jar到maven私服仓库，这部分阿里云有提供，可以申请使用。另外，可以尝试检索下 Maven 私服搭建和使用。
    

- 这一部分会使用到 IntelliJ IDEA Maven Deploy + Maven Settings.xml 配置阿里云私服。
    

## 三、私服申请

地址：[https://packages.aliyun.com/](https://packages.aliyun.com/)

### 1. 申请配置

![ai-agent-scaffold-3-2-02.png](https://article-images.zsxq.com/Fu2I-t3fR0g_sopuf83qPjYPeso2)  

- 你可以在 `生产库-release` 里，下载 settings.xml 配置文件，之后放到你的 maven 中使用。
    

### 2. 文件说明

![ai-agent-scaffold-3-2-03.png](https://article-images.zsxq.com/FgOU50jG93v5NMqwlzoRRlN484Hv)  

- 你下载的这份文件会配置好上传信息，只要放到 maven 里替换原本的 settings.xml 即可使用。
    

- 另外，也可以通过推送命令；`mvn clean install org.apache.maven.plugins:maven-deploy-plugin:2.8:deploy -DskipTests` 进行推送。
    

## 四、文件配置（maven）

### 1. IntelliJ IDEA Maven

![ai-agent-scaffold-3-2-04.png](https://article-images.zsxq.com/Fpsqf8Y1iWtRDArdQlJn6E4GoOFH)  

- 首先，在 IntelliJ IDEA 找到你的 maven settings.xml 文件地址。
    

- 之后，对于 Windows、Mac 都有可能是在隐藏文件夹下，可以开启查看隐藏文件。
    

### 2. Maven 文件替换

![ai-agent-scaffold-3-2-05.png](https://article-images.zsxq.com/FlXB4E75VuliPdT9wslC6NB3sTcO)  

- 在你的 IntelliJ IDEA 指定的配置路径下，找到 settings.xml 进行替换。
    

## 五、发布Jar

### 1. Maven Deploy

![ai-agent-scaffold-3-2-06.png](https://article-images.zsxq.com/Fr1IoBSo8V735vjkhhn7ec7DBxVH)  

- 首先，要用 IntelliJ IDEA 单独打开下 Maven 脚手架工程（生成出来的这个工程）。
    

- 之后，注意删掉 resources 下的 `.idea`，工程最下面的 pom.xml 修改版本为 1.0，如果已经发布过，可以修改1.1
    

- 最后，点击 deploy 进行发布，发布需要一小会。
    

### 2. 检查发布

![ai-agent-scaffold-3-2-07.png](https://article-images.zsxq.com/FrRnV6M3hFhA4H1U_VsN5HNb9szL)  

- 你需要进入到自己的生产库的包列表查看发布结果，地址；[https://packages.aliyun.com/](https://packages.aliyun.com/)