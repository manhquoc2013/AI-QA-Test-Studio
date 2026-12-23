---
module: M-032
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 555e82505849b850de4ef36544a8f2eed5be3923
revision-tested: 8024663d8137d8671820e7fffc7b07fcb6438034
last-updated: 2026-12-23
---
# M-032 — QA wave-2 re-certification: WO-verify-gates

## Summary — Pass (high)

All three gates exit 0 on the current tree. HEAD at report write is `8024663d8` (gate start `112457c1b`; validation revision `555e82505` is an ancestor). `git diff --name-only 555e82505..8024663d8 -- services/agent-orchestrator scripts apps/desktop-ui docs/intel/_gates.json` is empty and `git status --short -- services/agent-orchestrator` is empty, so no M-032 product/test byte or gate input changed; receipts apply to `555e82505`, `112457c1b` and `8024663d8`. `ai-kit-gate` was not run by this seat per dispatch (stage record executes the declared white-box scope; `_evidence.json` already holds `white_box: true`, 27 + 44 pass). No source or test file was edited.

## Receipts (fresh, this attempt)

| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed, 27 total** (4.51 s), receipt `run_call_03_H6BAcpZzjOSD5JivdOQ30040` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `pytest tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py tests/test/test_generator_case_schema.py tests/test/test_generator_script.py tests/test/test_generator_api_test.py tests/test_pom_codegen.py -q` (`services/agent-orchestrator`, test_runner; declared M-032 white-box cmd 2 / M-002+M-011) | 0 | **44 passed, 44 total** (20.14 s), receipt `run_call_02_MCc5yEL7GrGD67ZgA08B4275` |
| 5 | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts` (`apps/desktop-ui`, test_runner; M-020/F-121 consumers) | 0 | **15 passed, 0 failed, 0 skipped**, receipt `run_call_03_vzDev5Stx1yZ4OFd5Drl5449` |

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

All 12 acceptance-map `test_name` entries exist in the two oracle files (6 + 6). No defects found. `assumption:` full `pytest` was not run (runtime exact-file scope); declared M-032 white-box scope is `docs/intel/_gates.json:150-153`. Overturnable by orchestrator if a whole-suite gate is required.
