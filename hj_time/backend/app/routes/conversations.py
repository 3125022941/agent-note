"""Conversations REST routes (persisted dialog history)."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.db import get_session
from app.repositories import conversation_repo, proactive_repo
from app.schemas.api import ConversationDetail, ConversationMessageOut, ConversationOut, UnreadResult

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
def list_conversations(
    limit: int = 50, session: Session = Depends(get_session)
) -> list[ConversationOut]:
    convs = conversation_repo.list_conversations(session, limit=limit)
    return [ConversationOut.model_validate(c) for c in convs]


@router.get("/unread", response_model=UnreadResult)
def get_unread(
    since: str | None = Query(None, description="上次最新 message_id"),
    tz: str = Query("Asia/Shanghai", description="用户时区"),
    session: Session = Depends(get_session),
) -> UnreadResult:
    """轮询未读主动消息数。since 为空时返回今日全部 daily 消息计数。"""
    msgs = proactive_repo.messages_after(session, since, tz)
    if not msgs:
        return UnreadResult(count=0)
    latest = msgs[-1]
    return UnreadResult(
        count=len(msgs),
        latest_message_id=latest.id,
        latest_message=ConversationMessageOut.model_validate(latest),
    )


@router.get("/daily/{target_date}", response_model=ConversationDetail)
def get_daily(
    target_date: date,
    session: Session = Depends(get_session),
) -> ConversationDetail:
    """获取某日的 daily conversation + 消息。不存在返回 404。"""
    conv = proactive_repo.find_daily_conversation(session, target_date)
    if conv is None:
        raise HTTPException(status_code=404, detail="Daily conversation not found")
    msgs = proactive_repo.list_daily_messages(session, target_date)
    return ConversationDetail(
        conversation=ConversationOut.model_validate(conv),
        messages=[ConversationMessageOut.model_validate(m) for m in msgs],
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: str, session: Session = Depends(get_session)
) -> ConversationDetail:
    conv = conversation_repo.get_conversation(session, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = conversation_repo.list_messages(session, conversation_id)
    return ConversationDetail(
        conversation=ConversationOut.model_validate(conv),
        messages=[m for m in msgs],
    )
