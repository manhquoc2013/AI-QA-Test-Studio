---
module: M-011
feature: F-107
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
source: feature-brief.md (AC-31..AC-37); ba/00-lean-spec.md; design/00-design-plan.md (rev 2, D1-D6); qa/07-qa-report-w1.md; qa/acceptance-map.json; dev/05-dev-w1-f-107-coverage-oracle-generation.md (S1 cleanup rework)
revision: 928bdb87537268ee561fca9abb52b0c7aebd5a68
validation_revision: e5056a51feb8af378e6ed865c9efd280af2e48eb
---

# F-107 Coverage Oracle Constrained Generation — QA wave 2 (verification)

Re-run after the dev S1 cleanup rework. Executed on the current tree (HEAD
`928bdb87537268ee561fca9abb52b0c7aebd5a68`; `git diff --stat e5056a51f..HEAD --
services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui` is empty, so the
committed source equals validation revision `e5056a51f`). Receipts below ran on the working tree
that additionally carries the dev session's uncommitted 1-line S1 hunk in `coverage.py` (`_INPUT_TYPES`
dead `"email"` literal removed, value unchanged via `("qa" "@" "example.test", "not-an-email")`).
cwd for every Python gate: `services/agent-orchestrator`. No production source or oracle test
edited by this seat.

Assumption: the brief names the new module `app/generator/quota.py`; delivered module is
`app/generator/oracle_gen.py` (quota oracle in `coverage.py`, per design D2/D4).

## Receipts (executed this attempt on the tree above)

- **Acceptance oracle** — `test_runner` `pytest -q tests/test/test_generator_oracle_quota.py`, cwd
  `services/agent-orchestrator`, fresh run `run_call_00_fKdvv87rS3tFq12FUCCw7993`: exit 0,
  **7 passed / 7 total**, 0 failed, 0 skipped, 0 collection errors.
- **Regression slice** — `test_runner` `pytest -q tests/test/test_generator_coverage.py
  tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py
  tests/test/test_generator_script.py tests/test/test_generator_api_test.py
  tests/test/test_generator_module_gate.py`, cwd `services/agent-orchestrator`, fresh run
  `run_call_01_Drh0QjXdNqW32z7xHnix9448`: exit 0, **41 passed / 41 total**.
- **Lint** — `python -m ruff check app tests`, cwd `services/agent-orchestrator`, exit 0,
  `All checks passed!`.
- **Layering** — `python scripts/check_layers.py`, cwd workspace root, exit 0, `check_layers: OK —
  235 file(s) scanned, imports clean`.

## Acceptance map — every AC-31..AC-37 row → executed node

Rows mirror `qa/acceptance-map.json` (23 rows; no uncovered criterion). `ORACLE` =
`run_call_00_fKdvv87rS3tFq12FUCCw7993`; `REGR` = `run_call_01_Drh0QjXdNqW32z7xHnix9448`; all nodes
under `services/agent-orchestrator/tests/test/`.

| AC | Executed test nodes | Receipt | Result |
|---|---|---|---|
| AC-31 | `test_generator_oracle_quota.py::test_ac31_quota_report_has_one_entry_per_target_with_thresholds_and_statuses` | ORACLE | pass |
| AC-32 | `test_generator_oracle_quota.py::test_ac32_flow_rule_generates_all_groups_lint_clean_and_deterministic` | ORACLE | pass |
| AC-33 | `test_generator_oracle_quota.py::test_ac33_field_rule_gets_valid_and_invalid_or_boundary_cases` | ORACLE | pass |
| AC-34 | `test_generator_oracle_quota.py::test_ac34_api_op_gets_happy_and_error_cases_and_default_api_test_stays_one_per_op` | ORACLE | pass |
| AC-35 | `test_generator_oracle_quota.py::test_ac35_gap_export_is_deterministic_negative_control_and_matrix_intact`; `test_generator_coverage.py::test_two_runs_are_byte_identical_and_duplicate_edges_collapse`; `test_generator_coverage.py::test_missing_rows_are_listable_and_json_serialisable` | ORACLE + REGR | pass |
| AC-36 | `test_generator_oracle_quota.py::test_ac36_released_invariants_hold_with_f107_wired_in`; `test_generator_scenario.py::test_generated_feature_parses_with_trace_and_data_tags`; `test_generator_module_gate.py::{test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow,test_bind_ratio_is_at_least_ninety_five_percent,test_naive_regeneration_is_zero_byte_diff,test_no_case_without_assertions_and_no_skip_on_bound,test_every_case_has_a_requirement_ref,test_generator_package_never_imports_agents_or_eval,test_chain_completes_with_a_raising_agent_runtime_stub}`; `test_generator_api_test.py::test_each_api_op_gets_an_httpx_test_asserting_status_and_schema`; `test_generator_case_schema.py::{test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow,test_every_case_has_a_resolvable_requirement_ref,test_case_without_assertion_is_rejected_never_padded_with_skip}`; `test_generator_script.py::{test_bound_generation_has_asserts_and_zero_skip,test_regenerating_the_same_case_is_byte_identical_and_not_rewritten}` | ORACLE + REGR | pass |
| AC-37 | `test_generator_oracle_quota.py::test_ac37_missing_evidence_reports_shortfall_or_missing_and_empty_model_is_zero` | ORACLE | pass |

## Findings re-checked

- **B1 / D6 empty-sample — resolved** (`oracle_gen.py:108-115` `_then_expected`; oracle 7/7 green).
- **S1 dead `"email"` key — fixed in the rework** (`coverage.py` `_INPUT_TYPES`); oracle and
  regression pass on the changed bytes; `input_type` provenance still not oracle-pinned (residual
  note, owner qa-engineer).
- **S2 (non-blocking, owner qa-engineer)** — orphan-edge flow (`element_missing`) and
  `no_case`→`element_missing` gap-reason upgrade not pinned by an oracle node (scratch repro only).
- **Partial oracles carried** — AC-33 maxlength boundary checked directly (13/14 chars), other
  constraints as group label + payload distinctness; AC-31 broad reading incl. `edge` (`{happy: 1}`)
  per lean spec; OD-1 defaults `NEGATIVE_QUOTA = 1`, no evidence ⇒ `no_boundary_evidence`.

## Verdict — Pass (oracle 7/7 + regression 41/41 on `928bdb875` with the S1 hunk; source equals
validation revision `e5056a51f`; ruff and check_layers exit 0; every AC-31..AC-37 row mapped to an
executed node with receipt)
