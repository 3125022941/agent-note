"""Chat 路由测试：SSE 流式响应解析 + 错误处理（用 fake LLM 注入）。"""
from __future__ import annotations

import json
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

    # 阻止 lifespan 启动真实 scheduler 和 init_db
    monkeypatch.setattr("app.main.init_db", lambda: None)
    monkeypatch.setattr("app.services.reminder_scheduler.start_scheduler", lambda: None)
    monkeypatch.setattr("app.services.reminder_scheduler.shutdown_scheduler", lambda: None)
    app.dependency_overrides[get_session] = _override_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    SQLModel.metadata.drop_all(engine)


def _parse_sse(text: str) -> list[tuple[str, dict]]:
    """解析 SSE 响应文本为 (event, data) 列表。"""
    events: list[tuple[str, dict]] = []
    cur_event = ""
    for line in text.split("\n"):
        if line.startswith("event: "):
            cur_event = line[len("event: ") :].strip()
        elif line.startswith("data: "):
            data = json.loads(line[len("data: ") :])
            events.append((cur_event, data))
            cur_event = ""
    return events


def test_chat_empty_message_returns_400(client):
    resp = client.post("/chat", json={"message": "   "})
    assert resp.status_code == 400


def test_chat_sse_streams_events(client, monkeypatch):
    """注入 fake LLM，验证 SSE 事件流。"""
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
    monkeypatch.setattr("app.routes.chat.build_llm", lambda **kwargs: fake)

    with client.stream("POST", "/chat", json={"message": "建一个测试任务"}) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        body = "".join(resp.iter_text())

    events = _parse_sse(body)
    types = [e for e, _ in events]
    # 应包含 thinking、tool_call、tool_result、message、done
    assert "thinking" in types
    assert "tool_call" in types
    assert "tool_result" in types
    assert "message" in types
    assert "done" in types

    # message 事件内容正确
    msg_events = [d for t, d in events if t == "message"]
    assert any("测试任务" in d["text"] for d in msg_events)

    # done 事件带 conversation_id
    done_events = [d for t, d in events if t == "done"]
    assert done_events[0]["conversation_id"]

    # 验证数据写入
    items = client.get("/items").json()
    assert len(items) == 1
    assert items[0]["title"] == "测试任务"


def test_chat_sse_plain_reply_no_tools(client, monkeypatch):
    """LLM 直接回复（无 tool）时，事件流只有 thinking/message/done。"""
    fake = FakeToolCallingLLM(responses=[AIMessage(content="好的，没问题。")])
    monkeypatch.setattr("app.routes.chat.build_llm", lambda **kwargs: fake)

    with client.stream("POST", "/chat", json={"message": "在吗"}) as resp:
        body = "".join(resp.iter_text())

    events = _parse_sse(body)
    types = [e for e, _ in events]
    assert "tool_call" not in types
    assert "tool_result" not in types
    assert "message" in types
    assert "done" in types


def test_chat_sse_continues_conversation(client, monkeypatch):
    """第二轮带 conversation_id，复用会话。"""
    fake1 = FakeToolCallingLLM(
        responses=[
            AIMessage(content="", tool_calls=[
                {"name": "create_item", "args": {"title": "任务一", "type": "todo"}, "id": "c1", "type": "tool_call"}
            ]),
            AIMessage(content="已创建。"),
        ]
    )
    monkeypatch.setattr("app.routes.chat.build_llm", lambda **kwargs: fake1)
    with client.stream("POST", "/chat", json={"message": "建任务一"}) as resp:
        body = "".join(resp.iter_text())
    done_events = [d for t, d in _parse_sse(body) if t == "done"]
    conv_id = done_events[0]["conversation_id"]

    fake2 = FakeToolCallingLLM(responses=[AIMessage(content="你好呀。")])
    monkeypatch.setattr("app.routes.chat.build_llm", lambda **kwargs: fake2)
    with client.stream("POST", "/chat", json={"message": "在吗", "conversation_id": conv_id}) as resp:
        body = "".join(resp.iter_text())
    done_events = [d for t, d in _parse_sse(body) if t == "done"]
    assert done_events[0]["conversation_id"] == conv_id

    # 会话有 4 条消息（2 轮 × 2）
    detail = client.get(f"/conversations/{conv_id}").json()
    assert len(detail["messages"]) == 4
