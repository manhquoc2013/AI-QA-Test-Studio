---
id: F-015
name: TestArchitectAgent (ISO/IEEE 29119)
slug: test-architect-agent
module-id: M-004
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:29Z
last-updated: 2026-12-08T07:09:23Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - services/agent-orchestrator/app/agents/test_architect.py
  - services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py
---
# Feature: TestArchitectAgent (ISO/IEEE 29119)

## Description

TestArchitect turns one requirement into the SOP tree `Story → Scenario → TestCase` (§4.2) through two entry points. `generate_from_chat(project_id, text)` makes one step and one tree for a chat prompt; a prompt under 120 characters leaves room for inference, so every generated case is flagged `ASSUMPTION_NEEDS_REVIEW`, while a longer prompt keeps the model's own flags. `generate_from_document(project_id, title, text, max_batches, on_progress)` runs the Auto-Continuation loop of §5: one model call per batch, each batch asking for at most `batch_target` cases (15–25 band, default 20), the next prompt carrying `batch_index` and the `TC-xxx` codes already produced, each artifact persisted immediately, and one progress callback per persisted batch. Both paths pin `project_id` to the caller's value, drop `case_id`s that were already generated, and persist `binding_status = "UNBOUND"` — GĐ1 generates and stores, it does not bind to UI.

## Business Intent

§11 GĐ1:529 sets the exit bar — "Nhập 1 đoạn chat hoặc 1 file spec đều sinh cây `Story → Scenario → TestCase` hợp lệ trong SQLite ở trạng thái `UNBOUND`, không đứt gãy batch (15–25 case/batch)" — and §3:38 requires that each batch be saved the moment it is complete so a break never loses the earlier work. Chat and document must reach the same artifact shape, because everything downstream (binding in GĐ2, the tree view in M-007) reads that shape and not the prompt it came from. The short-chat flag is the honesty mechanism of §3:111 and §12:556: when the user's sentence is too thin to justify a case, the system says so instead of presenting inference as verified fact, which is what keeps a QA reviewer's trust in the generated tree.

## Flow Summary

Main (document): `generate_from_document` resolves the batch cap → per batch it builds the prompt with `batch_index`, the generated codes and the batch target → `run_step` masks, gates, calls and validates → duplicate `case_id`s are dropped → the artifact is persisted → the progress callback fires with `{batch_index, cases}` → the loop continues while the batch was full and contributed new cases.

Main (chat): `generate_from_chat` builds one prompt → one `run_step` → `project_id` is overwritten with the caller's value → the short-chat flag is applied when `len(text) < 120` → the tree is persisted `UNBOUND` and returned.

Alternate: a batch that contributes fewer cases than the target is treated as the model signalling completion — it is persisted and the loop stops. A batch whose codes all repeat contributes nothing: it is not persisted, no progress event fires, and the loop stops.

Error: `max_batches` below 1 is a caller bug and raises `ValueError` before any call or write. A cap above the hard ceiling is clamped, never raised, so a stuck model cannot loop past `MAX_BATCHES`. A failed step (`StepFailed` from F-012) aborts the loop with the batches already persisted intact.

## Acceptance Criteria

