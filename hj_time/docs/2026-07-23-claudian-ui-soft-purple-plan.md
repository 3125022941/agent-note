# Claudian UI 柔和紫语改版 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the three `lib/presentation/` pages (board / chat / farm) plus the shell and theme under the "柔和紫语" visual direction — soft purple primary, macaron accents, large-radius cards, soft shadows, emoji icons — while fixing the Today/Upcoming filtering bug, unifying button copy to Chinese, and removing build-time side effects. No `domain`/`application`/`data` layer changes.

**Architecture:** All visual work stays inside `lib/presentation/`. Introduce a new `theme.dart` constants module so colors, radii, and gradients live in one place. Pages keep consuming the existing `PlannerController` (ChangeNotifier) via `AnimatedBuilder`; the shell switches from per-build page construction to `IndexedStack`. Derived farm attributes (sunlight/water) are computed in the page from the existing snapshot — no `FarmState` extension. Button copy moves to Chinese; tests that hardcode English copy are updated in lockstep.

**Tech Stack:** Flutter/Dart, existing `flutter_test`, existing `flutter_local_notifications`, existing `intl`. No new dependencies. `provider` and `go_router` remain unused and will be removed from `pubspec.yaml`.

**Spec:** `hj_time/docs/2026-07-23-claudian-ui-soft-purple-design.md`

## Global Constraints

- Work on branch `trae/agent-35nwzh` (already current); keep commits focused, one task per commit.
- Application code lives under `hj_time/apps/claudian_planner`.
- Project documentation lives under `hj_time/docs`.
- Do NOT modify `lib/domain/`, `lib/application/`, `lib/data/`, or `lib/calendar/` — the design contract is presentation-only.
- `FarmState` fields (`nutrients`, `growthStage`, `isVisible`) and `FarmState.rewardForCompletion()` are immutable contracts; derived sunlight/water values are computed in the page.
- `isReadOnly == true` items must keep showing no complete button; `externalRemovedAt != null` items must stay visible.
- Agent reply strings are test-hardcoded and MUST NOT change: `'已加入你的计划。'`, `'这条计划已经存在，我没有重复创建。'`, `'已取消，没有写入计划。'`, `'我刚才没有处理成功，请换个说法再试一次。'`.
- `PlannerController` public API is frozen: `snapshot`, `messages`, `isSendingMessage`, `isConfirmingDraft`, `lastImportMessage`, `submitMessage`, `confirmDraft`, `cancelDraft`, `complete`, `undoLast`, `importCalendar`.
- Use TDD where it makes sense: widget tests for new components come first; pure style swaps (colors, radii) can be verified via golden-less widget tests + manual `flutter run`.
- After each task: `flutter test` must be green and `flutter analyze` must report no errors. Do not advance with red tests or analyzer errors.
- Final task must additionally pass `flutter build linux --debug --no-pub`.
- `pubspec.yaml` removal of `provider`/`go_router`/`cupertino_icons` happens in Task 8, AFTER all code that might transitively reference them is confirmed gone.

---

## File Structure

