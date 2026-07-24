"""飞书推送服务测试（用 respx mock httpx）。"""
from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest
import respx
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.repositories import config_repo
from app.services import feishu_notifier


@pytest.fixture()
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    SQLModel.metadata.drop_all(engine)


_WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/test123"


def test_send_skips_when_not_configured(session):
    """未配置 webhook 时静默跳过，返回 False。"""
    assert feishu_notifier.send(session, "标题", "内容") is False


def test_send_success(session):
    config_repo.set_config(session, "feishu_webhook_url", _WEBHOOK)
    with respx.mock(base_url=_WEBHOOK) as mock:
        mock.post("", json__msg_type="interactive").respond(
            status_code=200, json={"code": 0, "msg": "ok"}
        )
        ok = feishu_notifier.send(session, "标题", "**内容**")
    assert ok is True


def test_send_http_error_returns_false(session):
    config_repo.set_config(session, "feishu_webhook_url", _WEBHOOK)
    with respx.mock(base_url=_WEBHOOK) as mock:
        mock.post("").respond(status_code=500)
        ok = feishu_notifier.send(session, "标题", "内容")
    assert ok is False


def test_send_biz_error_returns_false(session):
    """飞书业务错误（code != 0）返回 False。"""
    config_repo.set_config(session, "feishu_webhook_url", _WEBHOOK)
    with respx.mock(base_url=_WEBHOOK) as mock:
        mock.post("").respond(
            status_code=200, json={"code": 19021, "msg": "invalid sign"}
        )
        ok = feishu_notifier.send(session, "标题", "内容")
    assert ok is False


def test_send_reminder_uses_reminder_card(session):
    config_repo.set_config(session, "feishu_webhook_url", _WEBHOOK)
    captured: dict = {}

    def _intercept(request):
        captured["payload"] = request.read().decode()
        return httpx.Response(200, json={"code": 0, "msg": "ok"})

    with respx.mock(base_url=_WEBHOOK) as mock:
        mock.post("").mock(side_effect=_intercept)
        feishu_notifier.send_reminder(session, "周会", "2026-07-24T15:00:00+08:00")

    import json
    payload = json.loads(captured["payload"])
    assert payload["msg_type"] == "interactive"
    assert "周会" in payload["card"]["elements"][0]["content"]
    assert payload["card"]["header"]["title"]["content"] == "日程提醒"


def test_send_uses_env_when_db_empty(session, monkeypatch):
    """DB 未配置时回退到环境变量。"""
    monkeypatch.setenv("FEISHU_WEBHOOK_URL", _WEBHOOK)
    with respx.mock(base_url=_WEBHOOK) as mock:
        mock.post("").respond(status_code=200, json={"code": 0, "msg": "ok"})
        ok = feishu_notifier.send(session, "标题", "内容")
    assert ok is True
