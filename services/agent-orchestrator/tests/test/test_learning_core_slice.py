"""Developer slice test for M-035 shared learning seams (F-114 core + shared).

Covers the seams the other F-115/F-116 slices build on: settings key, store
import surface, guidance contract and advisory host hooks. The acceptance
oracles remain ``test_f114_coverage_gap_synthesis.py`` (QA-owned).
"""
from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from app.api.learning_router import CoverageGapBody
from app.learning.coverage_gap import (
    GAP_PRIORITY,
    rebuild_matrix,
    synthesize_coverage_gaps,
)
from app.learning.guidance import apply_guidance, guidance_block
from app.learning.hooks import (
    after_generation_batch,
    guided_heal_prompt,
)
from app.learning.settings import (
    LEARNING_ENABLED_KEY,
    LEARNING_SETTING_KEYS,
    is_learning_enabled,
)
from app.learning.store import (
    LEARNING_SOURCE_KINDS,
    MISUNDERSTANDING_SOURCE_KIND,
    RECURRENT_FAILURE_SOURCE_KIND,
    LearningStore,
)


class _Resolved:
    def __init__(self, value: Any, scope: str) -> None:
        self.value = value
        self.source = {"scope": scope}


class _Settings:
    def __init__(self, value: Any = None) -> None:
        self.value = value

    def resolve(self, *, key: str, scope: str, scope_id: str = "") -> Any:
        if self.value is None:
            return _Resolved(False, "default")
        if scope == "global":
            return _Resolved(self.value, "global")
        return _Resolved(False, "default")


def _factory_bomb() -> Any:
    class _Bomb:
        calls: list[Any] = []

        def runtime_for(self, *args: Any, **kwargs: Any) -> Any:
            raise AssertionError("LLM factory must not be reached")

    return _Bomb()


def test_learning_enabled_setting_key_is_declared_and_shipped() -> None:
    spec = next(k for k in LEARNING_SETTING_KEYS if k.key == LEARNING_ENABLED_KEY)
    assert spec.type == "bool"
    assert spec.default is False
    assert spec.secret is False
    from app.api import server

    assert LEARNING_ENABLED_KEY in {key.key for key in server.SHIPPED_SETTING_KEYS}
    assert server.DEFAULT_SETTING_KEYS == ()


def test_is_learning_enabled_reads_ladder_and_fails_closed() -> None:
    assert is_learning_enabled(None) is False
    assert is_learning_enabled(_Settings()) is False
    assert is_learning_enabled(_Settings(False)) is False
    assert is_learning_enabled(_Settings(True), project_id="p1") is True


def test_store_exposes_learning_source_kinds_and_store_type() -> None:
    assert MISUNDERSTANDING_SOURCE_KIND == "learning.misunderstanding"
    assert RECURRENT_FAILURE_SOURCE_KIND == "learning.recurrent_failure"
    assert set(LEARNING_SOURCE_KINDS) == {
        MISUNDERSTANDING_SOURCE_KIND,
        RECURRENT_FAILURE_SOURCE_KIND,
    }
    assert callable(LearningStore)
    assert callable(rebuild_matrix)


def test_guidance_disabled_and_blank_query_never_touch_db_or_apply() -> None:
    off = _Settings(False)
    assert guidance_block(None, off, project_id="p1", query="any") == ""
    baseline = "System prompt baseline"
    assert apply_guidance(baseline, "") == baseline
    block = "## Learned guidance\n- entry"
    assert apply_guidance(baseline, block) == baseline + "\n\n" + block.strip()


def test_guidance_whitespace_query_returns_empty_without_storage() -> None:
    assert guidance_block(None, _Settings(True), project_id="p1", query="  ") == ""


def test_gap_priority_order_and_invalid_max_targets() -> None:
    assert GAP_PRIORITY == {
        "flow_rule": 0,
        "field_rule": 1,
        "edge": 2,
        "api_op": 3,
    }
    with pytest.raises(ValueError):
        synthesize_coverage_gaps(
            None,
            _Settings(True),
            None,
            _factory_bomb(),
            project_id="p1",
            max_targets=0,
        )


def test_disabled_synthesis_and_hooks_have_zero_side_effects() -> None:
    off = _Settings(False)
    result = synthesize_coverage_gaps(
        None, off, None, _factory_bomb(), project_id="p1"
    )
    assert result["status"] == "disabled"
    assert result["llm_calls"] == 0
    assert result["targets"] == []

    hook_disabled = after_generation_batch(
        None, off, None, _factory_bomb(), project_id="p1"
    )
    assert hook_disabled["status"] == "disabled"

    baseline = "Heal prompt baseline bytes"
    assert (
        guided_heal_prompt(
            baseline, None, off, project_id="p1", query="sig-1"
        )
        == baseline
    )


def test_route_body_defaults_and_forbids_extra_fields() -> None:
    body = CoverageGapBody(project_id="p1")
    assert body.max_targets == 10
    with pytest.raises(ValidationError):
        CoverageGapBody.model_validate({"project_id": "p1", "unknown": True})
    with pytest.raises(ValidationError):
        CoverageGapBody(project_id="p1", max_targets=0)
