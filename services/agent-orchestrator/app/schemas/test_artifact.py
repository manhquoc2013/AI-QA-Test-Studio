"""Generated test-case artifact schema (M-011 / F-038).

Extends the frozen SOP ``TestCase`` (M-003) with the two fields generation adds:
``requirement_ref`` (what SiteModel item this case proves) and ``assertions``
(what the emitted script asserts). Every case carries a ``case_key`` — the
natural business key that makes a regenerated set byte-identical (AC-15).

Pairing rule (AC-13): a case body and its assertions live or die together. A
case with steps but no assertion is exactly the assert-less case the module
forbids, and an assertion with no step has no reproducible path to reach it. A
case with neither is allowed as a bare requirement stub: the generator never
emits one, and the trace index reports it if one arrives from elsewhere.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.sop_models import TestCase

AssertionKind = Literal[
    "visible",
    "text",
    "url",
    "status",
    "schema",
    "equals",
    "contains",
    "status_code",
    "json_path",
    "count",
    "regex",
]


class Assertion(BaseModel):
    """One assertion the emitted script must carry (D2/D6)."""

    kind: AssertionKind
    target: str
    expected: str

    @field_validator("target")
    @classmethod
    def _target_present(cls, value: str) -> str:
        if not str(value).strip():
            raise ValueError("target must not be empty")
        return str(value)

    @field_validator("expected")
    @classmethod
    def _expected_present(cls, value: str) -> str:
        if not str(value).strip():
            raise ValueError("expected must not be empty")
        return str(value)


class TestCaseArtifact(TestCase):
    """A generated case: the SOP case plus its trace ref and assertions."""

    requirement_ref: str
    assertions: list[Assertion] = Field(default_factory=list)
    case_key: str
    #: M-012 / F-041: the raw data contract (validated by the binding pass). The
    #: raw mapping, not the model, so M-011's persisted projection is unchanged.
    data_contract: dict[str, Any] | None = None

    @field_validator("requirement_ref")
    @classmethod
    def _require_ref(cls, value: str) -> str:
        if not str(value).strip():
            raise ValueError("requirement_ref must not be empty: every case traces to an item")
        return str(value)

    @field_validator("objective")
    @classmethod
    def _require_objective(cls, value: str) -> str:
        if not str(value).strip():
            raise ValueError("objective must not be empty")
        return str(value)

    @field_validator("case_key")
    @classmethod
    def _require_key(cls, value: str) -> str:
        if not str(value).strip():
            raise ValueError("case_key must not be empty")
        return str(value)

    @model_validator(mode="after")
    def _pair_steps_and_assertions(self) -> "TestCaseArtifact":
        if self.assertions and not self.steps:
            raise ValueError("steps must not be empty when assertions are present")
        if self.steps and not self.assertions:
            raise ValueError("assertions must not be empty when steps are present")
        return self


class CaseRejection(BaseModel):
    """One scenario the case generator refused, with its typed reason (F-038)."""

    code: str
    scenario_id: str
    detail: str = ""


class CaseSet(BaseModel):
    """A generated case set: cases, per-flow counts and every refusal."""

    project_id: str = ""
    site_hash: str = ""
    cases: list[TestCaseArtifact] = Field(default_factory=list)
    per_flow_counts: dict[str, int] = Field(default_factory=dict)
    duplicates_dropped: int = 0
    rejected: list[CaseRejection] = Field(default_factory=list)
    #: AC-1: how many cases landed in each data-contract status.
    data_contract_counts: dict[str, int] = Field(default_factory=dict)
    shortfalls: list[str] = Field(default_factory=list)
