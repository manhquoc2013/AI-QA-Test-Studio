---
feature-id: F-106
module-id: M-002
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer-wave-2
verdict: Pass
wave: 2
revision: 297929bb2ab174010094fb33f6ae4fd5c6cd01fa
last-updated: 2026-12-23
---

# QA Wave-2 Report — F-106 TestSuite Storage & Schema v10 (M-002)

Candidate verified: HEAD `297929bb2ab174010094fb33f6ae4fd5c6cd01fa` (code candidate `a14bbb6d6` / c18930e6d, dev wave-1 Pass + review Pass + security Pass). QA-owned oracle edits (2 new tests + CRLF-normalised blob hash) are in the working tree on top of this revision; no product source was edited.

## Receipts (all run this seat, on this revision)

| Gate | cwd | Command | Receipt | Result |
|---|---|---|---|---|
| AC-20..AC-26 exact-file oracle | `services/agent-orchestrator` | `pytest tests/test/test_suite_migration_v10.py tests/test/test_suite_storage.py -q` | `run_call_00_zPsEvQyUNd1NKtu5pmSG7570` | **18 passed / 18 total**, exit 0 (16 wave-1 oracles + 2 new rework-edge oracles) |
| AC-24 14 pinned files | `services/agent-orchestrator` | `pytest tests/test/test_agent_profiles.py tests/test/test_prompt_templates.py tests/test/test_usage_migration_v8.py tests/test/test_storage_indexes.py tests/test/test_memory_migration_v9.py tests/test/test_target_adapter_core.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_desktop_evidence.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_policy_budget.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_migration_ladder_projects.py tests/test/test_vision_grounding_guard.py -q` | `run_call_01_UY1KE9rgbnX5Bg9xot181621` | **96 passed / 96 total**, exit 0 |
| Python lint | `services/agent-orchestrator` | `python -m ruff check app tests` | lint tool call (exit 0) | `All checks passed!`, 0 violations |
| Layer invariant | repo root | `python scripts/check_layers.py` | bash exit 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |

Test typecheck: NONE declared for Python at `services/agent-orchestrator/` (no phase separate from build).

## Oracle coverage (AC-20..AC-26)

All 16 wave-1 oracles pass unchanged on the handed-over revision:
- AC-20 (`test_ac20_head_is_v10_and_a_rerun_is_a_noop`, `test_ac20_fresh_and_v9_databases_converge_on_the_v10_schema`, `test_ac20_failed_step10_rolls_back_to_v9_with_no_v10_object_left`)
- AC-21 (`test_ac21_test_suites_table_shape_constraints_and_cascade`, `test_ac21_create_and_list_suites_round_trip_and_errors`, + new `test_ac21_explicit_suite_id_is_trimmed`)
- AC-22 (`test_ac22_suite_cases_table_shape_pk_fks_and_index`)
- AC-23 (`test_ac23_suite_lifecycle_create_get_update_delete_with_errors`, `test_ac23_membership_add_list_remove_and_typed_errors`, `test_ac23_writes_go_through_single_writer_queue`, `test_ac23_pydantic_models_validate_and_round_trip`, + new `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row`)
- AC-24 (`test_ac24_head_pins_updated_and_migrations_blob_repinned`)
- AC-25 (`test_ac25_v10_is_additive_only_and_keeps_v1_to_v9_rows`, `test_ac25_migrate_refuses_v11_with_exact_message`)
- AC-26 (`test_ac26_reorder_normalises_order_and_rejects_bad_membership`, `test_ac26_criteria_json_defaults_and_nested_round_trip_after_reopen`, `test_ac26_project_isolation_for_suites_and_membership`)

## Wave-2 oracle edits (QA-owned test files, no product source)

1. `services/agent-orchestrator/tests/test/test_suite_migration_v10.py` `_git_blob_sha1` (deferred reviewer finding, clean Windows CRLF checkout): normalises CRLF→LF (`.replace(b"\r\n", b"\n")`) before computing the git-blob sha1, matching `test_storage_indexes._blob_sha1`. Workspace files are `i/lf w/lf` (`git ls-files --eol`), pin `e92bc368e7e5c3731fda1af3f2ca1335b202e10a` still matches.
2. `services/agent-orchestrator/tests/test/test_suite_storage.py` new `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row`: seeds a corrupt stored `criteria_json` (`"{not-json"` and `"[1, 2]"`), calls `update_suite(sid, name="ShouldNotPersist")`, asserts `ValueError` and that `name`, `criteria_json` and `updated_at` in the DB are unchanged (rollback, 0 row change; covers rework `repository.py:1664-1674` decode-before-commit).
3. `services/agent-orchestrator/tests/test/test_suite_storage.py` new `test_ac21_explicit_suite_id_is_trimmed`: `suite_id="  SUITE-trimmed  "` persists/returns `"SUITE-trimmed"`; blank `suite_id="   "` raises `ValueError` with row count unchanged.

## AC-25 frozen-surface check

- F-106 code commits `3855b480b`, `0d3ca18b1`, `67391f2aa` touch only `app/storage/migrations.py`, `app/repository/repository.py`, `app/schemas/sop_models.py`, `app/models/sop.py`, the 14 head-10 pin tests and F-106 docs — no `app/api/*`, no `app/generator/*`, no `app/llm/*`, no `app/schemas/test_artifact.py`, no `apps/desktop-ui`, no `crates/`.
- The live `/suites*` routes (`app/suites/router.py:172-299`, registered via `app/api/server.py`) and `app/schemas/test_artifact.py` changes come from sibling lanes (M-032/F-108 suite API, F-109 assertion library), not from F-106 commits.
- No F-106 `/suites` route or campaign wiring was added by this feature.

## Acceptance map

- Feature map `qa/acceptance-map.json` (already holds the 7 F-106 rows AC-20..AC-26) unchanged and consistent with the oracle file/function names above.
- **BLOCKED (write guard, not content):** appending the 7 verbatim F-106 rows to the module-level `docs/modules/M-002-core-storage/qa/acceptance-map.json` was refused by this session's write guard (declared output is `.../F-106-suite-storage-v9/qa/07-qa-report-w2.md`; the edit tool refuses writes outside that directory). The orchestrator / a module-scoped wave must append the same 7 rows from `docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9/qa/acceptance-map.json` (module map currently ends at AC-19).

## Notes / gaps

- Brief header in one dispatch line named `qa/08-qa-report-w2.md`; the declared Required output and assigned stage scope name `qa/07-qa-report-w2.md` (consistent with `07-qa-report-w1.md`) — written to `07-qa-report-w2.md`.
- No uncommitted edits outside the two QA oracle test files and this report; `docs/intel/_run-claim.json` untouched.
- Revision note: receipts ran with the QA oracle edits present in the worktree on top of `297929bb2`; scope-limited to test files only (no product source changed after dev/review/security receipts).

## Verdict — Pass

All AC-20..AC-26 oracles (18/18), the 14 AC-24 pin files (96/96), `ruff check app tests` and `scripts/check_layers.py` are green on the handed-over candidate. Remaining gap is an administrative write-guard refusal for the module-level acceptance map append, not a product defect.
