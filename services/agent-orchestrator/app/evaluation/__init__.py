"""Offline agent output evaluation harness (M-030 / F-099).

Static JSON fixture suites are compared against an agent's deterministic output
through a closed metric set — no LLM, no network, no new table (schema v8's
``eval_scorecards`` is consumed as shipped). ``compare_scorecards`` yields the
deterministic cross-variant deltas the CLI and ``GET /eval/scorecards`` report.
"""
from __future__ import annotations

from pathlib import Path

from app.evaluation.fixtures import (
    DEFAULT_SUITE,
    FixtureError,
    METRICS,
    SUITE_NAME_RE,
    Suite,
    fixtures_root,
    load_suite,
)
from app.evaluation.harness import (
    DEFAULT_MIN_SCORE,
    EvalError,
    EvaluationError,
    evaluate_suite,
    list_scorecards,
    run_eval,
    store_scorecard,
)
from app.evaluation.metrics import compare_scorecards, evaluate_case, score_cases

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
BASELINE_SUITE = "agent-baseline"

__all__ = [
    "BASELINE_SUITE",
    "DEFAULT_MIN_SCORE",
    "DEFAULT_SUITE",
    "EvalError",
    "EvaluationError",
    "FIXTURES_DIR",
    "FixtureError",
    "METRICS",
    "SUITE_NAME_RE",
    "Suite",
    "compare_scorecards",
    "evaluate_case",
    "evaluate_suite",
    "fixtures_root",
    "list_scorecards",
    "load_suite",
    "run_eval",
    "score_cases",
    "store_scorecard",
]
