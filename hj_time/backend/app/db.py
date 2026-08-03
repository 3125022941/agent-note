"""SQLModel engine and session helpers."""
from __future__ import annotations

import logging
from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine, text

from app.config import get_settings

logger = logging.getLogger(__name__)

_settings = get_settings()
_db_url = _settings.effective_database_url
_connect_args = {"check_same_thread": False} if _db_url.startswith("sqlite") else {}
engine = create_engine(
    _db_url,
    echo=False,
    connect_args=_connect_args,
)


def init_db() -> None:
    """Create all tables. Called on lifespan startup."""
    # Import models so SQLModel registers them before create_all.
    from app import models  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _migrate_columns()


def _migrate_columns() -> None:
    """SQLite 不会自动 ALTER TABLE 加列，手动补齐。

    幂等：列已存在则跳过。
    """
    _ensure_column("items", "completed_at", "DATETIME")
    _ensure_column("items", "reminded_at", "DATETIME")


def _ensure_column(table: str, column: str, ddl_type: str) -> None:
    try:
        with Session(engine) as session:
            # SQLite: PRAGMA table_info(<table>) 返回列信息
            rows = session.exec(text(f"PRAGMA table_info({table})")).all()  # type: ignore[arg-type]
            existing = {r[1] for r in rows} if rows else set()
            if column in existing:
                return
            session.exec(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))  # type: ignore[arg-type]
            session.commit()
            logger.info("migrate: added column %s.%s", table, column)
    except Exception as e:  # noqa: BLE001
        logger.warning("migrate %s.%s failed: %s", table, column, e)


def backfill_completed_at() -> None:
    """回填历史 completed items 的 completed_at = updated_at。幂等。"""
    try:
        with Session(engine) as session:
            stmt = text(
                "UPDATE items SET completed_at = updated_at "
                "WHERE status = 'completed' AND completed_at IS NULL"
            )
            result = session.exec(stmt)  # type: ignore[arg-type]
            session.commit()
            if result.rowcount:  # type: ignore[attr-defined]
                logger.info("backfill completed_at: %d rows", result.rowcount)  # type: ignore[attr-defined]
    except Exception as e:  # noqa: BLE001
        logger.warning("backfill completed_at failed: %s", e)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
