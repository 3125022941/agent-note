"""Migrate data from the Flutter app into the Claudian backend SQLite DB.

Usage (run from the backend directory):

    uv run python scripts/migrate_from_flutter.py --input path/to/snapshot.json
    uv run python scripts/migrate_from_flutter.py --input snapshot.json --db ~/.claudian/claudian.db
    uv run python scripts/migrate_from_flutter.py --input snapshot.json --dry-run

Expected input JSON (produced by Flutter `PlannerSnapshot.toJson()`):

    {
      "items": [
        {
          "id": "...",
          "type": "todo|calendar|memo",
          "title": "...",
          "scheduledAt": "2026-07-23T21:00:00.000",   // ISO8601 or null
          "durationMinutes": 60,                        // int or null
          "timeZone": "Asia/Shanghai",                  // str or null
          "priority": 1,                                // int or null
          "recurrence": null,
          "status": "open|completed",
          "tags": ["..."],
          "createdAt": "...",
          "updatedAt": "...",
          "sourceConversationId": null,
          "externalSourceId": null,
          "externalEventId": null,
          "isReadOnly": false,
          "lastImportedAt": null,
          "externalRemovedAt": null
        }
      ],
      "farm": {"nutrients": 2, "growthStage": 1, "isVisible": true},
      "operations": [...]   // ignored: backend operation log has a different shape
    }

The script is idempotent: existing item ids are skipped (not overwritten).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine, select

# Ensure the backend package is importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import FarmState, Item, ItemSource, ItemStatus, ItemType  # noqa: E402


def _parse_dt(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    text = str(value)
    # Flutter's toIso8601String() may omit timezone offset; fromisoformat handles both.
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _coerce_enum(value: object, allowed: dict[str, str], default: str) -> str:
    if value is None:
        return default
    text = str(value)
    return allowed.get(text, default)


def _map_item(raw: dict) -> Item:
    """Map a Flutter PlannerItem JSON (camelCase) to the backend Item model."""
    external_source_id = raw.get("externalSourceId")
    source = (
        ItemSource.external_calendar.value
        if external_source_id
        else ItemSource.user.value
    )
    return Item(
        id=str(raw["id"]),
        type=_coerce_enum(
            raw.get("type"),
            {e.value: e.value for e in ItemType},
            ItemType.todo.value,
        ),
        title=str(raw.get("title", "")),
        scheduled_at=_parse_dt(raw.get("scheduledAt")),
        duration_minutes=raw.get("durationMinutes"),
        time_zone=raw.get("timeZone"),
        priority=raw.get("priority"),
        recurrence=raw.get("recurrence"),
        status=_coerce_enum(
            raw.get("status"),
            {e.value: e.value for e in ItemStatus},
            ItemStatus.open.value,
        ),
        tags=list(raw.get("tags") or []),
        created_at=_parse_dt(raw.get("createdAt")) or datetime.utcnow(),
        updated_at=_parse_dt(raw.get("updatedAt")) or datetime.utcnow(),
        source_conversation_id=raw.get("sourceConversationId"),
        source=source,
        external_source_id=external_source_id,
        external_event_id=raw.get("externalEventId"),
        is_read_only=bool(raw.get("isReadOnly", False)),
        last_imported_at=_parse_dt(raw.get("lastImportedAt")),
        external_removed_at=_parse_dt(raw.get("externalRemovedAt")),
    )


def _load_snapshot(path: Path) -> tuple[list[dict], dict | None]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data, None
    if isinstance(data, dict) and "items" in data:
        return list(data["items"]), data.get("farm")
    raise ValueError(
        "Input JSON must be a list of items or a snapshot object with an 'items' key."
    )


def migrate(input_path: Path, db_path: str | None, dry_run: bool) -> None:
    items_raw, farm_raw = _load_snapshot(input_path)

    db_url = f"sqlite:///{db_path}" if db_path else None
    if db_url is None:
        # Fall back to the app's configured engine so we migrate into the live DB.
        from app.db import engine as engine
    else:
        engine = create_engine(db_url, connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        existing_ids = {row[0] for row in session.exec(select(Item.id)).all()}
        added = 0
        skipped = 0
        for raw in items_raw:
            if not isinstance(raw, dict) or "id" not in raw:
                continue
            if str(raw["id"]) in existing_ids:
                skipped += 1
                continue
            if not dry_run:
                session.add(_map_item(raw))
                session.commit()
            added += 1

        farm_updated = False
        if farm_raw and not dry_run:
            farm = session.get(FarmState, 1)
            if farm is None:
                farm = FarmState(id=1)
                session.add(farm)
            farm.nutrients = int(farm_raw.get("nutrients", 0))
            farm.growth_stage = int(farm_raw.get("growthStage", 0))
            farm.is_visible = bool(farm_raw.get("isVisible", True))
            session.add(farm)
            session.commit()
            farm_updated = True

    prefix = "[dry-run] " if dry_run else ""
    print(f"{prefix}迁移完成：新增 {added} 项，跳过已存在 {skipped} 项，"
          f"农场状态{'已更新' if farm_updated else '未更新（无 farm 字段或 dry-run）'}。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate Flutter snapshot to backend DB.")
    parser.add_argument("--input", required=True, help="Path to exported snapshot JSON.")
    parser.add_argument("--db", default=None, help="Target SQLite file path. "
                        "Defaults to the app's configured CLAUDIAN_DB_PATH.")
    parser.add_argument("--dry-run", action="store_true", help="Do not write anything.")
    args = parser.parse_args()

    input_path = Path(args.input).expanduser()
    if not input_path.is_file():
        sys.exit(f"输入文件不存在：{input_path}")

    migrate(input_path, args.db, args.dry_run)


if __name__ == "__main__":
    main()
