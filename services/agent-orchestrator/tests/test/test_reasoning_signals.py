"""Wave-1 acceptance oracle for M-017/F-061 — deterministic complexity signals.

Every test names the criterion it grades (F-061-AC-1..AC-6). No test carries a
skip or xfail marker: the behaviour is implemented and graded for real. The
criterion -> test map lives in
``docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w1.md``.

The frozen seed oracle ``tests/test/test_reasoning_complexity.py`` is not edited;
this file asserts around it — same public functions, wider boundaries.
"""
from __future__ import annotations

import socket
import sqlite3
import time
from typing import Any

import pytest
from pydantic import BaseModel

from app.agents import complexity
from app.agents.complexity import (
    LEVELS,
    MAX_TOKENS_MULTIPLIER,
    TaskSignals,
    decide_effort,
    level_for_score,
    score,
)
from app.agents.runtime import AgentRuntime


class _Out(BaseModel):
    answer: str


class _Recorder:
    """Minimal LLM client seam: records every payload, replays fixed replies."""

    def __init__(self, replies: list[str]) -> None:
        self.calls: list[dict[str, Any]] = []
        self._replies = replies

    def complete(self, **kwargs: Any) -> str:
        self.calls.append(dict(kwargs))
        return self._replies.pop(0)


# --------------------------------------------------------------------------- AC-1


def test_f061_ac1_same_signals_same_decision_1000_times() -> None:
    """F-061-AC-1: 1.000 runs of the same input return one identical decision."""
    kwargs = {
        "system": "You are the test architect.",
        "user": "Design a login flow for the demo shop.",
        "task_class": "analysis",
        "retry_count": 1,
    }
    first = decide_effort(**kwargs)
    seen = {(d.level, d.score, d.effort) for d in (decide_effort(**kwargs) for _ in range(1000))}
    assert seen == {(first.level, first.score, first.effort)}, f"non-deterministic: {sorted(seen)}"
    assert first.level in LEVELS
    assert first.effort in LEVELS


def test_f061_ac1_decisions_add_no_client_calls() -> None:
    """F-061-AC-1: a step with 3 attempts makes exactly 3 client calls."""
    llm = _Recorder(replies=["not json", "not json", '{"answer": "ok"}'])
    runtime = AgentRuntime(llm, max_retries=2)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    assert len(llm.calls) == 3, "one client call per attempt, no extra call for scoring"
    assert len(runtime.reasoning_decisions) == 3


def test_f061_ac1_decision_carries_policy_version() -> None:
    """F-061-AC-1: the frozen 4-tuple includes a non-empty ``policy_version``."""
    version = getattr(decide_effort(system="s", user="u"), "policy_version", None)
    assert isinstance(version, str) and version, "every ReasoningDecision carries policy_version"


# --------------------------------------------------------------------------- AC-2

#: BR-061-1 term by term; each row isolates ONE signal (all others zero) so the
#: expected number is exactly that term's clamped contribution.
_CONTRIBUTION_TABLE: list[tuple[str, dict[str, Any], int]] = [
    ("prompt 0", {"prompt_chars": 0}, 0),
    ("prompt 400", {"prompt_chars": 400}, 1),
    ("prompt 12000", {"prompt_chars": 12000}, 30),
    ("prompt 20000 over cap", {"prompt_chars": 20000}, 30),
    ("context 0", {"context_items": 0}, 0),
    ("context 7 hits cap", {"context_items": 7}, 20),
    ("context 20 over cap", {"context_items": 20}, 20),
    ("tool 0", {"required_tools": 0}, 0),
    ("tool 5 hits cap", {"required_tools": 5}, 20),
    ("tool 9 over cap", {"required_tools": 9}, 20),
    ("ambiguity 0", {"ambiguity_markers": 0}, 0),
    ("ambiguity 3 hits cap", {"ambiguity_markers": 3}, 12),
    ("ambiguity 6 over cap", {"ambiguity_markers": 6}, 12),
    ("artifact empty", {"artifact_kind": ""}, 0),
    ("artifact diff", {"artifact_kind": "diff"}, 10),
    ("artifact other", {"artifact_kind": "screenshot"}, 5),
    ("class quick", {"task_class": "quick"}, 0),
    ("class generation", {"task_class": "generation"}, 8),
    ("class analysis", {"task_class": "analysis"}, 10),
    ("class healing", {"task_class": "healing"}, 14),
    ("class unknown", {"task_class": "review"}, 0),
    ("retry 0", {"retry_count": 0}, 0),
    ("retry 1", {"retry_count": 1}, 15),
    ("retry 2 hits cap", {"retry_count": 2}, 30),
    ("retry 7 over cap", {"retry_count": 7}, 30),
]


