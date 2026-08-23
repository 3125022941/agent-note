# Claudian 部署指南

**日期**：2026-07-24
**范围**：阶段 8 上云部署准备（PostgreSQL + Docker + 飞书应用机器人）

---

## 一、本地开发（SQLite，零依赖）

适合功能开发与调试，无需 Docker / PostgreSQL。

```bash
cd backend
cp .env.example .env        # 按需填写 DEEPSEEK_API_KEY
uv sync                      # 安装依赖
uv run uvicorn app.main:app --reload --port 8000
```

数据库文件默认落 `~/.claudian/claudian.db`，可通过 `CLAUDIAN_DB_PATH` 覆盖。

健康检查：

```bash
curl http://127.0.0.1:8000/health   # {"status":"ok"}
```

---

## 二、Docker Compose 部署（PostgreSQL + App，推荐上云）

### 2.1 准备环境变量

在 `hj_time/` 根目录新建 `.env`（docker-compose 会读取）：

```env
# 必填
DEEPSEEK_API_KEY=sk-xxxxx

# PostgreSQL 密码（生产务必改强密码）
POSTGRES_PASSWORD=change_me_in_prod

# 飞书通知（二选一，见第三节）
FEISHU_WEBHOOK_URL=
FEISHU_APP_ID=
FEISHU_APP_SECRET=
FEISHU_RECEIVE_OPEN_ID=

# 前端跨域（生产填真实域名）
CLAUDIAN_CORS_ORIGIN=*
```

### 2.2 启动

```bash
cd hj_time
docker compose up -d --build
```

服务：

| 服务 | 端口 | 说明 |
|---|---|---|
| `db` | 5432 | PostgreSQL 16，数据卷 `pgdata` 持久化 |
| `app` | 8000 | FastAPI，依赖 db 健康后启动 |

应用通过 `CLAUDIAN_DATABASE_URL=postgresql+psycopg://claudian:...@db:5432/claudian` 连库；注释掉该变量则回退 SQLite（挂 `appdata` 卷持久化）。

### 2.3 验证

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/debug/feishu-test   # 飞书联调
```

### 2.4 查看日志 / 停止

```bash
docker compose logs -f app
docker compose down              # 停止（保留数据卷）
docker compose down -v           # 停止并清空数据库
```

---

## 三、飞书通知配置

系统支持两种推送方式，调度器按优先级回退：

1. **应用机器人（发个人）** — 优先。需 `app_id` + `app_secret` + `receive_open_id`。
2. **群 webhook（发群）** — 回退。仅需 webhook URL。

未配置时静默跳过，不影响主流程。

### 3.1 应用机器人配置步骤

1. 在[飞书开放平台](https://open.feishu.cn/)创建「企业自建应用」，记录 `App ID` / `App Secret`。
2. 应用能力开通「机器人」。
3. 权限管理申请：`im:message`（发送消息给用户）。
4. 获取接收人的 `open_id`（通讯录 API 或开发者后台调试工具）。
5. 写入环境变量（见 2.1），或运行时通过 API 设置：

```bash
curl -X PUT http://127.0.0.1:8000/config/feishu_app_id \
  -H 'Content-Type: application/json' \
  -d '{"value":"cli_xxxxx"}'

curl -X PUT http://127.0.0.1:8000/config/feishu_app_secret \
  -H 'Content-Type: application/json' \
  -d '{"value":"xxxxx"}'

curl -X PUT http://127.0.0.1:8000/config/feishu_receive_open_id \
  -H 'Content-Type: application/json' \
  -d '{"value":"ou_xxxxx"}'
```

`tenant_access_token` 会在进程内缓存（2 小时有效，提前 5 分钟刷新）。

### 3.2 联调测试

```bash
curl -X POST http://127.0.0.1:8000/debug/feishu-test
```

返回示例：

```json
{
  "app_notifier": {"configured": true, "sent": true},
  "webhook": {"configured": false, "sent": false}
}
```

---

## 四、环境变量速查

| 变量 | 必填 | 默认 | 说明 |
|---|---|---|---|
| `DEEPSEEK_API_KEY` | 是 | — | LLM 调用密钥 |
| `CLAUDIAN_DATABASE_URL` | 否 | — | PostgreSQL URL；留空走 SQLite |
| `CLAUDIAN_DB_PATH` | 否 | `~/.claudian/claudian.db` | SQLite 文件路径 |
| `CLAUDIAN_CORS_ORIGIN` | 否 | `*` | 跨域白名单，生产填真实域名 |
| `FEISHU_WEBHOOK_URL` | 否 | — | 群机器人 webhook |
| `FEISHU_APP_ID` | 否 | — | 应用机器人 App ID |
| `FEISHU_APP_SECRET` | 否 | — | 应用机器人 App Secret |
| `FEISHU_RECEIVE_OPEN_ID` | 否 | — | 接收人 open_id |
| `POSTGRES_PASSWORD` | Docker | `claudian_dev` | compose 内 PG 密码 |

> 飞书配置既可用环境变量，也可通过 `/config` API 运行时设置（存数据库，优先级高于环境变量）。

---

## 五、定时提醒行为

`reminder_scheduler` 用 APScheduler 每分钟扫描：

- `status = open`
- `scheduled_at` 在「现在 ~ 未来 15 分钟」窗口内
- `reminded_at` 为空

命中后调用 `_send_reminder`（优先应用机器人，回退群 webhook），无论推送成功与否都标记 `reminded_at`，避免失败重试刷屏；失败靠日志排查。
