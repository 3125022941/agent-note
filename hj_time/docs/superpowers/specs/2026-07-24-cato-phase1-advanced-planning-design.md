# CATO Phase 1 Advanced Planning Design

## Scope

Build the first-stage feature set from the CATO feature poster:

1. Important item strong reminders
2. Long-term plan continuous progress
3. Difficult task step breakdown
4. Pomodoro focus timer

Phase 1 deliberately excludes the poster's remaining two features:

- Desktop super board
- Multiple cat persona unlocks

Those belong to Phase 2, after the underlying planning and focus data is stable.

## Product Principles

CATO remains an agent-first planner. Conversation is the primary input surface: the user can say things like "帮我追杀期末复习", "这个月读完100页书", "帮我拆一下做PPT", or "开始专注背单词25分钟". The app should also expose direct controls where conversation alone is too weak, especially for starting, pausing, and completing a focus timer.

The implementation should avoid local natural-language rules as the fallback brain. The Agent should interpret user intent and call explicit tools. Local code owns persistence, validation, timers, reminders, and UI state.

## Feature Design

### 1. Strong Reminders

Planner items gain reminder behavior beyond the existing one-shot `reminded_at` field.

New item concepts:

- `reminder_level`: `normal` or `strong`
- `reminder_state`: `idle`, `scheduled`, `reminding`, `snoozed`, `stopped`
- `reminder_next_at`: next reminder attempt time
- `reminder_last_sent_at`: last sent time
- `reminder_count`: number of sent reminders

When the user marks an item as important, urgent, "强提醒", "追杀", or equivalent intent, the Agent sets `reminder_level=strong`. A strong reminder does not stop after the first push unless the item is completed, postponed, or cancelled. If the item is still open after the initial reminder, the scheduler creates follow-up attempts using a conservative interval such as 10 minutes. Follow-ups should be capped per item per day to prevent spam; the cap should be configurable.

The existing Feishu personal bot remains the only reminder delivery channel. There is still no group webhook fallback.

### 2. Long-Term Plans

Add a first-class `Goal` model for plans that span days or weeks.

Goal fields:

- `id`
- `title`
- `description`
- `status`: `active`, `paused`, `completed`, `cancelled`
- `start_at`
- `target_at`
- `progress_current`
- `progress_target`
- `progress_unit`
- `cadence`: `daily`, `weekly`, or `manual`
- `next_review_at`
- `created_at`
- `updated_at`

Add `Milestone` records linked to a goal.

Milestone fields:

- `id`
- `goal_id`
- `title`
- `due_at`
- `status`
- `sort_order`

Items can optionally link to a goal with `goal_id`. This lets CATO turn a long-term plan into immediate next actions while preserving the larger plan context.

Agent behaviors:

- Create a goal from natural language.
- Ask for missing measurable details when needed.
- Update progress from conversation, such as "今天读到第35页".
- Suggest the next action based on due date, progress gap, and open items.
- Create or update milestones when the user asks for a phased plan.

### 3. Difficult Task Breakdown

Task breakdown uses parent-child planner items in Phase 1 instead of adding a separate breakdown table:

- Add `parent_item_id` to `Item`.
- Add `goal_id` to `Item`.
- Add optional `sort_order` for ordered steps.

The Agent gets a `break_down_task` tool that can:

- Create a parent item if one does not already exist.
- Create 3-7 child todo items with concrete action verbs.
- Optionally attach those child items to a goal.
- Preserve order for display.

Good breakdown output should be actionable, small, and bounded. For example, "帮我拆解一下做PPT" should produce steps like "确认主题和听众", "列出3-5页大纲", "收集素材", "制作第一页", and "检查格式". It should not create vague steps like "开始做PPT".

### 4. Pomodoro Focus Timer

Add `FocusSession` as a first-class model.

Fields:

- `id`
- `title`
- `status`: `running`, `paused`, `completed`, `cancelled`
- `duration_minutes`
- `remaining_seconds`
- `started_at`
- `paused_at`
- `completed_at`
- `item_id`
- `goal_id`
- `created_at`
- `updated_at`

The backend stores focus session state. The Flutter client computes the live countdown locally from the persisted timestamps, then syncs state transitions back through API calls. This keeps the UI responsive while still making the session recoverable after app restart.

Entry points:

- Conversation: "开始专注背单词25分钟"
- Manual UI: lightweight timer panel with title, duration, start, pause, resume, complete, cancel

Completion behavior:

- Completing a focus session records history.
- If linked to an item, the app can offer to mark the item complete, but should not automatically complete it unless the user explicitly asks.
- If linked to a goal, the session contributes to goal context, but progress numbers still require explicit user update unless the goal unit is time.

## Backend Architecture

Add models and repositories:

- `Goal`
- `Milestone`
- `FocusSession`
- Extend `Item` with `goal_id`, `parent_item_id`, `sort_order`, and reminder fields.

Add API routes:

- `/goals`
- `/goals/{id}/milestones`
- `/focus-sessions`
- Item update fields for strong reminder and parent/goal linking

Add Agent tools:

- `create_goal`
- `update_goal_progress`
- `create_milestone`
- `break_down_task`
- `set_strong_reminder`
- `start_focus_session`
- `pause_focus_session`
- `resume_focus_session`
- `complete_focus_session`
- `cancel_focus_session`

The Agent prompt should explicitly explain these tools and prefer using them over plain prose when the user is asking CATO to remember, track, remind, break down, or time something.

## Frontend Architecture

Keep the existing three-tab shell for Phase 1:

- Board
- Chat
- Farm

Enhance existing pages:

- Chat page: render tool events in user-friendly language for strong reminders, goals, breakdown steps, and focus sessions.
- Board page: show strong reminder badges, parent/child steps, goal labels, and a compact active focus banner.
- Farm page: no major feature work in Phase 1 beyond continuing to reward completed tasks.

Add reusable widgets:

- `FocusTimerPanel`
- `GoalProgressCard`
- `StrongReminderBadge`
- `TaskStepList`

The timer panel should support both active session display and manual start. It should be compact enough to appear in the board or chat context without becoming a full new page.

## Reminder Scheduler Behavior

The scheduler should scan:

- Normal reminders: existing one-shot behavior
- Strong reminders: repeated follow-ups while the item remains open

Stop conditions:

- Item status becomes `completed`
- Item is deleted
- Item is rescheduled and `reminder_next_at` moves to the new time
- User cancels or stops reminder through Agent/tool/API

The scheduler should mark failed delivery attempts to avoid tight loops. It should not use group webhook fallback.

## Data Flow

Conversation example:

1. User: "这个月读完100页的书，每天提醒我推进"
2. Agent calls `create_goal`
3. Agent calls `create_milestone` or creates next-action items
4. Backend persists goal, milestones, and linked items
5. Flutter refreshes snapshot and shows progress card / board labels

Pomodoro example:

1. User: "开始专注背单词25分钟"
2. Agent calls `start_focus_session`
3. Backend persists a running session
4. Flutter receives stream event, refreshes active focus session
5. Timer panel counts down locally
6. User completes or cancels from UI or chat

## Error Handling

- If Feishu personal bot is not configured, strong reminders remain scheduled but delivery logs a skipped attempt. The UI should expose that reminder delivery needs configuration when relevant.
- If the Agent lacks enough details for a long-term plan, it should ask one clear question instead of inventing a target date or progress metric.
- If a focus session is already running, starting another one should ask whether to stop the current one or continue it.
- If a breakdown target already has child steps, Agent should update or append only after confirming intent.

## Testing Plan

Backend tests:

- Models serialize and default correctly.
- Goal and milestone repositories create/update/list.
- Focus session transitions enforce valid state changes.
- Strong reminder scheduler repeats only while open and stops on completion/cancel/reschedule.
- Agent tools create correct records and return usable JSON.

Frontend tests:

- Chat page displays new tool events in CATO style.
- Board renders strong reminder badges and task steps.
- Timer panel starts, pauses, resumes, completes, and handles reload state.
- Goal progress card renders current/target progress and next action.

Integration smoke:

- Conversation creates a strong reminder.
- Conversation creates a measurable long-term goal.
- Conversation breaks down a task into child items.
- Conversation starts a focus session and UI can complete it.

## Rollout

Implement in vertical slices:

1. Schema/API foundation for goals, child items, reminders, and focus sessions
2. Agent tools and prompt updates
3. Flutter domain/API/controller wiring
4. UI widgets and board/chat integration
5. Reminder scheduler polish and end-to-end verification

This order keeps each capability testable before layering the next UI polish step.
