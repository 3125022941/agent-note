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
#### **2.2 实现接口**

Java

```java
@Slf4j
@RestController
@RequestMapping("/api/v1/ssh")
@CrossOrigin(origins = "*")
public class SshConnectionController implements ISshConnectionService {

    private static final DateTimeFormatter FMT = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    @Resource
    private ISshConnectionDomainService sshConnectionDomainService;

    @RequestMapping(value = "create_connection", method = RequestMethod.POST)
    @Override
    public Response<SshConnectionResponseDTO> createConnection(@RequestBody SshConnectionRequestDTO requestDTO) {
        try {
            log.info("创建SSH连接 name={} host={}", requestDTO.getConnectionName(), requestDTO.getHost());

            SshConnectionEntity entity = toEntity(requestDTO);
            SshConnectionConfigEntity configEntity = toConfigEntity(requestDTO);

            sshConnectionDomainService.createConnection(entity, configEntity);

            return Response.<SshConnectionResponseDTO>builder()
                    .code(ResponseCode.SUCCESS.getCode())
                    .info(ResponseCode.SUCCESS.getInfo())
                    .data(toResponseDTO(entity))
                    .build();
        } catch (IllegalArgumentException e) {
            log.warn("创建SSH连接参数错误: {}", e.getMessage());
            return Response.<SshConnectionResponseDTO>builder()
                    .code(ResponseCode.ILLEGAL_PARAMETER.getCode())
                    .info(e.getMessage())
                    .build();
        } catch (Exception e) {
            log.error("创建SSH连接失败", e);
            return Response.<SshConnectionResponseDTO>builder()
                    .code(ResponseCode.UN_ERROR.getCode())
                    .info(ResponseCode.UN_ERROR.getInfo())
                    .build();
        }
    }
    
    // ... 其他的，也都是类似的，直接看代码就可以。
}  
```

- **这部分就是封装 CRUD 拿到入参，转换对象，调用领域服务，输出返回结果。搞定！**
### **3. 前端对接（walissh-client）**

前端的代码，来自于 vibe coding 实现，对话的时候，把服务端接口拖到对话框，并加入前端工程，告诉 AI 进行接口对接，可以通过前端界面的操作完成，SSH 服务端的相关配置、连接、断开等操作。

这一节的前端部分，核心就干了 3 件事：

1. **封装 HTTP 请求（request.ts）—— 把** `fetch` **包装成好用的** `get/post/put/del` **方法**
    
2. **对接 SSH API（sshConnection.ts）—— 定义 DTO 和接口方法，和后端一一对齐**
    
3. **状态管理 + 交互弹窗（connectionStore.ts + SSHConnectionModal.tsx）—— 管理连接列表的状态流转，以及新建/编辑连接的弹窗交互**
    

接下来，我们逐个来看。

#### **3.1 HTTP 请求封装（request.ts）**

Java

```java
/** 后端统一响应结构 */
export interface ApiResponse<T = unknown> {
  code: string
  info: string
  data: T | null
}

/** 默认服务端地址 */
const DEFAULT_SERVER_URL = 'http://localhost:8091'

/** 请求超时（毫秒） */
const TIMEOUT_MS = 15000

/**
 * 通用请求方法
 */
async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  params?: Record<string, string>,
): Promise<ApiResponse<T>> {
  // 拼接 query string
  let url = `${baseUrl}${path}`
  if (params) {
    const qs = Object.entries(params)
      .filter(([, v]) => v !== undefined && v !== null && v !== '')
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
      .join('&')
    if (qs) url += `?${qs}`
  }

  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS)

  try {
    const res = await fetch(url, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    })

    if (!res.ok) {
      return { code: String(res.status), info: res.statusText, data: null }
    }

    return (await res.json()) as ApiResponse<T>
  } catch (err: any) {
    if (err?.name === 'AbortError') {
      return { code: 'TIMEOUT', info: '请求超时', data: null }
    }
    return { code: 'NETWORK_ERROR', info: err?.message || '网络错误', data: null }
  } finally {
    clearTimeout(timer)
  }
}

/** GET / POST / PUT / DELETE 快捷方法 */
export function get<T>(path: string, params?: Record<string, string>) {
  return request<T>('GET', path, undefined, params)
}

export function post<T>(path: string, body?: unknown, params?: Record<string, string>) {
  return request<T>('POST', path, body, params)
}

export function put<T>(path: string, body?: unknown, params?: Record<string, string>) {
  return request<T>('PUT', path, body, params)
}

export function del<T>(path: string, params?: Record<string, string>) {
  return request<T>('DELETE', path, undefined, params)
}
```

