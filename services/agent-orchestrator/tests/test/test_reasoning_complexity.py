"""Tests for deterministic reasoning-effort selection (M-017/F-061..F-063)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from app.agents.complexity import (
    MAX_TOKENS_MULTIPLIER,
    decide_effort,
    level_for_score,
    score,
    TaskSignals,
)
from app.agents.runtime import AgentRuntime
from app.llm.adapter import ScriptedLLM


class Out(BaseModel):
    ok: bool


class EffortRecorder:
    """A client that advertises reasoning-effort support and records the call."""

    supports_reasoning_effort = True

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def complete(self, **kwargs: Any) -> str:
        self.calls.append(kwargs)
        return '{"ok": true}'


def test_decision_is_deterministic() -> None:
    first = decide_effort(system="s", user="u" * 5000, task_class="analysis")
    second = decide_effort(system="s", user="u" * 5000, task_class="analysis")
    assert first == second
    assert first.level in MAX_TOKENS_MULTIPLIER


def test_larger_prompt_never_lowers_the_level() -> None:
    small = decide_effort(system="", user="u" * 200, task_class="analysis")
    large = decide_effort(system="", user="u" * 20000, task_class="analysis")
    order = ["minimal", "low", "medium", "high"]
    assert order.index(large.level) >= order.index(small.level)
    assert large.score >= small.score


def test_retry_escalates_and_caps() -> None:
    fresh = decide_effort(system="", user="", task_class="quick")
    retried = decide_effort(
        system="", user="", task_class="quick", retry_count=2
    )
    capped = decide_effort(
        system="", user="", task_class="quick", retry_count=99
    )
    assert retried.score > fresh.score
    assert capped.score == 30  # retry term is capped


def test_unsupported_minimal_falls_back_to_low() -> None:
    decision = decide_effort(
        system="", user="u", supported=frozenset({"low", "medium", "high"})
    )
    assert decision.level == "minimal"
    assert decision.effort == "low"


def test_score_is_clamped() -> None:
    huge = TaskSignals(
        prompt_chars=10_000_000,
        context_items=999,
        required_tools=999,
        ambiguity_markers=999,
        task_class="healing",
        retry_count=999,
    )
    assert 0 <= score(huge) <= 100
    assert level_for_score(100) == "high"


def test_runtime_passes_effort_without_user_input() -> None:
    recorder = EffortRecorder()
    runtime = AgentRuntime(recorder)
    runtime.run_step("healing.repair", system="sys", user="u" * 4000, schema=Out)
    assert recorder.calls, "the model was called"
    assert recorder.calls[0]["reasoning_effort"] in MAX_TOKENS_MULTIPLIER
    assert runtime.reasoning_decisions[0][0] == "healing.repair"


def test_scripted_client_keeps_its_call_shape() -> None:
    llm = ScriptedLLM(['{"ok": true}'])
    AgentRuntime(llm).run_step("quick.answer", system="s", user="u", schema=Out)
    assert "reasoning_effort" not in llm.calls[0]
    assert set(llm.calls[0]) == {"system", "user", "model", "max_tokens"}
