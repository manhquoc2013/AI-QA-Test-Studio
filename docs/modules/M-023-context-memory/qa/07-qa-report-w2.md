---
stage: engineering-qa-engineer-wave-2
module: M-023
feature: F-081
verdict: Pass
revision: 484e4a39c0e62d3dfb86db7f6e6603439060b285
candidate: 08e44249409bc0635da008e078e548530cfc4571
date: 2026-12-21
---

# M-023 / F-081 — Wave-2 validation report (Project Memory)

**Scope:** wave-2 validation of the F-081 Project Memory delivery on the handed-over
validation revision `484e4a39c0e62d3dfb86db7f6e6603439060b285` (candidate code in
`08e44249409bc0635da008e078e548530cfc4571`, gate scope in `484e4a39c`). Every command
below was run by this seat (qa-engineer, verification owner for this revision) from
`services/agent-orchestrator` unless a different cwd is stated.

## Receipts (executed on 484e4a39c)

| # | Command (cwd) | Outcome | Receipt |
|---|---|---|---|
| 1 | `pytest -q tests/test/test_project_memory.py tests/test/test_memory_zero_leak.py tests/test/test_memory_migration_v9.py` (`services/agent-orchestrator`) | exit 0; **37 passed, 37 total** (`37 passed in 30.60s`) | `run_call_00_pagNPTjQ6TFYOeTWEHC53094` |
| 2 | `pytest -q tests/test/test_storage_indexes.py tests/test/test_migration_ladder_projects.py tests/test/test_usage_migration_v8.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_policy_budget.py tests/test/test_vision_grounding_guard.py tests/test/test_agent_profiles.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_prompt_templates.py` (`services/agent-orchestrator`) | exit 0; **86 passed, 86 total** (`86 passed in 40.38s`) | `run_call_00_WZG0GVqanVIDbIEoFa0x2798` |
| 3 | `pytest -q tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py tests/test/test_settings_api.py tests/test/test_settings_registry.py` (`services/agent-orchestrator`) | exit 0; **60 passed, 60 total** (`60 passed in 29.21s`) | `run_call_01_mxQoeQu4uzAKRtk2oRiK7175` |
| 4 | `python -m ruff check app tests` (`services/agent-orchestrator`) | exit 0; `All checks passed!` | tool receipt (`lint`, no violations) |
| 5 | `python scripts/check_layers.py` (workspace root) | exit 0; `check_layers: OK` — `202 file(s) scanned, imports clean` | tool receipt (`build`, exit 0) |

Batch 2 was re-run fresh by this seat even though the backend-developer's identical run
4 minutes earlier matched, so the 86-passed row carries this attempt's own receipt.
Batch 1 is the oracle trio: the 34 F-081 criterion→test rows in
`qa/acceptance-map.json` expand to 37 pytest cases because the AC-2 invalid-kind test is
parametrized over 4 inputs (missing, note, empty, null) and all 37 execute and pass.

## AC → test coverage (F-081-AC-1..AC-11, all Must)

| AC | Tests |
|---|---|
| F-081-AC-1 | `test_project_memory.py::test_f081_ac1_duplicate_post_returns_same_row_200_one_active_row_and_one_fts_doc`, `::test_f081_ac1_same_content_in_two_projects_is_isolated` |
| F-081-AC-2 | `test_project_memory.py::test_f081_ac2_all_six_kinds_are_accepted_and_stored`, `::test_f081_ac2_missing_or_unknown_kind_is_422_invalid_args_with_zero_rows` (4 parametrized cases) |
| F-081-AC-3 | `test_project_memory.py::test_f081_ac3_past_expiry_becomes_expired_row_kept_and_excluded_from_recall`, `::test_f081_ac3_lazy_sweep_on_get_and_recall_marks_due_rows_expired` |
| F-081-AC-4 | `test_project_memory.py::test_f081_ac4_supersede_keeps_old_row_marks_superseded_and_recall_returns_new`, `::test_f081_ac4_supersedes_bad_target_is_404_or_409_with_zero_row_changes`, `::test_f081_ac4_reposting_superseded_content_creates_new_active_row` |
| F-081-AC-5 | `test_memory_zero_leak.py::test_f081_ac5_post_get_recall_mask_content_provenance_before_store_and_fts`, `::test_f081_ac5_masked_content_fingerprint_dedupes_two_different_raw_secrets`, `::test_f081_ac5_provenance_only_secret_is_masked_and_never_echoed`, `::test_f081_ac5_error_responses_never_echo_raw_secrets` |
| F-081-AC-6 | `test_project_memory.py::test_f081_ac6_default_app_registers_no_memory_keys_and_routes_refuse_403`, `::test_f081_ac6_shipped_schema_declares_memory_keys_and_defaults`, `::test_f081_ac6_off_by_default_blocks_routes_and_recall_until_enabled` |
| F-081-AC-7 | `test_project_memory.py::test_f081_ac7_post_returns_full_row_provenance_fingerprint_and_defaults`, `::test_f081_ac7_get_list_filters_kind_and_q_and_keeps_statuses`, `::test_f081_ac7_delete_removes_row_and_fts_doc_and_second_delete_is_404`, `::test_f081_ac7_error_matrix_401_404_422_413_leaves_zero_rows_changed` |
| F-081-AC-8 | `test_project_memory.py::test_f081_ac8_recall_top_k_returns_at_most_k_full_items`, `::test_f081_ac8_recall_token_ceiling_drops_whole_items_and_respects_max_tokens_arg`, `::test_f081_ac8_equal_relevance_orders_by_confidence_then_updated_at_desc`, `::test_f081_ac8_no_match_empty_store_and_recall_does_not_write` |
| F-081-AC-9 | `test_project_memory.py::test_f081_ac9_feedback_helpful_raises_confidence_use_count_and_last_used`, `::test_f081_ac9_feedback_unhelpful_lowers_confidence_clamped_and_keeps_use_count`, `::test_f081_ac9_higher_confidence_ranks_first_in_recall_when_relevance_equal`, `::test_f081_ac9_feedback_errors_404_422_403_zero_row_changes` |
| F-081-AC-10 | `test_memory_migration_v9.py::test_f081_ac10_fresh_db_reaches_v9_with_full_shape_constraints_and_indexes`, `::test_f081_ac10_v8_fixture_converges_with_fresh_schema_and_keeps_legacy_row`, `::test_f081_ac10_migrate_is_idempotent_no_ddl_and_one_fts_doc_per_memory`, `::test_f081_ac10_step_nine_failure_rolls_back_to_v8_and_retry_succeeds`, `::test_f081_ac10_ux_pm_active_partial_unique_cascade_and_fks` |
| F-081-AC-11 | `test_project_memory.py::test_f081_ac11_f080_defaults_shipped_composition_and_no_ml_dependencies` |

