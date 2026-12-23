---
module: M-030
feature: F-127
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
validation_revision: f02016b646055abe7d8b39f57e92a9749b81f6d0
executed_revision: f02016b646055abe7d8b39f57e92a9749b81f6d0
candidate: 46bac4433 + f0a62deef (QA test fixes carried in 5bfdc8371)
---
# F-127 — QA wave 2: Pass on 698dcc6e4
Fresh run after requeue. 8/8 acceptance oracles and 31/31 regressions pass on HEAD `698dcc6e4b7bf7505e4d3dc051162d93acc606f0`; ruff clean on the 7 F-127 files and on `app tests`. F-127 paths are clean in the worktree before and after the runs.

## Receipts (cwd `services/agent-orchestrator`, executed this attempt on HEAD `698dcc6e4`)
- `pytest tests/test/test_cross_model_evaluator.py -q` (via test_runner) → `run_call_00_jtS0XoBeGbDfGLFtQ3ty0183`, exit 0, **8 passed / 8**.
- `pytest tests/test/test_eval_harness.py tests/test/test_vision_policy_budget.py tests/test/test_settings_ui_theme.py tests/test/acceptance/test_f007_repository_sop.py -q` (via test_runner) → `run_call_01_F2rOx9NfEXl2Krg2ZaFt9086`, exit 0, **31 passed / 31**.
- `python -m ruff check app/evaluation/cross_model.py app/evaluation/settings.py app/api/eval_router.py app/settings/registry.py app/api/server.py app/repository/repository.py tests/test/test_cross_model_evaluator.py` → exit 0, `All checks passed!`
- `python -m ruff check app tests` → exit 0, `All checks passed!`
- Byte-identity at HEAD: `git diff --stat 5bfdc8371 HEAD -- app/evaluation/cross_model.py app/evaluation/settings.py app/api/eval_router.py tests/test/test_cross_model_evaluator.py` → empty; `git diff --stat c465dc0ad HEAD -- <7 F-127 files>` → empty. Between `5bfdc8371` and HEAD only additive hunks from M-010/M-032/M-033/M-034/M-035 land in `server.py` (+31), `settings/registry.py` (+18), `repository.py` (+150/-4); `EVALUATION_SETTING_KEYS`, `eval_router` mount and `flag_cases_for_review` untouched.
- `git status --porcelain -- <F-127 feature dir + 7 F-127 files>` → empty before and after the runs.
- Cited (not re-run): code-reviewer Pass on F-127 seams (`reviewer/08-review-report.md`).

## Acceptance (all 9 `acceptance-map.json` mappings green)
- AC-14 `test_ac14_evaluator_uses_a_different_model_through_runtime_and_reports_both_models` — PASS
- AC-15 `test_ac15_no_different_model_returns_typed_error_and_changes_no_flag`, `test_ac15_real_binding_fallback_never_self_judges` — PASS
- AC-16 `test_ac16_grounding_is_project_scoped_caps_top_k_and_skips_llm_without_context` — PASS
- AC-17 `test_ac17_low_verdict_flags_in_one_transaction_and_high_verdict_never_clears` — PASS
- AC-18 `test_ac18_default_disabled_reports_disabled_and_keeps_the_harness_offline` — PASS
- AC-19 `test_ac19_judge_failure_and_unknown_case_leave_db_unchanged` — PASS
- AC-20 `test_ac20_token_gate_masks_secrets_writes_one_usage_row_and_persists_no_text` — PASS

## Developer-reported oracle defects — re-verified fixed in the QA-owned test file
- F127-R2 AC-15 (`:508` reported → `:476`): `insert_case()` returns 8 keys (`:150-159`) vs 14-col `_case_row`; test now snapshots `_case_row(conn, "C-15")` after seeding (`:476`) and compares full rows (`:525`). Unsatisfiable as reported; fixed and passing.
- F127-R3a AC-20 (`:1157` reported → `:1286`): `SettingsStore.put` upserts in place (`app/settings/store.py:230-238`), delta is `(0,1)`; test now asserts `(0,1)` (`:1285-1288`), revision +1 (`:1289-1291`), and exactly one global row for the key (`:1292-1296`).
- F127-R3b AC-20 (`:1234` reported → `:1372`): `_seeded_input_tables()` (`:200-213`) skips only self-seeded `test_cases`/`document_chunks*` (incl. FTS5 shadow tables); product-written rows stay scanned, judge-text scan remains whole-DB (`:1377-1380`).
- No other assertion proven unsatisfiable by the spec/design at HEAD; no test-file edit made in this attempt (candidate `5bfdc8371` already carries the fixes, byte-identical at HEAD).

## Design-vs-oracle divergences (recorded, non-blocking)
- F127-QA-1: `app/evaluation/cross_model.py:522` — `ok` rows return `review_flag=None`; oracles `:843` and `:1327` assert `None`; design line 32 says existing value (null only disabled). AC-17 DB invariant passes (`:845`, `:868`). Owner: solution-designer.
- F127-QA-2: `_ground_case` / `_field_queries` (`cross_model.py:161-219`) — per-field fallback after the full query misses, vs design line 30 single query; deterministic, project-scoped, top-k capped; AC-16 passes. Owner: solution-designer.

## Scope
Edited: this report only. Source/reviewer untouched. Carry-over reviewer notes: F127-R6 (`evaluation/settings.py:51-61`), F127-R7 (`repository/repository.py:1218-1227`) — backend-developer.

## Verdict
Pass — AC-14..AC-20 green on HEAD `698dcc6e4` with fresh receipts (8/8 + 31/31), ruff clean, F-127 bytes unchanged from the QA-tested candidate.

Re-emitted (no-shell) for validation revision ca1f4f821: F-127 bytes unchanged since 698dcc6e4; receipts cited from that run, not re-run this attempt.

Re-emitted (no-shell) for validation revision d250e566c: F-127 bytes unchanged since 698dcc6e4; receipts cited from that run, not re-run this attempt.

## Fresh in-session receipts — HEAD `f02016b64` (cwd `services/agent-orchestrator`)
- `git rev-parse --short HEAD` → `f02016b64`; report file clean before edit.
- `pytest tests/test/test_cross_model_evaluator.py -q` (via test_runner) → `run_call_00_wK51RugxNYCnH9OJ8LUr1925`, exit 0, **8 passed / 8** in 2.24s.
- `python -m ruff check app/evaluation/cross_model.py app/evaluation/settings.py app/api/eval_router.py app/settings/registry.py app/api/server.py app/repository/repository.py tests/test/test_cross_model_evaluator.py` → exit 0, `All checks passed!`.
- Verdict kept Pass on validation revision `f02016b646055abe7d8b39f57e92a9749b81f6d0`.
