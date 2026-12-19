"""Selection vocabulary: what one step asked for, got, and why not (M-019 D-6).

These are plain frozen records so a trace can be serialised, compared byte for
byte and replayed. The *decision* lives in ``app.extensions.skills.registry`` —
this module only names its input and its output.
"""
from __future__ import annotations

import weakref
from dataclasses import dataclass, field
from math import ceil
from typing import Any, Iterable, Mapping, Optional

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


# -- F-091: skill catalog metadata (progressive disclosure, tier 1) ----------
#: OD-1: the same deterministic 4-chars-per-token estimate as the runtime's
#: ``estimate_tokens``, so the catalog budget and the step charge agree.
TOKENS_PER_CHAR = 4
#: BR-1 / AC-1: a catalog entry may cost at most 30 tokens (120 chars).
CATALOG_TOKEN_BUDGET = 30
CATALOG_LINE_CHARS = CATALOG_TOKEN_BUDGET * TOKENS_PER_CHAR
#: OD-2: every metadata field a catalog entry may expose; never a body.
CATALOG_FIELDS = ("id", "name", "description", "version", "token_budget", "when", "requires")


def estimate_catalog_tokens(text: str) -> int:
    """Deterministic token estimate (OD-1): ``ceil(chars / 4)``, 0 for empty."""
    return ceil(len(text) / TOKENS_PER_CHAR) if text else 0


def _clean(value: Any) -> str:
    """One bounded single-line value; ``|`` is the field delimiter, so fold it."""
    text = " ".join(("" if value is None else str(value)).split())
    return text.replace("|", "/")


def _when_parts(when: Any) -> tuple[tuple[str, tuple[str, ...]], ...]:
    if when is None:
        return ()
    parts: list[tuple[str, tuple[str, ...]]] = []
    for name in ("intent", "step", "tags"):
        raw = when.get(name) if isinstance(when, Mapping) else getattr(when, name, None)
        if not raw:
            continue
        values = (raw,) if isinstance(raw, str) else tuple(raw)
        cleaned = tuple(sorted({_clean(v) for v in values if str(v).strip()}))
        if cleaned:
            parts.append((name, cleaned))
    return tuple(parts)


def _requires_servers(requires: Any) -> tuple[str, ...]:
    if not isinstance(requires, Mapping):
        return ()
    servers = requires.get("mcp") or ()
    if isinstance(servers, str):
        servers = (servers,)
    return tuple(sorted({_clean(s) for s in servers if str(s).strip()}))


@dataclass(frozen=True)
class CatalogEntry:
    """F-091 catalog metadata: what a skill publishes before its body is loaded.

    Never carries ``prompt``/``instructions`` (AC-1): the body is only returned
    by the registry for the skills a step actually selected (AC-2).
    """

    id: str
    name: str
    description: str = ""
    version: str = "0.0.0"
    token_budget: int = 0
    when: tuple[tuple[str, tuple[str, ...]], ...] = ()
    requires: tuple[str, ...] = ()

    @classmethod
    def from_manifest(cls, manifest: Any) -> "CatalogEntry":
        return cls(
            id=str(getattr(manifest, "id", "")),
            name=_clean(getattr(manifest, "name", "")),
            description=_clean(getattr(manifest, "description", "") or ""),
            version=_clean(getattr(manifest, "version", "") or "0.0.0"),
            token_budget=int(getattr(manifest, "token_budget", 0) or 0),
            when=_when_parts(getattr(manifest, "when", None)),
            requires=_requires_servers(getattr(manifest, "requires", None)),
        )

    def to_dict(self) -> dict[str, Any]:
        """The JSON metadata shape of ``GET /skills/catalog`` (AC-5)."""
        payload: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "token_budget": self.token_budget,
        }
        if self.when:
            payload["when"] = {key: list(values) for key, values in self.when}
        if self.requires:
            payload["requires"] = {"mcp": list(self.requires)}
        return payload

    @property
    def line(self) -> str:
        """Fixed-order, deterministic line within the 30-token budget (BR-1).

        Essential fields come first so truncation only ever shortens the
        free-text description; the hard ceiling keeps *every* entry <= 120 chars.
        """
        head = f"{_clean(self.id)}|{self.name}|v{self.version}|b{self.token_budget}"
        if self.requires:
            head += "|mcp=" + ",".join(self.requires)
        if self.when:
            head += "|when=" + ";".join(
                f"{key}={','.join(values)}" for key, values in self.when
            )
        if len(head) >= CATALOG_LINE_CHARS:
            return head[:CATALOG_LINE_CHARS]
        room = CATALOG_LINE_CHARS - len(head) - 1
        description = self.description[:room] if room > 0 else ""
        return f"{head}|{description}" if description else head


def catalog_entries(manifests: Iterable[Any]) -> tuple[CatalogEntry, ...]:
    """Sorted metadata entries for an iterable of manifests or entries."""
    entries = [
        item if isinstance(item, CatalogEntry) else CatalogEntry.from_manifest(item)
        for item in manifests
    ]
    return tuple(sorted(entries, key=lambda entry: entry.id))


def serialize_catalog(manifests: Iterable[Any]) -> str:
    """The fixed catalog text: one deterministic line per skill, no body."""
    return "\n".join(entry.line for entry in catalog_entries(manifests))


def catalog_metadata(manifests: Iterable[Any]) -> list[dict[str, Any]]:
    """Metadata dicts only — the wire shape of ``GET /skills/catalog``."""
    return [entry.to_dict() for entry in catalog_entries(manifests)]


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
    "CATALOG_FIELDS",
    "CATALOG_LINE_CHARS",
    "CATALOG_TOKEN_BUDGET",
    "CatalogEntry",
    "catalog_entries",
    "catalog_metadata",
    "estimate_catalog_tokens",
    "serialize_catalog",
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
