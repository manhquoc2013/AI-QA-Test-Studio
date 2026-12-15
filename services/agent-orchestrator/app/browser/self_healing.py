"""Dual-loop self-healing (M-006 / F-021, spec §6.2, §7.2).

Two confidence thresholds drive what a healed locator may do:

* ``confidence >= 0.65`` — run the rest of the flow with the healed locator and
  mark the case ``HEALED`` (no source change);
* ``confidence >= 0.85`` — additionally emit a unified diff for the test/POM
  source, stored as a ``PENDING_APPROVAL`` patch for a human to apply;
* below ``0.65`` — refuse the heal; the case stays FAILED.

A healed selector must also match the expected role + accessible name before it
is trusted (a path to "Delete" instead of "Save" scores high on similarity and
is exactly the failure §7.2 warns about).
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from enum import Enum
from typing import Any

RUN_LOOP_THRESHOLD = 0.65
PERSIST_DIFF_THRESHOLD = 0.85


class HealingTier(str, Enum):
    REJECT = "REJECT"
    RUN_LOOP_065 = "RUN_LOOP_065"
    PERSIST_DIFF_085 = "PERSIST_DIFF_085"


class HealingRejected(RuntimeError):
    """Raised when a candidate cannot be trusted (threshold or semantics)."""


@dataclass(frozen=True)
class HealingPatch:
    case_id: str
    confidence: float
    tier: HealingTier
    old_selector: str
    new_selector: str
    unified_diff: str
    file_path: str
    approval_status: str = "PENDING_APPROVAL"

    def as_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "confidence": self.confidence,
            "tier": self.tier.value,
            "old_selector": self.old_selector,
            "new_selector": self.new_selector,
            "unified_diff": self.unified_diff,
            "file_path": self.file_path,
            "approval_status": self.approval_status,
        }


def tier_for(confidence: float) -> HealingTier:
    """Map a confidence score onto its loop tier."""
    if confidence < 0.0 or confidence > 1.0:
        raise ValueError("confidence must be within [0, 1]")
    if confidence >= PERSIST_DIFF_THRESHOLD:
        return HealingTier.PERSIST_DIFF_085
    if confidence >= RUN_LOOP_THRESHOLD:
        return HealingTier.RUN_LOOP_065
    return HealingTier.REJECT


def selector_matches(
    candidate: dict[str, Any],
    expected_role: str | None = None,
    expected_name: str | None = None,
) -> bool:
    """Semantic guard: every expected field (role and/or name) must agree."""
    role = str(candidate.get("role") or "").strip().lower()
    name = str(candidate.get("name") or candidate.get("accessible_name") or "").strip().lower()
    if expected_role is not None and role != expected_role.strip().lower():
        return False
    if expected_name is not None and name != expected_name.strip().lower():
        return False
    return True


def unified_diff(old_source: str, new_source: str, file_path: str) -> str:
    """Unified diff with a stable header, ready for ``healing_patches.unified_diff``."""
    diff = difflib.unified_diff(
        old_source.splitlines(keepends=True),
        new_source.splitlines(keepends=True),
        fromfile=f"a/{file_path}",
        tofile=f"b/{file_path}",
    )
    return "".join(diff)


def build_patch(
    *,
    case_id: str,
    confidence: float,
    old_selector: str,
    new_selector: str,
    old_source: str,
    new_source: str,
    file_path: str,
    expected_role: str | None = None,
    expected_name: str | None = None,
    candidate: dict[str, Any] | None = None,
) -> HealingPatch | None:
    """Return a pending patch for the persist tier, ``None`` for the run-loop tier.

    Raises ``HealingRejected`` when the score is below 0.65, when the confidence
    claims the persist tier but the diff is empty, or when a semantic guard was
    supplied and the candidate does not match it.
    """
    tier = tier_for(confidence)
    if tier is HealingTier.REJECT:
        raise HealingRejected(f"confidence {confidence:.2f} < {RUN_LOOP_THRESHOLD}")

    if expected_role is not None or expected_name is not None:
        if candidate is None or not selector_matches(candidate, expected_role, expected_name):
            raise HealingRejected("candidate does not match expected role/accessible name")

    if tier is HealingTier.RUN_LOOP_065:
        return None

    diff = unified_diff(old_source, new_source, file_path)
    if not diff.strip():
        raise HealingRejected("persist tier requested but the generated diff is empty")
    return HealingPatch(
        case_id=case_id,
        confidence=confidence,
        tier=tier,
        old_selector=old_selector,
        new_selector=new_selector,
        unified_diff=diff,
        file_path=file_path,
    )
