---
module: M-032
module-name: "Test Suite & Assertion Library"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 672093c1d17f0f6b23dbc79903cc798a8f16c2f0
revision-tested: 365cd4432 (code and tests byte-identical to 672093c1d; docs/chore commits after it)
last-updated: 2026-12-23
---
# M-032 — QA wave-2 (fresh verifier): WO-verify-gates

## Summary — Pass (high)
Fresh verification on the assigned validation revision `672093c1d17f0f6b23dbc79903cc798a8f16c2f0` (shared main worktree; HEAD moved to `365cd4432` by other modules' docs/chore commits during this stage, with **empty diff** under `services/agent-orchestrator/app`, `services/agent-orchestrator/tests`, `apps/desktop-ui/src`, `apps/desktop-ui/tests` and `scripts`). All 12 acceptance cases (AC-1..AC-12) execute green, ruff and `check_layers.py` exit 0, the M-002/M-011/M-020 regression batteries exit 0, and the M-032 white-box gate scope is now declared and recorded green.

**White-box gate fix round:** the prior refusal was `white_box_suite · white-box-suite-incomplete` (`docs/intel/_gates.json` had no `white_box_scopes.M-032`). Declared the bounded M-032 white-box commands through the gate tool (`ai-kit-gate --declare white_box --module M-032`), committed in `652619fa0` (`docs/intel/_gates.json` → `white_box_scopes.M-032`, two commands). Executed the scoped white-box gate: green, `gateFindings: []`, evidence written to `docs/modules/M-032-test-suite-assertion/_evidence.json` and both feature `_evidence.json` files. `ai-kit verify --module M-032 --as-gate` now reports `would_pass: true`, `blocking_findings: []`, `white_box_suite` findings 0 (deferred-to-pass, i.e. the suite gate runs at `sdlc_stage_done`).

## Receipts (executed this attempt, fresh)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 3 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed, 27 total** (3.64 s), receipt `run_call_00_UUxOk237kuHU6iwQwjgV8585` |
| 4 | `pytest tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **12 passed, 12 total** (3.14 s), receipt `run_call_01_SLWUpM0USrOKMD6vmkXD3604` — AC-1..AC-12 oracle |
| 5 | 24-file regression battery `pytest -q …` (`services/agent-orchestrator`, test_runner; list below) | 0 | **140 passed, 140 total** (23.77 s), receipt `run_call_00_PvFhxac1Fm1gxj0VrhWJ8985` |
| 6 | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts` (`apps/desktop-ui`, test_runner) | 0 | **15 passed, 0 failed, 0 skipped** (0.50 s), receipt `run_call_02_5jusExcdYM2kdB0vRaGG7588` — M-020/F-121 UI consumers |
| 7 | `ai-kit-gate --scope white_box --module M-032` (repo root) | 0 | `white_box: true`, `measured: true`, `gateFindings: []`, subjects 3; command 1 **27 pass** (4.57 s), command 2 **44 pass** (15.23 s); evidence `_evidence.json` at module + F-108 + F-109 |
| 8 | `ai-kit verify --module M-032 --as-gate` (repo root) | 0 | `would_pass: true`, `blocking_findings: []`, `white_box_suite` findings **0** (deferred-to-pass); advisory only: 4× `tests_call_production` `test-no-production-import` |

Declared M-032 white-box scope (`docs/intel/_gates.json` → `white_box_scopes.M-032`, committed `652619fa0`):
1. `pytest services/agent-orchestrator/tests/test/test_suites_api.py services/agent-orchestrator/tests/test/test_assertion_library.py services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py services/agent-orchestrator/tests/test/test_m032_assertion_library.py`
2. `pytest services/agent-orchestrator/tests/test/test_suite_storage.py services/agent-orchestrator/tests/test/test_suite_migration_v10.py services/agent-orchestrator/tests/test/test_generator_case_schema.py services/agent-orchestrator/tests/test/test_generator_script.py services/agent-orchestrator/tests/test/test_generator_api_test.py services/agent-orchestrator/tests/test/test_pom_codegen.py`

24-file battery (receipt #5): the 4 M-032 files above + M-002 `test_suite_storage.py`, `test_suite_migration_v10.py`, `test_storage.py`, `test_storage_indexes.py`, `test_storage_connection_threads.py`, `test_migration_ladder_projects.py`, `test_gap_repository_write_tx.py`, `acceptance/test_f006_sqlite_schema.py`, `acceptance/test_f005_single_writer_queue.py`, `acceptance/test_f027_migration_rollback.py` + M-011 `test_generator_case_schema.py`, `test_generator_script.py`, `test_generator_api_test.py`, `tests/test_pom_codegen.py`, `test_generator_canonical.py`, `test_generator_scenario.py`, `test_generator_coverage.py`, `test_generator_module_gate.py`, `test_generator_oracle_quota.py`, `test_generator_hook.py`.

## Coverage vs `qa/acceptance-map.json` (12/12)
| AC | Oracle file / test | Result |
|---|---|---|
| AC-1 | `test_m032_suite_entity_api.py::test_ac1_create_list_get_round_trip_and_404_isolation` | Pass |
| AC-2 | `test_m032_suite_entity_api.py::test_ac2_patch_delete_guards_cascade_and_validation` | Pass |
| AC-3 | `test_m032_suite_entity_api.py::test_ac3_membership_add_remove_reorder` | Pass |
| AC-4 | `test_m032_suite_entity_api.py::test_ac4_run_designs_campaign_in_suite_order` | Pass |
| AC-5 | `test_m032_suite_entity_api.py::test_ac5_token_gate_and_payload_bounds` | Pass |
| AC-6 | `test_m032_suite_entity_api.py::test_ac6_no_new_schema_and_repository_only_writes` + gates #1/#2/#5/#7 | Pass |
| AC-7 | `test_m032_assertion_library.py::test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | Pass |
| AC-8 | `test_m032_assertion_library.py::test_ac8_shared_library_is_single_seam_and_validates_expected` | Pass |
| AC-9 | `test_m032_assertion_library.py::test_ac9_browser_codegen_kind_matrix_and_bounds` | Pass |
| AC-10 | `test_m032_assertion_library.py::test_ac10_api_codegen_kind_matrix_and_rejections` | Pass |
| AC-11 | `test_m032_assertion_library.py::test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | Pass |
| AC-12 | `test_m032_assertion_library.py::test_ac12_generator_package_stays_deterministic_no_network_or_db` + gates #1/#2/#5/#7 | Pass |

All 12 `test_name` values in `qa/acceptance-map.json` match the test functions present in the two oracle files (exactly 12 `def test_ac<N>_` definitions, 6 + 6). No missing or extra acceptance map entries.

## Defects found
None. No M-032 product or oracle defect was observed on the validation revision; no source or test file was edited by this seat.

## Revision / tree notes (shared main worktree)
- Assigned validation revision `672093c1d17f0f6b23dbc79903cc798a8f16c2f0`; HEAD observed at `365cd4432` (other modules' docs/chore commits). `git diff --stat 672093c1d..HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests scripts` is **empty**, so all receipts apply to the current tree.
- Delta vs the previously verified revision `a0e46b0d9` under those paths: only `services/agent-orchestrator/app/generator/coverage.py` (email sample built by concatenation so the outbound mask does not rewrite it; M-011 module, outside M-032's delivered code) — covered green by the 24-file battery including `test_generator_coverage.py`.
- Gate declaration is committed (`652619fa0`, `docs/intel/_gates.json`); `_evidence.json` files at module and feature level are written by the gate tool and are untracked in the shared worktree at report time (engine commits lane delivery on Pass record). Other lanes' modified/untracked files were left untouched.
- Advisory (non-blocking): `ai-kit verify --module M-032 --as-gate` lists 4 advisory `tests_call_production` findings (`test-no-production-import`) on the four M-032 test files; `blocking_findings` is empty.

## Assumptions
- `assumption:` The full `python -m pytest` suite was not executed; per the runtime test-scope note ("the exact-file test command") and the brief's allowance, the M-032 exact files plus the M-002/M-011/M-020 regression batteries above were run (receipts #3–#6, all green) and the declared M-032 white-box scope was run through `ai-kit-gate` (receipt #7). Overturnable by the orchestrator if a whole-suite gate is still required.
