"""F-053 acceptance oracles — verdict machine (AC-36, AC-37, AC-41).

Wave 1: authored from ``ba/00-lean-spec.md`` + the F-053 feature brief before
implementation; expected red until ``app.campaigns.verdict`` ships.

The oracle contract this file pins (published to the designer/dev by
``qa/07-qa-report-w1.md``):

    derive_verdict(*, policy_blocked=False, timed_out=False, passed=None,
                   failed=None, skipped=None, exit_code=None) -> str
    aggregate_verdict(verdicts: Iterable[str], missing_required: int = 0) -> str

Verdict domain: PASS, FAIL, BLOCKED, INDETERMINATE, UNKNOWN.
"""

from __future__ import annotations

import pytest

from app.campaigns.verdict import aggregate_verdict, derive_verdict

# AC-41 (frozen contract surface) lives in test_f053_frozen_oracle.py so it can
# execute before app.campaigns exists.


# --------------------------------------------------------------------------
# AC-36 — seven rules applied in order
# --------------------------------------------------------------------------

AC36_TABLE = [
    # (id, kwargs, expected, rule exercised)
    ("policy_wins_over_fail", {"policy_blocked": True, "passed": 0, "failed": 5, "exit_code": 1}, "BLOCKED"),
    ("policy_wins_over_pass", {"policy_blocked": True, "passed": 9, "failed": 0, "exit_code": 0}, "BLOCKED"),
    ("timeout_wins_over_pass", {"timed_out": True, "passed": 9, "failed": 0, "exit_code": 0}, "INDETERMINATE"),
    ("timeout_with_null_counts", {"timed_out": True, "passed": None, "failed": None}, "INDETERMINATE"),
    ("passed_null_is_unknown", {"passed": None, "failed": 0, "exit_code": 0}, "UNKNOWN"),
    ("failed_null_is_unknown", {"passed": 3, "failed": None, "exit_code": 0}, "UNKNOWN"),
    # BR-5/BR-6 negative control: exit code 0 is NOT the truth of the product.
    ("exit_zero_but_failed", {"passed": 3, "failed": 1, "exit_code": 0}, "FAIL"),
    ("nonzero_exit_with_clean_counts", {"passed": 5, "failed": 0, "skipped": 0, "exit_code": 2}, "FAIL"),
    ("null_exit_with_passes", {"passed": 3, "failed": 0, "skipped": 0, "exit_code": None}, "UNKNOWN"),
    # BR-7 negative control: skip-only is never PASS.
    ("skip_only", {"passed": 0, "failed": 0, "skipped": 4, "exit_code": 0}, "INDETERMINATE"),
    ("skip_only_with_nonzero_exit", {"passed": 0, "failed": 0, "skipped": 4, "exit_code": 1}, "FAIL"),
    ("plain_pass", {"passed": 3, "failed": 0, "skipped": 0, "exit_code": 0}, "PASS"),
    ("pass_with_skips", {"passed": 1, "failed": 0, "skipped": 2, "exit_code": 0}, "PASS"),
    ("nothing_ran", {"passed": 0, "failed": 0, "skipped": 0, "exit_code": 0}, "UNKNOWN"),
    ("everything_null", {"passed": None, "failed": None, "exit_code": None}, "UNKNOWN"),
]


@pytest.mark.parametrize("case_id,kwargs,expected", AC36_TABLE, ids=[c[0] for c in AC36_TABLE])
def test_ac36_derive_verdict_applies_the_seven_rules_in_order(case_id, kwargs, expected):
    assert derive_verdict(**kwargs) == expected, f"{case_id}: {kwargs}"


def test_ac36_skip_only_is_never_pass_under_any_shape():
    """Negative control from the brief: a skip-only run must never read PASS."""
    for exit_code in (0, 1, None):
        for skipped in (1, 7):
            assert derive_verdict(
                policy_blocked=False, timed_out=False, passed=0, failed=0,
                skipped=skipped, exit_code=exit_code,
            ) != "PASS"


# --------------------------------------------------------------------------
# AC-37 — aggregation priority
# --------------------------------------------------------------------------

AC37_TABLE = [
    ("empty_is_unknown", [], 0, "UNKNOWN"),
    ("all_pass", ["PASS", "PASS"], 0, "PASS"),
    ("fail_beats_pass", ["PASS", "FAIL"], 0, "FAIL"),
    ("fail_beats_blocked", ["BLOCKED", "FAIL"], 0, "FAIL"),
    ("fail_beats_missing_required", ["FAIL", "PASS"], 3, "FAIL"),
    ("blocked_beats_indeterminate", ["PASS", "INDETERMINATE", "BLOCKED"], 0, "BLOCKED"),
    ("missing_required_blocks", ["PASS", "PASS"], 1, "BLOCKED"),
    ("indeterminate_beats_pass", ["PASS", "INDETERMINATE"], 0, "INDETERMINATE"),
    ("unknown_beats_pass", ["PASS", "UNKNOWN"], 0, "UNKNOWN"),
    ("indeterminate_and_unknown", ["UNKNOWN", "INDETERMINATE"], 0, "INDETERMINATE"),
    ("blocked_beats_unknown", ["UNKNOWN", "BLOCKED"], 0, "BLOCKED"),
]


@pytest.mark.parametrize("case_id,verdicts,missing,expected", AC37_TABLE, ids=[c[0] for c in AC37_TABLE])
def test_ac37_aggregate_verdict_priority(case_id, verdicts, missing, expected):
    assert aggregate_verdict(verdicts, missing_required=missing) == expected, case_id


def test_ac37_aggregate_accepts_unknown_verdict_tokens_only_from_the_closed_set():
    assert aggregate_verdict(iter(["PASS", "FAIL"])) == "FAIL"
    with pytest.raises(ValueError):
        aggregate_verdict(["PASS", "MAYBE"])


# AC-41 (frozen contract surface) lives in test_f053_frozen_oracle.py so it can
# execute before app.campaigns exists.
