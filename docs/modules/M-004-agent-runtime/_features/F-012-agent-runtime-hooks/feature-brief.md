---
id: F-012
name: AgentRuntime Pre/Post-Call Hooks (D-05)
slug: agent-runtime-hooks
module-id: M-004
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:17Z
last-updated: 2026-12-08T07:09:22Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/runtime.py
  - services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py
---
# Feature: AgentRuntime Pre/Post-Call Hooks (D-05)

## Description

`AgentRuntime` is the single execution path every agent role runs through. `run_step(step_key, system, user, schema, max_tokens)` (`app/agents/runtime.py:105-161`) replays a stored result for a known key, and otherwise executes the two mandatory D-05 hooks around exactly one model call: the pre-call hook masks both prompt sides with `SecretMasker.mask` and refuses the step when the estimated charge would cross `token_budget`; the post-call hook parses the response JSON and validates it against the caller's Pydantic schema, retrying with the concrete error appended. Exhausted retries raise `StepFailed(reason="retries_exhausted")` and mark the step `FAILED`; a budget refusal raises `StepFailed(reason="budget_exceeded")` before any call is made. Every finished step appends a `StepRecord(step_key, status, attempts, tokens_charged)` so attempt count and cost are observable per step. Because Q-02 removes AutoGen, this class is the whole orchestrating machinery: roles are plain step graphs, not framework agents.

## Business Intent

The spec puts three guarantees at one seam and nowhere else: no secret leaves the machine (§7.1:403 "Trước khi gửi bất kỳ chuỗi nào … tới LLM provider"), no unvalidated model output reaches storage (§13 D-05:582), and no run can burn an unbounded token budget. §7.2:415 names the concrete failure that motivates the post-call hook — "Vỡ JSON khi sinh hàng loạt test case … tự động retry parse tối đa 2 lần với thông báo lỗi schema cụ thể" — which is the GĐ1 risk of a 15–25-case batch being cut off mid-JSON. Making these hooks mandatory and structural, instead of something each agent remembers to do, is what lets the D-04 replay be safe (a replayed step must not re-egress anything) and what makes Q-02 viable: without a framework, `AgentRuntime` is the only place a policy can be enforced once for four roles.

## Flow Summary

Main: a caller (Orchestrator or the TestArchitect loop) names a step and its prompt → `run_step` returns the stored result when `step_key` is already known → otherwise it masks `system` and `user` → estimates the charge (`~4 chars/token` + `max_tokens`) → the budget gate passes → `LLMClient.complete` returns text → the text is parsed as JSON and validated against `schema` → the model is stored under the key, a `SUCCEEDED` record is appended, and the typed model is returned.

Alternate: the model returns broken JSON or a payload that violates the schema → the hook appends that concrete error to the prompt inside a `[RETRY]` block (each error bounded to 500 chars) and calls again, up to `max_retries` (default 2). A retry that finally validates records `SUCCEEDED` with `attempts > 1`; a transport `LLMError` is retried the same way.

Error: the budget gate refuses before the call ⇒ `StepFailed("budget_exceeded")`, record `FAILED`, nothing sent. All attempts fail ⇒ `StepFailed("retries_exhausted")` carrying every error, record `FAILED`, the caller gets no artifact. A step that fails stores no result, so a later re-delivery re-calls the model rather than replaying a failure.

## Acceptance Criteria