- `ApiResponse<T>` *_这个泛型结构，就是对应后端的**_ `_Response<T>_` _**统一响应体。*_`code: '0000'` *_表示成功，*_`data` *_是业务数据，*_`info` **是提示信息。**
    
- `baseUrl` **是动态的，开发模式走 Vite 代理（空字符串），生产模式直连用户配置的地址。用户可以在设置界面修改服务端地址，修改后持久化到** `localStorage`**。**
    
- `AbortController` **+** `setTimeout` **组合实现请求超时控制，15 秒超时自动取消。**
    
- **👩🏻‍🏫敲黑板：这里用** `fetch` **而不是** `axios`**，因为 Tauri 2.0 环境下** `fetch` **是原生支持的，无需额外引入依赖，包体积更小。**

#### **3.2 SSH API 对接（sshConnection.ts）**

Java

```java
import { get, post } from './request'

// ===== 类型定义 =====

/** SSH 连接响应 DTO（与后端 SshConnectionResponseDTO 对齐） */
export interface SshConnectionDTO {
  connectionId: string
  connectionName: string
  host: string
  port: number
  username: string
  authType: number     // 1-密码, 2-私钥
  status: number       // 0-未连接, 1-已连接, 2-连接中, 3-连接失败
  encrypted: number
  userId: string
  createdAt: string
  updatedAt: string
}

/** 创建/更新连接请求体 */
export interface SshConnectionPayload {
  connectionId?: string
  connectionName: string
  host: string
  port: number
  username: string
  authType: number
  password?: string
  privateKey?: string
  userId?: string
  connectTimeout?: number
  keepaliveInterval?: number
  startupCommand?: string
  compression?: boolean
  strictHostKeyCheck?: boolean
}

// ===== API 方法 =====

const BASE = '/api/v1/ssh'

/** 创建 SSH 连接 */
export function createConnection(payload: SshConnectionPayload) {
  return post<SshConnectionDTO>(`${BASE}/create_connection`, payload)
}

/** 更新 SSH 连接 */
export function updateConnection(payload: SshConnectionPayload) {
  return post<SshConnectionDTO>(`${BASE}/update_connection`, payload)
}

/** 删除 SSH 连接（POST + @RequestParam connectionId） */
export function deleteConnection(connectionId: string) {
  return post<void>(`${BASE}/delete_connection`, undefined, { connectionId })
}

/** 查询单个连接 */
export function getConnection(connectionId: string) {
  return get<SshConnectionDTO>(`${BASE}/get_connection`, { connectionId })
}

/** 查询连接列表 */
export function getConnectionList(userId = 'default') {
  return get<SshConnectionDTO[]>(`${BASE}/connection_list`, { userId })
}

/** 建立 SSH 连接 */
export function connect(connectionId: string) {
  return post<void>(`${BASE}/connect`, undefined, { connectionId })
}

/** 断开 SSH 连接 */
export function disconnect(connectionId: string) {
  return post<void>(`${BASE}/disconnect`, undefined, { connectionId })
}
```

- `export interface SshConnectionDTO` *_是定义一个使用的对象，类似 java 的类一样。字段和后端的**_ `_SshConnectionResponseDTO_` _**一一对应，*_`authType` *_用数字枚举（1-密码，2-私钥），*_`status` **也是数字枚举（0~3）。**
    
- `export interface SshConnectionPayload` *_是创建和更新共用的请求体，*_`connectionId` **可选——新建时不传，编辑时传入。这跟后端的** `SshConnectionRequestDTO` **对齐。**
    
- `export function createConnection` **是定义函数方法，入参是属性名称在前面，类型在后面。调用** `post<SshConnectionDTO>(...)` **即发起 POST 请求，泛型** `<SshConnectionDTO>` **告诉 TypeScript 返回的** `data` **字段类型。**
    
- `post<void>(`**${BASE}/disconnect**`, undefined, { connectionId })` **— body 传** `undefined`**（没有请求体），第三个参数是 query string 参数，最终拼成** `?connectionId=xxx`**。这和后端** `@RequestParam` **接参方式是对齐的。**
    

