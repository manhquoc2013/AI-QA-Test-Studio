---
module: M-004
stage: engineering-business-analyst
output: lean
verdict: Pass
source: docs/MASTER_SPECIFICATION.md (v2.0.0-DETAILED) §3, §4.2, §5, §7.1, §11 (GĐ1), §12, §13 (Q-02, Q-03, D-04, D-05); docs/MODULE_PLAN.md §3–4; AGENTS.md (D-02); docs/adr/ADR-007-no-autogen.md; TRI-1796711715548-eefe
features: F-012, F-013, F-014, F-015
risk-path: L
revision: 2026-12-08 — first pass over the partially built Phase-1 baseline
---
## Scope and non-goals
In scope: the one step engine `AgentRuntime` with both mandatory D-05 hooks, the D-04 idempotency keys, the single model egress (`LLMClient` + OpenAI-compatible adapter, Q-03), and TestArchitect's GĐ1 generation from chat and long documents (§11 GĐ1:529).
Out of scope: any agent framework (Q-02/D-02); `BOUND` mapping, selectors and script/POM codegen (§11 GĐ2); storage DDL, parsing and chunking (M-002/M-003); UI and progress transport (M-007); multi-user auth/RBAC (Q-04:571).
## Actors and flows
Actors: local end user (Q-04: no auth/RBAC); caller/`OrchestratorAgent` naming a role and step; `TestArchitect`; the external OpenAI-compatible model; `Repository` (M-002), `SecretMasker` (M-003).
Main: caller names a step → `run_step` replays the stored result for that `step_key`, else masks system and user → budget gate → `LLMClient.complete` → JSON parse → Pydantic validate → store result + `StepRecord(SUCCEEDED)` → `TestArchitect` persists the tree `UNBOUND`.
Alternate: a parse/schema failure retries with the concrete error appended (default 2 retries); the batch loop continues until a short batch or one contributing no new case.
Error: `budget_exceeded` before any call; retries exhausted ⇒ step `FAILED`, no artifact; `max_batches < 1` ⇒ `ValueError`; transport or payload-shape faults ⇒ `LLMError`, retried.
## Acceptance index (text lives in each feature brief; ids stable module-wide)
| Feature | AC ids (all Must) | unhappy-path taxonomy edge |
|---|---|---|
| F-012 hooks | AC-1…AC-7 | AC-3 malformed payload, AC-4 boundary `max_retries=0`, AC-5 equality, AC-7 secret inside error text |
| F-013 keys | AC-8…AC-12 | AC-8 redelivery, AC-11 false hit, AC-12 negative (failed step not stored) |
| F-014 adapter | AC-13…AC-17 | AC-13 missing model, AC-14 malformed payload, AC-15 transport, AC-16 script exhaustion |
| F-015 TestArchitect | AC-18…AC-24 | AC-19 cap, AC-20 invalid input 0/-1, AC-21 boundary 101→100, AC-22 counts, AC-23 boundary 120, AC-24 repeat |
## Business rules
| ID | Rule | Source |
|---|---|---|
| BR-1 | Nothing reaches the model unmasked: system, user and the retry suffix each pass `SecretMasker` first, replaced by the §7.1 placeholder whose kind is `API_KEY`, `JWT`, `PASSWORD`, `CONN_STR` or `PRIVATE_KEY` | §7.1:403-408; :42; D-05:582 |
| BR-2 | No agent framework: roles run as plain steps through `AgentRuntime`; no `autogen` import or dependency anywhere | Q-02:569; AGENTS.md D-02; ADR-007 |
| BR-3 | Keys are lowercase sha256 hex: `batch_key = sha256("{doc_id}|batch|{index}|{prefix}")`, `step_key = sha256("{batch_key}|step|{index}|{name}")` | D-04:581; `app/ingestion/chunker.py:73-82` |
| BR-4 | One model egress: `LLMClient.complete(system, user, model, max_tokens)`; model from config, `max_tokens` per task, stdlib `urllib` only | Q-03:570 |
| BR-5 | Cases persist `binding_status="UNBOUND"`; `ASSUMPTION_NEEDS_REVIEW` only for inferred content of short chat | §4.3:325-326; §3:111; §11:528 |
## NFRs
| ID | Characteristic | Measurable target | Source |
|---|---|---|---|
| NFR-1 | Security (zero-leak outbound) | 0 raw secret literals in any `complete` payload, initial or retry | §7.1:403 |
| NFR-2 | Idempotency / determinism | identical `step_key` ⇒ 0 extra model calls, 0 extra tokens charged | D-04:581 |
| NFR-3 | Reliability | ≤3 attempts per step (initial + 2 retries); exhausted ⇒ `FAILED` | §7.2:415; D-05:582 |
| NFR-4 | Observability / cost control | 1 `StepRecord(step_key, status, attempts, tokens)` per finished step; 0 calls when the charge exceeds the budget | D-05:582 |
## Constraints and data/permission boundaries
Single local user, no RBAC (Q-04:571). Storage is M-002's: M-004 writes through `Repository.save_artifact` and adds no table or column. `mask()` is M-003's; M-004 never re-implements masking. `project_id` is the tenant boundary, pinned by the agent, never trusted from the model (`test_architect.py:85`).
Known spec defect: `MASTER_SPECIFICATION.md:4`, `:54`, `:333` still name `autogen-agentchat`; Q-02:569 and ADR-007 (Status: Accepted) govern — no AutoGen.
## Open decisions
| ID | Question | Default taken | Owner |
|---|---|---|---|
| OD-1 | Key shape diverges: `test_architect.py:112,119` builds `doc:{project_id}:{sha256(title,text)[:16]}:{index}` (truncated, colon frame, `project_id` as identity) while D-04:581 and `chunker.py:73-82` freeze bare sha256 hex over `{doc_id}|batch|{index}|{prefix}` | Consume `chunker.batch_key`/`step_key`; the local builder is replaced, never blessed; `doc_id` = source-document identity | engineering-solution-designer |
| OD-2 | `{prefix}` has no defined value and `doc_id` no defined source (§13 D-04:581 names neither) | Caller-supplied content prefix, `""` when absent, as `batch_key(..., content_prefix="")` | engineering-solution-designer |
| OD-3 | `MAX_BATCHES = 100` is a code constant (`test_architect.py:28`), not a spec number; over-cap requests clamp rather than raise | Keep 100 as the hard ceiling; clamp is the contract (AC-21) | engineering-solution-designer |
| OD-4 | S-2 residual: the clamp/ValueError branch had no counterfactual oracle — only `max_batches=2` was tested | AC-19–AC-22 are the oracle targets; add them in QA wave 1 | qa-engineer |
| OD-5 | May raw document text enter a key preimage? `_hash(title, text)` puts it there today | Permitted: a sha256 preimage is one-way and never egresses | security-design pass |