```text
hj_time/apps/claudian_planner/lib/presentation/theme.dart
  New constants module: color palette, radii, shadows, gradients, emoji map.

hj_time/apps/claudian_planner/lib/main.dart
  Swap ThemeData seed from green to deep purple; wire cardTheme + inputDecorationTheme.

hj_time/apps/claudian_planner/lib/presentation/planner_shell.dart
  IndexedStack page cache + floating capsule bottom nav with emoji icons.

hj_time/apps/claudian_planner/lib/presentation/board_page.dart
  Gradient header, filter chips, four real sections (today/upcoming/inbox/completed),
  card component with type-based color bar + emoji, empty states.

hj_time/apps/claudian_planner/lib/presentation/chat_page.dart
  Asymmetric bubble corners, inline confirmation card, quick-action chips,
  capsule input + gradient send button, move scroll side effect out of build.

hj_time/apps/claudian_planner/lib/presentation/farm_page.dart
  Sky-to-grass gradient, growth-stage emoji, derived sunlight/water/nutrients cards,
  progress bar, weekly achievement card, empty state.

hj_time/apps/claudian_planner/test/presentation/theme_test.dart
  New: assert palette constants and ThemeData primary is purple, card radius 16.

hj_time/apps/claudian_planner/test/presentation/board_filter_test.dart
  New: assert four-section filtering by today/upcoming/inbox/completed.

hj_time/apps/claudian_planner/test/presentation/farm_derived_attributes_test.dart
  New: assert sunlight = completed calendar count, water = completed todo count.

hj_time/apps/claudian_planner/test/smoke_test.dart
  Update: 'Today' → '今日'.

hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart
  Update: 'Send'/'Confirm' → '发送'/'确认'.

hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart
  No change — already Chinese.

hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart
  Update: complete button is no longer TextButton; switch finder to widget type
  matching the new card trailing.

hj_time/apps/claudian_planner/integration_test/planner_flow_test.dart
  Update: 'Send'/'Confirm'/'Complete'/'Undo' → Chinese equivalents.

hj_time/apps/claudian_planner/pubspec.yaml
  Remove provider, go_router, cupertino_icons.
```

---

