"""Chat 路由测试：错误处理 + 基本流程（用 fake LLM 注入）。"""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.db import get_session
from app.main import app
from tests.fake_llm import FakeToolCallingLLM


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def _override_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    monkeypatch.setattr("app.main.init_db", lambda: None)
    app.dependency_overrides[get_session] = _override_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    SQLModel.metadata.drop_all(engine)


def test_chat_empty_message_returns_400(client):
    resp = client.post("/chat", json={"message": "   "})
    assert resp.status_code == 400


def test_chat_with_fake_llm(client, monkeypatch):
    """注入 fake LLM，验证 /chat 端到端流程。"""
    fake = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "create_item",
                        "args": {"title": "测试任务", "type": "todo"},
                        "id": "c1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="已创建「测试任务」。"),
        ]
    )
    monkeypatch.setattr("app.routes.chat.build_llm", lambda: fake)

    resp = client.post("/chat", json={"message": "建一个测试任务"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "测试任务" in body["reply"]
    assert body["conversation_id"]
    assert any(e["type"] == "tool_call" for e in body["tool_events"])

    # 验证数据写入
    items = client.get("/items").json()
    assert len(items) == 1
    assert items[0]["title"] == "测试任务"

    # 验证对话可查
    convs = client.get("/conversations").json()
    assert len(convs) == 1


def test_chat_continues_conversation(client, monkeypatch):
    """第二轮带 conversation_id，复用会话。"""
    fake1 = FakeToolCallingLLM(
        responses=[
            AIMessage(content="", tool_calls=[
                {"name": "create_item", "args": {"title": "任务一", "type": "todo"}, "id": "c1", "type": "tool_call"}
            ]),
            AIMessage(content="已创建。"),
        ]
    )
    monkeypatch.setattr("app.routes.chat.build_llm", lambda: fake1)
    r1 = client.post("/chat", json={"message": "建任务一"}).json()
    conv_id = r1["conversation_id"]

    fake2 = FakeToolCallingLLM(responses=[AIMessage(content="你好呀。")])
    monkeypatch.setattr("app.routes.chat.build_llm", lambda: fake2)
    r2 = client.post("/chat", json={"message": "在吗", "conversation_id": conv_id}).json()
    assert r2["conversation_id"] == conv_id

    detail = client.get(f"/conversations/{conv_id}").json()
    assert len(detail["messages"]) == 4
