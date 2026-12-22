---
feature-id: F-106
module-id: M-002
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Pass
wave: 1
attempt: 2
last-updated: 2026-12-22
---
## What ran (cwd `services/agent-orchestrator`)
- `python -m ruff check app tests` → exit 0, `All checks passed!` (declared verify command).
- `test_runner` (`pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q`, receipt `run_call_00_b3xIXpBCzfpU0NezYu6B8046`) → 16 failed / 16 total, exit 1, all expected pre-dev reds (no collection/syntax errors): 15 fail at `_require_v10()` with `SCHEMA_VERSION == 10, got 9`; `test_ac23_pydantic_models_validate_and_round_trip` fails with `app.models.sop must re-export ['TestSuite', 'SuiteCase']`. Wave-2 owns the green run after WO-f106-v10-schema + WO-f106-suite-repo.
## Acceptance map
- Feature map written: `qa/acceptance-map.json` (AC-20..AC-26). Module canonical map `test/acceptance/core-storage/acceptance-map.json` has AC-20..AC-26 appended (feature `F-106`, gray-box, verbatim Then + machine check, execution `pipeline`).
- BLOCKED (write guard, not content): `docs/modules/M-002-core-storage/qa/acceptance-map.json` is outside this feature-scoped session's writable dir; orchestrator/module-scoped wave 2 must append the same 7 rows.
## Oracles (16 tests)
- AC-20 `test_suite_migration_v10.py`: `test_ac20_head_is_v10_and_a_rerun_is_a_noop`, `test_ac20_fresh_and_v9_databases_converge_on_the_v10_schema`, `test_ac20_failed_step10_rolls_back_to_v9_with_no_v10_object_left` — head 10, contiguous `_LADDER`, fresh vs v1..v9-walked convergence on identical v10 SQL, columns/NOT NULL/defaults/PK/UNIQUE, re-run no-op, wrong-shaped `test_suites` rollback to `user_version=9` with no v10 object + successful retry.
- AC-21 `test_suite_storage.py`: `test_ac21_test_suites_table_shape_constraints_and_cascade`, `test_ac21_create_and_list_suites_round_trip_and_errors` — DDL shape, DEFAULT `'{}'`, FK CASCADE on project delete, UNIQUE(project_id,name); create/get/list round trip, trim, SUITE- id, nested criteria, ORDER BY created_at,id, project isolation, IntegrityError/ValueError with 0 row change.
- AC-22 `test_suite_storage.py`: `test_ac22_suite_cases_table_shape_pk_fks_and_index` — PK (suite_id,case_id), both FK CASCADE, order_no DEFAULT 0, `idx_suite_cases_order` + EXPLAIN QUERY PLAN, duplicate IntegrityError, delete case/suite cascades membership.
- AC-23 `test_suite_storage.py`: `test_ac23_suite_lifecycle_create_get_update_delete_with_errors`, `test_ac23_membership_add_list_remove_and_typed_errors`, `test_ac23_writes_go_through_single_writer_queue`, `test_ac23_pydantic_models_validate_and_round_trip` — lifecycle + `updated_at` bump (SQL-backdated, no sleep), typed errors/0 row change, membership add (MAX+1 / explicit / duplicate / foreign / bad order), remove, order, persistence across connection; 6 writes counted through `Repository(conn, queue=RecordingQueue)`; model defaults, `TestSuite.__test__ is False`, lossless round trip, `SopArtifact` unchanged.
- AC-24 `test_suite_migration_v10.py`: `test_ac24_head_pins_updated_and_migrations_blob_repinned` — `SCHEMA_VERSION = 10` source, `PINNED_MIGRATIONS_BLOB` == git-blob sha1 of `migrations.py`, repo-wide scan for non-comment `SCHEMA_VERSION == 9` / `SCHEMA_VERSION = 9`. Full gate = pytest over AC-24's 14 files + ruff + `python scripts/check_layers.py` in wave 2.
- AC-25 `test_suite_migration_v10.py`: `test_ac25_v10_is_additive_only_and_keeps_v1_to_v9_rows`, `test_ac25_migrate_refuses_v11_with_exact_message` — object diff is exactly the 3 v10 objects, v1..v9 SQL/rows unchanged, second connection reads v10; `user_version=11` → exact RuntimeError text, version stays 11.
- AC-26 `test_suite_storage.py`: `test_ac26_reorder_normalises_order_and_rejects_bad_membership`, `test_ac26_criteria_json_defaults_and_nested_round_trip_after_reopen`, `test_ac26_project_isolation_for_suites_and_membership` — reorder 0..n-1 in returned/list/raw DB, bad sets ValueError with rows unchanged, missing suite KeyError, `{}` default + nested unicode round trip, project isolation.
## Notes / gaps
- AC-24 file list: brief's 14 files match live grep (`test_active_scan_adapter`, `test_agent_profiles`, `test_mcp_policy`, `test_memory_migration_v9`, `test_migration_ladder_projects`, `test_prompt_templates`, `test_scan_scope_opt_in`, `test_storage_indexes`, `test_target_adapter_core`, `test_target_desktop_evidence`, `test_target_mobile_evidence`, `test_usage_migration_v8`, `test_vision_grounding_guard`, `test_vision_policy_budget`); the design-plan WO's differing 14 (cutover/zero_leak/memory_recall_api…) are not the live pins — use the brief's list. `_LADDER`-head list pins are covered by running those files in wave 2, not by the SCHEMA_VERSION scan.
- AC-25 frozen-file criteria (no `/suites` route; `app/schemas/test_artifact.py`, generator, assertion, LLM, UI, campaign untouched) are diff-based → verify with `git diff --name-only` in wave 2.
- Tests pin the landed design contract exactly (keyword-only `create_suite`, optional `project_id` guards, `add_suite_case(..., order_no=None)`, models re-exported from `app.models.sop`).
- Gap: module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` append declined by write guard (above); no product-coverage gap.
## Revision / resubmission (attempt 2)
- Re-dispatched after attempt 1 was stamped `Changes-requested` mechanically by a seat-mutation guard on the shared claim ledger (`docs/intel/_run-claim.json` touched by sibling P9 lanes), not for any finding against the wave-1 oracles. BA re-confirmed Pass with no defect; the F-106 oracle files and maps on disk are unchanged.
- Re-verified against the accepted brief `feature-brief.md`, `ba/00-lean-spec.md` and `design/00-design-plan.md`: no oracle changes needed.
- Fresh test run (`pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q`, cwd `services/agent-orchestrator`, receipt `run_call_00_mxzog6UnR97wOTLihPwt0296`) → 16 failed / 16 total, exit 1, all expected pre-dev reds, no collection/syntax errors: 15 at `_require_v10()` (`SCHEMA_VERSION == 10, got 9`) and 1 at `test_ac23_pydantic_models_validate_and_round_trip` (`app.models.sop must re-export ['TestSuite', 'SuiteCase']`). Matches attempt-1 results.
- Fresh lint (`python -m ruff check app tests`, cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`, 0 violations.
- Write scope respected: only F-106's own files (2 test files, feature `qa/acceptance-map.json`, this report); `docs/intel/_run-claim.json` and module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` untouched (module map left to wave 2 as before); no source/product file edited.
## Verdict — Pass (oracles + maps authored; 16/16 red for expected pre-dev reasons; ruff green; re-verified on attempt 2)
