---
module: M-032
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: be6304418e97061f659cf876edfa7ee154fa16e9
revision-tested: be6304418e97061f659cf876edfa7ee154fa16e9
last-updated: 2026-12-23
---
# M-032 — QA wave-2 re-certification: WO-verify-gates

## Summary — Pass (high)

Fresh re-certification after the forced `stage_rollback`. Current HEAD is `be6304418e97061f659cf876edfa7ee154fa16e9` (identical to the dispatch validation revision). All three required gates plus the M-002/M-011/M-020 regression set exit 0 on this tree. `git diff --name-only 27d8c999e..HEAD -- services/agent-orchestrator` lists only other-lane files (`app/explorer/crawler.py`, `app/generator/coverage.py`, `app/learning/guidance.py`, `app/learning/hooks.py`, `tests/explorer/test_context_aware_crawler.py`, `tests/test/test_learning_recurrent_slice.py`); no M-032 product or test byte changed, and `git status --porcelain` for `services/agent-orchestrator`, `apps/desktop-ui`, `scripts`, `docs/intel/_gates.json` is empty. `ai-kit-gate` was not run by this seat per dispatch (the stage record executes the declared white-box scope). No source, test or other-lane file was edited.

## Receipts (fresh, this attempt on HEAD `be6304418`)

| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed, 27 total** (4.32 s), receipt `run_call_01_BwJBAP9Gz41KYff5DFRC5468` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `pytest tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py tests/test/test_generator_case_schema.py tests/test/test_generator_script.py tests/test/test_generator_api_test.py tests/test_pom_codegen.py -q` (`services/agent-orchestrator`, test_runner; M-002/M-011/M-020 regression) | 0 | **44 passed, 44 total** (26.06 s), receipt `run_call_00_enkrnnSXH2rRucaARK9G9682` |

Note: the dispatch path `tests/test/test_pom_codegen.py` does not exist; the real file is `tests/test_pom_codegen.py` and was run there. The other five targets match the dispatch verbatim.

## Coverage vs `qa/acceptance-map.json` (12/12)

| AC | Oracle test (`test_m032_*`) | Result |
|---|---|---|
| AC-1 | `suite_entity_api::test_ac1_create_list_get_round_trip_and_404_isolation` | Pass |
| AC-2 | `suite_entity_api::test_ac2_patch_delete_guards_cascade_and_validation` | Pass |
| AC-3 | `suite_entity_api::test_ac3_membership_add_remove_reorder` | Pass |
| AC-4 | `suite_entity_api::test_ac4_run_designs_campaign_in_suite_order` | Pass |
| AC-5 | `suite_entity_api::test_ac5_token_gate_and_payload_bounds` | Pass |
| AC-6 | `suite_entity_api::test_ac6_no_new_schema_and_repository_only_writes` + gates #1/#2/#3 | Pass |
| AC-7 | `assertion_library::test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | Pass |
| AC-8 | `assertion_library::test_ac8_shared_library_is_single_seam_and_validates_expected` | Pass |
| AC-9 | `assertion_library::test_ac9_browser_codegen_kind_matrix_and_bounds` | Pass |
| AC-10 | `assertion_library::test_ac10_api_codegen_kind_matrix_and_rejections` | Pass |
| AC-11 | `assertion_library::test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | Pass |
| AC-12 | `assertion_library::test_ac12_generator_package_stays_deterministic_no_network_or_db` + gates #1/#2/#3 | Pass |

All 12 acceptance-map `test_name` entries exist in the two oracle files (6 + 6) and passed. No defects found. `assumption:` full `pytest` was not run (runtime exact-file scope); declared M-032 white-box scope is in `docs/intel/_gates.json`. Overturnable by the orchestrator if a whole-suite gate is required.
