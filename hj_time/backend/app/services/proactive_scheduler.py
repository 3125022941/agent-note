"""Proactive scheduler: 4 个 job 主动写入对话 + 飞书推送。

触发场景：
- morning_briefing: 每日 09:00 (本地) 早间简报
- pre_task: 每分钟扫描未来 15min 的待提醒项 → 写入对话（飞书仍由 reminder_scheduler 负责）
- idle_nudge: 每小时检查，N 小时无对话 + 有 open items 时催办（一天最多 2 次）
- evening_review: 每日 22:00 (本地) 晚间复盘

去重：基于 ProactiveNotification(kind, target_date) 表，跨重启幂等。
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from sqlmodel import Session, select

from app.db import engine
from app.models import Conversation, ConversationMessage, Item, ItemStatus, ProactiveKind, ProactiveNotification
from app.repositories import config_repo, proactive_repo
from app.services import feishu_app_notifier

logger = logging.getLogger(__name__)

DEFAULT_TZ = "Asia/Shanghai"
DEFAULT_MORNING_TIME = "09:00"
DEFAULT_NOON_TIME = "12:00"
DEFAULT_EVENING_TIME = "22:00"
DEFAULT_IDLE_HOURS = 4
MAX_IDLE_NUDGES_PER_DAY = 2

# 首次启动时写入 app_config 的默认值（key 不存在才写）
DEFAULT_CONFIG: dict[str, str] = {
    "proactive_enabled": "true",
    "proactive_tz": DEFAULT_TZ,
    "proactive_morning_time": DEFAULT_MORNING_TIME,
    "proactive_noon_time": DEFAULT_NOON_TIME,
    "proactive_evening_time": DEFAULT_EVENING_TIME,
    "proactive_idle_hours": str(DEFAULT_IDLE_HOURS),
}

_scheduler: BackgroundScheduler | None = None


def _get_tz(session: Session) -> ZoneInfo:
    """时区从 config 读取，默认 Asia/Shanghai。"""
    tz_str = config_repo.get_config(session, "proactive_tz") or DEFAULT_TZ
    try:
        return ZoneInfo(tz_str)
    except Exception:  # noqa: BLE001
        return ZoneInfo(DEFAULT_TZ)


def _is_enabled(session: Session) -> bool:
    val = config_repo.get_config(session, "proactive_enabled")
    if val is None:
        return True  # 默认启用
    return val.lower() in ("1", "true", "yes", "on")


def _parse_hhmm(s: str) -> tuple[int, int]:
    parts = s.strip().split(":")
    if len(parts) != 2:
        return 9, 0
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return 9, 0


def _to_local(naive_utc: datetime, tzinfo: ZoneInfo) -> datetime:
    """DB 读出的 naive datetime（实为 UTC）转本地时区。

    避免直接 .astimezone() 把 naive 当系统本地时间。
    """
    if naive_utc.tzinfo is None:
        naive_utc = naive_utc.replace(tzinfo=timezone.utc)
    return naive_utc.astimezone(tzinfo)


def init_default_config() -> None:
    """首次启动时把 proactive 默认配置写入 app_config（已存在的 key 不覆盖）。"""
    try:
        with Session(engine) as session:
            for key, value in DEFAULT_CONFIG.items():
                if config_repo.get_config(session, key) is None:
                    config_repo.set_config(session, key, value)
    except Exception as e:  # noqa: BLE001
        logger.warning("init_default_config failed: %s", e)


def _send_feishu(session: Session, title: str, content: str) -> None:
    """发飞书卡片，失败静默（不影响对话写入）。"""
    try:
        if feishu_app_notifier.is_configured(session):
            feishu_app_notifier.send(session, title, content)
    except Exception as e:  # noqa: BLE001
        logger.warning("feishu send failed: %s", e)


# ---------- 早间简报 ----------

def _morning_briefing() -> None:
    try:
        with Session(engine) as session:
            if not _is_enabled(session):
                return
            tzinfo = _get_tz(session)
            today = datetime.now(timezone.utc).astimezone(tzinfo).date()

            if proactive_repo.has_sent_today(session, ProactiveKind.morning_briefing, today):
                return  # 已发过

            # 今日 open items（scheduled_at 在今日范围）
            day_start_local = datetime.combine(today, datetime.min.time(), tzinfo=tzinfo)
            day_end_local = day_start_local + timedelta(days=1)
            stmt = select(Item).where(
                Item.status == ItemStatus.open.value,
                Item.scheduled_at.is_not(None),  # type: ignore[union-attr]
                Item.scheduled_at >= day_start_local.astimezone(timezone.utc),
                Item.scheduled_at < day_end_local.astimezone(timezone.utc),
            ).order_by(Item.scheduled_at.asc())
            today_items = list(session.exec(stmt).all())

            # 构造消息
            if today_items:
                lines = [f"- {_to_local(it.scheduled_at, tzinfo):%H:%M} {it.title}" for it in today_items]  # type: ignore[arg-type]
                content = f"🌅 早安老大，今天你有 {len(today_items)} 项安排：\n" + "\n".join(lines)
            else:
                content = "🌸 早安～今天没有固定安排，要不要计划一件想做的事？"

            conv = proactive_repo.get_or_create_daily_conversation(session, today)
            msg = proactive_repo.add_proactive_message(
                session, conv.id, content, ProactiveKind.morning_briefing
            )
            proactive_repo.record_sent(
                session, ProactiveKind.morning_briefing, today,
                conversation_id=conv.id, message_id=msg.id,
                payload={"item_count": len(today_items)},
            )
            _send_feishu(session, "🌅 早间简报", content)
            logger.info("morning_briefing sent: %d items", len(today_items))
    except Exception as e:  # noqa: BLE001
        logger.exception("morning_briefing failed: %s", e)


# ---------- 午间简报 ----------

def _noon_briefing() -> None:
    """午间简报：列出今日剩余（当前时间之后）的 open 安排。"""
    try:
        with Session(engine) as session:
            if not _is_enabled(session):
                return
            tzinfo = _get_tz(session)
            today = datetime.now(timezone.utc).astimezone(tzinfo).date()

            if proactive_repo.has_sent_today(session, ProactiveKind.noon_briefing, today):
                return  # 已发过

            now = datetime.now(timezone.utc)
            day_end_local = datetime.combine(today, datetime.min.time(), tzinfo=tzinfo) + timedelta(days=1)
            # 今日剩余 open items（scheduled_at >= now 且在今日范围内）
            stmt = select(Item).where(
                Item.status == ItemStatus.open.value,
                Item.scheduled_at.is_not(None),  # type: ignore[union-attr]
                Item.scheduled_at >= now,
                Item.scheduled_at < day_end_local.astimezone(timezone.utc),
            ).order_by(Item.scheduled_at.asc())
            upcoming = list(session.exec(stmt).all())

            if upcoming:
                lines = [f"- {_to_local(it.scheduled_at, tzinfo):%H:%M} {it.title}" for it in upcoming]  # type: ignore[arg-type]
                content = f"🌤️ 午安，今天还剩 {len(upcoming)} 项安排：\n" + "\n".join(lines)
            else:
                content = "🌤️ 午安～今天剩下的时间没有固定安排，轻松一下～"

            conv = proactive_repo.get_or_create_daily_conversation(session, today)
            msg = proactive_repo.add_proactive_message(
                session, conv.id, content, ProactiveKind.noon_briefing
            )
            proactive_repo.record_sent(
                session, ProactiveKind.noon_briefing, today,
                conversation_id=conv.id, message_id=msg.id,
                payload={"item_count": len(upcoming)},
            )
            _send_feishu(session, "🌤️ 午间简报", content)
            logger.info("noon_briefing sent: %d upcoming items", len(upcoming))
    except Exception as e:  # noqa: BLE001
        logger.exception("noon_briefing failed: %s", e)


# ---------- 任务前提醒（写入对话） ----------

def _pre_task_reminder() -> None:
    """扫描未来 15min 待提醒项 → 写入对话。

    与 reminder_scheduler 解耦：reminder_scheduler 负责飞书推送（用
    item.reminded_at 去重），本函数仅写入对话消息，用 proactive_notification
    表 (kind, target_date, payload.item_id) 去重，两者互不干扰。
    """
    try:
        with Session(engine) as session:
            if not _is_enabled(session):
                return
            tzinfo = _get_tz(session)
            today = datetime.now(timezone.utc).astimezone(tzinfo).date()

            now = datetime.now(timezone.utc)
            window_end = now + timedelta(minutes=15)
            # 不依赖 item.reminded_at：该字段由 reminder_scheduler 维护（飞书去重）。
            # 本函数用 proactive_notification 表去重，避免与 reminder_scheduler 竞争
            # 同一字段导致对话消息写不进去。
            stmt = select(Item).where(
                Item.status == ItemStatus.open.value,
                Item.scheduled_at.is_not(None),  # type: ignore[union-attr]
                Item.scheduled_at <= window_end,
                Item.scheduled_at >= now,
            )
            due_items = list(session.exec(stmt).all())
            if not due_items:
                return

            # 今日已发过 pre_task 消息的 item_id 集合
            already = list(session.exec(
                select(ProactiveNotification).where(
                    ProactiveNotification.kind == ProactiveKind.pre_task.value,
                    ProactiveNotification.target_date == today,
                )
            ))
            already_ids = {
                (r.payload or {}).get("item_id") for r in already
            }

            conv = proactive_repo.get_or_create_daily_conversation(session, today)
            sent_count = 0
            for item in due_items:
                if item.id in already_ids:
                    continue  # 已写过 pre_task 消息，跳过避免重复
                # item.scheduled_at 从 DB 读出为 naive datetime（实为 UTC），
                # 需先标注 UTC 再转本地时区，否则 .astimezone 会把它当系统本地时间。
                sched = item.scheduled_at
                if sched.tzinfo is None:  # type: ignore[union-attr]
                    sched = sched.replace(tzinfo=timezone.utc)  # type: ignore[union-attr]
                local_time = sched.astimezone(tzinfo)
                content = f"⏰「{item.title}」马上要开始啦（{local_time:%H:%M}）"
                msg = proactive_repo.add_proactive_message(
                    session, conv.id, content, ProactiveKind.pre_task
                )
                proactive_repo.record_sent(
                    session, ProactiveKind.pre_task, today,
                    conversation_id=conv.id, message_id=msg.id,
                    payload={"item_id": item.id, "title": item.title},
                )
                sent_count += 1
            logger.info("pre_task_reminder: sent %d/%d items", sent_count, len(due_items))
    except Exception as e:  # noqa: BLE001
        logger.exception("pre_task_reminder failed: %s", e)


# ---------- 闲置催办 ----------

def _idle_nudge() -> None:
    try:
        with Session(engine) as session:
            if not _is_enabled(session):
                return
            tzinfo = _get_tz(session)
            today = datetime.now(timezone.utc).astimezone(tzinfo).date()

            # 今日已发 idle_nudge 次数
            sent_count = proactive_repo.count_idle_nudges_today(session, today)
            if sent_count >= MAX_IDLE_NUDGES_PER_DAY:
                return

            # 读取配置的闲置小时数
            idle_hours_str = config_repo.get_config(session, "proactive_idle_hours") or str(DEFAULT_IDLE_HOURS)
            try:
                idle_hours = int(idle_hours_str)
            except ValueError:
                idle_hours = DEFAULT_IDLE_HOURS

            now = datetime.now(timezone.utc)
            threshold = now - timedelta(hours=idle_hours)

            # 检查最近 N 小时是否有任何对话消息（user 或 assistant，排除 daily 自身）
            daily_prefix = proactive_repo.DAILY_CONVERSATION_TITLE_PREFIX
            stmt_recent = (
                select(ConversationMessage)
                .join(Conversation, ConversationMessage.conversation_id == Conversation.id)
                .where(
                    ConversationMessage.created_at >= threshold,
                    ~Conversation.title.startswith(daily_prefix),
                )
            )
            recent_user_msgs = list(session.exec(stmt_recent).all())
            if recent_user_msgs:
                return  # 用户最近交互过

            # 当前 open items
            open_count = len(list(session.exec(
                select(Item).where(Item.status == ItemStatus.open.value)
            )))
            if open_count == 0:
                return

            content = f"👋 老大，{open_count} 个待办还在等你，要不要挑一个开始？"
            conv = proactive_repo.get_or_create_daily_conversation(session, today)
            msg = proactive_repo.add_proactive_message(
                session, conv.id, content, ProactiveKind.idle_nudge
            )
            proactive_repo.record_sent(
                session, ProactiveKind.idle_nudge, today,
                conversation_id=conv.id, message_id=msg.id,
                payload={"sequence": sent_count + 1, "open_count": open_count},
            )
            _send_feishu(session, "👋 闲置催办", content)
            logger.info("idle_nudge sent: %d open items", open_count)
    except Exception as e:  # noqa: BLE001
        logger.exception("idle_nudge failed: %s", e)


# ---------- 晚间复盘 ----------

def _evening_review() -> None:
    try:
        with Session(engine) as session:
            if not _is_enabled(session):
                return
            tzinfo = _get_tz(session)
            today = datetime.now(timezone.utc).astimezone(tzinfo).date()

            if proactive_repo.has_sent_today(session, ProactiveKind.evening_review, today):
                return

            day_start_local = datetime.combine(today, datetime.min.time(), tzinfo=tzinfo)
            day_end_local = day_start_local + timedelta(days=1)
            day_start_utc = day_start_local.astimezone(timezone.utc)
            day_end_utc = day_end_local.astimezone(timezone.utc)

            # 今日完成项
            completed_stmt = select(Item).where(
                Item.status == ItemStatus.completed.value,
                Item.completed_at.is_not(None),  # type: ignore[union-attr]
                Item.completed_at >= day_start_utc,
                Item.completed_at < day_end_utc,
            ).order_by(Item.completed_at.asc())
            completed_items = list(session.exec(completed_stmt).all())

            # 今日仍 open 的（含未完成 + 过期）
            open_stmt = select(Item).where(
                Item.status == ItemStatus.open.value,
                Item.scheduled_at.is_not(None),  # type: ignore[union-attr]
                Item.scheduled_at < day_end_utc,
            )
            open_items = list(session.exec(open_stmt).all())

            if completed_items:
                titles = "、".join(it.title for it in completed_items[:5])
                more = f" 等 {len(completed_items)} 项" if len(completed_items) > 5 else ""
                content = f"🌙 今日复盘：完成 {len(completed_items)} 项（{titles}{more}）"
            else:
                content = "🌙 今日复盘：今天还没完成事项，早点休息吧～"
            if open_items:
                content += f"\n还有 {len(open_items)} 项未完成，要挪到明天吗？"

            conv = proactive_repo.get_or_create_daily_conversation(session, today)
            msg = proactive_repo.add_proactive_message(
                session, conv.id, content, ProactiveKind.evening_review
            )
            proactive_repo.record_sent(
                session, ProactiveKind.evening_review, today,
                conversation_id=conv.id, message_id=msg.id,
                payload={"completed": len(completed_items), "open": len(open_items)},
            )
            _send_feishu(session, "🌙 晚间复盘", content)
            logger.info("evening_review sent: %d completed, %d open",
                        len(completed_items), len(open_items))
    except Exception as e:  # noqa: BLE001
        logger.exception("evening_review failed: %s", e)


# ---------- 调度器 ----------

def start_scheduler() -> BackgroundScheduler:
    """启动后台调度器（idempotent）。"""
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    # 从数据库读配置（一次）
    try:
        with Session(engine) as session:
            tz_str = config_repo.get_config(session, "proactive_tz") or DEFAULT_TZ
            morning = config_repo.get_config(session, "proactive_morning_time") or DEFAULT_MORNING_TIME
            noon = config_repo.get_config(session, "proactive_noon_time") or DEFAULT_NOON_TIME
            evening = config_repo.get_config(session, "proactive_evening_time") or DEFAULT_EVENING_TIME
    except Exception:  # noqa: BLE001
        tz_str, morning, noon, evening = (
            DEFAULT_TZ, DEFAULT_MORNING_TIME, DEFAULT_NOON_TIME, DEFAULT_EVENING_TIME,
        )

    m_h, m_m = _parse_hhmm(morning)
    n_h, n_m = _parse_hhmm(noon)
    e_h, e_m = _parse_hhmm(evening)

    _scheduler = BackgroundScheduler(timezone=tz_str)
    _scheduler.add_job(
        _morning_briefing,
        trigger="cron",
        hour=m_h, minute=m_m,
        id="proactive_morning",
        replace_existing=True,
    )
    _scheduler.add_job(
        _noon_briefing,
        trigger="cron",
        hour=n_h, minute=n_m,
        id="proactive_noon",
        replace_existing=True,
    )
    _scheduler.add_job(
        _pre_task_reminder,
        trigger="interval",
        minutes=1,
        id="proactive_pre_task",
        replace_existing=True,
    )
    _scheduler.add_job(
        _idle_nudge,
        trigger="interval",
        hours=1,
        id="proactive_idle",
        replace_existing=True,
    )
    _scheduler.add_job(
        _evening_review,
        trigger="cron",
        hour=e_h, minute=e_m,
        id="proactive_evening",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        "proactive scheduler started (tz=%s, morning=%02d:%02d, noon=%02d:%02d, evening=%02d:%02d)",
        tz_str, m_h, m_m, n_h, n_m, e_h, e_m,
    )
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("proactive scheduler stopped")


# ---------- 手动触发（测试用） ----------

def run_morning_briefing() -> None:
    _morning_briefing()


def run_noon_briefing() -> None:
    _noon_briefing()


def run_pre_task_reminder() -> None:
    _pre_task_reminder()


def run_idle_nudge() -> None:
    _idle_nudge()


def run_evening_review() -> None:
    _evening_review()
