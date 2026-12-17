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
import os
import re
import stat
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, TypeGuard

from .loader import (
    PACKAGE_BUILTIN,
    READY,
    LoadOutcome,
    LoadReport,
    apply_pins,
    load_extensions,
)
from .rules import Finding, RuleBlocked, RuleEngine
from .skills import BUDGET_EXCEEDED, HEALTHY, MCP_NOT_HEALTHY, SkillRegistry, SkillUnavailable

#: The one trigger the generation gate scans for (C6/AC-F048-3).
TRIGGER = "after_generate"
#: Where the blocked artifact report lands, relative to the artifact root's parent.
BLOCKED_FILENAME = "blocked.json"
EXTENSIONS_DIRNAME = "extensions"
#: Bound the gate's input: an artifact tree larger than this is refused fail-closed
#: rather than silently scanned partially (H-12; the engine caps findings at 1000).
MAX_GATE_FILES = 5_000
#: Bound the number of directories walked as well (F-4: a deep/wide empty tree
#: must not turn the gate scan into an unbounded walk).
MAX_GATE_DIRS = 1_000
#: Reason code carried by a load-time pin refusal, shared with the loader (M-17).
PIN_UNAVAILABLE = "pin_unavailable"
#: Activation address override for the tree (ADR-013); unset means ``<app-data>/extensions``.
ROOT_ENV = "QA_EXTENSIONS_ROOT"
#: Evidence root override for the post-run provenance record (D-12).
EVIDENCE_ENV = "QA_EVIDENCE_ROOT"
#: The case a generation's provenance is filed under: one chain is one "run".
GENERATE_CASE_ID = "generate"
DATA_DIRNAME = ".ai-qa-test-studio"
_SEGMENT_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")

_LOCK = threading.Lock()
_ACTIVE: Optional["Extensions"] = None
#: One automatic load per process (ACT-1): guarded separately from ``_LOCK``
#: because ``load`` takes ``_LOCK`` itself inside ``activate``.
_BOOTSTRAP_LOCK = threading.Lock()
_BOOTSTRAPPED = False
#: The audit repository this module opened and owns (closed by ``deactivate``).
_OWNED: dict[str, Any] = {}


