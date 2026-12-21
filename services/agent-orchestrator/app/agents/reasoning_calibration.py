"""Opt-in deterministic band calibration from the latest eval scorecard (F-101 AC-13).

``reasoning.calibrated`` defaults to ``false``: with it off (or absent, or with no
usable scorecard row) the frozen m017 thresholds apply unchanged. When on, the
latest ``eval_scorecards`` row for the reasoning calibration suite yields a
threshold triple computed with deterministic integer arithmetic — no network, no
new table and never an exception into ``run_step`` (SEC-M030-04).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from app.agents.complexity import BAND_THRESHOLDS
from app.agents.reasoning_settings import read_calibrated

#: The eval suite whose latest score calibrates the reasoning bands.
CALIBRATION_SUITE = "reasoning_policy"

#: Hard safety bounds for the calibrated thresholds.
_MIN_THRESHOLD = 1
_MAX_THRESHOLD = 100


@dataclass(frozen=True)
class Calibration:
    """One calibration outcome: default thresholds or calibrated ones."""

    source: str
    thresholds: tuple[int, int, int]
    scorecard_id: str | None = None
    score: float | None = None

    @property
    def is_default(self) -> bool:
        return self.source == "default"


DEFAULT_CALIBRATION = Calibration(
    source="default",
    thresholds=tuple(int(value) for value in BAND_THRESHOLDS),  # type: ignore[arg-type]
    scorecard_id=None,
    score=None,
)


def _clamp(value: int, low: int, high: int) -> int:
    if value < low:
        return low
    if value > high:
        return high
    return value


def thresholds_for_score(score: float) -> tuple[int, int, int]:
    """Deterministic basis-point thresholds from a score in ``[0, 1]`` (OD-6)."""
    factor = round(float(score) * 100) + 50
    low = _clamp((15 * factor + 50) // 100, 1, 97)
    medium = _clamp((35 * factor + 50) // 100, low + 1, 98)
    high = _clamp((60 * factor + 50) // 100, medium + 1, 100)
    return low, medium, high


def _valid_score(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0.0 or number > 1.0:
        return None
    return number


def calibration_from_connection(
    connection: Any,
    *,
    suite: str = CALIBRATION_SUITE,
) -> Calibration:
    """Read the latest suite score and derive thresholds; never raises."""
    if connection is None:
        return DEFAULT_CALIBRATION
    try:
        row = connection.execute(
            "SELECT id, score FROM eval_scorecards WHERE suite = ?"
            " ORDER BY created_at DESC, id DESC LIMIT 1",
            (suite,),
        ).fetchone()
    except Exception:  # missing table, closed connection, lock — always default
        return DEFAULT_CALIBRATION
    if row is None:
        return DEFAULT_CALIBRATION
    scorecard_id = row[0] if len(row) > 0 else None
    score = _valid_score(row[1] if len(row) > 1 else None)
    if score is None:
        return DEFAULT_CALIBRATION
    try:
        thresholds = thresholds_for_score(score)
    except Exception:
        return DEFAULT_CALIBRATION
    return Calibration(
        source="calibrated",
        thresholds=thresholds,
        scorecard_id=str(scorecard_id) if scorecard_id is not None else None,
        score=score,
    )


def calibration_for(
    settings: Any,
    connection: Any = None,
    *,
    project_id: str | None = None,
    workspace_id: str | None = None,
    suite: str = CALIBRATION_SUITE,
) -> Calibration:
    """Resolve the flag through the ladder; only ``true`` reads a scorecard row."""
    try:
        enabled = read_calibrated(
            settings, project_id=project_id, workspace_id=workspace_id
        )
    except Exception:
        enabled = False
    if not enabled:
        return DEFAULT_CALIBRATION
    if connection is None and settings is not None:
        from app.llm.usage import connection_for

        try:
            connection = connection_for(settings)
        except Exception:
            connection = None
    return calibration_from_connection(connection, suite=suite)


__all__ = [
    "CALIBRATION_SUITE",
    "Calibration",
    "DEFAULT_CALIBRATION",
    "calibration_for",
    "calibration_from_connection",
    "thresholds_for_score",
]
