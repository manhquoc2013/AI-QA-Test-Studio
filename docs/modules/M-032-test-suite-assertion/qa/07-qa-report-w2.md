---
module: M-032
module-name: "Test Suite & Assertion Library"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: bec5b324f097791967579a9ab7abe10829a64bf5
revision-tested: bec5b324f097791967579a9ab7abe10829a64bf5
last-updated: 2026-12-23
---
# M-032 — QA wave-2 (fresh verifier): WO-verify-gates

## Summary — Pass (high)
Fresh verification on validation candidate `bec5b324f097791967579a9ab7abe10829a64bf5`. All 12 acceptance cases (AC-1..AC-12) execute green, ruff and `check_layers.py` exit 0, and the M-002/M-011/M-020 regression batteries exit 0. Supersedes the prior wave-2 report (which tested `ccc0f449a`): since that revision, commit `27d8c999e` touched `app/suites/router.py`, `app/suites/service.py` and `tests/test/test_suites_api.py` (422 `field` on service refusals, 401 probe on all suites routes, extra assertions), so every gate was re-executed here from scratch.

## Receipts (executed this run)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 3 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed, 27 total** (3.28 s), receipt `run_call_00_BKO6LrOmbuc0bbCfPkxu0917` |
| 4 | `pytest tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **12 passed, 12 total** (2.44 s), receipt `run_call_00_qGY3Qs2u0hEuJS7sbT2I8714` — AC-1..AC-12 oracle |
| 5 | `pytest` 24-file regression battery (`services/agent-orchestrator`, test_runner; list below) | 0 | **140 passed, 140 total** (28.28 s), receipt `run_call_00_ld2YXEWVLyUmcphyfVEB1357` |
| 6 | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts` (`apps/desktop-ui`, test_runner) | 0 | **15 passed, 0 failed** (0.51 s), receipt `run_call_01_Qk6TjjykrBPwHSd6a80T2264` — M-020/F-121 UI consumers |

24-file battery (receipt #5): the 4 M-032 files above + M-002 `test_suite_storage.py`, `test_suite_migration_v10.py`, `test_storage.py`, `test_storage_indexes.py`, `test_storage_connection_threads.py`, `test_migration_ladder_projects.py`, `test_gap_repository_write_tx.py`, `acceptance/test_f006_sqlite_schema.py`, `acceptance/test_f005_single_writer_queue.py`, `acceptance/test_f027_migration_rollback.py` + M-011 `test_generator_case_schema.py`, `test_generator_script.py`, `test_generator_api_test.py`, `tests/test_pom_codegen.py`, `test_generator_canonical.py`, `test_generator_scenario.py`, `test_generator_coverage.py`, `test_generator_module_gate.py`, `test_generator_oracle_quota.py`, `test_generator_hook.py`.

## Coverage vs `qa/acceptance-map.json` (12/12)
| AC | Oracle file / test | Result |
|---|---|---|
| AC-1 | `test_m032_suite_entity_api.py::test_ac1_create_list_get_round_trip_and_404_isolation` | Pass |
| AC-2 | `test_m032_suite_entity_api.py::test_ac2_patch_delete_guards_cascade_and_validation` | Pass |
| AC-3 | `test_m032_suite_entity_api.py::test_ac3_membership_add_remove_reorder` | Pass |
| AC-4 | `test_m032_suite_entity_api.py::test_ac4_run_designs_campaign_in_suite_order` | Pass |
| AC-5 | `test_m032_suite_entity_api.py::test_ac5_token_gate_and_payload_bounds` | Pass |
| AC-6 | `test_m032_suite_entity_api.py::test_ac6_no_new_schema_and_repository_only_writes` + gates #1/#2/#5 | Pass |
| AC-7 | `test_m032_assertion_library.py::test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | Pass |
| AC-8 | `test_m032_assertion_library.py::test_ac8_shared_library_is_single_seam_and_validates_expected` | Pass |
| AC-9 | `test_m032_assertion_library.py::test_ac9_browser_codegen_kind_matrix_and_bounds` | Pass |
| AC-10 | `test_m032_assertion_library.py::test_ac10_api_codegen_kind_matrix_and_rejections` | Pass |
| AC-11 | `test_m032_assertion_library.py::test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | Pass |
| AC-12 | `test_m032_assertion_library.py::test_ac12_generator_package_stays_deterministic_no_network_or_db` + gates #1/#2/#5 | Pass |

All 12 `test_name` values in `qa/acceptance-map.json` match the test functions present in the two oracle files (grep: exactly 12 `def test_ac<N>_` definitions, 6 + 6). No missing or extra acceptance map entries.

## Defects found
None. No M-032 product or oracle defect was observed on `bec5b324f`; no source or test file was edited by this seat.

## Revision / tree notes (shared main worktree)
- HEAD moved `bec5b324f` → `03ba0534f` (two merge commits from other sessions) while the gates ran. `git diff --stat bec5b324f..03ba0534f` touches only `docs/intel/**` and other modules' `_state.md`/report files — **zero diff** under `services/agent-orchestrator/app`, `services/agent-orchestrator/tests`, `apps/desktop-ui/tests`, so all receipts remain valid for the current tree.
- `git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/tests` is empty (clean before and after the runs). Pre-existing uncommitted edits from other lanes under `docs/intel/**` and `docs/modules/M-010|M-011|M-016|M-021/**` were present and left untouched.
- Count delta vs prior report: the exact 4-file run is 27 passed (previously 26) because `27d8c999e` extended `tests/test/test_suites_api.py`.

## Assumptions
- `assumption:` The full `python -m pytest` suite was not executed; per the runtime test-scope note ("the exact-file test command") and the brief's allowance, the M-032 exact files plus the M-002/M-011/M-020 regression batteries above were run (159 Python tests + 15 node tests, all green). Overturnable by the orchestrator if a whole-suite gate is still required.