## Task 1: Introduce theme constants module

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/presentation/theme.dart`
- Test: `hj_time/apps/claudian_planner/test/presentation/theme_test.dart`

**Interfaces:**
- `class ClaudianColors` with static `const Color primary = Color(0xFF8B5CF6)`, `primaryLight = Color(0xFFC4B5FD)`, `primaryUltraLight = Color(0xFFF3E8FF)`, `pink = Color(0xFFFBCFE8)`, `green = Color(0xFFBBF7D0)`, `yellow = Color(0xFFFEF3C7)`, `textPrimary = Color(0xFF1F2937)`, `textSecondary = Color(0xFF9CA3AF)`, `background = Color(0xFFFAFAFA)`, plus section bar colors `todayBar = primary`, `todoBar = Color(0xFFF472B6)`, `upcomingBar = Color(0xFFA5B4FC)`, `completedBar = Color(0xFF34D399)`.
- `class ClaudianRadii` with `const double card = 16`, `chip = 999`, `icon = 12`.
- `class ClaudianGradients` with `LinearGradient pageHeader`, `LinearGradient primaryButton`, `LinearGradient farmBackground`.
- `class ClaudianEmojis` with static maps: `itemTypeEmoji {calendar: '🏃‍♀️', todo: '🛒', memo: '💡'}`, `farmStageEmoji {0: '🌰', 1: '🌱', 2: '🌿', 3: '🌸', 4: '🌻'}`, `farmStageName {0: '种子', 1: '小嫩芽', 2: '小苗', 3: '花苞', 4: '向日葵'}`.
- `class ClaudianShadows` with `BoxShadow card` (`color: primary @ 6%, blurRadius: 12, offset: (0,2)`), `BoxShadow nav` (`color: primary @ 10%, blurRadius: 16, offset: (0,-2)`).

- [ ] **Step 1: Write the failing theme test**

Create `test/presentation/theme_test.dart` asserting each constant equals the spec value, and a helper `buildClaudianTheme()` returns a `ThemeData` whose `colorScheme.primary` is `Color(0xFF8B5CF6)` and `cardTheme.shape` is `RoundedRectangleBorder(borderRadius: BorderRadius.circular(16))`.

- [ ] **Step 2: Implement `theme.dart`**

Create the constants classes and a `ThemeData buildClaudianTheme()` function that uses `ColorScheme.fromSeed(seedColor: ClaudianColors.primary)` plus overridden `cardTheme`, `inputDecorationTheme` (999 radius, primaryUltraLight border), and `navigationBarTheme`.

- [ ] **Step 3: Verify**

`flutter test test/presentation/theme_test.dart` green; `flutter analyze` clean.

- [ ] **Step 4: Commit**

`feat(ui): add Claudian theme constants module`

---

## Task 2: Wire theme into main.dart

**Files:**
- Edit: `hj_time/apps/claudian_planner/lib/main.dart`
- Edit: `hj_time/apps/claudian_planner/test/smoke_test.dart`

**Changes:**
- Replace `ThemeData(colorSchemeSeed: Colors.green, useMaterial3: true)` with `buildClaudianTheme()`.
- Smoke test currently asserts `find.text('Today')`; this task only swaps the theme, the Today label stays English until Task 7. Keep smoke test green.

- [ ] **Step 1: Update main.dart**

Import `presentation/theme.dart` and call `buildClaudianTheme()`.

- [ ] **Step 2: Verify**

`flutter test` green; `flutter analyze` clean. Visually confirm via `flutter run -d linux` that the app launches with purple tint (manual check, record result in commit body).

- [ ] **Step 3: Commit**

`feat(ui): switch app theme to soft purple`

---

## Task 3: Rebuild planner_shell with IndexedStack + capsule nav

**Files:**
- Edit: `hj_time/apps/claudian_planner/lib/presentation/planner_shell.dart`

**Changes:**
- Replace per-build `[BoardPage, ChatPage, FarmPage]` list with fields initialized in `initState` and cached.
- Use `IndexedStack(index: index, children: _pages)` as `Scaffold.body`.
- Replace `NavigationBar` + `NavigationDestination` with a custom floating capsule: `Container` with `ClaudianColors.primaryUltraLight` border, `ClaudianShadows.nav`, `BorderRadius.circular(999)`, holding three emoji + label items. Selected item shows a `Container` with `ClaudianGradients.primaryButton` circle behind the emoji.
- Wrap nav in `SafeArea` + `Padding` so it floats above content.

- [ ] **Step 1: Implement IndexedStack + capsule nav**

Rewrite `planner_shell.dart`. Keep `PlannerShell({required this.controller})` signature unchanged.

- [ ] **Step 2: Verify**

`flutter test` green (no test directly asserts shell internals; smoke test still finds 'Today'). `flutter analyze` clean. Manual run: tab switching preserves scroll/state on each page.

- [ ] **Step 3: Commit**

`feat(ui): IndexedStack page cache + capsule bottom nav`

---

## Task 4: Rebuild board_page with real filtering + cards

**Files:**
- Edit: `hj_time/apps/claudian_planner/lib/presentation/board_page.dart`
- Create: `hj_time/apps/claudian_planner/test/presentation/board_filter_test.dart`

**Changes:**

*Header:*
- Top section with `ClaudianGradients.pageHeader` background (top 40% of viewport).
- Left: date (`intl` `DateFormat('M 月 d 日 · E', 'zh')`) + greeting `今天 🌸`.
- Right: 36px circle with `ClaudianGradients.primaryButton` + 🌱 emoji.

*Filter chips:*
- Horizontal `ListView` of `ChoiceChip`: 全部 / 日程 / 待办 / 已完成.
- State stored as `String? _filter` (null = 全部).

*Sections (the filtering fix):*
Compute four lists from `controller.snapshot.items`:
- `today`: `status == open && scheduledAt != null && scheduledAt.isSameDay(DateTime.now())`
- `upcoming`: `status == open && scheduledAt != null && scheduledAt.isAfter(endOfToday) && scheduledAt.isBefore(now.add(Duration(days: 7)))`
- `inbox`: `status == open && scheduledAt == null`
- `completed`: `status == completed`

Helper `bool _isSameDay(DateTime a, DateTime b)` and `DateTime _endOfToday` computed once per build (cheap).

Render only sections that match the active filter; when filter is 全部, render all four in order 今日 / 即将到来 / 待办 / 已完成 with the spec's left color bars.

*Card component:*
Extract `_PlannerCard` StatelessWidget: white background, `ClaudianRadii.card`, `ClaudianShadows.card`, 3px left color bar by section, 40x40 icon container with type-based gradient + emoji, title 14px bold, subtitle 12px secondary, trailing:
- open + not read-only → 22px circle border `ClaudianColors.primaryLight`, tap calls `controller.complete(item.id)`.
- open + read-only → pink `只读` tag (background `#FCE7F3`, text `#DB2777`).
- completed → 22px filled purple circle with white ✓.

