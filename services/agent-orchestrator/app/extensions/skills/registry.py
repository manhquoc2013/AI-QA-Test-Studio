"""Skill registry: resolve skill ids, then gate each step before the LLM call (C7/D7).

The registry is deliberately *pure*: it never imports ``AgentRuntime``, never
calls the model and never touches a socket. A caller hands it the resolved
manifests (``LoadReport.resolved``), the observed MCP states and the charge the
runtime is about to spend, and gets back either the prepared skills or a
``SkillUnavailable`` naming why the step may not run.

Gate order is frozen by T-12/ADR-013 and is the whole point of this module:

1. ``requires.mcp`` — every required server must be ``healthy``;
2. budget — ``charge`` may not exceed the remaining budget nor any selected
   skill's own ``token_budget`` (``>``, so an exact-budget step still runs);
3. only then does the caller reach ``runtime.complete(...)``.

Checking the budget first would report a token problem for a step that could
never have run at all, hiding the real cause from the operator.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional

# F-069 re-exports the selection vocabulary here: the acceptance oracle and the
# runtime both reach ``RunContext`` through this module (one name, one import path).
from app.skills.selection import (  # noqa: F401  (re-exported)
    CATALOG_TOKEN_BUDGET,
    WHEN_NOT_MATCHED,
    CatalogEntry,
    RunContext,
    SelectedSkill,
    SelectionOutcome,
    SelectionRejection,
    SelectionTrace,
    StepSelectionTrace,
    catalog_entries,
    catalog_metadata,
    serialize_catalog,
)

#: The only MCP state that satisfies a ``requires.mcp`` declaration; everything
#: else (``starting``, ``restarting``, ``failed``, ``stopped``, absent) is
#: fail-closed (C8/D6).
HEALTHY = "healthy"
#: Reasons a skill set may not be used. Closed set — callers branch on these.
MCP_NOT_HEALTHY = "mcp_not_healthy"
BUDGET_EXCEEDED = "budget_exceeded"
UNKNOWN_SKILL = "unknown_skill"


class SkillUnavailable(Exception):
    """A step may not proceed; ``reason`` is the branch key, ``missing`` names what failed."""

    def __init__(
        self,
        reason: str,
        *,
        missing: Iterable[str] = (),
        skill_id: Optional[str] = None,
        detail: str = "",
    ) -> None:
        self.reason = reason
        self.missing = tuple(missing)
        self.skill_id = skill_id
        self.detail = detail
        parts = [reason]
        if skill_id:
            parts.append(f"skill={skill_id}")
        if self.missing:
            parts.append("missing=" + ",".join(self.missing))
        if detail:
            parts.append(detail)
        super().__init__(": ".join(parts))


@dataclass(frozen=True)
class PreparedSkills:
    """The skills a step may use, and the budget left after charging for it."""

    skills: tuple[Any, ...]
    charge: int
    remaining_budget: int
    budget: int

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(skill.id for skill in self.skills)

    @property
    def remaining_after(self) -> int:
        """What the runtime has left once this attempt's charge is spent."""
        return self.remaining_budget - self.charge

    @property
    def prompt(self) -> str:
        """The selected skills' instructions, in selection order."""
        return "\n\n".join(
            text
            for skill in self.skills
            for text in (getattr(skill, "prompt", None), getattr(skill, "instructions", None))
            if text
        )

    def __iter__(self):
        return iter(self.skills)

    def __len__(self) -> int:
        return len(self.skills)


def _skill_manifests(source: Any) -> list[Any]:
    """Accept a ``LoadReport``, a ``LoadOutcome`` or a plain manifest iterable."""
    report = getattr(source, "report", source)
    loaded = getattr(report, "loaded", None)
    if loaded is not None:
        return [
            item.manifest
            for item in loaded
            if getattr(item, "kind", None) == "skill" and item.manifest is not None
        ]
    resolved = getattr(report, "resolved", report)
    try:
        items = list(resolved)
    except TypeError:
        return []
    return [item for item in items if getattr(item, "kind", None) == "skill"]


