"""Farm REST tests."""
from __future__ import annotations


def test_farm_singleton_created_on_first_get(client):
    resp = client.get("/farm")
    assert resp.status_code == 200
    body = resp.json()
    assert body["nutrients"] == 0
    assert body["growth_stage"] == 0
    assert body["is_visible"] is True


def test_farm_update(client):
    resp = client.patch("/farm", json={"nutrients": 2, "is_visible": False})
    assert resp.status_code == 200
    body = resp.json()
    assert body["nutrients"] == 2
    assert body["is_visible"] is False
    assert body["growth_stage"] == 0


def test_farm_reward_wraps_at_three(client):
    # two rewards: nutrients 0 -> 1 -> 2
    for _ in range(2):
        client.post("/farm/reward")
    body = client.get("/farm").json()
    assert body["nutrients"] == 2
    assert body["growth_stage"] == 0
    # third reward: wrap to stage up
    client.post("/farm/reward")
    body = client.get("/farm").json()
    assert body["nutrients"] == 0
    assert body["growth_stage"] == 1