*Empty states:*
Each section, when empty, renders 40px emoji + 13px purple bold title + 11px gray subtitle (see spec §4.6 for copy).

*Source chips:*
- `externalSourceId != null` → small `外部日历` chip.
- `externalRemovedAt != null` → small gray `外部已移除` chip with strikethrough.

- [ ] **Step 1: Write failing board_filter_test.dart**

Pump `BoardPage` with a `PlannerController` backed by a fake `PlannerService` whose snapshot contains: one open calendar item scheduled today, one open calendar item scheduled in 3 days, one open todo with no scheduledAt, one completed todo. Assert `find.text('今日')`, `find.text('即将到来')`, `find.text('待办')`, `find.text('已完成')` all find exactly one widget. Assert today's item appears under 今日, the 3-day item under 即将到来, etc.

- [ ] **Step 2: Implement board_page.dart**

Full rewrite per spec §4. Keep `BoardPage({required this.controller})` signature.

- [ ] **Step 3: Update board_external_event_test.dart**

The test asserts `find.widgetWithText(TextButton, '完成')` findsNothing for read-only items. After rewrite there is no `TextButton` with '完成' — update to assert no tappable complete circle exists (e.g., assert the pink `只读` tag is present instead). Keep the assertion that read-only items show `外部日历` and `只读` chips.

- [ ] **Step 4: Verify**

`flutter test` green (including updated board_external_event_test); `flutter analyze` clean. Manual run: create items with various scheduledAt, confirm four sections render correctly.

- [ ] **Step 5: Commit**

`feat(ui): rebuild board with real filtering + purple cards`

---

## Task 5: Rebuild chat_page with bubbles + inline confirm card

**Files:**
- Edit: `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`
- Edit: `hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart`
- Edit: `hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart` (no change expected, verify)

**Changes:**

*Scroll side-effect fix:*
Remove `_scheduleScrollToBottom()` call from `AnimatedBuilder.builder`. Instead, in `initState`, attach `widget.controller.addListener(_onControllerChanged)`; `_onControllerChanged` posts a frame callback that scrolls to bottom if `_scroll.hasClients` and messages non-empty. Remove listener in `dispose`.

*Time separator:*
When `messages.isNotEmpty`, render a centered `今天` pill at the top of the list (background `ClaudianColors.primaryUltraLight`, 999 radius).

*Bubbles:*
Extract `_MessageBubble`:
- User: `ClaudianGradients.primaryButton` background, white text, `BorderRadius.only(topLeft: 16, topRight: 16, bottomLeft: 16, bottomRight: 0)`, max width 75%.
- Assistant: white background, `ClaudianShadows.card`, `BorderRadius.only(topLeft: 0, topRight: 16, bottomLeft: 16, bottomRight: 16)`, preceded by 36px AI avatar circle with 🌱.
- Avatar only on the LAST consecutive assistant message (skip for chained assistant bubbles).

*Inline confirmation card:*
When `message.draft != null`, render inside the assistant bubble:
- 12px purple bold label `✨ 帮你整理好啦，确认一下：`
- Preview card: `ClaudianColors.primaryUltraLight` background, 12 radius, icon + title + time.
- Button row: 取消 (gray `#F3F4F6` background) + 确认 ✓ (`ClaudianGradients.primaryButton`). Both 10 radius, equal flex.
- When `isConfirming` is true, 确认 button shows `保存中...` and is disabled.

*Quick-action chips (above input):*
Horizontal scroll of three `ActionChip`s: `➕ 新建待办` (focuses input), `📅 导入日历` (calls `controller.importCalendar`), `↩️ 撤销` (calls `controller.undoLast`). Style: white background, 1px `ClaudianColors.primaryLight` border, purple text, 999 radius.

