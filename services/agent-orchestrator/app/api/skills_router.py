"""``/skills`` (M-019 / D-7): inventory, install, upgrade diff/apply, pin, uninstall.

Eight routes, all behind the token dependency mounted in ``app.api.server``. The
router is a thin adapter: every write goes through ``app.skills.install`` or
``app.skills.manage``, every cap and pin comes from a typed settings key, and a
``project_root`` is only ever a path the database already knows (D-9) — an
unregistered root is a 403, not a directory to write into.
"""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, cast

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.settings.resolve import normalize_workspace_id
from app.skills import manage
from app.skills.install import InstallLimits, audit_row, install_package
from app.skills.loader import PackageRefused
from app.extensions.manifest import _ID_RE

router = APIRouter(prefix="/skills", tags=["skills"])

#: Only the two writable levels; ``builtin`` is read-only and ``global`` is not a
#: package level at all (F-068 AC-10 / D-9).
SCOPES = ("workspace", "project")
LIMITS_KEY = "skills.limits"
PINS_KEY = "skills.pins"


def _settings(request: Request) -> Any:
    registry = getattr(request.app.state, "settings_registry", None)
    if registry is None:
        raise HTTPException(status_code=503, detail={"code": "not_registered"})
    keys = {spec.key for spec in registry}
    if LIMITS_KEY not in keys:
        raise HTTPException(status_code=503, detail={"code": "not_registered"})
    return request.app.state.settings


def _audit_sink(request: Request) -> Any:
    """The app-state plugin audit writer (SEC-5): one row per operation."""
    extensions = getattr(request.app.state, "extensions", None)
    return getattr(extensions, "audit", None)


class _RouterRefused(PackageRefused):
    """A refusal this router decides before any use case runs (N-2).

    ``PackageRefused`` is both the router's wire error and the use case's, so only
    this subclass proves no read or write happened yet: the route then writes the
    one deny row without double-counting the row ``app.skills.manage`` writes for
    a refusal it decides itself.
    """


#: ``plugin_audit.level`` admits only these three (or NULL). A refused scope is
#: none of them, so such a row carries ``None`` rather than a value the writer's
#: closed-set check would reject after the refusal was already decided.
_AUDIT_LEVELS = ("builtin", "workspace", "project")


def _record_refusal(request: Request, refused: PackageRefused, *, scope: Any = None) -> None:
    """Exactly one deny row for one refused request, best-effort (N-2 / CWE-778).

    The row is not what refuses the request: the typed 4xx is already decided, so a
    failing audit store must not turn it into a 500 and rob the panel of the reason
    code. A write that is *not* already refused keeps failing closed — those paths
    call ``audit_row`` directly and let it raise.
    """
    level = str(scope) if scope is not None and str(scope) in _AUDIT_LEVELS else None
    # A path_escape refusal is about the skill id itself; any other router-level
    # refusal has no skill to name yet, so the route stands in as the target.
    skill_id = refused.offending_entry if refused.reason_code == "path_escape" else None
    try:
        audit_row(
            _audit_sink(request),
            "deny",
            # ``plugin_audit.level`` is nullable; ``audit_row``'s annotation predates a
            # refusal decided before any level resolved, so the NULL is cast past it.
            cast(str, level),
            skill_id,
            refused.offending_entry or str(request.url.path),
            "deny",
            reason_code=refused.reason_code,
            detail=refused.detail,
            operation="router_refusal",
        )
    except Exception:
        # The refusal stands without its row: auditing a deny cannot be the thing
        # that decides whether the deny is reported to the caller.
        return


def _skill_id(value: str) -> str:
    """F-1: a path param is a manifest id; ``..``/``/`` never reach a filesystem call."""
    if not _ID_RE.match(str(value)) or ".." in str(value) or "/" in str(value) or "\\" in str(value):
        raise _RouterRefused("path_escape", f"{value!r} is not a skill id", str(value))
    return str(value)


def _refuse(code: str, status: int = 422, **extra: Any) -> JSONResponse:
    body = {"code": code}
    body.update({key: value for key, value in extra.items() if value is not None})
    return JSONResponse(status_code=status, content=body)


