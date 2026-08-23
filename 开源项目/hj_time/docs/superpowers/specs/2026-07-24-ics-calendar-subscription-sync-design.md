# ICS Calendar Subscription Sync Design

## Goal

Make calendar import automatic for read-only ICS subscription URLs. A user can save an ICS URL once, trigger an immediate sync, and let the backend periodically refresh events without OAuth or write access to the external calendar.

## Scope

This design covers backend persistence, APIs, sync behavior, and tests. It does not add OAuth, two-way sync, account linking, or external calendar mutation. Existing one-off `/calendar/import` behavior remains available.

## User Flow

1. User adds a subscription with a display name and `ics_url`.
2. Backend stores the source as enabled.
3. User can call an immediate sync endpoint to import events right away.
4. Background sync periodically refreshes enabled sources.
5. Imported calendar items appear in existing board/chat APIs as read-only `external_calendar` items.

## Data Model

Add `CalendarSource` with:

- `id`: UUID string primary key.
- `name`: user-facing label.
- `ics_url`: subscription URL.
- `enabled`: defaults to true.
- `sync_interval_minutes`: defaults to 30.
- `days_back`: defaults to 7.
- `days_ahead`: defaults to 30.
- `last_synced_at`: timestamp of last attempted sync.
- `last_sync_status`: `success` or `error`, nullable before first sync.
- `last_sync_error`: short error text for failed sync.
- `created_at`, `updated_at`.

Existing `Item` fields are used for imported events:

- `source = external_calendar`
- `external_source_id = CalendarSource.id`
- `external_event_id = VEVENT UID`
- `is_read_only = true`
- `last_imported_at = sync timestamp`
- `external_removed_at = timestamp` when an event disappears from a later sync window

## Sync Rules

The sync service fetches the source URL, parses ICS events in the configured window, and upserts by `(external_source_id, external_event_id)`.

For each parsed event:

- If no matching item exists, create a read-only calendar item.
- If a matching item exists, update title, schedule time, duration, timezone, and clear `external_removed_at`.
- Always set `last_imported_at` to the current sync timestamp.

For previously imported items in the same source and sync window:

- If their `external_event_id` is absent from the latest ICS payload, mark `external_removed_at`.
- Do not hard-delete user-visible items in this first version.

Events without a UID are skipped because stable update identity is required for automatic sync.

## API

Add routes under `/calendar/sources`:

- `POST /calendar/sources`: create a source with `name`, `ics_url`, optional sync window and interval.
- `GET /calendar/sources`: list sources and last sync status.
- `PATCH /calendar/sources/{id}`: update name, URL, enabled flag, interval, or sync window.
- `DELETE /calendar/sources/{id}`: disable the source. Imported items remain read-only records.
- `POST /calendar/sources/{id}/sync`: run an immediate sync and return counts.

Sync response includes `added`, `updated`, `removed`, `skipped`, and `total_parsed`.

## Background Scheduler

Add a calendar sync scheduler similar to the reminder scheduler. On startup it runs every minute, finds enabled sources due for sync based on `last_synced_at + sync_interval_minutes`, and syncs them. Failures update source status and log details without crashing the app.

## Error Handling

- Invalid URL or fetch failure returns a sync error and stores `last_sync_status = error`.
- ICS parse failure returns a sync error and stores the parser message.
- One failed source does not block other sources.
- Sync never mutates external calendars.

## Testing

Add focused backend tests for:

- Creating and listing calendar sources.
- Immediate sync creates read-only items.
- Re-sync updates existing events instead of duplicating them.
- Missing events are marked `external_removed_at`.
- Disabled sources are skipped by background due-source scanning.
- Failed fetch/parse records error status.

