"""Agent 集成测试：用 fake LLM 驱动 run_agent，验证 tool 调用 + 对话持久化。"""
from __future__ import annotations

import pytest
from langchain_core.messages import AIMessage
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.agent.graph import run_agent
from app.repositories import conversation_repo, item_repo
from tests.fake_llm import FakeToolCallingLLM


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


def _llm_create_then_reply():
    """先返回一个 create_item tool_call，再返回纯文本回复。"""
    return FakeToolCallingLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "create_item",
                        "args": {"title": "写周报", "type": "todo"},
                        "id": "call_1",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="已为你创建「写周报」待办。"),
        ]
    )


def test_run_agent_creates_item_and_persists_conversation(session):
    llm = _llm_create_then_reply()
    result = run_agent(llm, session, "帮我建一个写周报的待办")

    # agent 返回了回复和 tool 事件
    assert "写周报" in result["reply"]
    assert result["conversation_id"]
    tool_events = result["tool_events"]
    assert any(e["type"] == "tool_call" and e["tool"] == "create_item" for e in tool_events)
    assert any(e["type"] == "tool_result" for e in tool_events)

    # 数据写入：items 表有一条
    items = item_repo.list_items(session)
    assert len(items) == 1
    assert items[0].title == "写周报"
    assert items[0].source == "agent"

    # 对话落库：1 个会话，2 条消息
    conv_id = result["conversation_id"]
    msgs = conversation_repo.list_messages(session, conv_id)
    assert len(msgs) == 2
    assert msgs[0].role == "user"
    assert "写周报" in msgs[0].content
    assert msgs[1].role == "assistant"
    assert msgs[1].tool_events  # assistant 消息带了 tool_events JSON


def test_run_agent_continues_existing_conversation(session):
    """第二轮对话复用同一 conversation_id，上下文延续。"""
    llm1 = _llm_create_then_reply()
    result1 = run_agent(llm1, session, "建一个写周报的待办")
    conv_id = result1["conversation_id"]

    # 第二轮：query_items tool + 回复
    llm2 = FakeToolCallingLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "query_items",
                        "args": {},
                        "id": "call_2",
                        "type": "tool_call",
                    }
                ],
            ),
            AIMessage(content="你目前有 1 个待办。"),
        ]
    )
    result2 = run_agent(llm2, session, "我现在有几个待办", conversation_id=conv_id)

    # 复用同一会话
    assert result2["conversation_id"] == conv_id

    # 会话现在有 4 条消息（2 轮 × 2）
    msgs = conversation_repo.list_messages(session, conv_id)
    assert len(msgs) == 4
    assert msgs[0].role == "user"
    assert msgs[1].role == "assistant"
    assert msgs[2].role == "user"
    assert msgs[3].role == "assistant"


def test_run_agent_new_conversation_when_id_not_found(session):
    """传入不存在的 conversation_id 时新建会话。"""
    llm = FakeToolCallingLLM(responses=[AIMessage(content="你好，我是 Claudian。")])
    result = run_agent(llm, session, "你好", conversation_id="nonexistent-id")
    # 新建了会话，id 不等于传入的
    assert result["conversation_id"] != "nonexistent-id"
    assert result["reply"]


def test_run_agent_reply_has_no_tool_when_llm_returns_plain_text(session):
    """LLM 直接回复（无 tool call）时，tool_events 为空。"""
    llm = FakeToolCallingLLM(responses=[AIMessage(content="好的，没问题。")])
    result = run_agent(llm, session, "在吗")
    assert result["reply"] == "好的，没问题。"
    assert result["tool_events"] == []