def test_f061_ac2_single_signal_contribution() -> None:
    """F-061-AC-2: every term is exactly ``min(clamp(weight), cap)`` from BR-061-1."""
    for label, signal, points in _CONTRIBUTION_TABLE:
        assert score(TaskSignals(**signal)) == points, label


# --------------------------------------------------------------------------- AC-3


def test_f061_ac3_band_boundaries() -> None:
    """F-061-AC-3: 14/15/34/35/59/60 are the exact band edges."""
    edges = [
        (0, "minimal"),
        (14, "minimal"),
        (15, "low"),
        (34, "low"),
        (35, "medium"),
        (59, "medium"),
        (60, "high"),
        (100, "high"),
    ]
    for total, expected in edges:
        assert level_for_score(total) == expected, total


def test_f061_ac3_score_stays_in_range_over_signal_grid() -> None:
    """F-061-AC-3: every combination scores 0..100 and lands on one of four levels."""
    prompts = (0, 12000)
    contexts = (0, 20)
    tools = (0, 20)
    ambiguities = (0, 12)
    artifacts = ("", "diff", "screenshot")
    classes = ("quick", "generation", "analysis", "healing", "review")
    retries = (0, 2)
    checked = 0
    for prompt in prompts:
        for context in contexts:
            for tool in tools:
                for ambiguity in ambiguities:
                    for artifact in artifacts:
                        for task_class in classes:
                            for retry in retries:
                                total = score(
                                    TaskSignals(
                                        prompt_chars=prompt,
                                        context_items=context,
                                        required_tools=tool,
                                        ambiguity_markers=ambiguity,
                                        artifact_kind=artifact,
                                        task_class=task_class,
                                        retry_count=retry,
                                    )
                                )
                                assert 0 <= total <= 100, total
                                assert level_for_score(total) in LEVELS
                                checked += 1
    assert checked == 2 * 2 * 2 * 2 * 3 * 5 * 2


# --------------------------------------------------------------------------- AC-4


def test_f061_ac4_degenerate_input_never_raises() -> None:
    """F-061-AC-4: negatives contribute 0, unknown class 0, other artifact 5."""
    degenerate = TaskSignals(
        prompt_chars=0,
        context_items=-5,
        required_tools=-1,
        ambiguity_markers=-3,
        retry_count=-2,
        task_class="review",  # not one of the four
        artifact_kind="video",  # non-empty and not "diff"
    )
    total = score(degenerate)
    assert total == 5, f"only the artifact term may fire, got {total}"
    assert 0 <= total <= 100
    assert level_for_score(total) == "minimal"
    assert score(TaskSignals()) == 0


# --------------------------------------------------------------------------- AC-5


def test_f061_ac5_pure_no_network_no_database(monkeypatch: pytest.MonkeyPatch) -> None:
    """F-061-AC-5: no socket and no sqlite3 handle is opened while deciding."""

    def _boom(*args: Any, **kwargs: Any) -> Any:
        pytest.fail("decide_effort must not touch the network or a database", pytrace=False)

    monkeypatch.setattr(socket, "socket", _boom)
    monkeypatch.setattr(sqlite3, "connect", _boom)
    decisions = [decide_effort(system="s", user="u", task_class="analysis") for _ in range(100)]
    assert len(decisions) == 100