class _UnavailableAudit:
    """Writer stand-in for "no audit sink could be built": the load fails closed."""

    def verify_triggers(self) -> bool:
        return False

    def append_once(self, *_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("extension audit sink is unavailable")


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

    def rebind_audit(self, audit: Any) -> None:
        """Point the sink (and the compiled gate) at the app that is asking now.

        ``ensure_loaded`` loads once per process, but each app in that process
        owns its own connection and its own writer. Keeping the first writer made
        a second app's skill installs fail with ``queue is closed`` once the
        first app's connection closed.
        """
        if audit is None or audit is self.audit:
            return
        self.audit = audit
        self._engine = None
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
    global _ACTIVE, _BOOTSTRAPPED
    with _LOCK:
        _ACTIVE = None
    with _BOOTSTRAP_LOCK:
        _BOOTSTRAPPED = False
        repository = _OWNED.pop("repository", None)
    if repository is not None:
        try:  # only a repository this module opened ever lands here
            repository.close()
        except Exception:  # pragma: no cover - shutdown must not raise
            pass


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


def extensions_root() -> Path:
    """``QA_EXTENSIONS_ROOT`` or ``<app-data>/extensions`` (the activation address)."""
    configured = os.environ.get(ROOT_ENV)
    if configured:
        return Path(configured).expanduser()
    return Path.home() / DATA_DIRNAME / "extensions"


def default_db_path() -> Path:
    """``QA_DB_PATH`` or ``<app-data>/studio.db`` (same default as the bridge)."""
    configured = os.environ.get("QA_DB_PATH")
    if configured:
        return Path(configured).expanduser()
    return Path.home() / DATA_DIRNAME / "studio.db"


def evidence_store() -> Any:
    """The D-12 evidence store a provenance record is written to."""
    from app.evidence.store import EvidenceStore

    configured = os.environ.get(EVIDENCE_ENV)
    if configured:
        return EvidenceStore(Path(configured).expanduser())
    return EvidenceStore(Path.home() / DATA_DIRNAME / "evidence")


def ensure_loaded(
    *,
    root: Any = None,
    audit: Any = None,
    repository: Any = None,
    db_path: Any = None,
    project_root: Any = None,
    project_id: Optional[str] = None,
    force: bool = False,
) -> Optional["Extensions"]:
    """Arm the rule gate once per process (ACT-1) — never spawns a child (ADR-012).

    The first call in a process loads; every later call returns the active set
    without touching the disk or the audit log (``force`` re-scans). ``root`` wins,
    else ``QA_EXTENSIONS_ROOT``, else ``<app-data>/extensions``.

    M-16: a caller that names an explicit ``root`` which does not exist gets
    nothing loaded, no created tree, **no database opened** and no sticky
    ``_BOOTSTRAPPED`` (a missing named root cannot poison a later valid call).
    The default path (``root is None``) is different: the builtin level ships
    inside the package and the loader always scans ``PACKAGE_BUILTIN``, so the
    builtins load on a clean install even before ``<app-data>/extensions``
    exists — and that default tree is still never created here.

    ``audit`` wins, else a ``PluginAuditWriter`` over ``repository`` (the bridge
    owns one), else one over a repository this call opens on ``db_path`` and keeps
    for the process. No sink at all means zero plugins and
    ``extensions_disabled_audit_failed``: an unaudited set is never enabled.
    """
    global _BOOTSTRAPPED
    with _BOOTSTRAP_LOCK:
        if _ACTIVE is not None:
            # Same process, possibly a newer app with its own connection: the
            # audit rows must follow that connection, not the first one's.
            _ACTIVE.rebind_audit(audit)
        if not force and _BOOTSTRAPPED:
            return _ACTIVE
        if _ACTIVE is not None and not force:
            return _ACTIVE  # another entry point already armed this process
        explicit_root = root is not None
        resolved = Path(root).expanduser() if explicit_root else extensions_root()
        if explicit_root and not resolved.is_dir():
            # ADR-013 + M-16: an explicitly named root that is absent means no
            # load, no DB open and no created tree. _BOOTSTRAPPED stays unset so
            # a missing root cannot poison a later call that names a valid one.
            return _ACTIVE
        writer = audit if audit is not None else _audit_writer(repository, db_path)
        loaded = load(
            resolved, audit=writer, project_root=project_root, project_id=project_id
        )
        _BOOTSTRAPPED = True
        return loaded


def _audit_writer(repository: Any = None, db_path: Any = None) -> Any:
    """A writer over ``repository`` or over an app-data repository this module owns."""
    from .audit import PluginAuditWriter

    if repository is not None:
        return PluginAuditWriter(repository.write_tx)
    try:
        from app.repository.repository import Repository
        from app.storage.db import initialize_schema, open_connection
        from app.storage.migrations import migrate

        path = Path(db_path).expanduser() if db_path is not None else default_db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = open_connection(path)
        initialize_schema(connection)
        migrate(connection)
        owned = Repository(connection)
        _OWNED["repository"] = owned
        return PluginAuditWriter(owned.write_tx)
    except Exception:  # no sink: fail closed instead of enabling plugins unaudited
        return _UnavailableAudit()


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
    engine = outcome.rule_engine()
    digest = getattr(outcome.report, "digest", "")
    try:
        artifacts = _artifacts(root)
    except ArtifactScanError as exc:
        finding = Finding(
            rule_id="artifact-scan",
            severity="block",
            path=exc.path,
            line=0,
            message=str(exc),
        )
        try:
            engine.refuse((finding,))
        except RuleBlocked as blocked:
            _write_blocked(root, blocked, digest)
            raise
        raise RuleBlocked((finding,))  # pragma: no cover - refuse always raises
    try:
        return engine.enforce(TRIGGER, artifacts)
    except RuleBlocked as blocked:
        _write_blocked(root, blocked, digest)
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
    pins: Optional[Mapping[str, Any]] = None,
    context: Any = None,
    system: str = "",
    user: str = "",
    max_tokens: Optional[int] = None,
) -> Any:
    """Gate one attempt before ``runtime`` calls the model (T-12/T-13).

    Order is frozen: ``requires.mcp`` → budget → ``.complete(``. The charge is
    computed with the runtime's own per-attempt formula from the exact prompt it
    is about to send (the retry suffix included), so the gate can never disagree
    with the runtime about what the call costs.

    ``pins`` (M-019 D-4) gates over the *pinned* view of the same load, so a step
    never prices or prepares against a copy its pin refused. A refusal is reported
    on that view (``pinned`` / ``pin_unavailable``), never on the tree report.

    Raises ``SkillUnavailable`` when a selected skill's ``when`` condition does
    not match ``context`` (``when_not_matched``, fail closed) or a required server
    is not healthy, and ``StepFailed(reason="budget_exceeded")`` when the attempt
    would exceed the budget (``>``: equal is allowed, AC-F049-5).
    """
    outcome = _resolve(report)
    if pins and outcome is not None:
        pinned_view = apply_pins(outcome, pins)
        if pinned_view is not None:
            refused_pins = tuple(
                sorted(
                    {
                        item.plugin_id
                        for item in pinned_view.report.rejected
                        if item.reason_code == PIN_UNAVAILABLE
                        and item.plugin_id is not None
                    }
                )
            )
            if not pinned_view.report.loaded and refused_pins:
                # Avoid the hole where an empty pinned view made the gate look
                # inactive and let the step through without its skills (M-17).
                raise SkillUnavailable(
                    PIN_UNAVAILABLE,
                    missing=refused_pins,
                    detail="pinned view has no loadable plugins; refusing fail-closed",
                )
            outcome = Extensions(
                pinned_view,
                audit=getattr(outcome, "audit", None),
                project_id=getattr(outcome, "project_id", None),
            )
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
            selected,
            mcp_states=states,
            charge=charge,
            remaining_budget=remaining,
            context=context,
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


