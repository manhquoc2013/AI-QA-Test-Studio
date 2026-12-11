"""Selection vocabulary: what one step asked for, got, and why not (M-019 D-6).

These are plain frozen records so a trace can be serialised, compared byte for
byte and replayed. The *decision* lives in ``app.extensions.skills.registry`` —
this module only names its input and its output.
"""
from __future__ import annotations

import weakref
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

#: Closed selection reasons (F-069). Order is the gate order D-5 fixes.
WHEN_NOT_MATCHED = "when_not_matched"
MCP_NOT_HEALTHY = "mcp_not_healthy"
BUDGET_EXCEEDED = "budget_exceeded"
UNKNOWN_SKILL = "unknown_skill"
SELECTION_REASONS = (WHEN_NOT_MATCHED, MCP_NOT_HEALTHY, BUDGET_EXCEEDED, UNKNOWN_SKILL)


@dataclass(frozen=True)
class RunContext:
    """What the step knows about itself when it asks for skills."""

    intent: str = ""
    step: str = ""
    tags: tuple[str, ...] = ()

    def values(self, name: str) -> tuple[str, ...]:
        value = getattr(self, name, ()) or ()
        if isinstance(value, str):
            return (value,) if value else ()
        return tuple(str(item) for item in value)


@dataclass(frozen=True)
class SelectedSkill:
    skill_id: str
    charge: int = 0
    token_budget: int = 0
    manifest: Any = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class SelectionRejection:
    skill_id: str
    reason_code: str
    detail: str = ""


@dataclass(frozen=True)
class SelectionOutcome:
    selected: tuple[SelectedSkill, ...] = ()
    rejected: tuple[SelectionRejection, ...] = ()
    charge: int = 0
    budget: int = 0
    remaining_budget: int = 0
    prompt: str = ""

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(item.skill_id for item in self.selected)

    @property
    def ok(self) -> bool:
        return not self.rejected


@dataclass(frozen=True)
class SelectionTrace:
    """One row per step: what was selected, what was refused and why."""

    step_key: str = ""
    run_id: Optional[str] = None
    selected: tuple[SelectedSkill, ...] = ()
    rejected: tuple[SelectionRejection, ...] = ()
    tokens_charged: int = 0
    budget: Optional[int] = None
    remaining_budget: Optional[int] = None


#: The oracle and the design both name the per-step row ``StepSelectionTrace``.
StepSelectionTrace = SelectionTrace


class SelectionTrail:
    """A bounded step log with **one store per app** (D-6: 500 rows, newest kept).

    A single instance can outlive one app, so the rows are not kept on the
    instance: ``open_store(app)`` gives an app its own list and ``for_app`` reads
    it back, which means app B never sees (or clears) app A's rows. The
    store is released with its app. The unscoped ``traces``/``append`` address the
    most recently opened store — only the fallback for a caller that named no app.
    """

    def __init__(self, max_entries: int = 500, run_id: Optional[str] = None) -> None:
        self.max_entries = int(max_entries)
        self.run_id = run_id
        # Keyed by the app object, not ``id(app)``: the entry goes when its app does,
        # so a long-lived process never accumulates a closed app's rows.
        self._stores: weakref.WeakKeyDictionary[Any, list[SelectionTrace]] = (
            weakref.WeakKeyDictionary()
        )
        self._default: list[SelectionTrace] = []
        self._current: list[SelectionTrace] = self._default

    def open_store(self, app: Any = None) -> list[SelectionTrace]:
        """Start this app's own empty store and make it the unscoped one."""
        store: list[SelectionTrace] = []
        self._current = store
        if app is not None:
            self._stores[app] = store
        return store

    def for_app(self, app: Any) -> list[SelectionTrace]:
        """This app's own store, created on first use — never another app's rows."""
        return self._stores.setdefault(app, [])

    def release(self, app: Any) -> None:
        """Drop a closed app's store, so a reused id can never read its rows."""
        store = self._stores.pop(app, None)
        if store is not None and self._current is store:
            self._current = self._default

    @property
    def traces(self) -> list[SelectionTrace]:
        return self._current

    def append(self, trace: SelectionTrace, store: Optional[list[SelectionTrace]] = None) -> SelectionTrace:
        rows = self._current if store is None else store
        rows.append(trace)
        overflow = len(rows) - self.max_entries
        if overflow > 0:
            del rows[:overflow]
        return trace

    def last(self) -> Optional[SelectionTrace]:
        return self._current[-1] if self._current else None

    def to_state(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "steps": [
                {
                    "step_key": trace.step_key,
                    "selected": [item.skill_id for item in trace.selected],
                    "rejected": {
                        item.skill_id: item.reason_code for item in trace.rejected
                    },
                    "tokens_charged": trace.tokens_charged,
                    "budget": trace.budget,
                }
                for trace in self._current
            ],
        }

    def __len__(self) -> int:
        return len(self._current)


def trace_for(
    outcome: SelectionOutcome,
    *,
    step_key: str,
    run_id: Optional[str] = None,
    charge: int = 0,
) -> SelectionTrace:
    """Project one outcome onto its step row, charging only what was selected."""
    selected = outcome.selected
    return SelectionTrace(
        step_key=step_key,
        run_id=run_id,
        selected=selected,
        rejected=outcome.rejected,
        tokens_charged=charge if selected else 0,
        budget=outcome.budget,
        remaining_budget=outcome.remaining_budget,
    )


def join_prompts(manifests: Iterable[Any]) -> str:
    parts: list[str] = []
    for manifest in manifests:
        body = getattr(manifest, "prompt", None) or getattr(manifest, "instructions", None)
        if body:
            parts.append(str(body))
    return "\n\n".join(parts)


#: The stable handle the runtime writes and ``GET /skills/selection`` reads;
#: ``create_app`` opens a fresh store on it for its own app, so the name stays the
#: same while the rows are per app.
PROCESS_TRAIL = SelectionTrail(max_entries=500)


def current_trail() -> SelectionTrail:
    return PROCESS_TRAIL


def open_app_trail(app: Any = None) -> SelectionTrail:
    """Give one app its own store on the shared handle and hand the handle back."""
    PROCESS_TRAIL.open_store(app)
    return PROCESS_TRAIL


__all__ = [
    "BUDGET_EXCEEDED",
    "SelectionTrail",
    "PROCESS_TRAIL",
    "current_trail",
    "open_app_trail",
    "MCP_NOT_HEALTHY",
    "RunContext",
    "SELECTION_REASONS",
    "SelectedSkill",
    "SelectionOutcome",
    "SelectionRejection",
    "SelectionTrace",
    "SelectionTrail",
    "StepSelectionTrace",
    "UNKNOWN_SKILL",
    "WHEN_NOT_MATCHED",
    "join_prompts",
    "trace_for",
]
