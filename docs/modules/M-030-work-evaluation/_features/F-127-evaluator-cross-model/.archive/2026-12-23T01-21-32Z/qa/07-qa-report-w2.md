---
module: M-030
feature: F-127
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
validation_revision: 913082837250b04ce502a3c107d8431fe918ef88
---
# F-127 Cross-Model Evaluator — QA wave 2 (oracle fixes + R1 fallback oracle)
Battery on revision `913082837` (has F127-R1 fix in `app/evaluation/cross_model.py`). Production code untouched; edits: QA-owned test file, feature `qa/acceptance-map.json`, this report.
## Baseline (pre-edit)
`test_runner` `pytest tests/test/test_cross_model_evaluator.py -q` @ `services/agent-orchestrator`, run `run_call_00_x7xliM41F9EWBkv3N0Pc1737`: exit 1, 5 passed / 2 failed of 7 (AC-15 `:508`, AC-20 `:1157`) — both **oracle**, not product.
## Oracle defects verified and fixed (QA-owned test only)
- **F127-R2 AC-15 `:508`→`:476`** — `insert_case()` returns 8 keys vs `_case_row()` 14 columns so equality never held. AC-15 requires unchanged `review_flag`; oracle now snapshots `_case_row(conn, "C-15")` after seeding (same-shape, all columns unchanged).
- **F127-R3a AC-20 `:1157`→`:1286`** — the seeded key is updated in place; `SettingsStore.put` (`app/settings/store.py:230-238`) upserts the existing row and appends 1 audit row → delta `(0, 1)`, not `(1, 1)`. AC-20/BR-14 require only "bool non-secret theo ladder M-015 + audit". Oracle asserts `(0, 1)`, revision `+1`, one global row for the key.
- **F127-R3b AC-20 `:1234`→`:1372`** — scan skipped only `test_cases` while the test seeds `PASSWORD_SENTINEL` into `document_chunks_fts` (virtual + FTS5 shadow tables). New `_seeded_input_tables()` (`:200`) skips only `test_cases`/`document_chunks*`; judge-text scan (`:1377`) stays whole-DB.
## F127-R1 real-binding fallback oracle (new)
`test_ac15_real_binding_fallback_never_self_judges` (`:568`), mapped under AC-14 and AC-15; real `LLMFactory`/`AgentRuntime` via `POST /eval/cross-model`, varying `optimizer.fallback.model`:
1. primary `gpt-4o`, fallback `gpt-4o-mini` (= generator `test_architect`) → explicit `evaluator_role=optimizer`: **409 `same_model`**; auto-pick skips optimizer: **409 `cross_model_unavailable`**; 0 network, 0 row delta, case row unchanged.
2. fallback `gpt-4o-fallback-distinct` → **200**, `evaluator_model=gpt-4o != generator_model=gpt-4o-mini`, 1 judge request on `gpt-4o`.
Pre-R1 code compared primary only, so phase 1 would have returned 200.
## Design-vs-oracle divergences (recorded, design not edited)
- **F127-QA-1** — ok rows return `review_flag=None` (`app/evaluation/cross_model.py:496`; oracles `:843`, `:1327`) vs design lines 32/33 (existing flag; null only `disabled`). AC-17 freezes the DB flag only (passes). Owner: **solution-designer** (amend design or response + both oracles).
- **F127-QA-2** — per-field grounding fallback (`app/evaluation/cross_model.py:184-218`) vs design line 30 single query; FTS5 `search_chunks` ANDs quoted tokens, so one query misses AC-14/17/19/20 fixtures; behaviour stays project-scoped, deterministic, top_k-capped (AC-16 passes). Owner: **solution-designer** to amend design line 30; no code change (reviewer R5).
## Receipts (final, edited files)
- **Exact-file suite**: `pytest tests/test/test_cross_model_evaluator.py -q` @ `services/agent-orchestrator`, run `run_call_01_JXJnZdpHJNPuMa2NaN6k2802`: exit 0, **8 passed / 8**.
- **Regression battery**: `pytest tests/test/test_eval_harness.py tests/test/test_vision_policy_budget.py tests/test/test_settings_ui_theme.py tests/test/acceptance/test_f007_repository_sop.py -q`, same cwd, run `run_call_00_ET_XdWf6CvGEYzEddlKTGco7080`: exit 0, **31 passed / 31**.
- **Ruff**: `python -m ruff check app tests`, same cwd: exit 0, `All checks passed!`. No separate Python typecheck; Rust/UI untouched; no browser/UI criteria (API/seam only).
## Untested edges
Runtime retry path (>1 `llm_usage` row) not exercised; reviewer R6 (settings resolve-error fall-through) remains a non-blocking suggestion.
## Verdict — Pass (8/8 acceptance, 31/31 regression, ruff green; R1 oracle added; R2/R3 fixed; R4/R5 recorded for solution-designer)