def test_f061_ac5_source_has_no_io_imports() -> None:
    """F-061-AC-5: the module imports no clock/random/env/db seam either."""
    source = complexity.__file__
    assert source is not None
    text = open(source, "r", encoding="utf-8").read()
    imports = [line.strip() for line in text.splitlines() if line.strip().startswith(("import ", "from "))]
    banned = ("sqlite3", "socket", "random", "time", "os", "pathlib", "requests", "httpx")
    offenders = [line for line in imports if line.split()[1].split(".")[0] in banned]
    assert offenders == [], f"purity ban violated by {offenders}"


def test_f061_ac5_latency_budget() -> None:
    """F-061-AC-5: 10.000 decisions under 1 s on CI, p50 under 0.5 ms."""
    signals = TaskSignals(
        prompt_chars=4000,
        context_items=3,
        required_tools=1,
        ambiguity_markers=1,
        artifact_kind="diff",
        task_class="analysis",
        retry_count=1,
    )
    samples: list[float] = []
    started = time.perf_counter()
    for _ in range(10_000):
        tick = time.perf_counter()
        score(signals)
        samples.append(time.perf_counter() - tick)
    elapsed = time.perf_counter() - started
    samples.sort()
    p50 = samples[len(samples) // 2]
    assert elapsed < 1.0, f"10.000 decisions took {elapsed:.3f}s"
    assert p50 < 0.0005, f"p50 {p50 * 1e6:.1f}us exceeds 0.5 ms"


# --------------------------------------------------------------------------- AC-6

#: Frozen golden vectors: (label, signals, score, level, effort multiplier).
#: Any weight or threshold edit without bumping ``policy_version`` turns this red.
_GOLDEN: list[tuple[str, TaskSignals, int, str, float]] = [
    ("empty", TaskSignals(), 0, "minimal", 1.0),
    ("small prompt", TaskSignals(prompt_chars=2000, task_class="quick"), 5, "minimal", 1.0),
    (
        "mixed medium",
        TaskSignals(
            prompt_chars=4000,
            context_items=3,
            required_tools=1,
            ambiguity_markers=1,
            task_class="generation",
        ),
        35,
        "medium",
        1.5,
    ),
    (
        "analysis with diff",
        TaskSignals(
            prompt_chars=8000,
            context_items=10,
            required_tools=3,
            ambiguity_markers=2,
            artifact_kind="diff",
            task_class="analysis",
            retry_count=1,
        ),
        95,
        "high",
        2.0,
    ),
    (
        "clamped at 100",
        TaskSignals(
            prompt_chars=12000,
            context_items=20,
            required_tools=9,
            ambiguity_markers=6,
            artifact_kind="screenshot",
            task_class="healing",
            retry_count=7,
        ),
        100,
        "high",
        2.0,
    ),
    ("healing retry medium", TaskSignals(prompt_chars=13200, task_class="healing", retry_count=1), 59, "medium", 1.5),
]


def test_f061_ac6_golden_vector_is_frozen() -> None:
    """F-061-AC-6: the golden table pins BR-061-1/BR-061-2 point for point."""
    for label, signals, expected_score, expected_level, mult in _GOLDEN:
        assert score(signals) == expected_score, label
        assert level_for_score(expected_score) == expected_level, label
        assert MAX_TOKENS_MULTIPLIER[expected_level] == mult, label


def test_f061_ac6_golden_vectors_through_decide_effort() -> None:
    """F-061-AC-6: the same frozen values come out of the public entry point."""
    decision = decide_effort(system="x" * 4000, user="", task_class="generation")
    assert (decision.score, decision.level, decision.effort) == (18, "low", "low")
