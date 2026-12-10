"""Verdict machine (M-013 / F-053): per-case verdict + campaign aggregate.

Closed vocabulary — a run or campaign is always exactly one of::

    PASS  FAIL  BLOCKED  INDETERMINATE  UNKNOWN

``derive_verdict`` reads one run's counts/flags (AC-36); ``aggregate_verdict``
folds per-case verdicts plus the missing-required count into one campaign
verdict (AC-37). Both are pure: no I/O, so the 15-row rule table and the
skip-only control are decidable from the arguments alone.

Precedence, most severe first: FAIL > BLOCKED > INDETERMINATE > UNKNOWN > PASS.
"""
from __future__ import annotations

from collections.abc import Iterable

PASS = "PASS"
FAIL = "FAIL"
BLOCKED = "BLOCKED"
INDETERMINATE = "INDETERMINATE"
UNKNOWN = "UNKNOWN"

VERDICTS: tuple[str, ...] = (PASS, FAIL, BLOCKED, INDETERMINATE, UNKNOWN)

_PRECEDENCE: dict[str, int] = {
    PASS: 0,
    UNKNOWN: 1,
    INDETERMINATE: 2,
    BLOCKED: 3,
    FAIL: 4,
}


def derive_verdict(
    *,
    passed: int | None,
    failed: int | None,
    skipped: int | None = 0,
    exit_code: int | None = None,
    timed_out: bool = False,
    policy_blocked: bool = False,
) -> str:
    """One run → one verdict (AC-36).

    Order matters: a policy block outranks everything (it never ran), a timeout
    is INDETERMINATE (no trustworthy result), then unknown counts, a counted
    failure or a non-zero exit is FAIL, and a run that reports zero passes —
    whether nothing ran or everything was skipped — is never PASS.
    """
    if policy_blocked:
        return BLOCKED
    if timed_out:
        return INDETERMINATE
    if passed is None or failed is None:
        return UNKNOWN
    if failed > 0:
        return FAIL
    if exit_code is None:
        return UNKNOWN
    if exit_code != 0:
        return FAIL
    if passed == 0:
        return INDETERMINATE if (skipped or 0) > 0 else UNKNOWN
    return PASS


def aggregate_verdict(verdicts: Iterable[str], missing_required: int = 0) -> str:
    """Per-case verdicts → campaign verdict (AC-37).

    ``missing_required`` is the number of pinned cases with no run yet; any
    missing case blocks a PASS. An empty campaign with nothing missing has no
    evidence at all, so it is UNKNOWN rather than a vacuous PASS.
    """
    if missing_required < 0:
        raise ValueError(f"missing_required must be >= 0, got {missing_required}")
    tokens = list(verdicts)
    for token in tokens:
        if token not in _PRECEDENCE:
            raise ValueError(f"unknown verdict token: {token!r}")
    if not tokens:
        return BLOCKED if missing_required > 0 else UNKNOWN
    worst = max(tokens, key=_PRECEDENCE.__getitem__)
    if missing_required > 0 and _PRECEDENCE[worst] < _PRECEDENCE[BLOCKED]:
        return BLOCKED
    return worst
