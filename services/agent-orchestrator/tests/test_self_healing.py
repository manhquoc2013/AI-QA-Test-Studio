"""F-021 acceptance: dual-loop self-healing thresholds 0.65 / 0.85 (spec §6.2, §7.2)."""

import pytest

from app.browser.self_healing import (
    RUN_LOOP_THRESHOLD,
    PERSIST_DIFF_THRESHOLD,
    HealingRejected,
    HealingTier,
    build_patch,
    selector_matches,
    tier_for,
    unified_diff,
)

OLD_SOURCE = 'SUBMIT = page.get_by_role("button", name="Lưu")\n'
NEW_SOURCE = 'SUBMIT = page.get_by_role("button", name="Lưu thay đổi")\n'


def test_thresholds_match_the_spec():
    assert RUN_LOOP_THRESHOLD == 0.65
    assert PERSIST_DIFF_THRESHOLD == 0.85


@pytest.mark.parametrize(
    ("confidence", "expected"),
    [
        (0.0, HealingTier.REJECT),
        (0.649, HealingTier.REJECT),
        (0.65, HealingTier.RUN_LOOP_065),
        (0.849, HealingTier.RUN_LOOP_065),
        (0.85, HealingTier.PERSIST_DIFF_085),
        (1.0, HealingTier.PERSIST_DIFF_085),
    ],
)
def test_tier_boundaries(confidence, expected):
    assert tier_for(confidence) is expected


def test_out_of_range_confidence_is_rejected():
    with pytest.raises(ValueError):
        tier_for(1.5)


def test_run_loop_tier_does_not_persist_a_patch():
    assert (
        build_patch(
            case_id="TC-1",
            confidence=0.70,
            old_selector="#old",
            new_selector="#new",
            old_source=OLD_SOURCE,
            new_source=NEW_SOURCE,
            file_path="tests/test_login.py",
        )
        is None
    )


def test_below_threshold_raises():
    with pytest.raises(HealingRejected):
        build_patch(
            case_id="TC-1",
            confidence=0.60,
            old_selector="#old",
            new_selector="#new",
            old_source=OLD_SOURCE,
            new_source=NEW_SOURCE,
            file_path="tests/test_login.py",
        )


def test_persist_tier_emits_pending_patch_with_unified_diff():
    patch = build_patch(
        case_id="TC-1",
        confidence=0.92,
        old_selector='role=button[name="Lưu"]',
        new_selector='role=button[name="Lưu thay đổi"]',
        old_source=OLD_SOURCE,
        new_source=NEW_SOURCE,
        file_path="tests/test_login.py",
    )
    assert patch is not None
    assert patch.approval_status == "PENDING_APPROVAL"
    assert patch.tier is HealingTier.PERSIST_DIFF_085
    assert "--- a/tests/test_login.py" in patch.unified_diff
    assert "+++ b/tests/test_login.py" in patch.unified_diff
    assert '+SUBMIT = page.get_by_role("button", name="Lưu thay đổi")' in patch.unified_diff


def test_empty_diff_at_persist_tier_is_refused():
    with pytest.raises(HealingRejected):
        build_patch(
            case_id="TC-1",
            confidence=0.90,
            old_selector="#same",
            new_selector="#same",
            old_source=OLD_SOURCE,
            new_source=OLD_SOURCE,
            file_path="tests/test_login.py",
        )


def test_semantic_guard_blocks_the_similar_but_wrong_target():
    candidate = {"role": "button", "name": "Xoá"}
    assert selector_matches(candidate, "button", "Xoá") is True
    with pytest.raises(HealingRejected):
        build_patch(
            case_id="TC-1",
            confidence=0.95,
            old_selector='role=button[name="Lưu"]',
            new_selector='role=button[name="Xoá"]',
            old_source=OLD_SOURCE,
            new_source=NEW_SOURCE,
            file_path="tests/test_login.py",
            expected_role="button",
            expected_name="Lưu",
            candidate=candidate,
        )


def test_unified_diff_header_format():
    diff = unified_diff("a\n", "b\n", "pages/login.py")
    assert diff.splitlines()[0] == "--- a/pages/login.py"
    assert diff.splitlines()[1] == "+++ b/pages/login.py"
