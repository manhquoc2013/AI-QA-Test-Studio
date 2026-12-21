---
module: M-030
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-21
features: F-099 Agent Output Evaluation Harness; F-100 Work Quality Scorecard; F-101 Reasoning Policy v2
source: ba/00-lean-spec.md; _features/F-099..F-101 feature-briefs (AC-1..AC-13, BR-1..BR-10, OD-1..OD-6); docs/MODULE_PLAN.md §1.4; phu-luc-P8 §D/§E/§F/§G; bo-sung-P8 §5; existing services/agent-orchestrator code and test patterns
---

# QA Wave 1 Report — M-030 Work Evaluation & Reasoning Policy (F-099, F-100, F-101)

## Verdict

**Pass.** All 13 acceptance criteria (F-099-AC-1..AC-4, F-100-AC-5..AC-8,
F-101-AC-9..AC-13) have an exact executable oracle test each, declared in
`qa/acceptance-map.json` (13 rows, `layer: acceptance`, `status: red-expected`).
Four NEW test files + one shared support module carry **17 oracle tests**; they
collect cleanly and the baseline is **17 failed / 17 total in 2.17 s** — red
only because the features are not implemented yet (no collection errors, no
broken tests, no network, no sleeps). The design plan
(`design/00-design-plan.md`) had not landed when this oracle was authored; the
seams the tests pin are listed below so the developer wave (or a QA reconcile
after the design lands) can align without guessing.

## Artifacts

| Artifact | Path |
|---|---|
| Acceptance map (13 rows) | `docs/modules/M-030-work-evaluation/qa/acceptance-map.json` |
| F-099 eval harness oracle (AC-1..AC-4) | `services/agent-orchestrator/tests/test/test_eval_harness.py` |
| F-100 work quality scorecard oracle (AC-5..AC-8) | `services/agent-orchestrator/tests/test/test_work_scorecard.py` |
| F-101 reasoning policy v2 oracle (AC-9, AC-11, AC-13 behaviour) | `services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py` |
| F-101 compat / API / settings oracle (AC-10, AC-12, AC-13 settings) | `services/agent-orchestrator/tests/test/test_reasoning_compat.py` |
| Shared oracle support (not a test module) | `services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py` |
| QA wave-1 report | `docs/modules/M-030-work-evaluation/qa/07-qa-report-w1.md` |

Standard library + pytest + the existing FastAPI/TestClient test seam only; no
network, no real model, no MCP/vision import, no sleep. Temp SQLite DBs start on
the shipped v8 schema (`SCHEMA_VERSION == 8`; `eval_scorecards` 11 columns,
`campaign_scorecards` 3 columns already present from M-029). Credential-shaped
literals are avoided (the loopback test token is assembled at runtime from the
support module).

## Test inventory (17 tests)

| File | Collected | Tests | ACs |
|---|---|---|---|
| `test_eval_harness.py` | 6 | `test_f099_ac1_baseline_suite_scores_ten_of_ten_exit_zero_and_one_row`, `test_f099_ac1_negative_control_scores_nine_of_ten_with_row_and_exit_one`, `test_f099_ac2_replay_byte_identical_and_compare_scorecards_deltas`, `test_f099_ac3_broken_fixture_is_typed_error_without_partial_row`, `test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx`, `test_f099_ac4_zero_network_zero_llm_and_schema_v8_untouched` | AC-1..AC-4 |
| `test_work_scorecard.py` | 5 | `test_f100_ac5_twenty_case_counts_pass_rate_and_verdict`, `test_f100_ac6_heal_retry_usage_latency_and_evidence_match_db`, `test_f100_ac6_no_usage_rows_yield_null_tokens_cost_latency`, `test_f100_ac7_route_gate_404_upsert_reproducible_and_offline`, `test_f100_ac8_campaign_report_adds_scorecard_block_only` | AC-5..AC-8 |
| `test_reasoning_policy_v2.py` | 3 | `test_f101_ac9_runtime_loads_seven_signals_and_factor_breakdown_sums_to_score`, `test_f101_ac11_profile_bounds_clamp_effort_and_reason_profile_clamp`, `test_f101_ac13_calibrated_true_deterministic_offline_and_fallback_without_eval_data` | AC-9, AC-11, AC-13 |
| `test_reasoning_compat.py` | 3 | `test_f101_ac10_default_policy_golden_matches_m017_1_and_keeps_knobs`, `test_f101_ac12_status_and_preview_expose_v2_signals_factors_and_read_only`, `test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app` | AC-10, AC-12, AC-13 |
| **Total** | **17** | | AC-1..AC-13 |

