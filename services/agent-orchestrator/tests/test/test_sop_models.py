"""Unit tests for the SOP Pydantic v2 models (app/schemas/sop_models.py).

Covers defaults, enum strictness, ST-/SC-/TC- id patterns, and JSON round-trip.
Strictness today = Literal enums + required fields; `extra='forbid'` is NOT
configured (Pydantic v2 default ignores unknown keys) — test_unknown_extra_field
pins the current behavior so enabling strict-extra later is a visible change.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.sop_models import SopArtifact, TestCase as SopTestCase


def _case(case_id="TC-TEST-001", **overrides):
    payload = {
        "case_id": case_id,
        "title": "Test case",
        "objective": "Objective",
        "test_type": "functional",
        "priority": "High",
        "preconditions": [],
        "test_data": {},
        "steps": [{"step_no": 1, "action": "Act", "input_data": "", "expected_result": "Ok"}],
        "postconditions": [],
    }
    payload.update(overrides)
    return payload


def test_default_binding_status_unbound_and_review_flag_verified():
    case = SopTestCase.model_validate(_case())
    assert case.binding_status == "UNBOUND"
    assert case.review_flag == "VERIFIED"


def test_assumption_needs_review_flag_accepted():
    assert SopTestCase.model_validate(
        _case(review_flag="ASSUMPTION_NEEDS_REVIEW")
    ).review_flag == "ASSUMPTION_NEEDS_REVIEW"
    assert SopTestCase.model_validate(_case(review_flag="VERIFIED")).review_flag == "VERIFIED"
    with pytest.raises(ValidationError):
        SopTestCase.model_validate(_case(review_flag="MAYBE"))


def test_strictness_rejects_invalid_enums_and_missing_required_steps():
    with pytest.raises(ValidationError):
        SopTestCase.model_validate(_case(binding_status="STUCK"))
    with pytest.raises(ValidationError):
        SopTestCase.model_validate(_case(test_type="smoke"))
    with pytest.raises(ValidationError):
        SopTestCase.model_validate(_case(priority="Urgent"))
    missing_steps = _case()
    missing_steps.pop("steps")
    with pytest.raises(ValidationError):
        SopTestCase.model_validate(missing_steps)


def test_st_sc_tc_id_patterns_roundtrip():
    artifact = {
        "sop_version": "1.0",
        "project_id": "proj-web-portal",
        "stories": [{
            "story_id": "ST-AUTH-01",
            "title": "Story",
            "scenarios": [{
                "scenario_id": "SC-AUTH-01-02",
                "title": "Scenario",
                "test_cases": [_case("TC-AUTH-005")],
            }],
        }],
    }
    parsed = SopArtifact.model_validate(artifact)
    story = parsed.stories[0]
    scenario = story.scenarios[0]
    assert story.story_id == "ST-AUTH-01" and story.story_id.startswith("ST-")
    assert scenario.scenario_id.startswith("SC-")
    assert scenario.test_cases[0].case_id == "TC-AUTH-005"
    assert scenario.test_cases[0].case_id.startswith("TC-")
    dumped = parsed.model_dump(mode="json")
    assert dumped["stories"][0]["story_id"] == "ST-AUTH-01"
    assert dumped["stories"][0]["scenarios"][0]["test_cases"][0]["case_id"] == "TC-AUTH-005"


def test_json_roundtrip_preserves_all_fields():
    source = {
        **_case("TC-AUTH-005"),
        "title": "Xác minh khóa 15 phút",
        "objective": "Đảm bảo chặn brute-force",
        "test_type": "negative",
        "binding_status": "UNBOUND",
        "review_flag": "VERIFIED",
        "preconditions": ["Tài khoản hợp lệ"],
        "test_data": {"wrong_otp": "000000", "max_attempts": 5},
        "steps": [{"step_no": 1, "action": "Nhập sai OTP", "input_data": "000000",
                   "expected_result": "Thông báo sai"}],
        "postconditions": ["Bị khóa tạm thời"],
        "automation_ref": {"framework": "playwright-python",
                           "page_object": "pages/login.py",
                           "test_file": "tests/test_otp.py",
                           "bound_elements": []},
    }
    dumped = SopTestCase.model_validate(source).model_dump(mode="json")
    for key in ("title", "objective", "test_type", "priority", "binding_status",
                "review_flag", "preconditions", "test_data", "steps",
                "postconditions", "automation_ref"):
        assert dumped[key] == source[key], key


def test_unknown_extra_field_is_dropped_not_stored():
    case = SopTestCase.model_validate(_case(unknown_field="x"))
    assert "unknown_field" not in case.model_dump(mode="json")