> 这些东西都是面向对象的，所以你学习过 java 再看 ts 就会感觉很亲切。但如果没学过前端，看 vue 就会感觉比较混乱了。

#### **3.3 状态管理（connectionStore.ts）**

前端用 **Zustand** 做状态管理，你可以把它理解为前端的"领域服务"——它管理连接列表的数据和操作。

Java

```java
import { create } from 'zustand'
import * as sshApi from '../api/sshConnection'

/** 后端 DTO → 前端模型 */
function dtoToConnection(dto: SshConnectionDTO): SSHConnection {
  return {
    id: dto.connectionId,
    name: dto.connectionName,
    host: dto.host,
    port: dto.port,
    username: dto.username,
    authType: dto.authType,
    status: dto.status,
    createdAt: new Date(dto.createdAt).getTime(),
    updatedAt: dto.updatedAt ? new Date(dto.updatedAt).getTime() : Date.now(),
  }
}

export const useConnectionStore = create<ConnectionStore>((set, get) => ({
  connections: [],           // 连接列表
  currentConnectionId: null, // 当前选中连接
  serverStatus: { connected: false, url: 'http://localhost:8091' },
  loading: false,
  error: null,

  // 获取连接列表
  fetchConnections: async (userId = 'default') => {
    set({ loading: true, error: null })
    try {
      const res = await sshApi.getConnectionList(userId)
      if (res.code === '0000' && res.data) {
        const connections = res.data.map(dtoToConnection)
        set({ connections, serverStatus: { ...get().serverStatus, connected: true } })
      } else {
        set({ error: res.info || '获取连接列表失败' })
      }
    } catch {
      set({ error: '网络错误，无法连接服务器' })
    } finally {
      set({ loading: false })
    }
  },

  // 创建连接
  createConnection: async (payload) => {
    const res = await sshApi.createConnection(payload)
    if (res.code === '0000' && res.data) {
      await get().fetchConnections()           // 刷新列表
      const newConn = dtoToConnection(res.data)
      set({ currentConnectionId: newConn.id }) // 自动选中新连接
      return true
    }
    return false
  },

  // 建立 SSH 连接（调用后端 connect 接口，成功后更新本地状态）
  connect: async (id) => {
    const res = await sshApi.connect(id)
    if (res.code === '0000') {
      set((state) => ({
        connections: state.connections.map((c) =>
          c.id === id ? { ...c, status: 1 } : c  // 本地标记为已连接
        ),
      }))
      return true
    }
    return false
  },

  // 断开 SSH 连接
  disconnect: async (id) => { /* 类似 connect，标记 status=0 */ },
}))
```

👩🏻‍🏫敲黑板，这里有几个关键设计：

1. **DTO 转换：**`dtoToConnection()` *_函数把后端的**_ `_SshConnectionDTO_` _**转成前端的**_ `_SSHConnection_` _**模型。为什么不让前端直接用 DTO？因为前端有自己的命名习惯（如**_ `_connectionId_` _**→**_ `_id_`_**，*_`connectionName` **→** `name`**），时间字段也要从字符串转成毫秒时间戳。这和后端 PO → Entity 的转换是一个道理。**
    
2. **乐观更新：**`connect` **和** `disconnect` **方法在接口调用成功后，直接修改本地** `connections` **数组中对应连接的** `status`**，不需要重新请求列表。这是一种"乐观更新"策略，减少网络请求，交互更流畅。**
    
3. **错误内聚：所有 API 调用的错误都收拢到** `error` **字段中，UI 层只需读取** `error` **就能展示错误提示，不需要每个组件自己 try-catch。**

#### **3.4 类型定义（types/index.ts）**

Java

```java
// SSH 连接信息（前端本地模型）
export interface SSHConnection {
  id: string
  name: string
  host: string
  port: number
  username: string
  password?: string
  privateKey?: string
  authType: number       // 1-密码, 2-私钥
  status: number         // 0-未连接, 1-已连接, 2-连接中, 3-连接失败
  createdAt: number
  updatedAt: number
}

// ===== SSH 连接状态枚举 =====
export const ConnectionStatus = {
  DISCONNECTED: 0,
  CONNECTED: 1,
  CONNECTING: 2,
  FAILED: 3,
} as const

export const AuthType = {
  PASSWORD: 1,
  PRIVATE_KEY: 2,
} as const
```

