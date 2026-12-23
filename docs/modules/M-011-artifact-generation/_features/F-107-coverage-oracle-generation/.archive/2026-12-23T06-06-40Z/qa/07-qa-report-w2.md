---
module: M-011
feature: F-107
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
revision: 3dc0a445a8ee62cfd6707056170d0880b84053b2
source: feature-brief.md (AC-31..AC-37, BR-1..BR-7); ba/00-lean-spec.md; design/00-design-plan.md (D1-D5); qa/07-qa-report-w1.md; dev/05-dev-w1-f-107-coverage-oracle-generation.md
oracle: services/agent-orchestrator/tests/test/test_generator_oracle_quota.py
---

# F-107 Coverage Oracle Constrained Generation — QA wave 2 (post-dev verification)

Wave-2 validation of F-107 on revision `3dc0a445a8ee62cfd6707056170d0880b84053b2` (dev wave-1
commit `8bbd5d750` plus two P9 worktree-clear chore commits; `git diff 8bbd5d750..HEAD` touches no
file under `services/agent-orchestrator`). All checks were executed in this attempt from the
declared working directories; every receipt below belongs to this revision.

## Verification battery (this attempt, HEAD `3dc0a445a8ee62cfd6707056170d0880b84053b2`)

| Check | Command | cwd | Result | Receipt |
|---|---|---|---|---|
| Acceptance oracle | `pytest -q tests/test/test_generator_oracle_quota.py` | `services/agent-orchestrator` | exit 0 — **7 passed / 7 total**, 0 failed, 0 skipped | `run_call_00_0H5rgA3YMknJxSP2uncb1696` |
| Generator regression slice | `pytest -q tests/test/test_generator_coverage.py tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py tests/test/test_generator_script.py tests/test/test_generator_api_test.py tests/test/test_generator_module_gate.py` | `services/agent-orchestrator` | exit 0 — **41 passed / 41 total** | `run_call_01_YJdivxvaVvoaBOiO5uMS1852` |
| Lint | `python -m ruff check app tests` | `services/agent-orchestrator` | exit 0 — `All checks passed!` | this attempt |
| Layering | `python scripts/check_layers.py` | workspace root | exit 0 — `check_layers: OK — 229 file(s) scanned, imports clean` | this attempt |

No separate typecheck for this Python service (`typecheck: NONE`; the build is the typecheck).

## Acceptance criterion → executed test node → receipt

Every node below executed green inside the two `test_runner` receipts above (oracle receipt
`run_call_00_0H5rgA3YMknJxSP2uncb1696`, regression receipt `run_call_01_YJdivxvaVvoaBOiO5uMS1852`).
Map: `qa/acceptance-map.json` (23 rows; every row resolves to a real `def test_...` node).

| AC | Test node | File | Executed under |
|---|---|---|---|
| AC-31 | `test_ac31_quota_report_has_one_entry_per_target_with_thresholds_and_statuses` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |
| AC-32 | `test_ac32_flow_rule_generates_all_groups_lint_clean_and_deterministic` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |
| AC-33 | `test_ac33_field_rule_gets_valid_and_invalid_or_boundary_cases` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |
| AC-34 | `test_ac34_api_op_gets_happy_and_error_cases_and_default_api_test_stays_one_per_op` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |
| AC-35 | `test_ac35_gap_export_is_deterministic_negative_control_and_matrix_intact` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |
| AC-35 | `test_two_runs_are_byte_identical_and_duplicate_edges_collapse`; `test_missing_rows_are_listable_and_json_serialisable` | `tests/test/test_generator_coverage.py` | regression receipt (41 passed) |
| AC-36 | `test_ac36_released_invariants_hold_with_f107_wired_in` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |
| AC-36 | `test_generated_feature_parses_with_trace_and_data_tags` | `tests/test/test_generator_scenario.py` | regression receipt (41 passed) |
| AC-36 | `test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow`; `test_bind_ratio_is_at_least_ninety_five_percent`; `test_naive_regeneration_is_zero_byte_diff`; `test_no_case_without_assertions_and_no_skip_on_bound`; `test_every_case_has_a_requirement_ref`; `test_generator_package_never_imports_agents_or_eval`; `test_chain_completes_with_a_raising_agent_runtime_stub` | `tests/test/test_generator_module_gate.py` | regression receipt (41 passed) |
| AC-36 | `test_each_api_op_gets_an_httpx_test_asserting_status_and_schema` | `tests/test/test_generator_api_test.py` | regression receipt (41 passed) |
| AC-36 | `test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow`; `test_every_case_has_a_resolvable_requirement_ref`; `test_case_without_assertion_is_rejected_never_padded_with_skip` | `tests/test/test_generator_case_schema.py` | regression receipt (41 passed) |
| AC-36 | `test_bound_generation_has_asserts_and_zero_skip`; `test_regenerating_the_same_case_is_byte_identical_and_not_rewritten` | `tests/test/test_generator_script.py` | regression receipt (41 passed) |
| AC-37 | `test_ac37_missing_evidence_reports_shortfall_or_missing_and_empty_model_is_zero` | `tests/test/test_generator_oracle_quota.py` | oracle receipt (7 passed) |

Coverage of the criterion set: AC-31..AC-37 all mapped and executed green; no uncovered criterion,
no missing acceptance-map row, no acceptance-map change needed.

## Scope and boundaries

- No production source edited by QA; delivered F-107 source (`app/generator/coverage.py`,
  `scenario.py`, `oracle_gen.py`, `__init__.py`) and the oracle test are untouched by this seat.
- Frozen boundaries untouched: `app/agents/test_architect.py`, `app/generator/api_test.py`,
  `app/schemas/test_artifact.py`, existing generator tests and fixtures.
- `git status --porcelain` for the feature dir, `app/generator` and the oracle test is empty on
  `3dc0a445a8ee62cfd6707056170d0880b84053b2` apart from this report (shared-worktree changes from
  other seats touch no F-107 path).

## Notes / open risks (non-blocking)

- `risk:` dev-report open risk (AC-35 negative control drops `checkout` boundary cases while that
  matrix row remains COVERED via other groups) — the current oracle passes as designed; a
  matrix-`MISSING` variant would belong to a later QA case if the owner wants it.
- `note:` dev-report cosmetic item — `coverage.py` `_INPUT_TYPES["email"]` valid sample is a masked
  placeholder; no test checks format, owner `engineering-backend-developer-wave-1` if tightened.

## Verdict — Pass

7/7 acceptance oracle green, 41/41 generator regression slice green, ruff exit 0, check_layers
exit 0 on `3dc0a445a8ee62cfd6707056170d0880b84053b2`; AC-31..AC-37 mapped to executed nodes and
receipts.