def post_run_after_generate(report: Any, generated: Any, store: Any = None) -> Any:
    """Seam 4 on the generation path: file provenance once the gate verdict is in.

    ``generate_all`` is the product's only artifact-producing chain and has no
    single case, so ``run_id`` is the generated set's site hash (one deterministic
    chain = one run) and ``case_id`` is :data:`GENERATE_CASE_ID`; ``store`` wins
    over the D-12 evidence store. No active set means no-op (M-011 byte-identical),
    and a write that fails propagates rather than leaving provenance silently
    missing (POST-RUN).
    """
    outcome = _resolve(report)
    if not _gate_is_active(outcome):
        return None
    return post_run(
        evidence_store() if store is None else store,
        outcome,
        project_id=_segment(str(getattr(generated, "project_id", "") or ""), "project"),
        run_id=_segment(str(getattr(generated, "site_hash", "") or ""), "unhashed"),
        case_id=GENERATE_CASE_ID,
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


def _segment(value: str, fallback: str) -> str:
    """A path segment ``EvidenceStore`` accepts (``[A-Za-z0-9][A-Za-z0-9._-]*``)."""
    token = _SEGMENT_UNSAFE.sub("-", value).strip("._-")[:96]
    return token if token else fallback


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


class ArtifactScanError(RuntimeError):
    """The artifact tree could not be scanned safely and completely (H-12)."""

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"artifact scan refused at {path or '.'}: {reason}")


def _is_link(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _within_root(root_real: str, candidate: str) -> bool:
    try:
        candidate_real = os.path.realpath(candidate)
        root_norm = os.path.normcase(root_real)
        candidate_norm = os.path.normcase(candidate_real)
        return os.path.commonpath([root_norm, candidate_norm]) == root_norm
    except (OSError, ValueError):
        return False


def _artifacts(root: Path) -> dict[str, Path]:
    """``{relative_posix_path: path}`` for every artifact under ``root`` (bounded).

    Links (symlink or win32 junction) are never followed outside ``root``, a
    tree over ``MAX_GATE_FILES`` is refused fail-closed instead of silently
    scanning only a prefix (H-12), and an entry the scan cannot read is refused
    as well: an incomplete scan must never look like a pass (C-01).
    """
    if not root.is_dir():
        return {}
    root_real = os.path.realpath(str(root))
    collected: dict[str, Path] = {}
    pending: list[Path] = [root]
    directories = 1
    while pending:
        current = pending.pop()
        try:
            with os.scandir(str(current)) as iterator:
                entries = sorted(iterator, key=lambda entry: entry.name)
        except OSError as exc:
            relative = "" if current == root else current.relative_to(root).as_posix()
            raise ArtifactScanError(
                relative, f"unreadable_directory: {exc.strerror or exc}"
            ) from exc
        for entry in entries:
            if current == root and entry.name == EXTENSIONS_DIRNAME:
                continue
            path = Path(entry.path)
            relative = path.relative_to(root).as_posix()
            try:
                info = os.lstat(entry.path)
            except OSError as exc:
                raise ArtifactScanError(
                    relative, f"unreadable_entry: {exc.strerror or exc}"
                ) from exc
            if _is_link(info):
                if not _within_root(root_real, entry.path):
                    raise ArtifactScanError(relative, "link_outside_artifact_root")
                if stat.S_ISDIR(info.st_mode) or entry.is_dir():
                    continue  # never descend through a link (cycles, duplicates)
                if os.path.isfile(entry.path):
                    collected[relative] = path
            elif stat.S_ISDIR(info.st_mode):
                directories += 1
                if directories > MAX_GATE_DIRS:
                    raise ArtifactScanError(
                        relative, f"more than {MAX_GATE_DIRS} artifact directories"
                    )
                pending.append(path)
                continue
            elif stat.S_ISREG(info.st_mode):
                collected[relative] = path
            else:
                continue
            if len(collected) > MAX_GATE_FILES:
                raise ArtifactScanError(
                    relative, f"more than {MAX_GATE_FILES} artifact files"
                )
    return {relative: collected[relative] for relative in sorted(collected)}


def _write_blocked(root: Path, blocked: RuleBlocked, digest: str) -> Path:
    """Write ``extensions/blocked.json``: findings + the report digest (R11).

    F-4: a linked ``extensions`` directory is refused (never write through a
    junction/symlink outside the artifact parent) and the record is written via
    a fresh temp file + ``os.replace`` so a pre-existing link at
    ``blocked.json`` is replaced as a directory entry, never followed.
    """
    directory = root.parent / EXTENSIONS_DIRNAME
    if directory.exists() or directory.is_symlink():
        try:
            info = os.lstat(directory)
        except OSError:
            info = None
        if info is not None and _is_link(info):
            raise ArtifactScanError(str(directory), "blocked_record_dir_is_link")
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "reason": "rule_blocked",
        "report_digest": digest,
        "findings": [finding.as_dict() for finding in blocked.findings],
        "written_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
    }
    data = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True).encode("utf-8")
    destination = directory / BLOCKED_FILENAME
    fd, temp_name = tempfile.mkstemp(
        dir=str(directory), prefix=f".{BLOCKED_FILENAME}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temp_name, destination)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    return destination
