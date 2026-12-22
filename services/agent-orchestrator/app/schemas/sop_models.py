"""SOP artifact Pydantic v2 models: Story → Scenario → TestCase (§4.2, §3 Bước 4).

- binding_status ∈ {UNBOUND, BOUND}, default UNBOUND (§4.1:219, §4.3)
- review_flag ∈ {VERIFIED, ASSUMPTION_NEEDS_REVIEW}, default VERIFIED (§4.3:326)
- test_type / priority: the §3 Step-4 closed lists (design-plan:37)
- steps is required: the §3 minimum field set (AC-14)
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

TestCaseBindingStatus = Literal["UNBOUND", "BOUND"]
TestCaseReviewFlag = Literal["VERIFIED", "ASSUMPTION_NEEDS_REVIEW"]


class AutomationRef(BaseModel):
    framework: str = "playwright-python"
    page_object: str = ""
    test_file: str = ""
    bound_elements: list[Any] = Field(default_factory=list)


class TestStep(BaseModel):
    # Domain name starts with "Test": keep pytest from probing it as a test class.
    __test__ = False

    step_no: int
    action: str
    input_data: Any = ""
    expected_result: str


class TestCase(BaseModel):
    # Domain name starts with "Test": keep pytest from probing it as a test class.
    __test__ = False

    case_id: str
    title: str
    objective: str
    test_type: Literal[
        "functional", "negative", "boundary", "security", "integration", "regression"
    ]
    priority: Literal["Critical", "High", "Medium", "Low"]
    binding_status: TestCaseBindingStatus = "UNBOUND"
    review_flag: TestCaseReviewFlag = "VERIFIED"
    preconditions: list[str] = Field(default_factory=list)
    test_data: dict[str, Any] = Field(default_factory=dict)
    steps: list[TestStep]
    postconditions: list[str] = Field(default_factory=list)
    script_path: str | None = None
    automation_ref: AutomationRef | None = None


class Scenario(BaseModel):
    scenario_id: str
    title: str
    description: str | None = None
    test_cases: list[TestCase] = Field(default_factory=list)


class Story(BaseModel):
    story_id: str
    title: str
    description: str | None = None
    source_doc_id: str | None = None
    scenarios: list[Scenario] = Field(default_factory=list)


class SopArtifact(BaseModel):
    sop_version: str
    project_id: str
    stories: list[Story] = Field(default_factory=list)


class TestSuite(BaseModel):
    # Domain name starts with "Test": keep pytest from probing it as a test class.
    __test__ = False

    id: str
    project_id: str
    name: str
    description: str | None = None
    criteria_json: dict[str, Any] = Field(default_factory=dict)
    created_at: str
    updated_at: str


class SuiteCase(BaseModel):
    suite_id: str
    case_id: str
    order_no: int = 0