- AC-1 (Must): Given a step whose `system` and `user` text carry an API key, a `password=...` pair, a three-part JWT and a connection string, when `run_step` calls the model, then each string handed to `LLMClient.complete` contains the §7.1 placeholder of the matching kind (`API_KEY`, `JWT`, `PASSWORD`, `CONN_STR`) where the secret was and none of the raw secret literals, while benign text (e.g. "authenticate with") survives unchanged. Source: §7.1:403-404 — "Che giấu tự động các mẫu dữ liệu nhạy cảm bằng token thay thế có định danh"; §13 D-05:582 — "pre-call (`SecretMasker` + kiểm tra budget/token)".
- AC-2 (Must): Given a response that is valid JSON conforming to the caller's schema on the first attempt, when the step runs, then `run_step` returns the validated model, appends exactly one `StepRecord(status="SUCCEEDED", attempts=1)` and adds `estimate_tokens(system, user) + max_tokens` to `tokens_used`. Source: §13 D-05:582 — "post-call (validate Pydantic, retry kèm lỗi, hết retry ⇒ step `FAILED`)"; `runtime.py:130-160`.
- AC-3 (Must): Given a first response that is not valid JSON or violates the schema, when the step retries, then the second prompt carries a `[RETRY]` block with the concrete error text (the offending field name, bounded to 500 chars), the model is called exactly twice, and the step records `SUCCEEDED` with `attempts=2`. Source: §7.2:415 — "tự động retry parse tối đa 2 lần với thông báo lỗi schema cụ thể".
- AC-4 (Must): Given every attempt fails validation with `max_retries=2`, when the last attempt fails, then `StepFailed(reason="retries_exhausted")` is raised with `attempts=3` and three collected errors, the last record is `FAILED`, and no artifact is returned; given `max_retries=0` (the zero-retry boundary), exactly one attempt is made before `FAILED`. Source: §13 D-05:582 — "hết retry ⇒ step `FAILED`".
- AC-5 (Must): Given a `token_budget` and a step whose estimated charge would exceed the remaining budget, when the step runs, then no call reaches `LLMClient.complete`, `StepFailed(reason="budget_exceeded")` is raised with `attempts=1`, and the record is `FAILED`; a charge exactly equal to the remaining budget is allowed and the call proceeds. Source: §13 D-05:582 — "kiểm tra budget/token"; `runtime.py:131-135`. [derived: the equality edge is not stated in the spec; the code's strict `>` comparison defines "exceeds"]
- AC-6 (Must): Given the orchestrator package, when its imports and declared dependencies are inspected, then no `autogen` (or other agent-framework) module is imported or declared, and a new role is added by writing a step graph against `run_step` rather than registering a framework agent. Source: §13 Q-02:569 — "**Bỏ AutoGen**; giữ 4 vai (`Orchestrator/TestArchitect/BrowserCoder/RunnerHealer`) + `TaskStep` DAG sau interface `AgentRuntime`"; AGENTS.md D-02; `docs/adr/ADR-007-no-autogen.md` (Status: Accepted).
- AC-7 (Must): Given a previous error whose text itself embeds a raw secret (e.g. a validation error quoting `password=hunter2`), when the retry prompt is built and sent, then the secret is masked inside the retry suffix too, so the raw literal reaches the model in no attempt. Source: `runtime.py:127-129` — "the retry suffix carries error text, so it is masked too"; §7.1:403 — "Trước khi gửi bất kỳ chuỗi nào (nội dung chat, chunk tài liệu, accessibility tree, log lỗi) tới LLM provider".

## In Scope

- The pre-call hook: masking of `system` and `user`, and the token-budget gate that refuses before egress.
- The post-call hook: JSON parse, Pydantic validation, error-carrying retry (default 2), `FAILED` on exhaustion.
- The per-step trail `StepRecord` (status, attempts, cumulative tokens) and the two `StepFailed` reasons.
- The replay short-circuit at the top of `run_step` (key derivation itself is F-013).
- The no-framework boundary: `AgentRuntime` is the role mechanism, with no `autogen` dependency.

## Out of Scope

- Key derivation, key shape and the cross-run replay contract — F-013 (D-04).
- Transport, request shape, response parsing and HTTP error mapping — F-014 (Q-03).
- Prompt content per role, batch planning and persistence of generated trees — F-015.
- Storage writes, `StepRecord` persistence to SQLite and schema changes — M-002 (`Repository`); this feature keeps the record in memory.
- Masking patterns and placeholder names — M-003 F-008 `SecretMasker`; M-004 only calls `mask()`.
- A real tokenizer: the flat `TOKENS_PER_CHAR = 4` estimate and its ~25% error stand for GĐ1 (`runtime.py:30-33`).
- Streaming, UI progress events and cancellation of an in-flight step — M-007.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Caller (`OrchestratorAgent`, module API) | invoke | Names the step key and schema; receives the typed model or `StepFailed` |
| `TestArchitect` (F-015) | invoke | The only GĐ1 agent role; runs its steps through this class |
| `SecretMasker` (M-003) | execute | Called on every prompt side; M-004 never bypasses it |
| External model provider | read | Sees masked prompts only; never sees the API key beyond the auth header (F-014) |
| End user | none | Single local user, no auth/RBAC (Q-04:571) |

## Entities

- Step — identity `step_key`, prompt (`system`, `user`), target `schema`, optional `max_tokens`.
- `StepRecord` — `step_key`, `status` (`SUCCEEDED`/`FAILED`), `attempts`, `tokens_charged` (cumulative).
- `StepFailed` — `step_key`, `reason` (`budget_exceeded`/`retries_exhausted`), `attempts`, `errors` tuple.
- Runtime budget — `token_budget` (config, `None` = unlimited) and `tokens_used` (running total).
- Replay entry — `step_key → validated Pydantic model` (in memory).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-012-BR-1 | Both prompt sides are masked before every call, including retries; no code path reaches the client unmasked | pre-call | §7.1:403; D-05:582 |
| F-012-BR-2 | The budget gate runs per attempt and refuses before the call, never after | pre-call | D-05:582 |
| F-012-BR-3 | A response must parse as JSON and validate against the caller's schema before it is returned or stored | post-call | §7.2:415; D-05:582 |
| F-012-BR-4 | A retry carries the concrete prior error, bounded to 500 characters, inside a `[RETRY]` block | post-call | §7.2:415; `runtime.py:74-79` |
| F-012-BR-5 | Retries default to 2 (≤3 attempts); exhaustion is `FAILED` and stores nothing | post-call | §7.2:415; D-05:582 |
| F-012-BR-6 | Roles execute as plain steps; no agent framework is introduced | whole feature | Q-02:569; D-02; ADR-007 |

## Testing Strategy

(populated by qa stage)
