---
module: M-032
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 25839731417ec49f7cf54572332878de1900661e
revision-tested: 574c23fcc2dded2fcbd98fa723257c7dd2d34043
last-updated: 2026-12-23
---
# M-032 — QA wave-2: WO-verify-gates (QA-4, AC-6/AC-12)

## Summary — Pass (high)
Fresh gate run for WO-verify-gates on the handed-over M-032 tree. Gate-time HEAD `574c23fcc`; dispatch validation revision `25839731417` is an ancestor and `git diff --name-only 25839731417..574c23fcc -- services/agent-orchestrator docs/intel/_gates.json docs/modules/M-032-test-suite-assertion` is empty — no product, test or gate-declaration byte moved since the handed-over revision. `git status --porcelain` over the same paths is empty. All three QA-4 gates exit 0, 12/12 acceptance-map oracles pass, no regression in M-002/M-011/M-020 files. No source/test/other-lane file edited.

## Receipts (fresh, this pass, HEAD `574c23fcc`)
| # | Command (cwd) | Exit | Output | Receipt |
|---|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` | lint |
| 2 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (svc dir, test_runner) | 0 | 27 passed, 27 total (4.02 s) | `run_call_01_qhwgleW7bFn7ddxfpasp1118` |
| 3 | `pytest tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py tests/test/test_generator_case_schema.py tests/test/test_generator_script.py tests/test/test_generator_api_test.py tests/test_pom_codegen.py -q` (svc dir, test_runner) | 0 | 46 passed, 46 total (23.22 s) | `run_call_02_vA4XOrhpPcj3DPRrvA8W0850` |
| 4 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` | bash |
| 5 | `pytest tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -v` (svc dir, test_runner) | 0 | 12 passed, 12 total (2.47 s) | `run_call_00_I1vp7joabqIWSIN8DoTf4120` |

#2 = declared 4-file M-032 oracle/suite command; #3 = declared regression command (`docs/intel/_gates.json` `white_box_scopes.M-032`); #4 covers the layer gate. Exact-file pytest per runtime test-scope note; `typecheck: NONE` for Python.

## Coverage vs `qa/acceptance-map.json` (12/12, all Pass)
- AC-1..AC-6: `test_m032_suite_entity_api.py::test_ac1_create_list_get_round_trip_and_404_isolation`, `test_ac2_patch_delete_guards_cascade_and_validation`, `test_ac3_membership_add_remove_reorder`, `test_ac4_run_designs_campaign_in_suite_order`, `test_ac5_token_gate_and_payload_bounds`, `test_ac6_no_new_schema_and_repository_only_writes`.
- AC-7..AC-12: `test_m032_assertion_library.py::test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips`, `test_ac8_shared_library_is_single_seam_and_validates_expected`, `test_ac9_browser_codegen_kind_matrix_and_bounds`, `test_ac10_api_codegen_kind_matrix_and_rejections`, `test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds`, `test_ac12_generator_package_stays_deterministic_no_network_or_db`.
All 12 ran in receipt #5 and inside #2. AC-6/AC-12 also supported by receipts #1/#2/#3/#4.

## Regression and findings
Receipt #3 (M-002 suite storage/migration v10, M-011 generator case/script/api/POM goldens): 46 passed, 0 failed. Developer suites `test_suites_api.py` (5) + `test_assertion_library.py` (9) passed inside #2. No defects, no blockers, no changes requested. Prior QA wave-2 report exists only archived (`qa/07-qa-report-w2.md`); this is the fresh canonical one written via `write_artifact`.
