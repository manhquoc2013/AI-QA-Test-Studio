---
module: M-030
feature: F-127
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
validation_revision: c465dc0ad528fd0fd2cd4cd8fcc5b074648721a4
executed_revision: 354ec4793a76d6156fdf7238f3978e18a3b939f3
candidate: 5bfdc8371 (QA test fixes + real-binding fallback oracle)
---
# F-127 — QA wave 2: Pass on c465dc0ad
8/8 acceptance oracles and 31/31 regressions pass; ruff clean. `git diff 354ec4793 c465dc0ad -- <7 F-127 files>` empty and working tree clean for those paths, so validated bytes equal HEAD.

## Receipts (cwd `services/agent-orchestrator`, executed this attempt)
- `python -m pytest tests/test/test_cross_model_evaluator.py -q` (via test_runner/pytest) → `run_call_00_MFnZ0jQEzSsgwACzKtht4095`, exit 0, **8 passed / 8**.
- `pytest tests/test/test_eval_harness.py tests/test/test_vision_policy_budget.py tests/test/test_settings_ui_theme.py tests/test/acceptance/test_f007_repository_sop.py -q` → `run_call_00_hHzJ8O5Lms5ToLP58BBb4024`, exit 0, **31 passed / 31**.
- `python -m ruff check app/evaluation/cross_model.py app/evaluation/settings.py app/api/eval_router.py app/settings/registry.py app/api/server.py app/repository/repository.py tests/test/test_cross_model_evaluator.py` → exit 0, `All checks passed!`
- `python -m ruff check app tests` → exit 0, `All checks passed!`
- Cited (not re-run): code-reviewer Pass on `04f11d8c0`, F-127 paths byte-identical (`reviewer/08-review-report.md`).

## Acceptance (all 9 `acceptance-map.json` mappings green)
- AC-14 `test_ac14_evaluator_uses_a_different_model_through_runtime_and_reports_both_models` — PASS
- AC-15 `test_ac15_no_different_model_returns_typed_error_and_changes_no_flag`, `test_ac15_real_binding_fallback_never_self_judges` — PASS
- AC-16 `test_ac16_grounding_is_project_scoped_caps_top_k_and_skips_llm_without_context` — PASS
- AC-17 `test_ac17_low_verdict_flags_in_one_transaction_and_high_verdict_never_clears` — PASS
- AC-18 `test_ac18_default_disabled_reports_disabled_and_keeps_the_harness_offline` — PASS
- AC-19 `test_ac19_judge_failure_and_unknown_case_leave_db_unchanged` — PASS
- AC-20 `test_ac20_token_gate_masks_secrets_writes_one_usage_row_and_persists_no_text` — PASS

## Developer-reported oracle defects — verified fixed (test file only)
- F127-R2 AC-15 `:508`→`:476`: `insert_case()` returns 8 keys (`:150-159`) vs 14-col `_case_row`; now snapshots/compares `_case_row("C-15")` (`:476`, `:525`). Unsatisfiable as reported; fixed.
- F127-R3a AC-20 `:1157`→`:1278-1300`: `SettingsStore.put` upserts in place (`app/settings/store.py:230-238`) so delta is `(0,1)`; oracle asserts `(0,1)`, revision +1, one global row.
- F127-R3b AC-20 `:1234`→`:1372`: `_seeded_input_tables()` (`:200-213`) skips only self-seeded `test_cases`/`document_chunks*` (incl. FTS5 shadow); judge-text scan stays whole-DB (`:1377-1380`). Fixed.
- No other assertion proven unsatisfiable; no further test edits needed (candidate `5bfdc8371` already carries them).

## Design-vs-oracle divergences (recorded, non-blocking)
- F127-QA-1: `app/evaluation/cross_model.py:522` ok rows return `review_flag=None`; oracles `:843`,`:1327` assert `None`; design lines 32-33 say existing value (null only disabled). AC-17 DB invariant passes (`:845`,`:868`). Owner: solution-designer.
- F127-QA-2: `_ground_case` (`cross_model.py:185-219`) per-field fallback after full query vs design line 30 single query; deterministic, project-scoped, top-k capped; AC-16 passes. Owner: solution-designer.

## Scope
Edited: this report only. Source/reviewer untouched. Carry-over reviewer notes: F127-R6 (`evaluation/settings.py:51-61`), F127-R7 (`repository/repository.py:1218-1227`) — backend-developer.

## Verdict
Pass — AC-14..AC-20 green with executed receipts (8/8 + 31/31), ruff clean, F-127 bytes identical at `c465dc0ad`.
