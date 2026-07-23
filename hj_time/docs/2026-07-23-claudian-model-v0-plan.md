# Claudian Planner Model v0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a first OpenAI-backed conversation interpreter while fixing the current stale confirmation and rigid-local-parser interaction problems.

**Architecture:** Keep `ConversationInterpreter` as the boundary. Add an OpenAI interpreter and a fallback wrapper; keep all writes behind the existing confirmation step. Fix stale confirmation cards by making conversation messages copyable and clearing draft cards whenever a new message, confirmation, or cancellation changes the active draft.

**Tech Stack:** Flutter, Dart, OpenAI Responses API over `dart:io` `HttpClient`, local rule fallback, Flutter widget tests.

## Global Constraints

- Do not persist data without explicit user confirmation.
- Do not commit API keys or secrets.
- If `OPENAI_API_KEY` is missing or the model call fails, fall back to the local rule interpreter.
- Prefer `gpt-5.6-terra` for MVP model calls.
- Keep documentation under `hj_time/docs`.

---

### Task 1: Fix stale confirmation cards and local vague-date interaction

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/application/conversation_message.dart`
- Modify: `hj_time/apps/claudian_planner/lib/application/planner_controller.dart`
- Modify: `hj_time/apps/claudian_planner/lib/application/draft_parser.dart`
- Modify: `hj_time/apps/claudian_planner/lib/presentation/chat_page.dart`
- Test: `hj_time/apps/claudian_planner/test/application/planner_controller_conversation_test.dart`
- Test: `hj_time/apps/claudian_planner/test/application/draft_parser_chinese_test.dart`
- Test: `hj_time/apps/claudian_planner/test/presentation/chat_page_conversation_test.dart`

**Interfaces:**
- Produce: `ConversationMessage.copyWith({DraftReady? draft, bool clearDraft})`
- Produce: controller behavior that keeps only the current draft card actionable.

- [ ] Write failing tests for stale draft card cleanup and vague-date todo fallback.
- [ ] Run targeted tests and verify they fail.
- [ ] Add `copyWith`, clear draft cards in controller state transitions, parse vague date-period messages as todos preserving the date phrase.
- [ ] Add chat auto-scroll after message changes.
- [ ] Run targeted tests and commit.

### Task 2: Add model interpreter contracts and fallback wrapper

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/application/model_json_client.dart`
- Create: `hj_time/apps/claudian_planner/lib/application/openai_conversation_interpreter.dart`
- Create: `hj_time/apps/claudian_planner/lib/application/fallback_conversation_interpreter.dart`
- Test: `hj_time/apps/claudian_planner/test/application/openai_conversation_interpreter_test.dart`
- Test: `hj_time/apps/claudian_planner/test/application/fallback_conversation_interpreter_test.dart`

**Interfaces:**
- Produce: `abstract interface class ModelJsonClient { Future<String> completeJson({required String instructions, required String userText, required Map<String, Object?> schema}); }`
- Produce: `OpenAiConversationInterpreter(client, now, timeZone)` implementing `ConversationInterpreter`.
- Produce: `FallbackConversationInterpreter(primary, fallback)` implementing `ConversationInterpreter`.

- [ ] Write failing tests for model JSON success, model clarification, invalid JSON failure, and fallback behavior.
- [ ] Run targeted tests and verify they fail.
- [ ] Implement model interpreter and fallback wrapper.
- [ ] Run targeted tests and commit.

### Task 3: Add OpenAI Responses API client and wire app factory

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/data/openai_responses_client.dart`
- Modify: `hj_time/apps/claudian_planner/lib/data/planner_factory.dart`
- Test: `hj_time/apps/claudian_planner/test/data/openai_responses_client_test.dart`

**Interfaces:**
- Produce: `OpenAiResponsesClient(apiKeyProvider, model, endpoint, postJson)` using Responses API request fields `model`, `instructions`, `input`, `text.format`.
- Consume: `ModelJsonClient.completeJson` from Task 2.

- [ ] Write failing tests for request body and output extraction.
- [ ] Run targeted tests and verify they fail.
- [ ] Implement the client with safe timeout/error handling.
- [ ] Wire `createPlannerController` to use `OPENAI_API_KEY` via `Platform.environment`, model `gpt-5.6-terra`, and fallback to local rules.
- [ ] Run targeted tests and commit.

### Task 4: Documentation and full verification

**Files:**
- Modify: `hj_time/apps/claudian_planner/README.md`

- [ ] Document model v0, `OPENAI_API_KEY`, and fallback behavior in Chinese.
- [ ] Run `flutter test`.
- [ ] Run `dart analyze`.
- [ ] Run `flutter build linux --debug --no-pub`.
- [ ] Commit docs and verification-ready changes.