*Input:*
Capsule `Container` (999 radius, white, 1px `ClaudianColors.primaryUltraLight` border, `ClaudianShadows.card`). `TextField` borderless inside. Trailing 36px circle with `ClaudianGradients.primaryButton` and ➤ icon as the send button. When `isSendingMessage`, replace ➤ with a `CircularProgressIndicator` (white, 18px) and disable.

*Last import message:*
Keep rendering `controller.lastImportMessage` but move it above the quick-action chips, styled as a small gray `Align(centerLeft)` text.

*Empty state:*
When `messages.isEmpty`, render centered column: 40px 🌱, 13px purple bold `嗨，我是你的小助手`, 11px gray `试试"明晚 8 点健身"`.

*Copy:*
The existing code already uses `发送` / `确认` / `取消` / `理解中...` in the conversation path. If `chat_page_test.dart` (the older MVP test) asserts English `Send`/`Confirm`, update those finders to `发送`/`确认`. Do NOT change agent reply strings.

- [ ] **Step 1: Audit chat_page_test.dart finders**

Read the file; list every `find.text(...)` and `find.widgetWithText(...)` that uses English copy. If any exist, plan the exact replacement.

- [ ] **Step 2: Implement chat_page.dart**

Full rewrite per spec §5. Keep `ChatPage({required this.controller})` signature.

- [ ] **Step 3: Update chat_page_test.dart finders**

Replace English `Send`/`Confirm` with `发送`/`确认`. If the test asserts `service.createCalls` count, keep that assertion — it tests behavior, not copy.

- [ ] **Step 4: Verify chat_page_conversation_test.dart unchanged**

Run `flutter test test/presentation/chat_page_conversation_test.dart`. It already uses Chinese finders and must pass without edits. If it fails, the rewrite broke a contract — fix the rewrite, not the test.

- [ ] **Step 5: Verify**

`flutter test` green; `flutter analyze` clean. Manual run: send a message, confirm card renders inline, confirm writes, observe scroll-to-bottom still works after the side-effect move.

- [ ] **Step 6: Commit**

`feat(ui): rebuild chat with bubbles + inline confirm + side-effect fix`

---

## Task 6: Rebuild farm_page with derived attributes + progress

**Files:**
- Edit: `hj_time/apps/claudian_planner/lib/presentation/farm_page.dart`
- Create: `hj_time/apps/claudian_planner/test/presentation/farm_derived_attributes_test.dart`

**Changes:**

*Derived attributes (no model change):*
From `controller.snapshot`:
- `sunlight` = `items.where((i) => i.type == ItemType.calendar && i.status == ItemStatus.completed).length`
- `water` = `items.where((i) => i.type == ItemType.todo && i.status == ItemStatus.completed).length`
- `nutrients` = `farm.nutrients` (existing field)

*Background:*
`Container` with `ClaudianGradients.farmBackground`. Decorative ☁️ emojis positioned absolutely (top-left 60px opacity 0.5, bottom-right 32px opacity 0.6).

*Header:*
Centered `🌻 我的小农场` (20px green bold `#166534`) + `完成任务，陪作物一起长大～` (12px `#15803D`).

*Crop display:*
80px emoji from `ClaudianEmojis.farmStageEmoji[farm.growthStage]` (clamp to 4 if higher). Stage name from `farmStageName`. Upgrade hint: if `nutrients < 3`, `再完成 ${3 - nutrients} 项就可以升级啦！`; else `已经是最高阶段啦～`.

*Three attribute cards:*
`Row` of three `Container`s with `rgba(255,255,255,0.7)` + `BackdropFilter` blur, 14 radius, each: emoji (☀️/💧/🌟), label (阳光/水分/养分) 11px, value 14px bold in matching color (`#D97706`/`#0284C7`/`#CA8A04`).

*Progress bar:*
`Container` rgba white 0.7, 16 radius, padding 14. Header row `🌿 成长进度` + `${nutrients} / 3`. Track 8px `ClaudianColors.green` radius 999. Fill `LinearGradient(90deg, #22C55E, #4ADE80)` width `nutrients / 3 * 100%`.

