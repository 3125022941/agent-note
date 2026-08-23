"""Proactive message repository.

- daily conversation: title=`__daily__::YYYY-MM-DD`，按日期隔离
- ProactiveNotification: 去重 + 审计
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from sqlmodel import Session, select

from app.models import Conversation, ConversationMessage, ProactiveKind, ProactiveNotification

DAILY_CONVERSATION_TITLE_PREFIX = "__daily__::"


def daily_title(target_date: date) -> str:
    return f"{DAILY_CONVERSATION_TITLE_PREFIX}{target_date.isoformat()}"


def get_or_create_daily_conversation(session: Session, target_date: date) -> Conversation:
    """获取或创建某日的 daily conversation。title=__daily__::YYYY-MM-DD"""
    title = daily_title(target_date)
    stmt = select(Conversation).where(Conversation.title == title)
    conv = session.exec(stmt).first()
    if conv is not None:
        return conv
    conv = Conversation(title=title)
    session.add(conv)
    session.commit()
    session.refresh(conv)
    return conv


def find_daily_conversation(session: Session, target_date: date) -> Conversation | None:
    stmt = select(Conversation).where(Conversation.title == daily_title(target_date))
    return session.exec(stmt).first()


def has_sent_today(
    session: Session, kind: ProactiveKind | str, target_date: date
) -> bool:
    """检查今天是否已发过某类主动消息（去重）。"""
    kind_value = kind.value if isinstance(kind, ProactiveKind) else kind
    stmt = select(ProactiveNotification).where(
        ProactiveNotification.kind == kind_value,
        ProactiveNotification.target_date == target_date,
    )
    return session.exec(stmt).first() is not None


def count_idle_nudges_today(session: Session, target_date: date) -> int:
    """今日已发闲置催办次数。"""
    kind_value = ProactiveKind.idle_nudge.value
    stmt = select(ProactiveNotification).where(
        ProactiveNotification.kind == kind_value,
        ProactiveNotification.target_date == target_date,
    )
    return len(list(session.exec(stmt).all()))


def record_sent(
    session: Session,
    kind: ProactiveKind | str,
    target_date: date,
    conversation_id: str,
    message_id: str | None = None,
    payload: dict | None = None,
) -> ProactiveNotification:
    """记录已发送的主动消息（去重 + 审计）。"""
    kind_value = kind.value if isinstance(kind, ProactiveKind) else kind
    record = ProactiveNotification(
        kind=kind_value,
        target_date=target_date,
        conversation_id=conversation_id,
        message_id=message_id,
        payload=payload or {},
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def add_proactive_message(
    session: Session,
    conversation_id: str,
    content: str,
    kind: ProactiveKind | str,
) -> ConversationMessage:
    """写入一条 assistant 主动消息，tool_events 标记来源。"""
    import json

    kind_value = kind.value if isinstance(kind, ProactiveKind) else kind
    msg = ConversationMessage(
        conversation_id=conversation_id,
        role="assistant",
        content=content,
        tool_events=json.dumps({"proactive_kind": kind_value}, ensure_ascii=False),
    )
    session.add(msg)
    # 更新 conversation.updated_at
    conv = session.get(Conversation, conversation_id)
    if conv is not None:
        conv.updated_at = datetime.now(timezone.utc)
        session.add(conv)
    session.commit()
    session.refresh(msg)
    return msg


def list_daily_messages(
    session: Session, target_date: date
) -> list[ConversationMessage]:
    """获取某日 daily conversation 的全部消息。"""
    conv = find_daily_conversation(session, target_date)
    if conv is None:
        return []
    stmt = (
        select(ConversationMessage)
        .where(ConversationMessage.conversation_id == conv.id)
        .order_by(ConversationMessage.created_at.asc())
    )
    return list(session.exec(stmt).all())


def messages_after(
    session: Session, since_message_id: str | None, tz: str = "Asia/Shanghai"
) -> list[ConversationMessage]:
    """获取所有 daily conversation 中 since 之后的消息。

    since_message_id 为 None 时返回今日（按 tz）的全部 daily 消息。
    用于前端轮询未读主动消息。
    """
    try:
        tzinfo = ZoneInfo(tz)
    except Exception:  # noqa: BLE001
        tzinfo = ZoneInfo("Asia/Shanghai")
    today_local = datetime.now(timezone.utc).astimezone(tzinfo).date()

    if since_message_id:
        # 找到 since 消息的 created_at，返回所有 daily 消息中晚于该时间的
        since_msg = session.get(ConversationMessage, since_message_id)
        if since_msg is None:
            # since 不存在，回退到今日全部
            return list_daily_messages(session, today_local)
        # 拉所有 daily conversation 中 created_at > since 的消息
        prefix = DAILY_CONVERSATION_TITLE_PREFIX
        stmt = (
            select(ConversationMessage)
            .join(Conversation, ConversationMessage.conversation_id == Conversation.id)
            .where(
                Conversation.title.startswith(prefix),
                ConversationMessage.created_at > since_msg.created_at,
            )
            .order_by(ConversationMessage.created_at.asc())
        )
        return list(session.exec(stmt).all())

    # since 为空：返回今日 daily 消息
    return list_daily_messages(session, today_local)