- `SSHConnection` *_是前端本地的连接模型，字段比 DTO 更精简。*_`id` *_对应后端的**_ `_connectionId_`_**，*_`name` **对应** `connectionName`**——前端的命名更短、更直觉。**
    
- `ConnectionStatus` **和** `AuthType` **用** `as const` **定义常量枚举，这样 TypeScript 能推断出精确的字面量类型，写代码时有自动补全，不用记数字。这和 Java 里定义 enum 是一个意思。**

#### **3.5 SSH 连接弹窗（SSHConnectionModal.tsx）**

这个组件是 SSH 连接的**新建/编辑弹窗**，分三个 Tab 页：基本信息、认证、高级选项。

Java

```java
export function SSHConnectionModal({ open, onClose, editingConnection }: SSHConnectionModalProps) {
  const { createConnection, updateConnection } = useConnectionStore()
  const isEditing = !!editingConnection

  const [tab, setTab] = useState<'basic' | 'auth' | 'advanced'>('basic')
  const [authMethod, setAuthMethod] = useState<AuthMethod>('password')

  // ... 表单状态省略 ...

  const handleConnect = useCallback(async () => {
    if (!validate()) return

    const payload: SshConnectionPayload = {
      connectionId: editingConnection?.id,
      connectionName: name.trim(),
      host: host.trim(),
      port,
      username: username.trim(),
      authType: authMethod === 'password' ? AuthType.PASSWORD : AuthType.PRIVATE_KEY,
      password: authMethod === 'password' && password ? password : undefined,
      privateKey: authMethod === 'privateKey' ? privateKey : undefined,
      userId: 'default',
      connectTimeout: connectionTimeout,
      keepaliveInterval: keepAliveInterval,
      startupCommand: startupCommand || undefined,
      compression: enableCompression,
      strictHostKeyCheck: true,
    }

    const ok = isEditing
      ? await updateConnection(payload)
      : await createConnection(payload)

    if (ok) onClose()
  }, [/* ... */])

  // ... 渲染逻辑省略 ...
}
```

- `editingConnection` **用来区分新建/编辑模式。传了就是编辑，没传就是新建——一个弹窗组件搞定两个场景。**
    
- `useEffect` **监听** `open` **和** `editingConnection` **变化：编辑模式时填充表单，新建模式时重置表单。**
    
- **表单校验** `validate()` **在提交前执行，校验不通过不调接口，直接在对应字段下方展示红色提示。**
    
- `handleConnect` **把表单数据组装成** `SshConnectionPayload`**，根据** `isEditing` **判断调** `createConnection` **还是** `updateConnection`**。成功就关弹窗，失败保持打开（错误信息已存到 store 里）。**
    

弹窗的三个 Tab 页对应的功能：

|**Tab**|**内容**|**说明**|
|---|---|---|
|基本信息|连接名称、主机地址、端口|必填项，标蓝色"必填"标签|
|认证|认证方式（密码/私钥）、用户名、密码/私钥|密码和私钥二选一，编辑模式可留空不改|
|高级选项|连接超时、保活间隔、启动命令、压缩、主机密钥检查|可选项，有合理的默认值|
#### **3.6 左侧栏连接列表（LeftSidebar.tsx）**

左侧栏是 SSH 连接的**管理中心**，展示连接列表，支持连接/断开、编辑、删除操作。

Java

```java
export function LeftSidebar({ activeTab }: LeftSidebarProps) {
  const { connections, currentConnectionId, selectConnection, 
          fetchConnections, removeConnection, connect, disconnect } = useConnectionStore()

  // 首次挂载加载连接列表
  useEffect(() => {
    fetchConnections()
  }, [fetchConnections])

  // 连接/断开切换
  const handleToggleConnection = async (e, conn) => {
    if (conn.status === ConnectionStatus.CONNECTED) {
      await disconnect(conn.id)
    } else {
      await connect(conn.id)
    }
  }

  // 渲染连接列表
  return (
    <div>
      {connections.map((conn) => (
        <div onClick={() => selectConnection(conn.id)}>
          {/* 状态圆点 + 连接名称 + 状态标签 */}
          <span style={{ backgroundColor: statusColor(conn.status) }} />  {/* 绿/黄/红 */}
          <span>{conn.name}</span>
          <span>{statusText(conn.status)}</span>  {/* 已连接/连接中/连接失败/未连接 */}
          
          {/* 连接/断开开关 */}
          <button onClick={(e) => handleToggleConnection(e, conn)}>...</button>
          {/* 编辑按钮 → 打开 SSHConnectionModal */}
          {/* 删除按钮 → 调 removeConnection */}
        </div>
      ))}
    </div>
  )
}
```

