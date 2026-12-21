# Dev wave 1 — WO-m030-eval-scorecard-reasoning

## Work orders delivered
- F-099 Agent Output Evaluation Harness → **implemented** (AC-1..AC-4, BR-1..BR-3).
- F-100 Work Quality Scorecard → **implemented** (AC-5..AC-8; fixture 10/5/3/2, total 20, pass_rate 0.5; one upserted row; report block verbatim).
- F-101 Reasoning Policy v2 → **implemented** (AC-9..AC-13; m017.2, 7 signals, profile_clamp, `reasoning.calibrated` default false).

## Files changed
NEW `app/evaluation/{__init__,fixtures,metrics,harness}.py`, `app/evaluation/fixtures/agent-baseline.json`, `app/cli/eval_run.py`, `app/api/eval_router.py`, `app/campaigns/scorecard.py`, `app/api/scorecard_router.py`, `app/agents/reasoning_calibration.py`.
EDIT `app/cli/__init__.py`, `app/cli/campaign_run.py`, `app/evidence/campaign_report.py`, `app/api/server.py` (eval_router + scorecard_router mounted once each behind `_require_settings_token`), `app/settings/registry.py` (`CALIBRATED_SETTING_KEY`), `app/agents/{complexity,reasoning_settings,runtime}.py`, `app/api/reasoning_router.py`, `tests/test/test_reasoning_runtime.py` (six→seven reasons pin).
SEC controls: SEC-M030-01 token gate; -02 label scan/bounds + masked CLI; -03 suite regex + no request fixtures_dir; -04 calibration validate/never-raise; -05 preview strict bounds; -C1 report `_esc` + whitelisted details.

## Tests owed (test seat receipts)
- 10-file slice (cwd `services/agent-orchestrator`): `pytest tests/test/test_eval_harness.py tests/test/test_work_scorecard.py tests/test/test_reasoning_policy_v2.py tests/test/test_reasoning_compat.py tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_signals.py tests/test/test_context_compression.py tests/test/test_campaign_report.py tests/test/test_headless_cli.py -q`
  Receipt `run_call_00_D98bhaOy5MdVzihOMkP25623`: **102 passed, 102 total**, exit 0 (24.35 s). AC-1..AC-13 proven.
- QA rework receipts: oracle 4-file `run_call_00_NSoAR7T499vDuz6JAa7x3916` 17/17; 10-file 102/102. The two earlier oracle defects (AC-3 snapshot-before-`make_app`; AC-11 int `prompt_version`) were fixed in the QA-owned files; I did not edit them.

## Build, lint and typecheck you ran
- `python -m ruff check app tests` (cwd services/agent-orchestrator): All checks passed, exit 0.
- `python scripts/check_layers.py`: `check_layers: OK — 195 file(s) scanned, imports clean`, exit 0.
- No separate Python typecheck exists; ruff is the lint gate. Aggregate `scripts/test-all.ps1` is the test seat's gate.

## Data and contract changes
None: 0 DDL, 0 new dependency, 0 network; consumes shipped schema v8 (`eval_scorecards`, `campaign_scorecards`, `healing_patches`, `llm_usage`).

## Method
Design plan OD-1..OD-6 (reconciled with the oracle): static JSON fixtures + closed METRICS, exact-Decimal gate, canonical JSON, SQL aggregates + nearest-rank percentile + pricing_catalog Decimal cost, opt-in band calibration (`CALIBRATION_SUITE="reasoning_policy"`), M-015 settings; no NOVEL parts.

## Open risks with an owner
- `qa-engineer`: SEC-M030-02..-05 and -C1 controls are implemented but not all exercised by the wave-1 oracle; QA wave 2 should add focused negative tests.
- No functional or lint blockers remain on this work order.
