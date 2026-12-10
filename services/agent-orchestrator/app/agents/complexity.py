"""Deterministic task-complexity scoring and reasoning-effort selection (M-017).

The desktop app never asks the user to pick a thinking level. Every agent step
is scored from cheap, local signals (prompt size, task class, retry count) and
mapped onto the provider's reasoning-effort scale. The decision is pure and
deterministic: the same step always gets the same level, so tests can assert it
and users can be told why a step ran deep.
"""
from __future__ import annotations

from dataclasses import dataclass

LEVELS: tuple[str, ...] = ("minimal", "low", "medium", "high")

#: Task-class weight: a healing step is riskier than a quick chat reply.
TASK_CLASS_WEIGHT: dict[str, int] = {
    "quick": 0,
    "generation": 8,
    "analysis": 10,
    "healing": 14,
}

#: Token headroom per level. The runtime keeps the caller's max_tokens for the
#: budget charge; these multipliers size the ceiling M-017 will apply.
MAX_TOKENS_MULTIPLIER: dict[str, float] = {
    "minimal": 1.0,
    "low": 1.25,
    "medium": 1.5,
    "high": 2.0,
}

SUPPORTED_EFFORTS = frozenset(LEVELS)

PROMPT_CHARS_PER_POINT = 400
PROMPT_CHARS_CAP = 30
RETRY_POINTS = 15
RETRY_CAP = 30


@dataclass(frozen=True)
class TaskSignals:
    prompt_chars: int = 0
    context_items: int = 0
    required_tools: int = 0
    artifact_kind: str = ""
    ambiguity_markers: int = 0
    task_class: str = ""
    retry_count: int = 0


@dataclass(frozen=True)
class ReasoningDecision:
    level: str
    score: int
    effort: str
    max_tokens_multiplier: float


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def score(signals: TaskSignals) -> int:
    """0..100 complexity score; every term is capped so one signal cannot dominate."""
    raw = (
        min(signals.prompt_chars // PROMPT_CHARS_PER_POINT, PROMPT_CHARS_CAP)
        + min(max(signals.context_items, 0) * 3, 20)
        + min(max(signals.required_tools, 0) * 4, 20)
        + min(max(signals.ambiguity_markers, 0) * 4, 12)
        + (10 if signals.artifact_kind == "diff" else 5 if signals.artifact_kind else 0)
        + TASK_CLASS_WEIGHT.get(signals.task_class, 0)
        + min(max(signals.retry_count, 0) * RETRY_POINTS, RETRY_CAP)
    )
    return _clamp(raw, 0, 100)


def level_for_score(total: int) -> str:
    if total < 15:
        return "minimal"
    if total < 35:
        return "low"
    if total < 60:
        return "medium"
    return "high"


def decide_effort(
    *,
    system: str,
    user: str,
    task_class: str = "",
    retry_count: int = 0,
    supported: frozenset[str] = SUPPORTED_EFFORTS,
) -> ReasoningDecision:
    """Choose the effort level for one step; no model call, no randomness."""
    signals = TaskSignals(
        prompt_chars=len(system) + len(user),
        task_class=task_class,
        retry_count=retry_count,
    )
    total = score(signals)
    level = level_for_score(total)
    effort = level
    if supported and level not in supported:
        effort = "low" if level == "minimal" else "medium"
    return ReasoningDecision(
        level=level,
        score=total,
        effort=effort,
        max_tokens_multiplier=MAX_TOKENS_MULTIPLIER[level],
    )
