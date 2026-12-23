---
module: M-032
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 27bbebe9188e94fa7f2df81c621ade1414cba782
revision-tested: 27d8c999e
head-at-authoring: 27bbebe9188e94fa7f2df81c621ade1414cba782
round: re-sign
gate-declaration: b7e8a163d
last-updated: 2026-12-23
---
# M-032 — QA wave-2 re-sign certification: WO-verify-gates

Re-sign round — gate declaration b7e8a163d. This report re-signs the Pass on the CURRENT
`docs/intel/_gates.json` declaration. The prior signed report was archived by the lane rollback at
2026-12-23T10:46:58Z (`docs/modules/M-032-test-suite-assertion/.archive/2026-12-23T10-46-58Z/qa/07-qa-report-w2.md`)
after the F-124 `_gates.json` commit landed and made the earlier validator receipt stale. This fresh
issue replaces it at the canonical path.

## Summary — Pass (high)

M-032 product/test bytes are unchanged: identical to `27d8c999e`. The gate declaration now carries
`white_box_scopes.M-032` (two bounded commands). Current dispatch validation revision is
`27bbebe9188e94fa7f2df81c621ade1414cba782`; no `services/agent-orchestrator` M-032 source or test
byte moved since the validated revision. All recorded receipts on this gate declaration are green:
exact-file M-032 pytest 27 passed (carrying the 12/12 AC oracle run), ruff `All checks passed!`,
`check_layers.py` OK on 235 files. White-box evidence records 27 + 44 pass, exit 0, `white_box: true`
in `../_evidence.json`. No test is red. No source, test or other-lane file was edited in this round,
and no shell command was executed in this re-sign round per dispatch; the receipts below are the
recorded receipts on the current gate declaration, cited verbatim.

## Receipts (recorded on gate declaration b7e8a163d, bytes identical to 27d8c999e)

| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed** (receipt `run_call_00_D91Sk4eYck1piezPC1Dn9641`) |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | White-box evidence `docs/modules/M-032-test-suite-assertion/_evidence.json` | 0 | `white_box: true`; command 1: `pass: 27, fail: 0`; command 2: `pass: 44, fail: 0`; both `exit_code: 0`, `ok: true`; `failed: []`; `stale_expected_red: []` |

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
files (6 + 6) and passed within the 27-test run. No defects found; no blocking findings.

`assumption:` this re-sign round executed no shell command (per dispatch: shared-worktree
seat-mutation guard); the green receipts are the recorded receipts on the current gate declaration
`b7e8a163d` against bytes identical to `27d8c999e` (qa-engineer), and the white-box evidence file
`_evidence.json` (27 + 44 pass, exit 0, `white_box: true`). Full `pytest` and the M-002/M-011/M-020
6-file regression batch were not run (runtime exact-file test scope); overturnable by the
orchestrator if a broader whole-suite gate is required.