*Weekly achievement:*
`Container` rgba white 0.8, 14 radius, centered: `🎉 本周完成了 N 项任务` (count completed items with `completedAt` in last 7 days; if no `completedAt` field, fall back to total completed count) + subtitle `小嫩芽马上就要开花啦～继续加油！` (or stage-appropriate variant).

*Empty state:*
When `farm.isVisible == false` OR (`growthStage == 0 && nutrients == 0`): render 🌰 60px + `完成任务开始种地吧～` centered. Skip attribute cards and progress bar.

*Visibility toggle:*
Spec `local-planner-mvp.md` mentions a visibility toggle but `FarmState.isVisible` has no controller method to flip it. Do NOT add one (would touch application layer). Just honor `isVisible`: when false, show empty state. Document this limitation in code comment.

- [ ] **Step 1: Write failing farm_derived_attributes_test.dart**

Pump `FarmPage` with a fake controller whose snapshot has: 2 completed calendar items, 1 completed todo, `farm.nutrients = 1`. Assert `find.text('2')` (sunlight), `find.text('1')` (water), `find.text('1')` (nutrients) — or more specific finders if multiple `1`/`2` collide, use `find.byKey` with `ValueKey('sunlight-value')` etc.

- [ ] **Step 2: Implement farm_page.dart**

Full rewrite per spec §6. Keep `FarmPage({required this.controller})` signature.

- [ ] **Step 3: Verify**

`flutter test` green; `flutter analyze` clean. Manual run: complete a few items, confirm attribute counts and progress bar update.

- [ ] **Step 4: Commit**

`feat(ui): rebuild farm with derived attributes + progress bar`

---

## Task 7: Unify copy to Chinese + update remaining tests

**Files:**
- Edit: `hj_time/apps/claudian_planner/test/smoke_test.dart`
- Edit: `hj_time/apps/claudian_planner/integration_test/planner_flow_test.dart`
- Verify: `hj_time/apps/claudian_planner/test/presentation/chat_page_test.dart` (already updated in Task 5)
- Verify: `hj_time/apps/claudian_planner/test/presentation/board_external_event_test.dart` (already updated in Task 4)

**Changes:**
- `smoke_test.dart`: `find.text('Today')` → `find.text('今日')`. (Board label changed in Task 4.)
- `integration_test/planner_flow_test.dart`: `'Send'` → `'发送'`, `'Confirm'` → `'确认'`, `'Complete'` → `'完成'`, `'Undo'` → `'撤销'`. If the integration test also references `'Today'`/`'Upcoming'`/`'Inbox'`/`'Completed'`, update to `今日`/`即将到来`/`待办`/`已完成`.
- Grep the full `test/` and `integration_test/` trees for any remaining English button copy (`Send`, `Confirm`, `Complete`, `Undo`, `Cancel`, `Today`, `Upcoming`, `Inbox`, `Completed`) and update to the Chinese equivalents from spec §9.1. Do NOT touch agent reply strings listed in Global Constraints.

- [ ] **Step 1: Grep for remaining English copy**

`grep -rn "'Send'\|'Confirm'\|'Complete'\|'Undo'\|'Cancel'\|'Today'\|'Upcoming'\|'Inbox'\|'Completed'" test/ integration_test/` and list every hit.

- [ ] **Step 2: Update each hit**

Apply the Chinese replacements. For any hit that is an agent reply string from Global Constraints, leave it alone and note in commit body.

- [ ] **Step 3: Verify**

`flutter test` green (including integration tests if they run in this env; if not, at minimum `flutter test` for unit/widget). `flutter analyze` clean.

- [ ] **Step 4: Commit**

`test: unify button copy to Chinese across tests`

---

## Task 8: Add motion polish + remove unused deps

**Files:**
- Edit: `hj_time/apps/claudian_planner/lib/presentation/planner_shell.dart` (page fade transition)
- Edit: `hj_time/apps/claudian_planner/lib/presentation/board_page.dart` (complete circle tap animation, long-press menu)
- Edit: `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart` (bubble slide-in)
- Edit: `hj_time/apps/claudian_planner/lib/presentation/farm_page.dart` (progress bar AnimatedContainer, upgrade toast)
- Edit: `hj_time/apps/claudian_planner/pubspec.yaml`

