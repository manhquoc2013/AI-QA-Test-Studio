"""Selection vocabulary: what one step asked for, got, and why not (M-019 D-6).

These are plain frozen records so a trace can be serialised, compared byte for
byte and replayed. The *decision* lives in ``app.extensions.skills.registry`` —
this module only names its input and its output.
"""
from __future__ import annotations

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


@dataclass
class SelectionTrail:
    """Append-only per-run list of step traces (the ``/skills/selection`` feed)."""

    run_id: Optional[str] = None
    traces: list[SelectionTrace] = field(default_factory=list)

    def append(self, trace: SelectionTrace) -> SelectionTrace:
        self.traces.append(trace)
        return trace

    def last(self) -> Optional[SelectionTrace]:
        return self.traces[-1] if self.traces else None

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
                for trace in self.traces
            ],
        }

    def __len__(self) -> int:
        return len(self.traces)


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


#: The process-wide trail the API reads (``app.state.skill_trail``). The runtime
#: still keeps its own ``selection_traces``; this one is what survives the step so
#: ``GET /skills/selection`` can explain the last run (D-6).
PROCESS_TRAIL = SelectionTrail()


__all__ = [
    "BUDGET_EXCEEDED",
    "PROCESS_TRAIL",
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
