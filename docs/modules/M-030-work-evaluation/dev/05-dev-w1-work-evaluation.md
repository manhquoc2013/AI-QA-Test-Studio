# Dev wave 1 — WO-m030-eval-scorecard-reasoning (rework after review 08)

## Work orders delivered
- F-099 Agent Output Evaluation Harness → **implemented** (AC-1..AC-4).
- F-100 Work Quality Scorecard → **implemented** (AC-5..AC-8; fixture 10/5/3/2, total 20, pass_rate 0.5; one upserted row; report block verbatim).
- F-101 Reasoning Policy v2 → **implemented** (AC-9..AC-13; m017.2, 7 signals, profile_clamp, `reasoning.calibrated` default false).

## Review rework (blockers B1–B3, optional R2/R3)
- B1: `runtime.py` restored `prompt_chars = len(masked_system) + len(prompt_user)` (system after M-028 role prompt resolution); `caller_masked_system` deleted. No oracle test edited.
- B2: `complexity.py` `AMBIGUITY_MARKERS = ("???", "TODO", "TBD", "ambiguous", "unclear")` (count case-insensitive, non-overlapping).
- B3: added pure `count_ambiguity_markers(text) -> int` and `clamp_level(level, effort_min=None, effort_max=None) -> tuple[str, bool]` in `complexity.py`; runtime + reasoning_router route through both (duplicated clamps removed); both calibration reads use `calibration_for`.
- R2: `scorecard.py` usage query uses a campaign subquery (no ~999-parameter IN list). R3: preview flat-vs-nested precedence via `model_fields_set`; fixture `version` validated positive int; runtime resolves missing scope ids from `active_scope_ids`.

## Files changed (all inside `services/agent-orchestrator/app/**`)
NEW `app/evaluation/{__init__,fixtures,metrics,harness}.py`, `app/evaluation/fixtures/agent-baseline.json`, `app/cli/eval_run.py`, `app/api/eval_router.py`, `app/campaigns/scorecard.py`, `app/api/scorecard_router.py`, `app/agents/reasoning_calibration.py`.
EDIT `app/cli/__init__.py`, `app/cli/campaign_run.py`, `app/evidence/campaign_report.py`, `app/api/server.py`, `app/settings/registry.py`, `app/agents/{complexity,reasoning_settings,runtime}.py`, `app/api/reasoning_router.py`, `tests/test/test_reasoning_runtime.py` (six→seven pin from wave 1).

## Tests owed (test seat receipts)
- 10-file slice (cwd `services/agent-orchestrator`): `pytest tests/test/test_eval_harness.py tests/test/test_work_scorecard.py tests/test/test_reasoning_policy_v2.py tests/test/test_reasoning_compat.py tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_signals.py tests/test/test_context_compression.py tests/test/test_campaign_report.py tests/test/test_headless_cli.py -q`
  Receipt `run_call_03_pcDwEyvpBZFKuuCTGu6c0339`: **102 passed, 102 total**, exit 0 (25.81 s), after QA's AC-11 re-baseline landed.

## Build, lint and typecheck you ran
- `python -m ruff check app tests` (cwd services/agent-orchestrator): All checks passed, exit 0.
- `python scripts/check_layers.py`: `check_layers: OK — 195 file(s) scanned, imports clean`, exit 0.

## Data and contract changes
None: 0 DDL, 0 new dependency, 0 network; consumes shipped schema v8 (`eval_scorecards`, `campaign_scorecards`, `healing_patches`, `llm_usage`).

## Method
Design plan OD-1..OD-6 (reconciled): static JSON fixtures + closed METRICS, exact-Decimal gate, canonical JSON, SQL aggregates + nearest-rank percentile + pricing_catalog Decimal cost, opt-in band calibration, M-015 settings; no NOVEL parts.

## Open risks with an owner
- `qa-engineer`: R1 follow-up — add a `reasoning_policy` suite row + malformed-score cases so the calibrated branch and SEC-M030-04 rejections are oracle-covered.
- No functional, lint or layer blockers remain.