## AC → test map (13/13)

| AC | Feature | File | Test |
|---|---|---|---|
| AC-1 | F-099 | `test_eval_harness.py` | `test_f099_ac1_baseline_suite_scores_ten_of_ten_exit_zero_and_one_row` |
| AC-2 | F-099 | `test_eval_harness.py` | `test_f099_ac2_replay_byte_identical_and_compare_scorecards_deltas` |
| AC-3 | F-099 | `test_eval_harness.py` | `test_f099_ac3_broken_fixture_is_typed_error_without_partial_row` |
| AC-4 | F-099 | `test_eval_harness.py` | `test_f099_ac4_zero_network_zero_llm_and_schema_v8_untouched` |
| AC-5 | F-100 | `test_work_scorecard.py` | `test_f100_ac5_twenty_case_counts_pass_rate_and_verdict` |
| AC-6 | F-100 | `test_work_scorecard.py` | `test_f100_ac6_heal_retry_usage_latency_and_evidence_match_db` |
| AC-7 | F-100 | `test_work_scorecard.py` | `test_f100_ac7_route_gate_404_upsert_reproducible_and_offline` |
| AC-8 | F-100 | `test_work_scorecard.py` | `test_f100_ac8_campaign_report_adds_scorecard_block_only` |
| AC-9 | F-101 | `test_reasoning_policy_v2.py` | `test_f101_ac9_runtime_loads_seven_signals_and_factor_breakdown_sums_to_score` |
| AC-10 | F-101 | `test_reasoning_compat.py` | `test_f101_ac10_default_policy_golden_matches_m017_1_and_keeps_knobs` |
| AC-11 | F-101 | `test_reasoning_policy_v2.py` | `test_f101_ac11_profile_bounds_clamp_effort_and_reason_profile_clamp` |
| AC-12 | F-101 | `test_reasoning_compat.py` | `test_f101_ac12_status_and_preview_expose_v2_signals_factors_and_read_only` |
| AC-13 | F-101 | `test_reasoning_compat.py` | `test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app` |

