## 一、本章诉求

对 ai-agent-scaffold 脚手架工程配置 maven-archetype-plugin，生成工程脚手架。以及通过命令使用脚手架（jar）创建出新的工程。

脚手架的目的就在于此，我们使用一套通用的代码，按照不同的工程使用新的工程名、包名、版本，来构建一套具有相同基础能力的新的项目。  
   
简单来说，maven-archetype-plugin 是 Maven 世界里的“项目模板生成器”。

如果把开发一个项目比作盖房子，这个插件的作用就是为你提供一套图纸和预制框架。你不需要每次都从零开始挖地基、垒砖头，只需要选好模板，它就会自动帮你把标准的目录结构和基础配置（pom.xml）搭建好。
## 二、流程设计

如图，从工程使用 maven 构建脚手架到使用的过程；

![ai-agent-scaffold-3-1-01.png](https://article-images.zsxq.com/FgYoRIBGEkmHVN-R6t8NQ1LMELil)  

- 左侧，对现有工程使用 maven-archetype-plugin 插件，构建工程脚手架。将当前的工程打包成一个可复用的 Archetype 模板。
    

- 中间，打包好的脚手架，可以在本地直接使用，也可以发布jar到私服，让大家都可以使用。私服部分，后续在做处理。
    

- 右侧，使用方可以基于命令，或者 IntelliJ IDEA 配置 Maven 脚手架的方式，创建和启动工程。这一节，我们先通过命令的方式使用。
## 三、功能实现

### 1. 工程结构

![ai-agent-scaffold-3-1-02.png](https://article-images.zsxq.com/FvxQvUf1rH2VHh1Wbp6bYyq6sy6s)  

- 首先，在 ai-agent-scaffold-lite 下，pom.xml 文件中 build 下，添加 `maven-archetype-plugin` 插件配置。以及设定一个输出路径和脚手架工程名称（不配置则会默认的创建到工程的 target 下的默认名称）。
    

- 之后，在右侧 Maven 的 Plugins 下，就可以看到 `archetype:create-from-project` 点击后，可以创建出一个工程的脚手架。注意，直接创建的这个脚手架还需要做一些修改，否则不能使用。
    

- 最后，就是使用这个脚手架。我把使用的脚本放到了 create-project.sh 你可以复制里面的脚本执行，如果 Windows 要到 powershell 里执行。
    

### 2. 生成框架

![ai-agent-scaffold-3-1-03.png](https://article-images.zsxq.com/FhAeElXtIELG5PcPuZFRqdAUBaIC)  

- 当你使用 `maven-archetype-plugin` 通过 `archetype:create-from-project` 执行后，是可以创建工程脚手架的。这个脚手架是保留你的功能，之后把一些文件夹设置了可以动态填充。
    

- 在 -app 的 pom.xml 文件中，mainClass 在我们创建完成后，是没有这个占位符 `{groupId}` 的，需要自己修改下。否则创建的项目，不能直接运行还要自己修改。
    

- 注意，当你打开 ai-agent-scaffold-lite-archetype 工程后，你是可以通过 IntelliJ IDEA 的 maven 执行 install 的。也就是把工程打包出一个 jar 来。脚手架就是使用的这个 jar 来生成新的项目的。
    

### 3. 使用框架

#### 3.1 命令使用

```
mvn archetype:generate -X -DarchetypeCatalog=local
```

![ai-agent-scaffold-3-1-04.png](https://article-images.zsxq.com/FlTeJ6MF-EhV9ZqrUbYKnDW-BR1z)  

执行脚本后（脚本在什么文件夹，项目就会在什么文件夹），这里会让你选择这里存在的脚手架。这里我选择2，是本次新增加的脚手架。你可以选择你的。

![ai-agent-scaffold-3-1-05.png](https://article-images.zsxq.com/FiKuV4PNmBLXmww5QcltrO5qUog2)  

之后，如图，要输入你的信息。如 groupId = `com.liergou.ai`、artifactId = `ai-book` 这个过程，就类似于你使用 IntelliJ IDEA 创建项目的过程。

![ai-agent-scaffold-3-1-06.png](https://article-images.zsxq.com/Fr1KWsG8ZF2zGkkFwXhMnuxEyaHS)  

执行完成后，你就可以获得到一个对应的项目，现在可以使用 IntelliJ IDEA 打开这个项目。如果没有被加载成 Maven 工程，可以删掉 .idea 在重新用 IntelliJ IDEA 打开即可。

![ai-agent-scaffold-3-1-07.png](https://article-images.zsxq.com/FgmxdtYyGJk0_5JbeeHjlLEJFiEZ)  

最后就可以启动运行项目了。

#### 3.2 配置使用

##### 3.2.1 添加框架

![ai-agent-scaffold-3-1-08.png](https://article-images.zsxq.com/FqWQmdBhCA6DmHu4Z-k4luPScfZM)  

```xml
<archetype>
  <groupId>cn.bugstack.ai</groupId>
  <artifactId>ai-agent-scaffold-lite-archetype</artifactId>
  <version>1.0</version>
</archetype>  
```

在 IntelliJ IDEA 配置脚手架。不过这个是一次性的，配置后没有保存。

##### 3.2.2 使用框架

![ai-agent-scaffold-3-1-09.png](https://article-images.zsxq.com/FkX1bzARTqo-lNBKM45B0bzk_LxE)  

- 添加创建项目的信息。
    

##### 3.2.3 创建项目

![ai-agent-scaffold-3-1-10.png](https://article-images.zsxq.com/FgHSgmWOFzfjIayIwJpaWz38HH1n)  

- 执行创建项目即可。