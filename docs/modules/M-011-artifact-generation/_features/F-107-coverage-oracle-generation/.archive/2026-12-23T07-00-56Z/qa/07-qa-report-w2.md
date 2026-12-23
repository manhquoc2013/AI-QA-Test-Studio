---
module: M-011
feature: F-107
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
source: feature-brief.md (AC-31..AC-37); ba/00-lean-spec.md; design/00-design-plan.md (rev 2, D1-D6); qa/07-qa-report-w1.md; qa/acceptance-map.json
revision: ccc0f449a32f6a0c348a66c44644fb8a09272015
---

# F-107 Coverage Oracle Constrained Generation — QA wave 2 (verification)

Wave-2 verification battery on validation candidate `ccc0f449a32f6a0c348a66c44644fb8a09272015`
("chore(candidate): F-107 validation candidate"). cwd for every Python gate:
`services/agent-orchestrator`. All seven acceptance oracles and the 41-test generator regression
slice executed green; ruff and `check_layers` exit 0. No production source edited; the intake edit
targets (`app/agents/test_architect.py`, `app/generator/api_test.py`,
`app/schemas/test_artifact.py`) are clean at HEAD.

Note (assumption): the dispatch brief names the new module `app/generator/quota.py`, but the
delivered module is `app/generator/oracle_gen.py` (`coverage.py` holds the quota oracle, per design
D2/D4 and `dev/05-dev-w1-f-107-coverage-oracle-generation.md`). Verification targeted the delivered
files; owner backend-developer / solution-designer can correct the brief naming.

## Receipts (executed this attempt on `ccc0f449a32f6a0c348a66c44644fb8a09272015`)

- **Acceptance oracle** — `test_runner` `pytest -q tests/test/test_generator_oracle_quota.py`, cwd
  `services/agent-orchestrator`, run `run_call_01_M086NGx8oLpC79hUgjw22132`: exit 0, **7 passed /
  7 total**, 0 failed, 0 skipped, 0 collection errors.
- **Regression slice** — `test_runner` `pytest -q tests/test/test_generator_coverage.py
  tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py
  tests/test/test_generator_script.py tests/test/test_generator_api_test.py
  tests/test/test_generator_module_gate.py`, cwd `services/agent-orchestrator`, fresh run
  `run_call_00_WqG8PFYrzDfNDCeTswaN1076`: exit 0, **41 passed / 41 total**.
- **Lint** — `python -m ruff check app tests`, cwd `services/agent-orchestrator`, exit 0,
  `All checks passed!`.
- **Layering** — `python scripts/check_layers.py`, cwd workspace root, exit 0, `check_layers: OK —
  235 file(s) scanned, imports clean`.
- **Production diff** — `git log -1 --format="%H %s" -- services/agent-orchestrator/app/generator/coverage.py
  services/agent-orchestrator/tests/test/test_generator_oracle_quota.py` shows the generator/test
  content committed at `a2f2ea66cfd22a5445e9d23d01120c7424c6b326` and carried unchanged into the
  validation candidate; `git status --porcelain --` over the three frozen scope files and the
  feature `qa/` dir is empty.

## Acceptance map — every AC-31..AC-37 row → executed node

All nodes below ran in the two receipts above (oracle receipt = `run_call_01_M086NGx8oLpC79hUgjw22132`;
regression receipt = `run_call_00_WqG8PFYrzDfNDCeTswaN1076`). Rows mirror
`qa/acceptance-map.json`; no uncovered criterion.

| AC | Test node (`services/agent-orchestrator/tests/test/…`) | Receipt | Result |
|---|---|---|---|
| AC-31 | `test_generator_oracle_quota.py::test_ac31_quota_report_has_one_entry_per_target_with_thresholds_and_statuses` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |
| AC-32 | `test_generator_oracle_quota.py::test_ac32_flow_rule_generates_all_groups_lint_clean_and_deterministic` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |
| AC-33 | `test_generator_oracle_quota.py::test_ac33_field_rule_gets_valid_and_invalid_or_boundary_cases` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |
| AC-34 | `test_generator_oracle_quota.py::test_ac34_api_op_gets_happy_and_error_cases_and_default_api_test_stays_one_per_op` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |
| AC-35 | `test_generator_oracle_quota.py::test_ac35_gap_export_is_deterministic_negative_control_and_matrix_intact` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |
| AC-35 | `test_generator_coverage.py::test_two_runs_are_byte_identical_and_duplicate_edges_collapse` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-35 | `test_generator_coverage.py::test_missing_rows_are_listable_and_json_serialisable` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_oracle_quota.py::test_ac36_released_invariants_hold_with_f107_wired_in` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |
| AC-36 | `test_generator_scenario.py::test_generated_feature_parses_with_trace_and_data_tags` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_bind_ratio_is_at_least_ninety_five_percent` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_naive_regeneration_is_zero_byte_diff` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_no_case_without_assertions_and_no_skip_on_bound` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_every_case_has_a_requirement_ref` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_generator_package_never_imports_agents_or_eval` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_module_gate.py::test_chain_completes_with_a_raising_agent_runtime_stub` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_api_test.py::test_each_api_op_gets_an_httpx_test_asserting_status_and_schema` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_case_schema.py::test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_case_schema.py::test_every_case_has_a_resolvable_requirement_ref` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_case_schema.py::test_case_without_assertion_is_rejected_never_padded_with_skip` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_script.py::test_bound_generation_has_asserts_and_zero_skip` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-36 | `test_generator_script.py::test_regenerating_the_same_case_is_byte_identical_and_not_rewritten` | run_call_00_WqG8PFYrzDfNDCeTswaN1076 | pass |
| AC-37 | `test_generator_oracle_quota.py::test_ac37_missing_evidence_reports_shortfall_or_missing_and_empty_model_is_zero` | run_call_01_M086NGx8oLpC79hUgjw22132 | pass |

## Findings

- **B1 (D6 empty-sample) — resolved.** Wave-1 oracle nodes AC-32/33/35/37 pass on the candidate;
  `oracle_gen.py` `_then_expected` avoids the bare `"equals:"` payload that `test_artifact.py:51-56`
  refused. Confirmed by the 7/7 oracle run and the reviewer's repro on `ccc0f449a`.
- **S1 (non-blocking, owner backend-developer / qa-engineer)** — `coverage.py:338-346` dead initial
  `"email"` key; `input_type` provenance not yet pinned by an oracle node.
- **S2 (non-blocking, owner qa-engineer)** — orphan-edge flow (`element_missing`) and the
  `no_case`→`element_missing` gap-reason upgrade are covered only by scratch repro, not an oracle
  node; `input_type` sample path and direct D6 empty-sample `text` assertion likewise. Recommend
  follow-up test work (F-107 qa file, QA-owned) before release if the risk is re-scoped.

## Partial oracles carried from wave 1

- **AC-33** — maxlength boundary length checked directly (13/14 chars); invalid semantics of
  `required` / `pattern` / `options` are checked as group label + payload distinctness from the
  valid case, not via a per-constraint validator re-implementation.
- **AC-31** — broad reading resolved by the lean spec (all four `target_ids` kinds incl. `edge`,
  `edge` quota `{happy: 1}`); oracle's exact target set matches.
- Assumed defaults from design OD-1: `NEGATIVE_QUOTA = 1`, flow boundary derived from field
  constraints on flow pages, no evidence ⇒ `no_boundary_evidence`.

## Verdict — Pass (oracle 7/7 + regression 41/41 on `ccc0f449a`; ruff and check_layers exit 0; every
AC-31..AC-37 row maps to an executed node; S1/S2 non-blocking recommendations)