Additional oracle tests (same ACs, not the map's primary row): AC-1 negative
control (9/10 → 0.9 → exit 1, row still written), AC-3 API route/token gate
(`test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx`), AC-6 no-usage →
null tokens/cost/latency, AC-13 `calibrated=true` determinism/offline/fallback.

## Pinned oracle seams (design plan not yet present; align or reconcile)

- **F-099** — package `app.evaluation` with static fixtures under
  `app/evaluation/fixtures/` (discovered by reading JSON files, not a hard-coded
  name; the suite must have 10 cases covering TestArchitect/BrowserCoder/Analyzer,
  each case carrying `expected` and a deterministic metric). CLI
  `python -m app.cli eval run --suite <suite> --variant <variant> --json` reads
  `QA_DB_PATH` and honours `QA_EVAL_FIXTURES_DIR` (a fixtures dir override used
  for the negative-control and broken-fixture runs); `--json` emits one JSON
  object carrying `passed`/`total`/`score` (top-level or nested). Exit codes:
  0 at/above threshold, 1 below threshold (row still written), non-zero typed
  error (no traceback, no row) for a broken/missing fixture. Routes behind the
  token gate (401 before read/write): `POST /eval/run` body `{suite, variant,
  ...}` → 200 scorecard JSON + one `eval_scorecards` row; `GET
  /eval/scorecards?suite=` → row list; unknown suite typed 4xx, missing suite
  422. `app.evaluation.compare_scorecards(left, right)` → `{"score", "passed",
  "total"}` deltas (right − left). `eval_scorecards` keeps the exact 11 v8
  columns.
- **F-100** — route `GET /campaigns/{id}/scorecard` behind the token gate (401
  before read; 404 unknown campaign). The route recomputes deterministically from
  the DB and upserts exactly one `campaign_scorecards` row (`campaign_id`,
  `summary_json`, `computed_at`); repeated reads are identical except
  `computed_at`. Scorecard/summary keys: `verdict`, `counts` (`pass`, `fail`,
  `blocked`, `indeterminate`, `unknown`, `missing`), `total`, `pass_rate`
  (`null` when total 0), `heal` (`success`, `total`, `success_rate`,
  `confidence_bands` high ≥ 0.8 / medium ≥ 0.5 / low < 0.5), `retry_escalation`
  (`retry`, `escalation` — counts of latest runs by `failure_branch`), `tokens`
  (`in`, `out`, `calls`; `null` when no `llm_usage` rows), `cost_usd` (catalog
  `gpt-4o-mini` 0.15/0.60 per 1M; `null` without usage), `latency_ms` (`p50`,
  `p95` nearest-rank; `null` without usage), `evidence_completeness` (`complete`,
  `total`, `rate` over latest runs with a non-empty `evidence_dir`).
  `campaign_report.write(..., summary)` copies an optional `summary["scorecard"]`
  block verbatim into `campaign-summary.json` and renders it in
  `campaign-report.html` without changing any existing field.
- **F-101** — `app.agents.complexity.POLICY_VERSION == "m017.2"`;
  `ReasoningDecision.policy_version == "m017.2"`; `factor_breakdown` keeps the
  fixed 7-factor order `prompt, context, tools, ambiguity, artifact, task_class,
  retry` and sums to `score`; old-signal golden values/caps/thresholds unchanged.
  Runtime seam: `AgentRuntime.run_step(..., context_items=, required_tools=,
  ambiguity_markers=, artifact_kind=)` optional signal intake; the recorded
  trace (`runtime.reasoning_decisions[-1]`) carries `policy_version`, `score`,
  `level`, `effort`, `effort_sent`, `reason`, and `signals` (object/mapping
  carrying the 7 signals). Profile bounds clamp the effort into
  `[effort_min, effort_max]` with `reason == "profile_clamp"` (post-clamp reason,
  matching `effort_sent`/wire `reasoning_effort`); in-bounds/no-bounds keep
  `auto_complexity`/`override_*`. `GET /reasoning/status` keeps its existing 5
  fields and adds `policy_version: "m017.2"` + `signals_json` listing all 7
  signal names; `POST /reasoning/preview` accepts optional `context_items`,
  `required_tools`, `ambiguity_markers`, `artifact_kind`, `retry_count`
  alongside `text`/`task_type`, returns 7 `factors` + `policy_version: "m017.2"`
  and the same decision as `decide_effort` on those signals; both routes remain
  401-gated and read-only. `reasoning.calibrated` joins
  `SHIPPED_SETTING_KEYS` (`bool`, default `false`, `secret=False`,
  `DEFAULT_SETTING_KEYS == ()` unchanged): bad type 422 with zero rows, one
  row + one `app_settings_audit` row per write, project layer overrides global;
  with `true` and no `eval_scorecards` rows the decision equals the default
  policy, and with eval rows present it is deterministic and offline.

## Baseline evidence (wave 1, expected RED)

- Receipt: `run_call_00_lY8jJe87VpMjYTGQoy9z2199` — `pytest` run via
  `test_runner`, cwd `services/agent-orchestrator`, pytest 9.2.0 / Python
  3.12.3, **exit code 1**.
- Command (exact files):
  `pytest tests/test/test_eval_harness.py tests/test/test_work_scorecard.py tests/test/test_reasoning_policy_v2.py tests/test/test_reasoning_compat.py`
- Outcome: **17 failed, 17 total, 2.17 s** (`test_eval_harness.py` 6 F,
  `test_work_scorecard.py` 5 F, `test_reasoning_policy_v2.py` 3 F,
  `test_reasoning_compat.py` 3 F). No collection errors, no import errors, no
  crash; every failure lands on its expected-red guard:
  - F-099: `ModuleNotFoundError: No module named 'app.evaluation'` (tests
    1,2,3,5,6) and the rejected argparse `usage_error` for the missing `eval`
    verb (test 4, explicitly refused by the oracle so it cannot pass vacuously).
  - F-100: `GET /campaigns/{id}/scorecard` → 404 (tests 1-4) and
    `campaign-summary.json` missing the `scorecard` block (test 5).
  - F-101: `POLICY_VERSION` is `m017.1` (AC-9, AC-10), effort not clamped by
    profile bounds (AC-11), `/reasoning/status` lacks `policy_version` /
    `signals_json` (AC-12), `reasoning.calibrated` not in
    `SHIPPED_SETTING_KEYS` (AC-13).
- Existing-test pins: a grep of `services/agent-orchestrator/tests/test` for the
  literal `m017.1` hits only the new F-101 oracle files, so no existing test
  needs a literal policy-version pin update for F-101 (other existing tests
  that assert the 4-field `/reasoning/status` body or the 4-factor preview shape
  may need alignment in the developer wave if they pin exact key sets).

## Proposed `white_box_scopes.M-030` command groups (for the dispatcher; `_gates.json` NOT edited)

Each command is bounded, uses repo-root-relative exact test paths (mirroring
`white_box_scopes.M-029`), and the oracle groups run in ~2.2 s at baseline
(<60 s each even after implementation). The dispatcher owns adding these to
`docs/intel/_gates.json`:

1. `pytest services/agent-orchestrator/tests/test/test_eval_harness.py`
2. `pytest services/agent-orchestrator/tests/test/test_work_scorecard.py`
3. `pytest services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py services/agent-orchestrator/tests/test/test_reasoning_compat.py`
4. `pytest services/agent-orchestrator/tests/test/test_reasoning_runtime.py services/agent-orchestrator/tests/test/test_reasoning_policy.py services/agent-orchestrator/tests/test/test_reasoning_signals.py services/agent-orchestrator/tests/test/test_reasoning_complexity.py services/agent-orchestrator/tests/test/test_campaign_report.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_resolve.py`

Group 4 is the existing regression neighbourhood (M-017 reasoning, M-013
campaign report, M-015 settings ladder) that the F-100/F-101 changes touch; it
is not a new-oracle group and is optional if the dispatcher prefers to keep the
scope to the new files only.

## Assumptions (overturnable by the solution designer / product owner)

- `assumption:` OD-1 fixture suite layout/schema: static JSON under
  `app/evaluation/fixtures/`, 10 cases across TestArchitect/BrowserCoder/Analyzer,
  each case carrying `agent`, `expected` and a metric; the suite name is
  discovered from the fixture JSON/filename (not hard-coded), and
  `QA_EVAL_FIXTURES_DIR` overrides the fixture directory for the CLI.
- `assumption:` OD-2 gate default threshold 100% (`passed == total`); variant is
  a free label with optional `prompt_version`/`model_key`/`policy_version`;
  negative control mutates one `expected` and still writes its row.
- `assumption:` OD-3 scorecard block key names listed under F-100 above
  (`counts`/`heal`/`retry_escalation`/`tokens`/`cost_usd`/`latency_ms`/
  `evidence_completeness`, confidence bands 0.8/0.5, nearest-rank percentiles,
  zero-usage → null, `summary["scorecard"]` passed to `campaign_report.write`).
- `assumption:` OD-4/F-101 trace seam: `run_step` optional explicit signal
  kwargs; trace `signals` attribute; `GET /reasoning/status` `signals_json`
  lists the 7 signal names when no step is bound; preview accepts the 4 new
  signal fields.
- `assumption:` OD-6 calibration stays an open design choice: the oracle only
  asserts determinism/offline/fallback-without-eval-data (no exact calibrated
  weights), so any deterministic offline calibration scheme satisfies it.
