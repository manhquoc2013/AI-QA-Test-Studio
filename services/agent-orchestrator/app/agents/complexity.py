"""Deterministic task-complexity scoring and reasoning-effort selection (M-017).

The desktop app never asks the user to pick a thinking level. Every agent step
is scored from cheap, local signals (prompt size, task class, retry count) and
mapped onto the provider's reasoning-effort scale. The decision is pure: same
signals in, same level out — no network, no database, no environment, no clock
(F-061-AC-1/AC-5, BR-061-6).

The four bands and the point table are the policy; ``POLICY_VERSION`` changes
whenever a weight or a threshold does, so a stored decision can be re-read
against the rule that produced it (BR-061-4).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, NamedTuple

#: The provider-facing scale, cheapest first. Mirrors the adapter's LEVELS.
LEVELS: tuple[str, ...] = ("minimal", "low", "medium", "high")
LEVEL_ORDER: dict[str, int] = {level: index for index, level in enumerate(LEVELS)}

#: Task class weights (BR-061-1). A class outside the table contributes 0 —
#: an unknown step name never raises and never inflates the score.
TASK_CLASS_WEIGHT: dict[str, int] = {
    "quick": 0,
    "generation": 8,
    "analysis": 10,
    "healing": 14,
}

#: How much longer a level may make the answer. Capped at 2.0x (OD-4).
MAX_TOKENS_MULTIPLIER: dict[str, float] = {
    "minimal": 1.0,
    "low": 1.25,
    "medium": 1.5,
    "high": 2.0,
}
ABSOLUTE_CEILING_MULTIPLIER = 2.0

#: Base answer budget when the caller passes no ``max_tokens``.
DEFAULT_MAX_TOKENS = 4096

#: Band starts: <15 minimal, <35 low, <60 medium, >=60 high (BR-061-2).
BAND_THRESHOLDS: tuple[int, int, int] = (15, 35, 60)
SCORE_CEILING = 100

#: Per-signal weights and caps (BR-061-3): one runaway signal cannot dominate.
PROMPT_CHARS_PER_POINT = 400
PROMPT_CAP = 30
CONTEXT_POINTS_PER_ITEM = 3
CONTEXT_CAP = 20
TOOLS_POINTS_PER_TOOL = 4
TOOLS_CAP = 20
AMBIGUITY_POINTS_PER_MARKER = 4
AMBIGUITY_CAP = 12
ARTIFACT_OTHER_POINTS = 5
ARTIFACT_DIFF_POINTS = 10
ARTIFACT_CAP = 10
RETRY_POINTS = 15
RETRY_CAP = 30

#: Bumped whenever a weight, a cap or a band changes (BR-061-4).
POLICY_VERSION = "m017.2"

#: Literal substrings that mark an ambiguous prompt (design OD-4; matched
#: case-insensitively, non-overlapping, on the masked text actually sent).
AMBIGUITY_MARKERS: tuple[str, ...] = (
    "???",
    "TODO",
    "TBD",
    "ambiguous",
    "unclear",
)


def count_ambiguity_markers(text: str) -> int:
    """Count non-overlapping literal occurrences of :data:`AMBIGUITY_MARKERS`.

    Matching is case-insensitive and pure: same text in, same count out.
    """
    if not isinstance(text, str) or not text:
        return 0
    lowered = text.lower()
    return sum(lowered.count(marker.lower()) for marker in AMBIGUITY_MARKERS)


def clamp_level(
    level: str,
    effort_min: str | None = None,
    effort_max: str | None = None,
) -> tuple[str, bool]:
    """Clamp ``level`` into the ``[effort_min, effort_max]`` profile bounds.

    Returns ``(chosen_level, changed)`` using the total order over ``LEVELS``;
    an unknown level or absent/unknown bounds leave the level unchanged. When
    both bounds are valid but inverted, no clamp is applied.
    """
    if level not in LEVEL_ORDER:
        return level, False
    low = effort_min if isinstance(effort_min, str) and effort_min in LEVEL_ORDER else None
    high = effort_max if isinstance(effort_max, str) and effort_max in LEVEL_ORDER else None
    if low is None and high is None:
        return level, False
    low = low or LEVELS[0]
    high = high or LEVELS[-1]
    if LEVEL_ORDER[low] > LEVEL_ORDER[high]:
        return level, False
    chosen = level
    if LEVEL_ORDER[chosen] < LEVEL_ORDER[low]:
        chosen = low
    elif LEVEL_ORDER[chosen] > LEVEL_ORDER[high]:
        chosen = high
    return chosen, chosen != level

#: What a provider that declares nothing is assumed to accept: nothing.
SUPPORTED_EFFORTS: frozenset[str] = frozenset(LEVELS)

_DECLARED_ATTRIBUTES: tuple[str, ...] = (
    "supported_efforts",
    "supported_reasoning_efforts",
    "reasoning_efforts",
    "declared_efforts",
)


@dataclass(frozen=True)
class TaskSignals:
    """The seven local signals one step exposes, already counted (no I/O)."""

    prompt_chars: int = 0
    context_items: int = 0
    required_tools: int = 0
    ambiguity_markers: int = 0
    retry_count: int = 0
    task_class: str = ""
    artifact_kind: str = ""


class ReasoningDecision(NamedTuple):
    """One banding plus the effort a client may accept, and the rule version."""

    level: str
    score: int
    effort: str
    max_tokens_multiplier: float
    policy_version: str = POLICY_VERSION


def _clamped(raw: int, cap: int) -> int:
    """A negative signal counts as 0, and one signal never exceeds its cap."""
    if raw <= 0:
        return 0
    return raw if raw < cap else cap


def _prompt_points(signals: TaskSignals) -> int:
    return _clamped(int(signals.prompt_chars) // PROMPT_CHARS_PER_POINT, PROMPT_CAP)


def _context_points(signals: TaskSignals) -> int:
    return _clamped(int(signals.context_items) * CONTEXT_POINTS_PER_ITEM, CONTEXT_CAP)


def _tools_points(signals: TaskSignals) -> int:
    return _clamped(int(signals.required_tools) * TOOLS_POINTS_PER_TOOL, TOOLS_CAP)


def _ambiguity_points(signals: TaskSignals) -> int:
    return _clamped(int(signals.ambiguity_markers) * AMBIGUITY_POINTS_PER_MARKER, AMBIGUITY_CAP)


def _artifact_points(signals: TaskSignals) -> int:
    kind = (signals.artifact_kind or "").strip().lower()
    if not kind:
        return 0
    points = ARTIFACT_DIFF_POINTS if kind == "diff" else ARTIFACT_OTHER_POINTS
    return _clamped(points, ARTIFACT_CAP)


def _task_class_points(signals: TaskSignals) -> int:
    return _clamped(TASK_CLASS_WEIGHT.get((signals.task_class or "").strip(), 0), TASK_CLASS_WEIGHT["healing"])


def _retry_points(signals: TaskSignals) -> int:
    return _clamped(int(signals.retry_count) * RETRY_POINTS, RETRY_CAP)


def factor_breakdown(signals: TaskSignals) -> tuple[tuple[str, int], ...]:
    """Every term, clamped, in a fixed order (F-061-AC-4: the terms sum to score)."""
    return (
        ("prompt", _prompt_points(signals)),
        ("context", _context_points(signals)),
        ("tools", _tools_points(signals)),
        ("ambiguity", _ambiguity_points(signals)),
        ("artifact", _artifact_points(signals)),
        ("task_class", _task_class_points(signals)),
        ("retry", _retry_points(signals)),
    )


def score(signals: TaskSignals) -> int:
    """The total, clamped to ``0..100`` — the same signals always give this number."""
    total = sum(points for _, points in factor_breakdown(signals))
    return max(0, min(total, SCORE_CEILING))


def level_for_score(
    total: int, thresholds: tuple[int, int, int] | None = None
) -> str:
    """Band the total; the boundaries belong to the higher band (BR-061-2)."""
    low, medium, high = thresholds or BAND_THRESHOLDS
    if total < low:
        return "minimal"
    if total < medium:
        return "low"
    if total < high:
        return "medium"
    return "high"


def normalize_efforts(candidate: Any) -> frozenset[str]:
    """Coerce a declared set to known levels only (TM-3: never put an unknown one on the wire)."""
    if candidate is None:
        return frozenset()
    if isinstance(candidate, str):
        # A bare string would otherwise iterate to characters.
        return frozenset([candidate]) & SUPPORTED_EFFORTS
    if isinstance(candidate, bool) or not hasattr(candidate, "__iter__"):
        return frozenset()
    try:
        items = list(candidate)
    except TypeError:
        return frozenset()
    return frozenset(item for item in items if isinstance(item, str)) & SUPPORTED_EFFORTS


def declared_efforts(client: Any) -> frozenset[str]:
    """The effort levels ``client`` declares, or empty when it declares nothing.

    A client that only carries ``supports_reasoning_effort = True`` declares the
    whole scale; a client with no such flag declares nothing, so no field is
    sent (F-063-AC-1).
    """
    if client is None:
        return frozenset()
    for name in _DECLARED_ATTRIBUTES:
        if not hasattr(client, name):
            continue
        # A present-but-empty set is a real declaration ("I accept none"), so it
        # must not fall through to the full scale (D4).
        return normalize_efforts(getattr(client, name))
    if getattr(client, "supports_reasoning_effort", False) is True:
        return SUPPORTED_EFFORTS
    return frozenset()


def remap_effort(level: str, supported: Any = None) -> str:
    """Map a level onto the declared set: nearest at or below, else the lowest.

    With nothing declared the level is used as-is (the caller gates the send).
    """
    declared = normalize_efforts(supported) or SUPPORTED_EFFORTS
    if level in declared:
        return level
    floor = LEVEL_ORDER.get(level, 0)
    below = [effort for effort in declared if LEVEL_ORDER[effort] <= floor]
    if below:
        return max(below, key=LEVEL_ORDER.__getitem__)
    return min(declared, key=LEVEL_ORDER.__getitem__)


def ceiling_for(
    max_tokens: int | None,
    level: str,
    *,
    explicit: bool | None = None,
) -> int:
    """The answer ceiling for one attempt.

    An explicit ``max_tokens`` is the binding quantity (M-016 OD-4): the level
    multiplier applies only when the caller passed nothing, and never exceeds
    ``ABSOLUTE_CEILING_MULTIPLIER``.
    """
    is_explicit = (max_tokens is not None) if explicit is None else explicit
    base = int(max_tokens) if max_tokens else DEFAULT_MAX_TOKENS
    if base <= 0:
        base = DEFAULT_MAX_TOKENS
    if is_explicit:
        return base
    multiplier = min(MAX_TOKENS_MULTIPLIER.get(level, 1.0), ABSOLUTE_CEILING_MULTIPLIER)
    return int(base * multiplier)


def factor_rows(signals: TaskSignals) -> list[dict[str, Any]]:
    """``factors[]`` for the preview: each term, its points and whether it capped."""
    rows: list[dict[str, Any]] = []
    for (name, points), cap in zip(factor_breakdown(signals), _FACTOR_CAPS):
        rows.append({"signal": name, "points": points, "capped": points == cap})
    return rows


#: One cap per term, in the same order :func:`factor_breakdown` emits them.
_FACTOR_CAPS: tuple[int, ...] = (
    PROMPT_CAP,
    CONTEXT_CAP,
    TOOLS_CAP,
    AMBIGUITY_CAP,
    ARTIFACT_CAP,
    TASK_CLASS_WEIGHT["healing"],
    RETRY_CAP,
)


def decide_effort(
    *,
    system: str = "",
    user: str = "",
    task_class: str = "",
    retry_count: int = 0,
    supported: Any = None,
    task_signals: TaskSignals | None = None,
    band_thresholds: tuple[int, int, int] | None = None,
) -> ReasoningDecision:
    """Band one step and pick the effort the client may accept.

    Scoring is prompt-only: the retry count is still an argument (callers pass
    it), but re-scoring the same retry is a no-op and the escalation lives in
    the band table, not in this function. ``band_thresholds`` carries the
    opt-in calibrated thresholds (F-101 AC-13); omitted, frozen m017 bands apply.
    """
    signals = task_signals or TaskSignals(
        prompt_chars=len(system or "") + len(user or ""),
        task_class=task_class,
        retry_count=retry_count,
    )
    total = score(signals)
    level = level_for_score(total, thresholds=band_thresholds)
    return ReasoningDecision(
        level=level,
        score=total,
        effort=remap_effort(level, supported),
        max_tokens_multiplier=MAX_TOKENS_MULTIPLIER[level],
    )


__all__ = [
    "ABSOLUTE_CEILING_MULTIPLIER",
    "AMBIGUITY_MARKERS",
    "BAND_THRESHOLDS",
    "DEFAULT_MAX_TOKENS",
    "LEVELS",
    "LEVEL_ORDER",
    "MAX_TOKENS_MULTIPLIER",
    "POLICY_VERSION",
    "ReasoningDecision",
    "SUPPORTED_EFFORTS",
    "TASK_CLASS_WEIGHT",
    "TaskSignals",
    "ceiling_for",
    "clamp_level",
    "count_ambiguity_markers",
    "declared_efforts",
    "decide_effort",
    "factor_breakdown",
    "factor_rows",
    "level_for_score",
    "normalize_efforts",
    "remap_effort",
    "score",
]
