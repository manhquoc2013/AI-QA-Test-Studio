"""Closed severity × confidence tier matrix (M-024 / F-083, D-5/D-8)."""
from __future__ import annotations

from typing import Any

from .errors import ScanError

SEVERITIES: tuple[str, ...] = ("low", "medium", "high", "critical")
CONFIDENCES: tuple[str, ...] = ("low", "medium", "high")
TIERS: tuple[str, ...] = ("info", "note", "warn", "gate")

SEVERITY_RANK: dict[str, int] = {"low": 1, "medium": 2, "high": 3, "critical": 4}
FAIL_ON_RANK: dict[str, int] = {
    "off": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}

#: The 12-row matrix (4 severities × 3 confidences); every pair is pinned.
TIER_MATRIX: dict[tuple[str, str], str] = {
    ("critical", "high"): "gate",
    ("critical", "medium"): "gate",
    ("critical", "low"): "warn",
    ("high", "high"): "gate",
    ("high", "medium"): "warn",
    ("high", "low"): "note",
    ("medium", "high"): "warn",
    ("medium", "medium"): "note",
    ("medium", "low"): "info",
    ("low", "high"): "note",
    ("low", "medium"): "info",
    ("low", "low"): "info",
}


def tier_for(severity: Any, confidence: Any) -> str:
    """Map ``(severity, confidence)`` to its tier; out-of-set ⇒ INVALID_ARGS."""
    try:
        return TIER_MATRIX[(severity, confidence)]
    except (KeyError, TypeError):
        raise ScanError(
            "INVALID_ARGS",
            f"unsupported severity/confidence pair: {severity!r}/{confidence!r}",
        ) from None
