"""Closed comparator set and deterministic scorecard deltas (F-099 AC-1/AC-2)."""
from __future__ import annotations

from typing import Any

#: The only comparisons a fixture case may declare (closed set).
METRICS: tuple[str, ...] = ("exact", "contains", "json_fields")


def _metric_ok(metric: str, output: Any, expected: Any) -> bool:
    if metric == "exact":
        return bool(output == expected)
    if metric == "contains":
        if not isinstance(expected, str):
            return False
        return expected in str(output if output is not None else "")
    if metric == "json_fields":
        if not isinstance(expected, dict) or not isinstance(output, dict):
            return False
        return all(key in output and output[key] == value for key, value in expected.items())
    return False


def evaluate_case(case: dict[str, Any]) -> bool:
    """True when the case's declared output satisfies every metric listed."""
    output = case.get("output", case.get("input"))
    expected = case.get("expected")
    metrics = case.get("metrics") or ["exact"]
    if isinstance(metrics, str):
        metrics = [metrics]
    return all(_metric_ok(metric, output, expected) for metric in metrics)


def score_cases(cases: list[dict[str, Any]]) -> tuple[int, int, float]:
    """Return ``(passed, total, score)``; an empty suite scores 0.0."""
    total = len(cases)
    passed = sum(1 for case in cases if evaluate_case(case))
    score = (passed / total) if total else 0.0
    return passed, total, score


def compare_scorecards(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    """Deterministic deltas ``right - left`` for score/passed/total."""
    return {
        "score": float(right.get("score", 0.0) or 0.0) - float(left.get("score", 0.0) or 0.0),
        "passed": int(right.get("passed", 0) or 0) - int(left.get("passed", 0) or 0),
        "total": int(right.get("total", 0) or 0) - int(left.get("total", 0) or 0),
    }


__all__ = ["METRICS", "compare_scorecards", "evaluate_case", "score_cases"]
