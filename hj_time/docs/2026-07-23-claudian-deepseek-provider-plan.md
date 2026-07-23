# Claudian Planner DeepSeek Provider Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Switch Claudian Planner's default model provider from OpenAI Responses API to DeepSeek Chat Completions API while keeping local fallback behavior.

**Architecture:** Keep `ModelJsonClient` as the provider boundary. Add `DeepSeekChatClient` in the data layer, wire it into `createPlannerController`, and keep the existing JSON-to-draft interpreter and fallback wrapper unchanged.

**Tech Stack:** Flutter, Dart, `dart:io` `HttpClient`, DeepSeek Chat Completions API, JSON Output, Flutter tests.

## Global Constraints

- Do not write API keys into source code, tests, docs, commits, or logs.
- Read DeepSeek key only from `DEEPSEEK_API_KEY`.
- Default model is `deepseek-v4-flash`; allow `DEEPSEEK_MODEL` override.
- If DeepSeek is not configured or fails, fall back to local rules.
- Keep all writes behind user confirmation.
- Save docs under `hj_time/docs`.

---

### Task 1: Add DeepSeek Chat client

**Files:**
- Create: `hj_time/apps/claudian_planner/lib/data/deepseek_chat_client.dart`
- Test: `hj_time/apps/claudian_planner/test/data/deepseek_chat_client_test.dart`

**Interfaces:**
- Consumes: `ModelJsonClient.completeJson({instructions, userText, schema})`.
- Produces: `DeepSeekChatClient(apiKeyProvider, model, endpoint, postJson, timeout)` implementing `ModelJsonClient`.

- [ ] Write failing tests that verify request body includes `model`, `messages`, `response_format`, `max_tokens`, and disabled thinking.
- [ ] Write failing tests that verify extraction from `choices[0].message.content`.
- [ ] Write failing tests that verify missing API key prevents posting and throws.
- [ ] Run `flutter test test/data/deepseek_chat_client_test.dart` and confirm compile/test failures.
- [ ] Implement `DeepSeekChatClient` using `HttpClient` and timeout handling.
- [ ] Run `flutter test test/data/deepseek_chat_client_test.dart` and confirm pass.
- [ ] Commit as `feat: add DeepSeek chat client`.

### Task 2: Wire DeepSeek as default provider

**Files:**
- Modify: `hj_time/apps/claudian_planner/lib/data/planner_factory.dart`
- Test: `hj_time/apps/claudian_planner/test/data/deepseek_chat_client_test.dart`

**Interfaces:**
- Consumes: `DeepSeekChatClient`.
- Produces: factory behavior that reads `DEEPSEEK_API_KEY` and `DEEPSEEK_MODEL`.

- [ ] Write a failing unit test for `DeepSeekChatClient.modelFromEnvironment({}) == 'deepseek-v4-flash'` and override behavior.
- [ ] Run targeted test and confirm failure.
- [ ] Add `modelFromEnvironment` helper and update factory to use DeepSeek client.
- [ ] Run targeted test and confirm pass.
- [ ] Commit as `feat: use DeepSeek provider by default`.

### Task 3: Update Chinese documentation and verify

**Files:**
- Modify: `hj_time/apps/claudian_planner/README.md`
- Modify: `hj_time/docs/2026-07-23-claudian-model-v0-design.md`

- [ ] Replace default OpenAI setup wording with DeepSeek setup wording.
- [ ] Mention `DEEPSEEK_API_KEY`, optional `DEEPSEEK_MODEL`, `deepseek-v4-flash`, and local fallback.
- [ ] Run `flutter test`.
- [ ] Run `dart analyze`.
- [ ] Run `flutter build linux --debug --no-pub`.
- [ ] Commit as `docs: document DeepSeek provider setup`.
