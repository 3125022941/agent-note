## **一、本章诉求**

建立服务端 SSH 服务连接 API 接口，与前端对接。让前端可以通过界面操作的方式，通过服务端的 API 与云服务器建立连接。

## **二、流程设计**

如图，从前端到后端的接口对接设计；

![walissh-1-6-01.png](https://article-images.zsxq.com/FiALYgbtEi3aU6MH0fNEOPpNkKTG)

- **首先，底层后端，要提供 SshConnectionController 接口，封装领域服务，把操作 SSH 服务器的能力通过接口形式对外暴漏出去。这里的 HTTP 接口，包括了全面的 SSH 连接管理，创建连接、更新连接、删除连接、获取连接、连接列表等。注意，右侧的 AI Agent 服务暂时没有对接，后续逐步处理。**
    
- **之后，由前端的 api/request.ts 与服务器的 HHTP 接口进行对接。往往前端的代码开发，会把一些列的 api 操作，都会汇总到一个类文件或者包文件下。这类的 ts 文件代码，也是面向对象的结构，与 java 的代码很类似。所以后端伙伴看这部分代码不会太吃力。**

## **三、功能实现**

### **1. 工程结构**

![walissh-1-6-02.png](https://article-images.zsxq.com/Fnu3AMbaVv__DBOv1KiWwaX54oFI)

- **左侧，后端 walissh-server，通过 SshConentionController 提供接口，让 walissh-client 进行对接。这部分其实就是把 domain 领域层进行包装对外。**
    
- **右侧，前端 walissh-client 通过 request.ts 封装 HTTP 请求方法（get、post、put、del），之后在 sshConnection.ts 中做具体的场景调用，如** `get<SshConnectionDTO>(`**${BASE}/get_connection**`, { connectionId })`**。再通过 connectionStore.ts 做状态管理，以及 SSHConnectionModal.tsx 做交互弹窗。**

### **2. 后端接口（walissh-server）**

#### **2.1 定义接口**

Java

```java
public interface ISshConnectionService {

    /**
     * 创建SSH连接
     */
    Response<SshConnectionResponseDTO> createConnection(SshConnectionRequestDTO requestDTO);

    /**
     * 更新SSH连接
     */
    Response<SshConnectionResponseDTO> updateConnection(SshConnectionRequestDTO requestDTO);

    /**
     * 删除SSH连接
     */
    Response<Void> deleteConnection(String connectionId);

    /**
     * 查询单个连接
     */
    Response<SshConnectionResponseDTO> getConnection(String connectionId);

    /**
     * 查询用户的所有连接
     */
    Response<List<SshConnectionResponseDTO>> getConnectionList(String userId);

    /**
     * 建立SSH连接
     */
    Response<Void> connect(String connectionId);

    /**
     * 断开SSH连接
     */
    Response<Void> disconnect(String connectionId);

}
```

- **这部分的接口就和增删改查是一样的，之后还有一组数据传输对象（DTO）；SshConnectionRequestDTO、SshConnectionResponseDTO，具体的 DTO 对象，可以到代码中查看。**
    
- **其他的简单的接口，就只是一个入参了，**`getConnection(String connectionId)`