**Changes:**

*Motion (keep minimal — explicit AnimationController only where it adds clear value):*
- Shell: wrap `IndexedStack` in `AnimatedSwitcher` with 200ms `FadeTransition` on index change. (If `AnimatedSwitcher` rebuilds children, fall back to a manual `AnimationController` driven by `addListener` on index — prefer the simpler `AnimatedSwitcher` first.)
- Board complete circle: on tap, run a 180ms `AnimationController` that scales the circle 0.8→1.0 and swaps border→filled before calling `controller.complete`. Use `GestureDetector` + `ScaleTransition`.
- Board long-press: `GestureDetector.onLongPress` (500ms) shows an overlay menu via `OverlayEntry` with `ScaleTransition` 0.8→1.0 150ms. Menu items: 编辑 / 复制 / 删除. 编辑 and 复制 are no-ops for now (just dismiss); 删除 calls `controller.complete` (closest existing write op — real delete is out of scope, document in comment).
- Chat bubble: wrap each new bubble in `TweenAnimationBuilder<double>(tween: Tween(0,1), duration: 240ms, builder: ...)` that translates Y by 8→0 and fades opacity 0→1.
- Farm progress bar: `AnimatedContainer(duration: 300ms, curve: Curves.easeOut)` on width change.
- Farm upgrade toast: when `growthStage` increases between rebuilds (track previous value in State), show a `SnackBar` `🎉 {stageName} 升级啦！` for 2s. Use `ScaffoldMessenger.of(context).showSnackBar`.

*pubspec cleanup:*
- Remove `provider: ^6.1.5+1`, `go_router: ^17.3.0`, `cupertino_icons: ^1.0.8`.
- Run `flutter pub get` to refresh `pubspec.lock`.
- Grep `lib/` for any accidental `package:provider/`, `package:go_router/`, `cupertino` references — must be zero.

- [ ] **Step 1: Implement motion in shell + board + chat + farm**

Apply the animations above. Prefer `TweenAnimationBuilder` and `AnimatedContainer` (implicit animations) over manual `AnimationController` where possible to keep code short.

- [ ] **Step 2: Remove unused deps from pubspec.yaml**

Edit `pubspec.yaml`, run `flutter pub get`, grep for accidental imports.

- [ ] **Step 3: Verify all tests still green**

`flutter test` green; `flutter analyze` clean. Animations are visual — manual `flutter run -d linux` smoke check that nothing throws during tab switch / send message / complete item / farm upgrade.

- [ ] **Step 4: Build verification**

`flutter build linux --debug --no-pub` succeeds.

- [ ] **Step 5: Commit**

`feat(ui): add motion polish + remove unused deps`

---

## Final Verification Checklist

- [ ] `flutter test` — all green
- [ ] `flutter analyze` — no errors
- [ ] `flutter build linux --debug --no-pub` — succeeds
- [ ] Manual `flutter run -d linux` — app launches, three tabs switch, board shows four real sections, chat send/confirm works, farm counts update on completion, no console exceptions
- [ ] `grep -rn "package:provider\|package:go_router\|cupertino" lib/` — zero hits
- [ ] `grep -rn "'Send'\|'Confirm'\|'Complete'\|'Undo'\|'Today'\|'Upcoming'\|'Inbox'\|'Completed'" test/ integration_test/` — zero hits (agent reply strings excluded)
- [ ] Spec section coverage: §3 colors ✓ §4 board ✓ §5 chat ✓ §6 farm ✓ §7 nav ✓ §8 motion ✓ §9 copy ✓ §10 constraints ✓

## Out of Scope (deferred)

- Real edit/delete for board cards (long-press menu wires delete to `complete` as a placeholder)
- Farm visibility toggle UI (requires controller method — would touch application layer)
- Cloud sync, multi-calendar bidirectional sync
- Custom font / typography beyond Material 3 defaults
- Golden image tests (visual regressions verified manually this round)
