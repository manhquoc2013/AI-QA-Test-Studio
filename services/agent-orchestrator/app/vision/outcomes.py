"""Closed outcome vocabulary for M-025 vision fallback (F-086..F-088).

Every value written to ``vision_traces.outcome`` and every refusal a caller can
observe comes from this one closed set; no caller mints an extra value.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class VisionOutcome(StrEnum):
    """The closed set of recorded vision outcomes (F-086 AC-6)."""

    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"
    CIRCUIT_OPEN = "CIRCUIT_OPEN"
    CAPTURE_FAILED = "CAPTURE_FAILED"
    REDACTION_FAILED = "REDACTION_FAILED"
    IMAGE_TOO_LARGE = "IMAGE_TOO_LARGE"
    MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE"
    ADAPTER_ERROR = "ADAPTER_ERROR"
    GUARD_ERROR = "GUARD_ERROR"


OUTCOMES: tuple[str, ...] = tuple(outcome.value for outcome in VisionOutcome)

#: The kill switch outcome: it reflects settings drift and writes ZERO rows.
VISION_DISABLED = "VISION_DISABLED"

#: Outcomes that count as a failed attempt for the consecutive-failure circuit.
FAILURE_OUTCOMES: tuple[str, ...] = (
    "CAPTURE_FAILED",
    "REDACTION_FAILED",
    "IMAGE_TOO_LARGE",
    "ADAPTER_ERROR",
    "GUARD_ERROR",
)

#: Outcomes that consumed a model call: they alone draw down the step/run budget.
CALL_OUTCOMES: tuple[str, ...] = (
    "RESOLVED",
    "REJECTED",
    "ADAPTER_ERROR",
    "GUARD_ERROR",
)

#: Refusal outcomes that persist exactly one row (image_hash NULL, redacted=1).
REFUSAL_OUTCOMES: tuple[str, ...] = (
    "MODEL_UNAVAILABLE",
    "BUDGET_EXHAUSTED",
    "CIRCUIT_OPEN",
)

#: Outcomes that reset the consecutive-failure streak.
RESET_OUTCOMES: tuple[str, ...] = ("RESOLVED", "REJECTED")


@dataclass(frozen=True)
class VisionTraceRow:
    """One ``vision_traces`` row (DDL v7, never altered by M-025)."""

    id: str
    project_id: str | None
    run_id: str | None
    case_id: str | None
    step_no: int | None
    provider: str | None
    model: str | None
    image_hash: str | None
    redacted: int
    outcome: str
    reason: str | None
    created_at: str