**Result:** 34 criterion→test rows = 37 pytest cases, **37 passed / 0 failed / 0 skipped**
on `484e4a39c`. `qa/acceptance-map.json` now records all 34 F-081 rows as `pass` with
the `run_call_00_pagNPTjQ6TFYOeTWEHC53094` receipt; the 32 F-080 rows are unchanged.

## Regression and unchanged-behaviour evidence

- **12-file pin regression row (86 passed):** the v8→v9 migration step shifted
  `SCHEMA_VERSION` 8→9, so `test_storage_indexes.py`,
  `test_migration_ladder_projects.py`, `test_usage_migration_v8.py`,
  `test_scan_scope_opt_in.py`, `test_target_adapter_core.py`,
  `test_target_mobile_evidence.py`, `test_vision_policy_budget.py`,
  `test_vision_grounding_guard.py`, `test_agent_profiles.py`,
  `test_active_scan_adapter.py`, `test_mcp_policy.py`, `test_prompt_templates.py` were
  re-pinned; all 86 tests pass on `484e4a39c` with no further edits.
- **F-080 / settings batch (60 passed):** `test_context_compression.py`,
  `test_compression_zero_leak.py`, `test_settings_api.py`, `test_settings_registry.py`
  all pass. `test_compression_zero_leak.py` was not modified by F-081;
  `test_context_compression.py` changed only to add `MEMORY_SETTING_KEYS` to the shipped
  catalog composition expectation (see rework note below).
- **Lint / layering:** ruff clean (`All checks passed!`) and `check_layers.py` clean
  (202 files scanned, imports clean).

## Locked wave-1 report and the four test-defect rework fixes

`docs/modules/M-023-context-memory/qa/07-qa-report-w1.md` is auto-locked as signed QA
evidence in `docs/intel/_meta.json` (`signed_stage: engineering-qa-engineer-wave-1`,
`locked_fields: ["content_hash"]`, `content_hash:
sha256:0bc893e655fedfa40a3cc093a73f3f4caf60babd51b9622db273d25b6316ce84`,
`signed_blob: 628f5cdc56cca5168a55635c32a17776d50ae59d`). It is left untouched; the
four test-defect rework fixes made after it was signed are recorded here:

1. `services/agent-orchestrator/tests/test/test_memory_zero_leak.py` — the recall probe
   queries `"auth"` (`_recall(conn, app.state.settings, PROJECT_ID, "auth")`, line 472)
   so FTS targets the secret-bearing content row instead of a non-matching term.
2. `services/agent-orchestrator/tests/test/test_memory_migration_v9.py` — `active-3`
   fixture in `test_f081_ac10_ux_pm_active_partial_unique_cascade_and_fks` (lines
   466-481): after deleting `active-1`, a `superseded` row with the same fingerprint and
   then `active-3` as `active` are inserted; proves `ux_pm_active` is partial
   (`WHERE status = 'active'`) and 5 rows coexist before the cascade check.
3. `services/agent-orchestrator/tests/test/test_context_compression.py` — imports
   `MEMORY_SETTING_KEYS` from `app.memory` (line 960) and composes it into the shipped
   key list (`*MEMORY_SETTING_KEYS`, line 987) for F-080-AC-7.
4. `services/agent-orchestrator/tests/test/test_account_lease.py` — the newer-database
   refusal test now sets `PRAGMA user_version = {migrations.SCHEMA_VERSION + 1}` (line
   429) instead of the hard-coded `9`, so it stays ahead of the ladder at v9.

## Boundary statement

Files written by this wave-2 seat: `qa/07-qa-report-w2.md` (new) and
`qa/acceptance-map.json` (34 F-081 rows `red`→`pass`, F-080 rows preserved). No source
code, tests, `_state.md`, `docs/intel/**`, `_features/F-081-project-memory/feature-brief.md`
(remains `status: proposed`), release note, wave-1 report or `.archive/` files were
modified by this seat.

## Gaps

- None blocking. Non-blocking observation carried forward: `qa/acceptance-map.json` is
  written by the QA seat at wave-2 (not by the test runner), so the settled stage gate
  should treat this report plus the receipts above as the wave-2 proof.
