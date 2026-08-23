"""飞书推送服务（自定义机器人 webhook）。

webhook URL 存 AppConfig 表 key=feishu_webhook_url，
或通过 .env 的 FEISHU_WEBHOOK_URL 预置。
未配置时静默跳过。
"""
from __future__ import annotations

import logging
import os

import httpx
from sqlmodel import Session

from app.repositories import config_repo

logger = logging.getLogger(__name__)

# 飞书自定义机器人 webhook 成功响应的 code
_FEISHU_OK_CODE = 0


def _resolve_webhook(session: Session) -> str | None:
    """优先从数据库读，回退到环境变量。"""
    url = config_repo.get_config(session, "feishu_webhook_url")
    if not url:
        url = os.getenv("FEISHU_WEBHOOK_URL", "")
    return url or None


def _build_card(title: str, content: str) -> dict:
    return {
        "msg_type": "interactive",
        "card": {
            "header": {"title": {"tag": "plain_text", "content": title}},
            "elements": [{"tag": "markdown", "content": content}],
        },
    }


def send(session: Session, title: str, content: str) -> bool:
    """同步发送（scheduler 在独立线程调用）。

    返回 True 表示成功；未配置 webhook 或调用失败均返回 False。
    """
    webhook = _resolve_webhook(session)
    if not webhook:
        logger.info("feishu_webhook not configured, skip: %s", title)
        return False
    payload = _build_card(title, content)
    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.post(webhook, json=payload)
        if resp.status_code != 200:
            logger.warning("feishu webhook http %s: %s", resp.status_code, resp.text[:200])
            return False
        body = resp.json()
        if body.get("code", _FEISHU_OK_CODE) != _FEISHU_OK_CODE:
            logger.warning("feishu webhook biz error: %s", body)
            return False
        return True
    except Exception as e:  # noqa: BLE001
        logger.warning("feishu webhook failed: %s", e)
        return False


def send_reminder(session: Session, item_title: str, scheduled_at: str) -> bool:
    """日程提醒卡片。"""
    content = f"**即将开始：** {item_title}\n\n时间：{scheduled_at}"
    return send(session, "日程提醒", content)
