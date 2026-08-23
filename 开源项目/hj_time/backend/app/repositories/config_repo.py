"""AppConfig repository (key/value runtime config)."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models import AppConfig


def get_config(session: Session, key: str) -> str | None:
    row = session.get(AppConfig, key)
    return row.value if row else None


def set_config(session: Session, key: str, value: str) -> AppConfig:
    row = session.get(AppConfig, key)
    if row is None:
        row = AppConfig(key=key, value=value)
    else:
        row.value = value
        row.updated_at = datetime.now(timezone.utc)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


def all_config(session: Session) -> list[AppConfig]:
    return list(session.exec(select(AppConfig)).all())


def get_config_dict(session: Session) -> dict[str, str]:
    return {row.key: row.value for row in all_config(session)}