def _required_servers(skill: Any) -> tuple[str, ...]:
    requires = getattr(skill, "requires", None) or {}
    if not isinstance(requires, Mapping):
        return ()
    servers = requires.get("mcp") or ()
    if isinstance(servers, str):  # a single name is a one-element list, not 6 servers
        return (servers,)
    return tuple(str(server) for server in servers)


def _when_matches(when: Any, context: Any) -> tuple[bool, str]:
    """Every declared ``when`` key must match the run context (M-019 D-5)."""
    declared = [name for name in ("intent", "step", "tags") if getattr(when, name, None)]
    if not declared:
        # Fail closed: a ``when`` that names no condition can never be satisfied,
        # otherwise ``when: {}`` would mean "always" by accident.
        return False, "when declares no condition and matches nothing"
    for name in declared:
        allowed = {str(value) for value in getattr(when, name)}
        actual = context.values(name)
        if not allowed & set(actual):
            return False, f"when.{name} {sorted(allowed)} does not match {list(actual)}"
    return True, ""


class SkillRegistry:
    """The resolved skills of one load, keyed by id (D2 already picked the winner)."""

    def __init__(self, source: Any = ()) -> None:
        skills = _skill_manifests(source)
        self._skills: dict[str, Any] = {}
        for skill in skills:
            # Later duplicates cannot occur after the loader's resolve; keeping the
            # first anyway makes the registry idempotent on any input order.
            self._skills.setdefault(skill.id, skill)

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._skills))

    def get(self, skill_id: str) -> Any:
        return self._skills.get(skill_id)

    def __contains__(self, skill_id: object) -> bool:
        return skill_id in self._skills

    def __len__(self) -> int:
        return len(self._skills)

    def __iter__(self):
        return iter(self._skills.values())

    # -- F-091: catalog metadata (tier 1) before any full body is loaded ------

    def catalog(self) -> tuple[CatalogEntry, ...]:
        """Metadata for every resolved skill, sorted by id, without any body."""
        return catalog_entries(self._skills.values())

    def catalog_metadata(self) -> list[dict[str, Any]]:
        """The metadata-only wire rows of ``GET /skills/catalog`` (AC-5)."""
        return catalog_metadata(self._skills.values())

    def serialize_catalog(self) -> str:
        """The fixed catalog text (<=30 tokens/skill, AC-1): metadata only."""
        return serialize_catalog(self._skills.values())

    # -- F-069: the declared set answers a step that named nothing ------------

    def auto_select(self, text: str, *, limit: int = 2) -> tuple[str, ...]:
        """Ids of the declared skills whose own description fits ``text``.

        A proposal only: ``select`` still applies ``when``, ``requires.mcp`` and
        the token budget afterwards, so an automatic pick is refused with a
        reason exactly like a named one (F-069 AC-5) and the trail stays honest.
        """
        from app.skills.auto import match_skills

        return match_skills(self._skills.values(), text, limit=limit)

    def prepare(
        self,
        skill_ids: Iterable[str] = (),
        *,
        mcp_states: Optional[Mapping[str, str]] = None,
        charge: int = 0,
        remaining_budget: int,
        context: Any = None,
    ) -> PreparedSkills:
        """Return the prepared skills or raise ``SkillUnavailable`` (never call the LLM).

        ``charge`` is this attempt's cost, computed by the runtime from the exact
        prompt it is about to send (the retry suffix included), so the registry
        cannot disagree with the runtime about what a call costs (T-13).

        ``context`` is the run context the ``when`` condition is checked against
        (D-5 gate order: ``when -> requires.mcp -> token_budget``). With no
        context a skill that declares ``when`` fails closed (``when_not_matched``)
        rather than loading with its condition unmet.
        """
        if isinstance(charge, bool) or not isinstance(charge, int) or charge < 0:
            raise ValueError(f"charge must be a non-negative int, got {charge!r}")

        wanted = tuple(skill_ids or ())
        selected: list[Any] = []
        unknown: list[str] = []
        for skill_id in wanted:
            skill = self._skills.get(skill_id)
            if skill is None:
                unknown.append(str(skill_id))
            else:
                selected.append(skill)
        if unknown:
            raise SkillUnavailable(
                UNKNOWN_SKILL,
                missing=unknown,
                detail="no such skill in the load report",
            )

        # 0. `when` first (D-5): a skill whose declared condition is unmet must
        #    never be prepared, even when the step named it explicitly.
        ctx = context if context is not None else RunContext()
        for skill in selected:
            when = getattr(skill, "when", None)
            if when is None:
                continue
            matched, detail = _when_matches(when, ctx)
            if not matched:
                raise SkillUnavailable(
                    WHEN_NOT_MATCHED,
                    skill_id=skill.id,
                    detail=detail,
                )

        # 1. requires.mcp first: an unavailable server is the more fundamental cause.
        states = mcp_states or {}
        unavailable: list[str] = []
        for skill in selected:
            for server in _required_servers(skill):
                if states.get(server) != HEALTHY and server not in unavailable:
                    unavailable.append(server)
        if unavailable:
            raise SkillUnavailable(
                MCP_NOT_HEALTHY,
                missing=unavailable,
                skill_id=selected[0].id if selected else None,
                detail="required MCP server is not healthy",
            )

        # 2. budget second: the hard ceiling is the tighter of the runtime's
        #    remaining budget and every selected skill's own token_budget.
        budgets = [remaining_budget] + [skill.token_budget for skill in selected]
        budget = min(budgets)
        if charge > budget:
            raise SkillUnavailable(
                BUDGET_EXCEEDED,
                missing=(),
                skill_id=selected[0].id if selected else None,
                detail=f"charge {charge} exceeds budget {budget}",
            )
        return PreparedSkills(
            skills=tuple(selected),
            charge=charge,
            remaining_budget=remaining_budget,
            budget=budget,
        )

    # -- F-069: selection with a reason per candidate -----------------------

    def select(
        self,
        skill_ids: Iterable[str],
        *,
        context: Any = None,
        mcp_states: Optional[Mapping[str, str]] = None,
        charge: int = 0,
        remaining_budget: Optional[int] = None,
    ) -> Any:
        """Return the skills this step may use and one closed reason per refusal.

        The gate order is ``when -> requires.mcp -> token_budget`` (D-5), so the
        first condition a candidate violates is the one reported. ``charge`` is
        the attempt's cost, not a per-skill cost — selecting three skills does not
        triple it.
        """
        from app.skills.selection import join_prompts

        ctx = context if context is not None else RunContext()
        states = dict(mcp_states or {})
        budget = int(remaining_budget) if remaining_budget is not None else 10**9
        wanted: list[str] = []
        for skill_id in skill_ids:
            if str(skill_id) not in wanted:
                wanted.append(str(skill_id))

        selected: list[Any] = []
        rejected: list[Any] = []
        for skill_id in wanted:
            manifest = self._skills.get(skill_id)
            if manifest is None:
                rejected.append(
                    SelectionRejection(skill_id, UNKNOWN_SKILL, "not in the resolved set")
                )
                continue
            when = getattr(manifest, "when", None)
            if when is not None:
                matched, detail = _when_matches(when, ctx)
                if not matched:
                    rejected.append(SelectionRejection(skill_id, WHEN_NOT_MATCHED, detail))
                    continue
            missing = [server for server in _required_servers(manifest) if states.get(server) != HEALTHY]
            if missing:
                rejected.append(
                    SelectionRejection(
                        skill_id, MCP_NOT_HEALTHY, "requires mcp " + ",".join(missing)
                    )
                )
                continue
            cap = int(getattr(manifest, "token_budget", 0) or 0)
            if charge > cap or charge > budget:
                rejected.append(
                    SelectionRejection(
                        skill_id,
                        BUDGET_EXCEEDED,
                        f"charge {charge} exceeds skill budget {cap} or remaining {budget}",
                    )
                )
                continue
            selected.append(SelectedSkill(skill_id, int(charge), cap, manifest))

        spent = int(charge) if selected else 0
        return SelectionOutcome(
            selected=tuple(selected),
            rejected=tuple(rejected),
            charge=spent,
            budget=budget,
            remaining_budget=max(budget - spent, 0),
            prompt=join_prompts(item.manifest for item in selected),
        )
