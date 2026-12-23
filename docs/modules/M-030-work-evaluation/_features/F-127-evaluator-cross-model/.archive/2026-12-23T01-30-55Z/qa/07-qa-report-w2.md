---
module: M-030
feature: F-127
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
validation_revision: 0d3ca18b13035311438067a0308494c47bae3f61
candidate: 5bfdc8371 (contains QA wave-2 test fixes + fallback oracle)
---
# F-127 Cross-Model Evaluator — QA wave 2 (accepted on 0d3ca18b1)
Delivered candidate `5bfdc8371` carries the QA-owned oracle fixes (F127-R2/R3) and the F127-R1 real-binding fallback oracle in `tests/test/test_cross_model_evaluator.py` + `qa/acceptance-map.json`; production code was not edited by this seat.
## Receipts (validation revision 0d3ca18b1)
- **Exact-file suite**: `pytest tests/test/test_cross_model_evaluator.py -q`, cwd `services/agent-orchestrator`, run `run_call_00_UuPGSj3SUJdY0eb0A1HZ1715`: exit 0, **8 passed / 8 total**.
- **Regression battery**: `pytest tests/test/test_eval_harness.py tests/test/test_vision_policy_budget.py tests/test/test_settings_ui_theme.py tests/test/acceptance/test_f007_repository_sop.py -q`, same cwd, run `run_call_00_OWwZuwMS2nvj8PZ6V0Pq7109`: exit 0, **31 passed / 31 total** (F-099 offline harness, vision/budget, settings UI theme, repository SOP).
- **Ruff**: `python -m ruff check app tests`, same cwd: exit 0, `All checks passed!`.
## Acceptance coverage (executed, all green)
| AC | Oracle test(s) in `tests/test/test_cross_model_evaluator.py` |
|---|---|
| AC-14 | `test_ac14_evaluator_uses_a_different_model_through_runtime_and_reports_both_models`; `test_ac15_real_binding_fallback_never_self_judges` |
| AC-15 | `test_ac15_no_different_model_returns_typed_error_and_changes_no_flag`; `test_ac15_real_binding_fallback_never_self_judges` |
| AC-16 | `test_ac16_grounding_is_project_scoped_caps_top_k_and_skips_llm_without_context` |
| AC-17 | `test_ac17_low_verdict_flags_in_one_transaction_and_high_verdict_never_clears` |
| AC-18 | `test_ac18_default_disabled_reports_disabled_and_keeps_the_harness_offline` |
| AC-19 | `test_ac19_judge_failure_and_unknown_case_leave_db_unchanged` |
| AC-20 | `test_ac20_token_gate_masks_secrets_writes_one_usage_row_and_persists_no_text` |
All 8 test ids are declared in `qa/acceptance-map.json`.
## Oracle defects proven unsatisfiable and fixed (QA-owned test only)
- **F127-R2 AC-15 `:508`→`:476`** — `insert_case()` returns 8 keys vs `_case_row()` 14 columns so the equality never held. AC-15 requires unchanged `review_flag`; oracle snapshots `_case_row(conn, "C-15")` after seeding (same-shape, all columns unchanged).
- **F127-R3a AC-20 `:1157`→`:1286`** — the pre-seeded key is updated in place; `SettingsStore.put` (`app/settings/store.py:230-238`) upserts the existing row + appends 1 audit row → delta `(0, 1)`. AC-20/BR-14 require only "bool non-secret theo ladder M-015 + audit". Oracle asserts `(0, 1)`, revision `+1`, one global row.
- **F127-R3b AC-20 `:1234`→`:1372`** — the scan skipped only `test_cases` while the test seeds `PASSWORD_SENTINEL` into `document_chunks_fts` (virtual + FTS5 shadow tables). `_seeded_input_tables()` (`:200`) skips only `test_cases`/`document_chunks*`; judge-text scan (`:1377`) stays whole-DB.
## F127-R1 real-binding fallback oracle added
`test_ac15_real_binding_fallback_never_self_judges` (`:568`), real `LLMFactory`/`AgentRuntime` via `POST /eval/cross-model`, varying `optimizer.fallback.model`:
1. primary `gpt-4o`, fallback `gpt-4o-mini` (= generator `test_architect`) → explicit `evaluator_role=optimizer`: **409 `same_model`**; auto-pick skips optimizer: **409 `cross_model_unavailable`**; 0 network, 0 row delta, case row unchanged.
2. fallback `gpt-4o-fallback-distinct` → **200**, `evaluator_model=gpt-4o != generator_model=gpt-4o-mini`, 1 judge request on `gpt-4o`.
Pre-R1 primary-only code would return 200 in phase 1, so the oracle is falsifiable against the regression.
## Design-vs-oracle findings (recorded; design not edited by QA)
- **F127-QA-1** — ok rows return `review_flag=None` (`app/evaluation/cross_model.py:496`; oracles `:843`, `:1327`) vs design lines 32/33 (existing flag; null only `disabled`). AC-17's frozen requirement (DB `review_flag` never cleared on high verdict) passes. Owner: **solution-designer** to reconcile design wording or response contract.
- **F127-QA-2** — per-field grounding fallback (`app/evaluation/cross_model.py:184-218`) vs design line 30 single query; FTS5 `search_chunks` ANDs quoted tokens, so one query misses AC-14/17/19/20 fixtures; behaviour is project-scoped, deterministic, top_k-capped (AC-16 passes). Owner: **solution-designer** to record the fallback in design line 30; no code change required.
## Verdict — Pass (8/8 acceptance, 31/31 regression, ruff green on 0d3ca18b1; AC-14..AC-20 each have an executed green oracle; R1 fallback oracle present; R2/R3 oracle defects fixed)
