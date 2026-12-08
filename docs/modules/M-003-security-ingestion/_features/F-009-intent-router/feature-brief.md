---
id: F-009
name: IntentRouter (4 Intent Modes)
slug: intent-router
module-id: M-003
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:09:52Z
last-updated: 2026-12-08T02:14:49Z
locked-fields: []
version: 1
consumed_by_modules:
  - M-004
source-paths:
  - services/agent-orchestrator/app/ingestion/intent_router.py
  - services/agent-orchestrator/tests/test/test_ingestion.py
---
# Feature: IntentRouter (4 Intent Modes)

## Description

The router is the single entry point that decides what an incoming request is allowed to do. It
registers all four intent modes of §3 Bước 1 — `chat_quick_case`, `doc_ingest_and_generate`,
`sync_and_automate`, `execute_and_heal` — as one `IntentMode` enum whose values are the wire strings
the desktop shell and the orchestrator exchange. In GĐ1 only the first two are executable: `route`
resolves a mode (accepting either the enum member or its string value) and returns it, while a mode
that is registered but not yet open raises `ModeNotEnabledError` whose message names the refused
mode, the phase that opens it and the modes GĐ1 does execute. The router is a pure decision
function: it performs no ingestion, no generation and no I/O, so every caller shares one definition
of "which modes exist" and one definition of "which modes this phase may run".

## Business Intent

Q-01 fixes the GĐ1 scope to two executable modes while requiring all four to be registered, so the
payload contract is locked from the router outward rather than renegotiated when GĐ2 opens
`SYNC_AND_AUTOMATE` and GĐ3 opens `EXECUTE_AND_HEAL`. A refusal that names the mode and its opening
phase makes an out-of-phase request a diagnosable error instead of a silent fallback into the wrong
pipeline, and it keeps dead code out of GĐ1: nothing behind the two closed modes ships until its
phase starts (§13 Q-01).

## Flow Summary

Main: a caller (WebSocket session start per §10.1, or the orchestrator) passes a mode value →
`route` coerces it to `IntentMode` → if the resolved mode is one of the two GĐ1 modes it is returned
and the caller proceeds into that pipeline. Alternate: the caller passes the enum member directly
instead of the string, and gets the same answer; `session.started` carries the session mode
(`CHAT` / `SPEC` / `SYNC_BIND` / `RUN_SUITE`) as a separate concept from the intent mode. Error: a
registered but closed mode (`sync_and_automate`, `execute_and_heal`) raises `ModeNotEnabledError`
carrying `NOT_ENABLED`, the refused mode's value and its opening phase. Error: an unknown string
raises the enum's `ValueError`, so a typo never silently reaches a pipeline.

## Acceptance Criteria

- AC-8 (Must): Given the router's mode enumeration, when its values are collected, then it holds exactly four modes — `chat_quick_case`, `doc_ingest_and_generate`, `sync_and_automate`, `execute_and_heal` — and no others. Source: §13 Q-01 — "Đăng ký đủ **4 intent mode** trên router; GĐ1 chỉ thực thi `CHAT_QUICK_CASE` + `DOC_INGEST_AND_GENERATE`; mở `SYNC_AND_AUTOMATE` ở GĐ2, `EXECUTE_AND_HEAL` ở GĐ3."
- AC-9 (Must): Given the two GĐ1 modes, when `route` is called with either the enum member or its string value, then it returns the corresponding `IntentMode` member and the call succeeds. Source: §3 lines 109–113 — "**`CHAT_QUICK_CASE`:** Người dùng mô tả ngắn gọn luồng hoặc quy tắc nghiệp vụ trong khung chat" / "**`DOC_INGEST_AND_GENERATE`:** Người dùng import tài liệu …".
- AC-10 (Must): Given `sync_and_automate` or `execute_and_heal`, when `route` is called, then it raises `ModeNotEnabledError` whose message contains `NOT_ENABLED`, the refused mode's own value, and the phase that opens it (`GĐ2` / `GĐ3`), with the refused mode carried on the error's `mode` attribute, and no pipeline work is started. Source: §13 Q-01 (same line as AC-8).
- AC-11 (Must): Given a string that is not one of the four registered modes, when `route` is called, then the call fails with an input error before any mode-specific work begins, and an unknown mode never degrades into one of the two GĐ1 pipelines. Source: §13 Q-01 — "Không tạo dead-code ở GĐ1; hợp đồng payload khoá ngay từ router." [derived: the closed four-value enum is what makes the payload contract lock from the router]
- AC-12 (Should): Given a later phase opens one of the closed modes, when the change is made, then it is a scope-set edit plus its own tests — the enum, the refusal error and the `route` signature stay unchanged, and the GĐ1 executable set contains exactly two modes. Source: §13 Q-01 (opening is phase-gated, not a redesign).

## In Scope

- The `IntentMode` enum with exactly the four §3 Bước 1 values, and its string wire values.
- `route(mode) -> IntentMode` for both enum and string input.
- `ModeNotEnabledError` with `NOT_ENABLED`, the refused mode and its opening phase in the message.
- The GĐ1 executable set: `chat_quick_case`, `doc_ingest_and_generate` (exactly two).
- The phase map that names GĐ2 / GĐ3 as the opening phase of the two closed modes.

## Out of Scope

- The pipelines behind the modes (chunk → FTS5 → generation → write; browser mapping; run + heal) —
  F-010 and M-004, M-006.
- Classifying free text into a mode (intent detection from user wording) — no source specifies a
  classifier for GĐ1; the mode arrives with the request.
- `session.started` emission and the WebSocket transport — §10.1, desktop-shell module.
- The `SYNC_AND_AUTOMATE` / `EXECUTE_AND_HEAL` implementations — GĐ2 / GĐ3 (§11, Q-01).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Orchestrator / session starter (caller) | read | Reads which modes GĐ1 executes; passes the requested mode to `route` |
| Desktop UI (caller) | none | Surfaces the mode it starts (§10.1 `session.started`); cannot widen the executable set |
| End user | none | Single local user, no auth/RBAC (§13 Q-04); chooses an available mode, a closed mode is refused with its phase |

## Entities

- `IntentMode` — enum of four values: `chat_quick_case`, `doc_ingest_and_generate`,
  `sync_and_automate`, `execute_and_heal` (not persisted; the wire string is the stored/carried form).
- `ModeNotEnabledError` — typed refusal carrying `mode` plus the derived opening phase.
- No table, no state file: the GĐ1 set and the phase map are in-process constants.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-009-BR-1 | All four modes are registered; GĐ1 executes exactly two | router | §13 Q-01 |
| F-009-BR-2 | A closed mode is refused by a typed error naming the mode and its opening phase — never a silent fallback | `route` | §13 Q-01 |
| F-009-BR-3 | The executable set widens only by phase decision, never by call-site override | GĐ1 scope set | §13 Q-01 |
| F-009-BR-4 | The mode vocabulary is the payload contract other layers key on: four stable string values | wire contract | §13 Q-01 ("hợp đồng payload khoá ngay từ router") |

## Testing Strategy

(populated by qa stage)
