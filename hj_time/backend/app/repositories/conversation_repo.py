"""Conversation repository (persisted dialog history)."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models import Conversation, ConversationMessage


def create_conversation(session: Session, title: str | None) -> Conversation:
    conv = Conversation(title=title)
    session.add(conv)
    session.commit()
    session.refresh(conv)
    return conv


def get_conversation(session: Session, conversation_id: str) -> Conversation | None:
    return session.get(Conversation, conversation_id)


def touch_conversation(session: Session, conversation_id: str) -> None:
    conv = session.get(Conversation, conversation_id)
    if conv is not None:
        conv.updated_at = datetime.now(timezone.utc)
        session.add(conv)
        session.commit()


def list_conversations(session: Session, limit: int = 50) -> list[Conversation]:
    stmt = (
        select(Conversation)
        .order_by(Conversation.updated_at.desc())
        .limit(limit)
    )
    return list(session.exec(stmt).all())


def add_message(
    session: Session,
    conversation_id: str,
    role: str,
    content: str,
    tool_events: str | None = None,
) -> ConversationMessage:
    msg = ConversationMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        tool_events=tool_events,
    )
    session.add(msg)
    touch_conversation(session, conversation_id)
    session.refresh(msg)
    return msg


def list_messages(session: Session, conversation_id: str) -> list[ConversationMessage]:
    stmt = (
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    return list(session.exec(stmt).all())


def recent_messages(
    session: Session, conversation_id: str, limit: int = 10
) -> list[ConversationMessage]:
    stmt = (
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conversation_id)
        .order_by(ConversationMessage.created_at.desc())
        .limit(limit)
    )
    msgs = list(session.exec(stmt).all())
    msgs.reverse()
    return msgs