- **组件挂载时** `useEffect` **自动调** `fetchConnections()` **加载连接列表。**
    
- **每个连接卡片显示：状态圆点（绿=已连接、黄=连接中、红=失败、灰=未连接）、连接名称、状态标签、连接/断开开关、编辑和删除按钮。**
    
- **连接/断开是一个 toggle 开关，已连接状态点一下就断开，未连接状态点一下就建立连接。**
    
- **编辑按钮点击后，把当前连接数据传给** `SSHConnectionModal`**，进入编辑模式。**

#### **3.7 设置面板（Settings.tsx）**

设置面板提供**服务端地址配置**，这是前端连接后端的关键配置项。

Java

```java
export function Settings({ open, onClose }: SettingsProps) {
  const { serverUrl, setServerUrl } = useConnectionStore()
  const [inputUrl, setInputUrl] = useState(serverUrl)

  /** 测试连接 — 直接请求用户输入的地址 */
  const handleTest = useCallback(async () => {
    const trimmed = inputUrl.trim().replace(/\/+$/, '')
    setTestStatus('testing')
    try {
      const res = await fetch(`${trimmed}/api/v1/ssh/connection_list?userId=default`, {
        signal: AbortSignal.timeout(8000),
      })
      const json = await res.json()
      setTestStatus(json.code === '0000' ? 'success' : 'fail')
    } catch {
      setTestStatus('fail')
    }
  }, [inputUrl])

  /** 保存设置 */
  const handleSave = useCallback(() => {
    const trimmed = inputUrl.trim().replace(/\/+$/, '')
    if (trimmed) setServerUrl(trimmed)
  }, [inputUrl, setServerUrl])
}
```

- **设置面板的核心功能是配置后端服务地址，用户修改后点"保存"，地址会通过** `setServerUrl()` **写入** `connectionStore`**，同时持久化到** `localStorage`**。**
    
- **"测试连接"按钮会直接用用户输入的地址请求后端接口，验证是否连通。成功显示绿色 ✓，失败显示红色 ✗，3 秒后自动恢复。**
    
- **开发模式下，如果用户配置的是默认地址** `http://localhost:8091`**，**`request.ts` *_会自动走 Vite 代理（*_`baseUrl = ''`**），避免跨域问题。**

## **四、启动测试**

### **1. 启动后端服务**

![walissh-1-6-03.png](https://article-images.zsxq.com/Fhy2Ng3v058jLEncTouJocS_7mSY)

### **2. 启动前端开发服务器**

纯文本

```plaintext
fuzhengwei@fuzhengweideMacBook-Pro-2 walissh-client % npm run tauri dev
```

### **3. 测试验证**

1. **新建连接：点击顶部"添加连接（SSH）"按钮 → 弹出新建弹窗 → 填写连接名称、主机地址、端口、认证信息 → 点击"连接"**
    
2. **连接列表：左侧栏"SSH 服务器"面板 → 查看新创建的连接卡片，状态显示"未连接"**
    
3. **建立连接：点击连接卡片右侧的 toggle 开关 → 状态变为"已连接"（绿色圆点）**
    
4. **编辑连接：hover 连接卡片 → 点击编辑图标 → 弹出编辑弹窗 → 修改后保存**
    
5. **断开连接：点击 toggle 开关 → 状态变为"未连接"**
    
6. **删除连接：hover 连接卡片 → 点击删除图标 → 连接从列表移除**
    
7. **设置地址：点击左侧栏底部设置 → 修改服务端地址 → 测试连接 → 保存**
    
    ![walissh-1-6-04.png](https://article-images.zsxq.com/FpHMdDd-fbfYLMpl4NrB13TWW8pO)
    

- **验证通过后，可以在终端面板中看到 SSH 连接的操作日志。后续章节我们会把终端和 SSH 通道打通，实现真正的远程终端操作。**