def _chip(error: PackageRefused) -> JSONResponse:
    return _refusal(error.reason_code, error.offending_entry, error.detail)


def _refusal(
    reason: str | None,
    offending: Any = None,
    detail: str = "",
    *,
    status: int | None = None,
) -> JSONResponse:
    # D-7: a read-only/unknown level and an unregistered root are 403 (the caller
    # may not touch that tree); every other refusal is a 422 — never a 200 body.
    # A caller may pin the status higher when the transaction itself failed (D-1).
    if status is None:
        status = 403 if reason in ("builtin_read_only", "project_root_unregistered") else 422
    return _refuse(
        str(reason or "io_error"),
        status=status,
        field="entry",
        offending_entry=offending,
        detail=detail,
    )


def _scope(value: Any) -> str:
    scope = str(value or "project")
    if scope not in SCOPES:
        raise _RouterRefused("builtin_read_only", f"scope {scope!r} is not writable", scope)
    return scope


def _registered_roots(request: Request) -> set[str]:
    """Every ``projects.workspace_path`` the database knows, resolved (D-9)."""
    connection = getattr(request.app.state, "connection", None)
    if connection is None:
        return set()
    try:
        rows = connection.execute("SELECT workspace_path FROM projects").fetchall()
    except sqlite3.OperationalError as exc:  # pragma: no cover - bare schema
        # Only "the table is not there" (a ladder built without ``initialize_schema``)
        # means no root is registered. A locked or corrupt store would otherwise
        # degrade every managed root to 403 and blame the caller for a server fault.
        if "no such table" not in str(exc):
            raise
        return set()
    return {
        str(Path(str(row[0])).resolve())
        for row in rows
        if row and row[0] and str(row[0]).strip()
    }


def _project_root(request: Request, value: Any) -> Any:
    """Accept only a root the database already owns; ``None`` stays ``None``."""
    if value in (None, ""):
        return None
    candidate = str(Path(str(value)).resolve())
    if candidate not in _registered_roots(request):
        raise _RouterRefused("project_root_unregistered", f"{value} is not a registered project")
    return candidate


