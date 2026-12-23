---
module: M-032
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 76f52048fc0531e236fd6d3d98993c9006b92a64
revision-tested: 76f52048fc0531e236fd6d3d98993c9006b92a64
head-at-authoring: 1fe83c9d671a5a3098d1a4a322f78e1e0283ab40
last-updated: 2026-12-23
---
# M-032 — QA wave-2 re-certification: WO-verify-gates

## Summary — Pass (high)

Fresh re-certification on the current commit after the forced `stage_rollback`. Gate-time HEAD
(`git log --oneline -1` in `services/agent-orchestrator`) was `76f52048f` — identical to the
dispatch validation revision `76f52048fc0531e236fd6d3d98993c9006b92a64`. While this report was
being authored, other lanes committed docs-only commits; current HEAD is `1fe83c9d6` and
`git diff --name-only 76f52048f..HEAD` lists only `docs/intel/_gates.json`,
`docs/modules/M-020-workbench-ux/_state.md` and
`docs/modules/M-020-workbench-ux/_features/F-121-suite-assertion-ui/_state.md` — no
`services/agent-orchestrator` byte moved after the gates ran.

M-032 product/test bytes are unchanged: `git diff --name-only 27d8c999e..HEAD --
services/agent-orchestrator` lists only other-lane files (`app/explorer/crawler.py`,
`app/generator/coverage.py`, `app/learning/guidance.py`, `app/learning/hooks.py`,
`tests/explorer/test_context_aware_crawler.py`, `tests/test/test_learning_recurrent_slice.py`),
and `git status --porcelain -- docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w2.md`
was empty before this write. All three required gates exit 0 on this tree. `ai-kit-gate` was
NOT run by this seat per dispatch (the stage record executes the declared white-box scope);
the 6-file M-002/M-011/M-020 regression batch was NOT run per dispatch either. No source,
test or other-lane file was edited.

## Receipts (fresh, this pass, gate-time HEAD `76f52048f`)

| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed, 27 total** (5.62 s), receipt `run_call_00_8ztCAHBqOQFi63xnN6Dk2067` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `git log --oneline -1` (`services/agent-orchestrator`) | 0 | `76f52048f docs(M-020/F-121): record SEAT_MUTATION_SHADOW deferral precedent in validator blocker runbook` |

## Coverage vs `qa/acceptance-map.json` (12/12)

| AC | Oracle test | Result |
|---|---|---|
| AC-1 | `test_m032_suite_entity_api.py::test_ac1_create_list_get_round_trip_and_404_isolation` | Pass |
| AC-2 | `test_m032_suite_entity_api.py::test_ac2_patch_delete_guards_cascade_and_validation` | Pass |
| AC-3 | `test_m032_suite_entity_api.py::test_ac3_membership_add_remove_reorder` | Pass |
| AC-4 | `test_m032_suite_entity_api.py::test_ac4_run_designs_campaign_in_suite_order` | Pass |
| AC-5 | `test_m032_suite_entity_api.py::test_ac5_token_gate_and_payload_bounds` | Pass |
| AC-6 | `test_m032_suite_entity_api.py::test_ac6_no_new_schema_and_repository_only_writes` + receipts #1/#2/#3 | Pass |
| AC-7 | `test_m032_assertion_library.py::test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | Pass |
| AC-8 | `test_m032_assertion_library.py::test_ac8_shared_library_is_single_seam_and_validates_expected` | Pass |
| AC-9 | `test_m032_assertion_library.py::test_ac9_browser_codegen_kind_matrix_and_bounds` | Pass |
| AC-10 | `test_m032_assertion_library.py::test_ac10_api_codegen_kind_matrix_and_rejections` | Pass |
| AC-11 | `test_m032_assertion_library.py::test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | Pass |
| AC-12 | `test_m032_assertion_library.py::test_ac12_generator_package_stays_deterministic_no_network_or_db` + receipts #1/#2/#3 | Pass |

All 12 `test_name` entries in `qa/acceptance-map.json` exist in the two `test_m032_*` oracle
files (6 + 6) and passed within the 27-test run. No defects found.

`assumption:` full `pytest` and the M-002/M-011/M-020 6-file regression batch were not run
(runtime exact-file test scope, dispatch explicitly excludes the 6-file batch because the
stage record's white-box gate runs the declared commands). Overturnable by the orchestrator
if a broader whole-suite gate is required.
