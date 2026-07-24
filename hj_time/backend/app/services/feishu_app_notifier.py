"""飞书应用机器人 notifier（通过 OpenAPI 发消息给个人）。

与 feishu_notifier.py（群 webhook）互补：
- feishu_notifier：webhook 方式，发到群，无需 app_id/secret
- feishu_app_notifier：应用机器人方式，发给个人，需 app_id/app_secret/open_id

reminder_scheduler 只用 app_notifier（发个人），
未配置或发送失败时不回退 webhook（发群）。

配置项（存 AppConfig 表或 .env）：
- feishu_app_id
- feishu_app_secret
- feishu_receive_open_id  （接收消息的用户 open_id）
"""
from __future__ import annotations

import logging
import os
import time

import httpx
from sqlmodel import Session

from app.repositories import config_repo

logger = logging.getLogger(__name__)

_BASE = "https://open.feishu.cn/open-apis"

# tenant_access_token 缓存（进程内）
_token_cache: dict[str, float | str] = {"token": "", "expire_at": 0.0}


def _get_config(session: Session, key: str, env_key: str) -> str:
    """优先从数据库读，回退到环境变量。"""
    val = config_repo.get_config(session, key)
    if not val:
        val = os.getenv(env_key, "")
    return val or ""


def _get_token(session: Session) -> str | None:
    """获取 tenant_access_token，带缓存（有效期 2 小时，提前 5 分钟刷新）。"""
    now = time.time()
    if _token_cache["token"] and now < _token_cache["expire_at"]:
        return _token_cache["token"]  # type: ignore[return-value]

    app_id = _get_config(session, "feishu_app_id", "FEISHU_APP_ID")
    app_secret = _get_config(session, "feishu_app_secret", "FEISHU_APP_SECRET")
    if not app_id or not app_secret:
        return None

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                f"{_BASE}/auth/v3/tenant_access_token/internal",
                json={"app_id": app_id, "app_secret": app_secret},
            )
        if resp.status_code != 200:
            logger.warning("feishu token http %s: %s", resp.status_code, resp.text[:200])
            return None
        body = resp.json()
        if body.get("code") != 0:
            logger.warning("feishu token biz error: %s", body)
            return None
        token = body["tenant_access_token"]
        expire = body.get("expire", 7200)
        _token_cache["token"] = token
        _token_cache["expire_at"] = now + expire - 300  # 提前 5 分钟过期
        return token
    except Exception as e:  # noqa: BLE001
        logger.warning("feishu get_token failed: %s", e)
        return None


def _build_card(title: str, content: str) -> dict:
    """构建交互卡片消息体。"""
    return {
        "receive_id_type": "open_id",
        "msg_type": "interactive",
        "content": __import__("json").dumps({
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": "purple",
            },
            "elements": [{"tag": "markdown", "content": content}],
        }, ensure_ascii=False),
    }


def send(session: Session, title: str, content: str) -> bool:
    """通过应用机器人发消息给个人。返回 True 成功。"""
    receive_id = _get_config(session, "feishu_receive_open_id", "FEISHU_RECEIVE_OPEN_ID")
    if not receive_id:
        logger.info("feishu_receive_open_id not configured, skip app notifier")
        return False

    token = _get_token(session)
    if not token:
        return False

    payload = _build_card(title, content)
    payload["receive_id"] = receive_id
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                f"{_BASE}/im/v1/messages?receive_id_type=open_id",
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
            )
        if resp.status_code != 200:
            logger.warning("feishu send http %s: %s", resp.status_code, resp.text[:200])
            return False
        body = resp.json()
        if body.get("code") != 0:
            logger.warning("feishu send biz error: %s", body)
            return False
        return True
    except Exception as e:  # noqa: BLE001
        logger.warning("feishu send failed: %s", e)
        return False


def is_configured(session: Session) -> bool:
    """检查应用机器人是否已配置（app_id + app_secret + open_id 齐全）。"""
    return all([
        _get_config(session, "feishu_app_id", "FEISHU_APP_ID"),
        _get_config(session, "feishu_app_secret", "FEISHU_APP_SECRET"),
        _get_config(session, "feishu_receive_open_id", "FEISHU_RECEIVE_OPEN_ID"),
    ])


def send_reminder(session: Session, item_title: str, scheduled_at: str) -> bool:
    """日程提醒卡片。"""
    content = f"**即将开始：** {item_title}\n\n⏰ 时间：{scheduled_at}"
    return send(session, "📅 日程提醒", content)
