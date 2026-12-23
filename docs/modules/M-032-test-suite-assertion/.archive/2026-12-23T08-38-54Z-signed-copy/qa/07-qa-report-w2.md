---
module: M-032
module-name: "Test Suite & Assertion Library"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 0ea974402d0681f55c60a4f1357dd8f2f26dbef0
revision-tested: 0ea974402
last-updated: 2026-12-23
---
# M-032 — QA wave-2 (re-certified after evidence-auditor rework): WO-verify-gates

## Summary — Pass (high)

All three gates exit 0 on validation revision `0ea974402` (current HEAD): ruff (`All checks passed!`), `scripts/check_layers.py` (235 files, imports clean), and the exact M-032 pytest files (**27 passed, 27 total**, including the 12/12 AC oracle). The declared M-032 white-box scope in `docs/intel/_gates.json` (`white_box_scopes.M-032`, lines 150-153, both commands) runs green through `ai-kit-gate --scope white_box --module M-032` (`white_box: true`, `measured: true`, `gateFindings: []`, commands 27 pass + 44 pass). M-002/M-011/M-020 regression batteries are green.

## Rework delta (after `utility-evidence-auditor` Changes-requested)

- Audit mismatch row (`docs/modules/M-032-test-suite-assertion/evidence-audit/09-evidence-audit-report.md`): the report said "no product or test byte changed since candidate `b3f85fdd`" while the validated revisions are `8161a8907`/`5d83030ee`/`c90af6b57e`. The stale `b3f85fdd` wording is removed and every claim now cites the current validation revision `0ea974402` and its ancestry `c90af6b57e`.
- Re-ran every gate this stage owns on the current HEAD `0ea974402` (invariant `git diff --ignore-cr-at-eol --name-only c90af6b57e 0ea974402` and `git diff ... HEAD` under `services/agent-orchestrator/app`, `services/agent-orchestrator/tests`, `apps/desktop-ui/src`, `apps/desktop-ui/tests`, `scripts`, `docs/intel/_gates.json` are empty): fresh receipts are listed below.
- `ai-kit-gate --scope white_box --module M-032` reports `white_box_reused: true` (memo age 335 s, from the 08:28:50Z run on `c90af6b57e`); the same two commands were executed fresh by this seat through `test_runner` on `0ea974402` minutes earlier (receipts #3 and #4), and the gate re-folded the unchanged inputs into `_evidence.json` at `2026-12-23T08:34:25.118Z` for module + F-108 + F-109.
- No source or test file was edited by this seat; no product/test byte changed. Only this report was rewritten.

## Receipts (executed this attempt on validation revision `0ea974402`, fresh)

| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 2 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 3 | `pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py` (`services/agent-orchestrator`, test_runner) | 0 | **27 passed, 27 total** (6.05 s; breakdown 5 + 10 + 6 + 6), receipt `run_call_02_8OiF5l3lZr4xDy8aesaQ9940` |
| 4 | `pytest tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py tests/test/test_generator_case_schema.py tests/test/test_generator_script.py tests/test/test_generator_api_test.py tests/test/test_pom_codegen.py` (`services/agent-orchestrator`, test_runner) — white-box scope command 2 / M-002 + M-011 regression | 0 | **44 passed, 44 total** (14.86 s), receipt `run_call_00_lKEOGia5wHTYJnoi9wDx9886` |
| 5 | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts` (`apps/desktop-ui`, test_runner) — M-020/F-121 UI consumers | 0 | **15 passed, 0 failed, 0 skipped** (472 ms), receipt `run_call_01_iWwed5bXsSHziN5EHMMk6440` |
| 6 | `ai-kit-gate --scope white_box --module M-032` (repo root) | 0 | `gated: true`, `measured: true`, `white_box: true`, `gateFindings: []`, subjects 3, commands 2, failed `[]`; command 1 **27 pass**, command 2 **44 pass**; `diagnostics.white_box.at = 2026-12-23T08:34:25.118Z`; `_evidence.json` written at module + F-108 + F-109 (`at = 2026-12-23T08:34:25.308Z`) |

Declared M-032 white-box scope confirmed in `docs/intel/_gates.json` lines 150-153 (both commands above; unchanged since `652619fa0`). Note: command 2's last file is `services/agent-orchestrator/tests/test_pom_codegen.py` (the `tests/test/` co-located name does not exist).

## Coverage vs `qa/acceptance-map.json` (12/12)

| AC | Oracle file / test | Result |
|---|---|---|
| AC-1 | `test_m032_suite_entity_api.py::test_ac1_create_list_get_round_trip_and_404_isolation` | Pass |
| AC-2 | `test_m032_suite_entity_api.py::test_ac2_patch_delete_guards_cascade_and_validation` | Pass |
| AC-3 | `test_m032_suite_entity_api.py::test_ac3_membership_add_remove_reorder` | Pass |
| AC-4 | `test_m032_suite_entity_api.py::test_ac4_run_designs_campaign_in_suite_order` | Pass |
| AC-5 | `test_m032_suite_entity_api.py::test_ac5_token_gate_and_payload_bounds` | Pass |
| AC-6 | `test_m032_suite_entity_api.py::test_ac6_no_new_schema_and_repository_only_writes` + gates #1/#2/#3/#6 | Pass |
| AC-7 | `test_m032_assertion_library.py::test_ac7_assertion_kind_has_eleven_values_and_legacy_payload_round_trips` | Pass |
| AC-8 | `test_m032_assertion_library.py::test_ac8_shared_library_is_single_seam_and_validates_expected` | Pass |
| AC-9 | `test_m032_assertion_library.py::test_ac9_browser_codegen_kind_matrix_and_bounds` | Pass |
| AC-10 | `test_m032_assertion_library.py::test_ac10_api_codegen_kind_matrix_and_rejections` | Pass |
| AC-11 | `test_m032_assertion_library.py::test_ac11_case_classifier_keeps_url_legacy_and_emits_new_kinds` | Pass |
| AC-12 | `test_m032_assertion_library.py::test_ac12_generator_package_stays_deterministic_no_network_or_db` + gates #1/#2/#3/#6 | Pass |

All 12 `test_name` entries in `qa/acceptance-map.json` match the test functions present in the two oracle files (6 + 6 `def test_ac<N>_`). No missing or extra acceptance-map entries.

## Defects found

None. No M-032 product or oracle defect observed on `0ea974402`; no source or test file was edited by this seat. The only file written by this attempt is this report.

## Tree / revision notes

- Validation revision `0ea974402` (HEAD); `c90af6b57e..0ea974402` contains only docs / intel meta commits (`M-035` release docs, merges, `chore(M-011/F-107)` claim ledger). `git diff --ignore-cr-at-eol --name-only` over `services/agent-orchestrator/app`, `services/agent-orchestrator/tests`, `apps/desktop-ui/src`, `apps/desktop-ui/tests`, `scripts`, `docs/intel/_gates.json` is empty both between `c90af6b57e` and `HEAD` and between `HEAD` and the working tree, so receipts apply to both revisions.
- `_evidence.json` files are written by the gate tool; other lanes' uncommitted/untracked files in the shared worktree were left untouched.
- Prior archived wave-2 report lives at `.archive/2026-12-23T08-29-27Z-signed-copy/qa/07-qa-report-w2.md`; this report supersedes it with fresh receipts on `0ea974402`.

## Assumptions

- `assumption:` The full `python -m pytest` suite was not executed; per the runtime test-scope note ("the exact-file test command") and the brief's allowance, the M-032 exact files, the declared M-032 white-box scope (including M-002/M-011 storage + generator regression), and the M-020/F-121 UI tests were run through `test_runner` and `ai-kit-gate` (all green). Overturnable by the orchestrator if a whole-suite gate is still required.
