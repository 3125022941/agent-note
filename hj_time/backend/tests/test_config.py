"""Config REST tests."""
from __future__ import annotations


def test_set_and_get_config(client):
    resp = client.put("/config/feishu_webhook_url", json={"value": "https://example.com/hook"})
    assert resp.status_code == 200
    assert resp.json()["key"] == "feishu_webhook_url"

    resp = client.get("/config/feishu_webhook_url")
    assert resp.status_code == 200
    assert resp.json()["value"] == "https://example.com/hook"


def test_get_all_config(client):
    client.put("/config/provider", json={"value": "deepseek"})
    client.put("/config/feishu_webhook_url", json={"value": "hook-url"})
    resp = client.get("/config")
    assert resp.status_code == 200
    body = resp.json()
    assert body["provider"] == "deepseek"
    assert body["feishu_webhook_url"] == "hook-url"


def test_get_missing_config_returns_404(client):
    resp = client.get("/config/nope")
    assert resp.status_code == 404


def test_update_existing_config(client):
    client.put("/config/provider", json={"value": "deepseek"})
    client.put("/config/provider", json={"value": "openai"})
    resp = client.get("/config/provider")
    assert resp.json()["value"] == "openai"
