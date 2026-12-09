"""Extension hook seams (C9 / ADR-013): one thin adapter, four no-op-by-default seams.

The seams and what each one may do:

* ``load``             — the ONLY load call (D3): validate every manifest before
                         any pipeline stage, audit through ``repo.write_tx``, and
                         publish the outcome as the process-wide active set.
* ``after_generate``   — the rule gate at the tail of ``generate_all``, *before*
                         M-013 executes the result. ``severity="block"`` raises
                         ``RuleBlocked`` **after** writing one ``deny`` row and
                         ``extensions/blocked.json`` (findings + report digest).
* ``before_step``      — the per-attempt pre-call gate inside ``AgentRuntime``:
                         ``requires.mcp`` first, then the budget (``>``, so an
                         exact-budget attempt still runs). The charge is computed
                         by the runtime itself, per attempt (T-13): the caller
                         never supplies it.
* ``post_run``         — the post-run seam: hand the load report to the evidence
                         store (``write_extension_report``) for provenance.

Every seam is a **no-op when nothing is active**: no ``.qa/extensions/`` tree, or
a load that failed closed, leaves M-011 generation, M-004 runtime and M-006
evidence byte-identical to their pre-M-014 behaviour (D9 compatibility).

Fail-closed rules that live here rather than in a caller:

* an audit write that fails refuses the action — the gate raises before it lets
  the artifact or the step through;
* a blocked artifact is **not** deleted: the pipeline is stopped, so no consumer
  downstream of ``generate_all`` ever sees the ``GenerateResult``. A consumer
  that reads ``artifact_root`` directly must re-run the gate on it (residual R11).
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, TypeGuard

from .loader import PACKAGE_BUILTIN, READY, LoadOutcome, LoadReport, load_extensions
from .rules import Finding, RuleBlocked, RuleEngine
from .skills import BUDGET_EXCEEDED, HEALTHY, MCP_NOT_HEALTHY, SkillRegistry, SkillUnavailable

#: The one trigger the generation gate scans for (C6/AC-F048-3).
TRIGGER = "after_generate"
#: Where the blocked artifact report lands, relative to the artifact root's parent.
BLOCKED_FILENAME = "blocked.json"
EXTENSIONS_DIRNAME = "extensions"
#: Bound the gate's input: an artifact tree larger than this is scanned partially
#: rather than allowed to stall the pipeline (the engine caps findings at 1000).
MAX_GATE_FILES = 5_000

_LOCK = threading.Lock()
_ACTIVE: Optional["Extensions"] = None


class Extensions(LoadOutcome):
    """A loaded, hook-ready extension set: the report plus the audit writer.

    ``LoadOutcome`` already carries ``report``/``status``/``loaded``/``rejected``/
    ``overrides``/``digest``; this subclass adds the writer the gate audits through
    and a lazily compiled ``RuleEngine`` (one compile per load, not per artifact).
    """

    def __init__(
        self,
        outcome: LoadOutcome,
        *,
        audit: Any = None,
        project_id: Optional[str] = None,
        builtin_root: Any = None,
    ) -> None:
        super().__init__(outcome.report, outcome.status)
        self.audit = audit
        self.project_id = project_id
        self.builtin_root = builtin_root
        self._engine: Optional[RuleEngine] = None
        self._engine_built = False

    def rule_engine(self) -> RuleEngine:
        """The gate for this load; compiled once, reused by every artifact scan."""
        if not self._engine_built:
            self._engine = RuleEngine(
                self.report, audit=self.audit, project_id=self.project_id
            )
            self._engine_built = True
        assert self._engine is not None
        return self._engine


# -- activation --------------------------------------------------------------


def activate(outcome: Any) -> "Extensions":
    """Publish one extension set as the process-wide active set (the load call does)."""
    global _ACTIVE
    resolved = _resolve(outcome)
    if resolved is None:  # not a load at all: nothing to publish
        raise TypeError(f"not an extension load: {type(outcome).__name__}")
    with _LOCK:
        _ACTIVE = resolved
    return resolved


def deactivate() -> None:
    """Forget the active set (tests, shutdown); every seam becomes a no-op again."""
    global _ACTIVE
    with _LOCK:
        _ACTIVE = None


def active() -> Optional["Extensions"]:
    """The active set, or ``None`` when nothing has been loaded."""
    return _ACTIVE


# -- seam 1: load ------------------------------------------------------------


def load(
    root: Any,
    *,
    audit: Any = None,
    project_root: Any = None,
    project_id: Optional[str] = None,
    activate_as: bool = True,
) -> "Extensions":
    """Load, validate and publish one extensions tree (D3: the only load call).

    ``audit`` is the ``PluginAuditWriter`` built on ``repo.write_tx``; when the
    audit cannot verify its triggers or cannot write, the loader returns
    ``extensions_disabled_audit_failed`` with no plugins and this function still
    returns (it does not raise) so ``main()`` can exit 2 and print why.
    """
    outcome = load_extensions(
        root, project_root=project_root, project_id=project_id, audit=audit
    )
    hooked = Extensions(
        outcome, audit=audit, project_id=project_id, builtin_root=PACKAGE_BUILTIN
    )
    if activate_as:
        activate(hooked)
    return hooked


# -- seam 2: after_generate (rule gate) --------------------------------------


def after_generate(report: Any, generated: Any) -> tuple[Finding, ...]:
    """Run the ``after_generate`` gate over ``generated.artifact_root``.

    Raises ``RuleBlocked`` (after exactly one ``deny`` audit row and
    ``extensions/blocked.json``) when a ``block`` finding exists; returns the
    findings otherwise. ``report=None`` means "the active set"; with no active
    set this is a no-op and writes nothing.
    """
    outcome = _resolve(report)
    if not _gate_is_active(outcome):
        return ()
    assert outcome is not None
    root = Path(getattr(generated, "artifact_root", generated))
    artifacts = _artifacts(root)
    engine = outcome.rule_engine()
    try:
        return engine.enforce(TRIGGER, artifacts)
    except RuleBlocked as blocked:
        _write_blocked(root, blocked, getattr(outcome.report, "digest", ""))
        raise


# -- seam 3: before_step (pre-call gate) -------------------------------------


def before_step(
    report: Any,
    runtime: Any,
    *,
    step_key: str,
    requires_mcp: Iterable[str] = (),
    skill_ids: Iterable[str] = (),
    mcp_states: Optional[Mapping[str, str]] = None,
    system: str = "",
    user: str = "",
    max_tokens: Optional[int] = None,
) -> Any:
    """Gate one attempt before ``runtime`` calls the model (T-12/T-13).

    Order is frozen: ``requires.mcp`` → budget → ``.complete(``. The charge is
    computed with the runtime's own per-attempt formula from the exact prompt it
    is about to send (the retry suffix included), so the gate can never disagree
    with the runtime about what the call costs.

    Raises ``SkillUnavailable`` when a required server is not healthy and
    ``StepFailed(reason="budget_exceeded")`` when the attempt would exceed the
    budget (``>``: equal is allowed, AC-F049-5).
    """
    outcome = _resolve(report)
    if not _gate_is_active(outcome):
        return None
    assert outcome is not None

    remaining = _remaining_budget(runtime)
    charge = _charge(runtime, system, user, max_tokens)
    if remaining is None:  # unbounded runtime: only a skill's own ceiling applies
        remaining = charge
    states = dict(mcp_states or {})

    missing = tuple(
        server for server in dict.fromkeys(requires_mcp) if states.get(server) != HEALTHY
    )
    if missing:
        raise SkillUnavailable(
            MCP_NOT_HEALTHY,
            missing=missing,
            detail="required MCP server is not healthy",
        )

    selected = tuple(skill_ids or ())
    registry = SkillRegistry(outcome)
    if not selected:
        if charge > remaining:
            _refuse_budget(step_key, charge, remaining)
        return None
    try:
        return registry.prepare(
            selected, mcp_states=states, charge=charge, remaining_budget=remaining
        )
    except SkillUnavailable as unavailable:
        if unavailable.reason == BUDGET_EXCEEDED:
            _refuse_budget(step_key, charge, remaining)
        raise


# -- seam 4: post_run (evidence) ---------------------------------------------


def post_run(
    store: Any,
    report: Any = None,
    *,
    project_id: str,
    run_id: str,
    case_id: str,
) -> Any:
    """Persist the load report beside a run's evidence (provenance, C9).

    No-op when nothing is active or the store has no ``write_extension_report``.
    """
    outcome = _resolve(report)
    if not _gate_is_active(outcome):
        return None
    assert outcome is not None
    writer = getattr(store, "write_extension_report", None)
    if not callable(writer):
        return None
    return writer(
        project_id=project_id,
        run_id=run_id,
        case_id=case_id,
        report=outcome.report,
    )


# -- helpers -----------------------------------------------------------------


def _resolve(report: Any) -> Optional["Extensions"]:
    """Accept ``None`` (active set), ``Extensions``, ``LoadOutcome`` or ``LoadReport``."""
    if report is None:
        return _ACTIVE
    if isinstance(report, Extensions):
        return report
    if isinstance(report, LoadOutcome):
        return Extensions(report, audit=getattr(report, "audit", None))
    inner = getattr(report, "report", None)
    if isinstance(inner, LoadOutcome):
        return _resolve(inner)
    if isinstance(report, LoadReport):
        return Extensions(LoadOutcome(report, getattr(report, "status", READY)))
    return None


def _gate_is_active(outcome: Optional["Extensions"]) -> TypeGuard[Extensions]:
    """A ready load with at least one plugin; anything else makes every seam inert."""
    if outcome is None or outcome.status != READY:
        return False
    return bool(outcome.report.loaded)


def _remaining_budget(runtime: Any) -> Optional[int]:
    value = getattr(runtime, "remaining_budget", None)
    return value if isinstance(value, int) else None


def _charge(
    runtime: Any, system: str, user: str, max_tokens: Optional[int]
) -> int:
    """The runtime's per-attempt cost; falls back to the same formula (ADR-013)."""
    calculator = getattr(runtime, "attempt_charge", None)
    if callable(calculator):
        computed = calculator(system, user, max_tokens)
        if isinstance(computed, int):
            return computed
    from app.agents.runtime import estimate_tokens

    return estimate_tokens(system, user) + (max_tokens or 0)


def _refuse_budget(step_key: str, charge: int, remaining: int) -> None:
    """Refuse with the runtime's own typed error, so no caller branches on ours."""
    from app.agents.runtime import StepFailed

    raise StepFailed(
        step_key,
        "budget_exceeded",
        1,
        (f"extension gate: charge {charge} exceeds remaining budget {remaining}",),
    )


def _artifacts(root: Path) -> dict[str, Path]:
    """``{relative_posix_path: path}`` for every artifact under ``root`` (bounded)."""
    if not root.is_dir():
        return {}
    artifacts: dict[str, Path] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if relative.split("/")[0] == EXTENSIONS_DIRNAME:
            continue
        artifacts[relative] = path
        if len(artifacts) >= MAX_GATE_FILES:
            break
    return artifacts


def _write_blocked(root: Path, blocked: RuleBlocked, digest: str) -> Path:
    """Write ``extensions/blocked.json``: findings + the report digest (R11)."""
    directory = root.parent / EXTENSIONS_DIRNAME
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "reason": "rule_blocked",
        "report_digest": digest,
        "findings": [finding.as_dict() for finding in blocked.findings],
        "written_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
    }
    destination = directory / BLOCKED_FILENAME
    destination.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )
    return destination