def _pin_project_root(request: Request, scope: str, scope_id: str) -> Any:
    """The registered project root for a project-scoped pin, when one exists."""
    if scope != "project" or not scope_id:
        return None
    connection = getattr(request.app.state, "connection", None)
    if connection is None:
        return None
    try:
        row = connection.execute(
            "SELECT workspace_path FROM projects WHERE id = ?", (scope_id,)
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    if row is None or not row[0] or not str(row[0]).strip():
        return None
    return str(Path(str(row[0])).resolve())


async def _body(request: Request) -> dict[str, Any]:
    try:
        payload = await request.json()
    except Exception:  # pragma: no cover - FastAPI validates JSON first
        return {}
    return payload if isinstance(payload, dict) else {}


def _limits(settings: Any) -> InstallLimits:
    rv = settings.resolve(key=LIMITS_KEY, scope="global", scope_id="")
    value = rv.value if isinstance(rv.value, dict) else {}
    return InstallLimits(
        max_bytes=int(value.get("max_bytes", InstallLimits.max_bytes)),
        max_entries=int(value.get("max_entries", InstallLimits.max_entries)),
    )


def _pins(settings: Any, scope: str, scope_id: str) -> dict[str, Any]:
    """The pin map at ``scope``; a layer the catalog does not declare reads as none."""
    return manage.read_pins(settings, scope=scope, scope_id=scope_id)


def _pin_scope(request: Request, params: Any, *, write: bool = False) -> tuple[str, str]:
    """The layer a pin is stored at: the requested one, keyed by a real project.

    A pin's ``scope_id`` is a project *id* the database owns — resolved from a
    registered ``project_id`` or from the registered ``project_root`` path the
    client sends. A root the database does not own is refused like any other
    unregistered project, never silently stored at ``global`` (N-2 / W3-D1).

    D-4 defaults a pin to ``project`` when the request names a registered project and
    to ``workspace`` otherwise. The ladder keys a workspace by a path a project
    already uses (``check_scope``), so the workspace layer is derived from the named
    project. A request that names no project at all cannot name a layer: a *write*
    is refused rather than widened to ``global`` (which would pin every project),
    while the read-only inventory falls back to the global layer so listing never
    needs a project.
    """
    layer = "project" if params is None else str(params.get("scope") or "project")
    if layer == "global":
        return "global", ""
    project_id = "" if params is None else str(params.get("project_id") or "")
    root = "" if params is None else str(params.get("project_root") or "")
    connection = getattr(request.app.state, "connection", None)
    rows: list[Any] = []
    if connection is not None:
        try:
            rows = connection.execute("SELECT id, workspace_path FROM projects").fetchall()
        except sqlite3.OperationalError as exc:  # pragma: no cover - bare schema
            if "no such table" not in str(exc):
                raise
            rows = []
    if project_id:
        match = {str(row[0]) for row in rows if str(row[0]) == project_id}
    elif root:
        wanted = str(Path(root).resolve())
        match = {
            str(row[0])
            for row in rows
            if row[1] and str(Path(str(row[1])).resolve()) == wanted
        }
    else:
        match = set()
    if not match:
        if not (project_id or root) and not write:
            # Read-only inventory with no project named: the global layer's pins.
            return "global", ""
        raise _RouterRefused(
            "project_root_unregistered",
            f"{project_id or root or layer} names no registered project",
        )
    chosen = sorted(match)[0]
    if layer == "workspace":
        # D-4: the workspace layer is keyed by the path that project works in.
        workspace = next(
            (
                normalize_workspace_id(str(row[1]))
                for row in rows
                if str(row[0]) == chosen and row[1]
            ),
            "",
        )
        if not workspace:
            raise _RouterRefused(
                "project_root_unregistered", f"project {chosen} names no workspace"
            )
        return "workspace", workspace
    return "project", chosen


def _governing_pins(settings: Any, request: Request, params: Any) -> dict[str, Any]:
    """Every pin layer that governs this skill, merged (D-4 / AC-9).

    A pin is *stored* at one layer but governs the whole resolved chain, so the
    upgrade gate reads the project layer **and** that project's workspace layer:
    a pin must not be bypassed by previewing or applying at the other layer. The
    map is keyed by ``skill_id``, so the most specific layer read last wins.

    The merge itself is ``app.skills.manage.governing_pins`` — the same one a step
    loads through — so the inventory, the write gate and the runtime cannot drift
    into two ladders (R-A). A workspace-scoped write that names no project still
    means one workspace, the session's, and that workspace's pins govern it (N-6);
    a project-scoped write that names no project means the session's project the
    same way, so the project layer's pins govern it too. Global only stays the
    fallback for a request neither layer resolves for.
    """
    named = dict(params or {})
    requested = str(named.get("scope") or "project")
    named["scope"] = "project"
    if requested == "project" and not (named.get("project_id") or named.get("project_root")):
        # ``_pin_scope`` reads a nameless project scope as read-only and falls back
        # to global alone; the session's project is the identity the runtime already
        # loads under, so its pins must gate an upgrade of that project's copy.
        session_project = _session_project_id(request)
        if session_project:
            named["project_id"] = session_project
    layer, project_id = _pin_scope(request, named)
    if layer != "project":
        workspace_id = _session_workspace(request) if requested == "workspace" else ""
        return manage.governing_pins(settings, workspace_id=workspace_id)
    try:
        workspace_scope, workspace_id = _pin_scope(
            request, {"scope": "workspace", "project_id": project_id}
        )
    except PackageRefused:
        workspace_scope, workspace_id = "", ""
    return manage.governing_pins(
        settings,
        project_id=project_id,
        workspace_id=workspace_id if workspace_scope == "workspace" else "",
    )


def _session_project_id(request: Request) -> str:
    """The project id this desktop session is looking at (N-6), from the same identity.

    ``active_scope_ids`` is the identity the runtime already resolves its pin layer
    from, so a project-scoped write that omits ``project_root``/``project_id`` is
    still governed by the pins that project's copy loads under.
    """
    from app.agents.reasoning_settings import active_scope_ids

    project_id, _ = active_scope_ids(getattr(request.app.state, "connection", None))
    return str(project_id) if project_id else ""


def _session_workspace(request: Request) -> str:
    """The workspace path this desktop session is looking at (N-6), normalised.

    ``active_scope_ids`` is the identity the runtime already resolves its pin layer
    from, so a workspace-scoped write that omits ``project_root`` is still governed
    by the pins a step in that workspace loads.
    """
    from app.agents.reasoning_settings import active_scope_ids

    _, workspace_id = active_scope_ids(getattr(request.app.state, "connection", None))
    return normalize_workspace_id(workspace_id) if workspace_id else ""


def _wire(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    return value


@router.get("")
async def list_skills(request: Request, project_root: str | None = None) -> Any:
    settings = _settings(request)
    try:
        root = _project_root(request, project_root)
    except _RouterRefused as refused:
        _record_refusal(request, refused)
        return _refuse(refused.reason_code, status=403, detail=refused.detail)
    except PackageRefused as refused:
        return _refuse(refused.reason_code, status=403, detail=refused.detail)
    try:
        # S-4: the same merged map the upgrade gate reads, not one layer, so the
        # inventory cannot report ``pinned: false`` for a copy the next apply refuses.
        pins = _governing_pins(settings, request, request.query_params)
    except _RouterRefused as refused:
        _record_refusal(request, refused)
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    model = manage.list_skills(_default_root(request), project_root=root, pins=pins)
    return _wire(model)


@router.post("/install")
async def install(request: Request) -> Any:
    settings = _settings(request)
    body = await _body(request)
    try:
        scope = _scope(body.get("scope"))
        project_root = _project_root(request, body.get("project_root") or body.get("project_id_root"))
        report = install_package(
            body.get("source") or "",
            scope=scope,
            root=_default_root(request),
            project_root=project_root,
            expected_sha256=body.get("expected_sha256"),
            limits=_limits(settings),
            audit=_audit_sink(request),
            dry_run=bool(body.get("dry_run")),
        )
    except _RouterRefused as refused:
        _record_refusal(request, refused, scope=body.get("scope"))
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    if report.status not in ("installed", "ready", "already_installed"):
        # D-1/D-6: only a landed install, a dry-run consent body and the
        # already-installed outcome are a 200. A refusal is a 4xx; a ``rolled_back``
        # transaction (and any status the router cannot name) is a 500 with the prior
        # copy intact — the panel must never read a rolled-back install as success.
        return _refusal(
            report.reason_code,
            report.offending_entry,
            report.detail,
            status=None if report.status == "refused" else 500,
        )
    return _wire(report)


@router.post("/{skill_id}/upgrade/preview")
async def preview(request: Request, skill_id: str) -> Any:
    settings = _settings(request)
    body = await _body(request)
    try:
        _skill_id(skill_id)
        scope = _scope(body.get("scope"))
        project_root = _project_root(request, body.get("project_root"))
        diff = manage.preview_upgrade(
            body.get("source") or "",
            scope=scope,
            root=_default_root(request),
            project_root=project_root,
            pins=_governing_pins(settings, request, body),
            limits=_limits(settings),
            audit=_audit_sink(request),
        )
    except _RouterRefused as refused:
        _record_refusal(request, refused, scope=body.get("scope"))
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    return _wire(diff)


@router.post("/{skill_id}/upgrade/apply")
async def apply(request: Request, skill_id: str) -> Any:
    settings = _settings(request)
    body = await _body(request)
    try:
        _skill_id(skill_id)
        scope = _scope(body.get("scope"))
        project_root = _project_root(request, body.get("project_root"))
        report = manage.apply_upgrade(
            {**body, "skill_id": skill_id},
            scope=scope,
            root=_default_root(request),
            project_root=project_root,
            pins=_governing_pins(settings, request, body),
            limits=_limits(settings),
            audit=_audit_sink(request),
        )
    except _RouterRefused as refused:
        _record_refusal(request, refused, scope=body.get("scope"))
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    return _wire(report)


@router.delete("/{skill_id}")
async def uninstall(request: Request, skill_id: str, scope: str = "project") -> Any:
    _settings(request)
    try:
        report = manage.uninstall_skill(
            _skill_id(skill_id),
            scope=_scope(scope),
            root=_default_root(request),
            project_root=_project_root(request, request.query_params.get("project_root")),
            audit=_audit_sink(request),
        )
    except _RouterRefused as refused:
        _record_refusal(request, refused, scope=scope)
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    return _wire(report)


@router.put("/{skill_id}/pin")
async def pin(request: Request, skill_id: str) -> Any:
    settings = _settings(request)
    body = await _body(request)
    version = str(body.get("version") or "")
    if not version:
        # CWE-778: the 422 the panel shows is still a deny the trail must hold, so it
        # goes through the one helper every other router refusal writes its row with.
        _record_refusal(
            request,
            _RouterRefused("invalid_version", "version is required"),
            scope=body.get("scope"),
        )
        return _refuse("invalid_version", field="version")
    try:
        _skill_id(skill_id)
        _scope(body.get("scope"))
        pin_scope, pin_scope_id = _pin_scope(request, body, write=True)
        manage.pin_skill(
            skill_id,
            version,
            settings=settings,
            scope=pin_scope,
            scope_id=pin_scope_id,
            root=_default_root(request),
            project_root=_pin_project_root(request, pin_scope, pin_scope_id),
            audit=_audit_sink(request),
        )
    except _RouterRefused as refused:
        _record_refusal(request, refused, scope=body.get("scope"))
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    return {"skill_id": skill_id, "version": version}


@router.delete("/{skill_id}/pin")
async def unpin(request: Request, skill_id: str, scope: str = "project") -> Any:
    settings = _settings(request)
    try:
        _skill_id(skill_id)
        _scope(scope)
        pin_scope, pin_scope_id = _pin_scope(request, request.query_params, write=True)
        manage.unpin_skill(
            skill_id,
            settings=settings,
            scope=pin_scope,
            scope_id=pin_scope_id,
            audit=_audit_sink(request),
        )
    except _RouterRefused as refused:
        _record_refusal(request, refused, scope=scope)
        return _chip(refused)
    except PackageRefused as refused:
        return _chip(refused)
    return {"skill_id": skill_id, "pinned": False}


@router.get("/selection")
async def selection(request: Request) -> Any:
    """The last selection trace per step: why each requested skill ran or did not."""
    trail = getattr(request.app.state, "skill_trail", None)
    # Per-app rows: this app's own store, never another app's.
    for_app = getattr(trail, "for_app", None)
    traces: Any = for_app(request.app) if callable(for_app) else getattr(trail, "traces", trail)
    traces = traces or ()
    rows = []
    for trace in traces:
        # F-8: the row explains the decision; a selected skill's full prompt is
        # never serialised back out of the process.
        rows.append(
            {
                "step_key": getattr(trace, "step_key", ""),
                "run_id": getattr(trace, "run_id", None),
                "selected": [
                    str(getattr(item, "skill_id", ""))
                    for item in getattr(trace, "selected", ())
                ],
                "rejected": {
                    str(getattr(item, "skill_id", "")): str(
                        getattr(item, "reason_code", "")
                    )
                    for item in getattr(trace, "rejected", ())
                },
                "tokens_charged": getattr(trace, "tokens_charged", 0),
                "budget": getattr(trace, "budget", None),
                "remaining_budget": getattr(trace, "remaining_budget", None),
            }
        )
    return {"steps": rows}


def _default_root(request: Request) -> Any:
    """The extensions root to manage; a caller may still pass an explicit one."""
    configured = getattr(request.app.state, "extensions_root", None)
    if configured is not None:
        return configured
    from app.extensions.hooks import extensions_root

    return extensions_root()
