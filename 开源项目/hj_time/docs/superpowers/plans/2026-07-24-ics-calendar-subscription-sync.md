# ICS Calendar Subscription Sync Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build read-only automatic sync for saved ICS calendar subscription URLs.

**Architecture:** Add a `CalendarSource` SQLModel table and REST API under `/calendar/sources`. Implement a sync service that reuses existing ICS fetch/parse code, upserts imported events into `Item`, and records sync status. Add a lightweight scheduler that periodically syncs enabled due sources on FastAPI startup.

**Tech Stack:** Python 3.12, FastAPI, SQLModel, APScheduler, httpx, icalendar, pytest, respx.

## Global Constraints

- Use ICS subscription URLs only; do not add OAuth or two-way calendar mutation.
- Imported events remain read-only `Item` records with `source = external_calendar`.
- Upsert identity is `(external_source_id, external_event_id)`.
- Events without UID are skipped during automatic sync.
- Missing events are marked with `external_removed_at`; do not hard-delete imported items.
- Existing one-off `/calendar/import` behavior remains available.

---

## File Structure

- Create `backend/app/models/calendar_source.py`: SQLModel table for saved ICS subscriptions.
- Modify `backend/app/models/__init__.py`: register and export `CalendarSource`.
- Create `backend/app/repositories/calendar_source_repo.py`: CRUD and due-source queries.
- Modify `backend/app/schemas/api.py`: request/response schemas for calendar sources and sync result.
- Create `backend/app/services/calendar_sync_service.py`: fetch, parse, upsert, removed-marking, status recording.
- Create `backend/app/services/calendar_sync_scheduler.py`: APScheduler wrapper for due-source sync.
- Modify `backend/app/routes/calendar_import.py`: add `/calendar/sources` routes beside existing manual import.
- Modify `backend/app/main.py`: start/stop the calendar sync scheduler with the existing reminder scheduler.
- Create `backend/tests/test_calendar_sources.py`: API and service coverage for source CRUD and sync behavior.

## Task 1: Calendar Source Model And API

**Files:**
- Create: `backend/app/models/calendar_source.py`
- Create: `backend/app/repositories/calendar_source_repo.py`
- Modify: `backend/app/models/__init__.py`
- Modify: `backend/app/schemas/api.py`
- Modify: `backend/app/routes/calendar_import.py`
- Test: `backend/tests/test_calendar_sources.py`

**Interfaces:**
- Produces: `CalendarSource`, `calendar_source_repo.create_source(session, req)`, `calendar_source_repo.list_sources(session)`, `calendar_source_repo.update_source(session, source_id, req)`, `calendar_source_repo.disable_source(session, source_id)`.

- [ ] **Step 1: Write failing API tests**

Add tests that create a source, list it, patch it disabled, and delete it as a disable operation.

Run: `cd backend && uv run pytest tests/test_calendar_sources.py -v`
Expected: FAIL because `CalendarSource` and `/calendar/sources` do not exist.

- [ ] **Step 2: Implement model, schemas, repository, and routes**

Add a SQLModel table with defaults: `enabled=True`, `sync_interval_minutes=30`, `days_back=7`, `days_ahead=30`. Add Pydantic schemas `CalendarSourceCreate`, `CalendarSourceUpdate`, and `CalendarSourceOut`. Add CRUD routes under `/calendar/sources`.

- [ ] **Step 3: Verify Task 1**

Run: `cd backend && uv run pytest tests/test_calendar_sources.py -v`
Expected: source CRUD tests pass.

## Task 2: Immediate ICS Sync Service

**Files:**
- Modify: `backend/app/services/calendar_sync_service.py`
- Modify: `backend/app/routes/calendar_import.py`
- Modify: `backend/tests/test_calendar_sources.py`

**Interfaces:**
- Consumes: `CalendarSource`.
- Produces: `sync_source(session, source, now=None) -> CalendarSyncResult`.

- [ ] **Step 1: Write failing sync tests**

Add tests for immediate sync creating read-only items, re-sync updating existing items without duplicates, missing events marking `external_removed_at`, and failed fetch storing `last_sync_status = "error"`.

Run: `cd backend && uv run pytest tests/test_calendar_sources.py -v`
Expected: FAIL because sync service and route do not exist.

- [ ] **Step 2: Implement sync service and route**

Implement `CalendarSyncResult` with counts `added`, `updated`, `removed`, `skipped`, `total_parsed`. Reuse `fetch_ics()` and `parse_ics()`. Upsert by source ID and UID. Set `last_imported_at`, clear `external_removed_at` on present events, and update source sync status.

- [ ] **Step 3: Verify Task 2**

Run: `cd backend && uv run pytest tests/test_calendar_sources.py -v`
Expected: all calendar source tests pass.

## Task 3: Background Sync Scheduler

**Files:**
- Create: `backend/app/services/calendar_sync_scheduler.py`
- Modify: `backend/app/main.py`
- Modify: `backend/tests/test_calendar_sources.py`

**Interfaces:**
- Consumes: `calendar_source_repo.list_due_sources(session, now)`.
- Produces: `start_scheduler()`, `shutdown_scheduler()`, `_scan_and_sync()`.

- [ ] **Step 1: Write failing scheduler tests**

Add tests that due enabled sources are synced and disabled sources are skipped by `_scan_and_sync()`.

Run: `cd backend && uv run pytest tests/test_calendar_sources.py -v`
Expected: FAIL because scheduler does not exist.

- [ ] **Step 2: Implement scheduler and lifespan wiring**

Create an APScheduler job that runs each minute, selects enabled sources whose `last_synced_at` is missing or older than `sync_interval_minutes`, and calls `sync_source()`. Start it in `main.py` lifespan and shut it down on exit.

- [ ] **Step 3: Verify Task 3 and full backend**

Run: `cd backend && uv run pytest tests/test_calendar_sources.py -v`
Expected: calendar source tests pass.

Run: `cd backend && uv run pytest`
Expected: full backend test suite passes.