- AC-18 (Must): Given a chat request of at least 120 characters, when `generate_from_chat` runs, then one model step produces one `Story → Scenario → TestCase` tree, every case keeps the model's own `review_flag`, `binding_status` is `"UNBOUND"` on every case, `project_id` equals the caller's argument even when the model returns another, and the tree is persisted before it is returned. Source: §11 GĐ1:529 — "sinh cây `Story → Scenario → TestCase` hợp lệ trong SQLite ở trạng thái `UNBOUND`"; §4.3:325-326 (binding and review states); `test_architect.py:84-89` — "pin the tenant boundary — never trust a project_id the model invented".
- AC-19 (Must): Given a long document and `max_batches=n` with `1 ≤ n ≤ 100`, when `generate_from_document` runs, then it makes at most n model calls, persists one artifact per completed batch, and fires `on_progress` exactly once per persisted batch with ascending `batch_index` starting at 0. Source: §5:338 — "Điều khiển vòng lặp **Auto-Continuation** theo batch (`15–25 cases/batch`) và phát sự kiện tiến độ về UI"; §3:38 — "lưu ngay vào DB sau mỗi batch"; §11 GĐ1:529.
- AC-20 (Must): Given `max_batches=0` and, separately, `max_batches=-1`, when `generate_from_document` is called, then `ValueError` is raised in both cases before any model call and before any row is written, so an invalid cap cannot be silently treated as "unlimited" or as "no batches". Source: §3:38 and §5:338 require the loop to persist per batch, which a non-positive cap cannot honour; `test_architect.py:108-109` rejects values below 1. [derived: the spec fixes no lower bound; the counterfactual is that a silent no-op or an uncapped loop would both violate the per-batch persistence rule]
- AC-21 (Must): Given `max_batches = MAX_BATCHES + 1` (101), when `generate_from_document` runs, then the cap clamps to `MAX_BATCHES` (100) and no more than 100 model calls occur; an explicit cap can only lower the hard ceiling, never raise it. Source: §3:123 and §5:338 fix 15–25 cases per call but never the number of batches; `MAX_BATCHES = 100` is the local hard ceiling (`test_architect.py:28`) — see lean spec OD-3. [derived: the spec states no maximum batch count, so the clamp is the declared contract for the code constant]
- AC-22 (Must): Given a run that persists k batches, when each batch completes, then its progress event is exactly `{"batch_index": i, "cases": k_i}` where `k_i` is the number of newly kept cases in that batch, the sum of `k_i` equals the number of cases persisted, and the event carries no document text, prompt, case title, `TC-xxx` code or secret. Source: §5:338 (progress events) and §3:38 (per-batch persistence); `test_architect.py:101-106` — "`on_progress` fires once per persisted batch with ``{"batch_index", "cases"}`` — counts only, never document text, prompts or secrets".
- AC-23 (Must): Given a chat under 120 characters, when the tree is generated, then every generated case carries `review_flag = "ASSUMPTION_NEEDS_REVIEW"`; at exactly 120 characters (the boundary) the flag is left as the model returned it, and a document path never applies this flag. Source: §3:111 — "Các nhánh nghiệp vụ người dùng không nói rõ nhưng Agent tự bổ sung sẽ gắn `review_flag = "ASSUMPTION_NEEDS_REVIEW"`"; §11:528 — "Sinh test case chuẩn ISO 29119 từ **chat ngắn** (kèm cờ `ASSUMPTION_NEEDS_REVIEW` cho phần suy diễn)"; §12:556. [derived: the spec says "chat ngắn"/"mơ hồ" without a number; the 120-character threshold is the code's definition (`SHORT_CHAT_THRESHOLD`, `test_architect.py:24`)]
- AC-24 (Must): Given a batch whose cases all repeat codes already generated, when the batch returns, then nothing from it is persisted, no progress event fires and the loop stops; given a batch with fewer new cases than `batch_target`, that batch is persisted and then the loop stops; and given repeated `case_id`s inside or across batches, duplicates are dropped before persistence so each `TC-xxx` code is stored once. Source: §5:338 (auto-continuation); §13 D-04:581 — "prompt batch kế tiếp mang `batch_index` + `generated_case_codes` để không lặp case và không lệch mã `TC-xxx`".

## In Scope

- `generate_from_chat`: single-step tree generation, tenant pinning, short-chat review flag, persistence.
- `generate_from_document`: numbered batch loop, next-batch prompt carrying `batch_index` + generated codes, per-batch persistence.
- The batch cap contract: `max_batches` lowers the hard ceiling, invalid values raise, over-cap values clamp.
- The progress callback: one event per persisted batch, counts only.
- Duplicate `case_id` suppression within a run and loop termination on an empty or short batch.
- The generated artifact shape and its `UNBOUND` / review-flag defaults (`SopArtifact`, `TestCase`).

## Out of Scope

- Masking, budget, retries and validation of each step — F-012; key composition — F-013; transport — F-014.
- `BOUND` mapping, selectors, script/POM generation and `automation_ref` population — GĐ2 (§11 GĐ2).
- Storage DDL, `save_artifact` semantics and duplicate handling at the database level — M-002 `Repository`.
- Chunking and document parsing: the loop receives `title` + `text` already extracted (M-003).
- Prompt quality tuning, model choice and provider configuration — Q-03 configuration (F-014).
- Progress delivery to the UI (WebSocket event naming) — M-007; this feature only calls `on_progress`.
- Human review workflow for `ASSUMPTION_NEEDS_REVIEW` cases — M-007 UI.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| End user | none | Supplies the chat or the document through the UI; single local user (Q-04:571) |
| `OrchestratorAgent` / API caller | invoke | Chooses the mode (`CHAT_QUICK_CASE` / `DOC_INGEST_AND_GENERATE`), passes `project_id` |
| `TestArchitect` (this feature) | write | Builds prompts, persists trees, emits progress |
| `AgentRuntime` (F-012) | execute | Executes each step; returns the validated `SopArtifact` |
| `Repository` (M-002) | write | Persists the artifact `UNBOUND`; the PK is the last duplicate defence |
| QA reviewer | read | Reviews the persisted tree and the `ASSUMPTION_NEEDS_REVIEW` flags |

## Entities

- `SopArtifact` — `sop_version`, `project_id`, `stories[]` (M-002/§4.2 schema).
- `Story` → `Scenario` → `TestCase` — `story_id`, `scenario_id`, `case_id` (`TC-xxx`), `title`, `objective`, `test_type`, `priority`, `steps[]`, `binding_status`, `review_flag`.
- Batch — `batch_index`, its generated `SopArtifact`, and the number of newly kept cases.
- Progress event — `{batch_index: int, cases: int}`.
- Batch cap — `max_batches` (caller), `MAX_BATCHES = 100` (hard ceiling), `batch_target` (15–25 band).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-015-BR-1 | Every generated case starts `binding_status = "UNBOUND"`; GĐ1 never binds | persistence | §4.3:325; §11 GĐ1:529 |
| F-015-BR-2 | Chat under 120 characters ⇒ every case `ASSUMPTION_NEEDS_REVIEW`; longer chat and documents keep the model's flags | chat path | §3:111; §11:528; §12:556 |
| F-015-BR-3 | `project_id` is the caller's value, overwritten after the model response | both paths | `test_architect.py:84-85` |
| F-015-BR-4 | One batch is one model call, persisted immediately; the next prompt carries `batch_index` and the generated codes | document path | §3:38; §13 D-04:581 |
| F-015-BR-5 | `max_batches` may only lower `MAX_BATCHES`; below 1 raises `ValueError` before any work | document path | §3:38; lean spec OD-3 |
| F-015-BR-6 | The loop stops on a batch that adds no new case or is shorter than the target; duplicates are dropped before persistence | document path | §5:338; D-04:581 |
| F-015-BR-7 | A progress event carries `batch_index` and a case count only — never document text, prompts or secrets | document path | §5:338; `test_architect.py:101-106` |

## Testing Strategy

(populated by qa stage)
