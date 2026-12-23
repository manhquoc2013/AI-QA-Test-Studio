---
feature-id: F-106
module-id: M-002
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer-wave-2
verdict: Pass
wave: 2
revision: 4e53bf4555ed5e3a838797a951da76da2c0a4185
last-updated: 2026-12-23
---

# QA Wave-2 Report — F-106 TestSuite Storage & Schema v10 (M-002)

Candidate verified: HEAD `4e53bf4555ed5e3a838797a951da76da2c0a4185` (validation candidate `87a6cd62` carrying dev wave-1 + round-2 rework; worktree clean, app/tests unchanged). QA-owned oracle edits are committed in the candidate.

## Receipts (all run this seat, on this revision)

| Gate | cwd | Command | Receipt | Result |
|---|---|---|---|---|
| AC-20..AC-26 exact-file oracle | `services/agent-orchestrator` | `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` | `run_call_00_0bVdL6YnC5mgtXjvffcj1729` | **18 passed / 18 total**, exit 0 |
| AC-24 14 pinned files | `services/agent-orchestrator` | `pytest tests/test/test_agent_profiles.py tests/test/test_prompt_templates.py tests/test/test_usage_migration_v8.py tests/test/test_storage_indexes.py tests/test/test_memory_migration_v9.py tests/test/test_target_adapter_core.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_policy_budget.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_migration_ladder_projects.py tests/test/test_vision_grounding_guard.py -q` | `run_call_01_tNkQZxwCNtdfBCO5Z54e3272` | **96 passed / 96 total**, exit 0 |
| Python lint | `services/agent-orchestrator` | `python -m ruff check app tests` | bash exit 0 | `All checks passed!`, 0 violations |
| Layer invariant | repo root | `python scripts/check_layers.py` | bash exit 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

Test typecheck: NONE declared for Python at `services/agent-orchestrator/` (no phase separate from build).

## Oracle coverage (AC-20..AC-26)

- AC-20 (`test_ac20_head_is_v10_and_a_rerun_is_a_noop`, `test_ac20_fresh_and_v9_databases_converge_on_the_v10_schema`, `test_ac20_failed_step10_rolls_back_to_v9_with_no_v10_object_left`)
- AC-21 (`test_ac21_test_suites_table_shape_constraints_and_cascade`, `test_ac21_create_and_list_suites_round_trip_and_errors`, `test_ac21_explicit_suite_id_is_trimmed`)
- AC-22 (`test_ac22_suite_cases_table_shape_pk_fks_and_index`)
- AC-23 (`test_ac23_suite_lifecycle_create_get_update_delete_with_errors`, `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row`, `test_ac23_membership_add_list_remove_and_typed_errors`, `test_ac23_writes_go_through_single_writer_queue`, `test_ac23_pydantic_models_validate_and_round_trip`)
- AC-24 (`test_ac24_head_pins_updated_and_migrations_blob_repinned`)
- AC-25 (`test_ac25_v10_is_additive_only_and_keeps_v1_to_v9_rows`, `test_ac25_migrate_refuses_v11_with_exact_message`)
- AC-26 (`test_ac26_reorder_normalises_order_and_rejects_bad_membership`, `test_ac26_criteria_json_defaults_and_nested_round_trip_after_reopen`, `test_ac26_project_isolation_for_suites_and_membership`)

QA-owned oracle edits confirmed present on disk:
1. `tests/test/test_suite_migration_v10.py:374` `_git_blob_sha1` normalises CRLF→LF (`.replace(b"\r\n", b"\n")`) before the git-blob sha1.
2. `tests/test/test_suite_storage.py:481` `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row` — corrupt `criteria_json` (`"{not-json"`, `"[1, 2]"`) → `update_suite` raises `ValueError`, stored row unchanged (rollback).
3. `tests/test/test_suite_storage.py:314` `test_ac21_explicit_suite_id_is_trimmed` — `suite_id="  SUITE-trimmed  "` persists `"SUITE-trimmed"`; blank raises `ValueError`.

## AC-25 frozen-surface check

- F-106 code commits `3855b480b`, `0d3ca18b1`, `67391f2aa` touch only `app/storage/migrations.py`, `app/repository/repository.py`, `app/schemas/sop_models.py`, `app/models/sop.py`, the head-10 pin tests and F-106 docs — no `app/api/*`, no `app/generator/*`, no `app/llm/*`, no `app/schemas/test_artifact.py`, no `apps/desktop-ui`, no `crates/`.
- Live `/suites*` routes (`app/suites/router.py:172-299`, registered via `app/api/server.py:88`) and `targets_router.py:182` come from sibling lanes (`adb550a4a feat(M-032)` suite API, F-107 targets), not from F-106 commits.
- No F-106 `/suites` route or campaign wiring was added by this feature.

## Acceptance map

- Feature map `qa/acceptance-map.json`: 7 F-106 rows AC-20..AC-26, consistent with oracle names above.
- Module map `docs/modules/M-002-core-storage/qa/acceptance-map.json`: AC-1..AC-19 preserved (AC-12 keeps `due_stage: release`) and AC-20..AC-26 appended at lines 21-27 verbatim from the feature map (committed `77dca2ebd`); earlier `NEED_MODULE_SCOPE_WRITE` blocker resolved.

## Notes / gaps

- Both report paths written (`07-qa-report-w2.md` canonical per Required output; `08-qa-report-w2.md` alias per task header, same receipts).
- No product source edited; `docs/intel/_run-claim.json` untouched.

## Verdict — Pass

All AC-20..AC-26 oracles (18/18), the 14 AC-24 pin files (96/96), `ruff check app tests` and `scripts/check_layers.py` are green on candidate `4e53bf455`; module acceptance map carries AC-20..AC-26; AC-25 frozen-surface check clean.
