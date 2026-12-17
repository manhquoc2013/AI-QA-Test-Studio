"""``/mcp/connections`` (F-064): the list, one item, the opt-in write, the delete.

The token gate is attached once at the mount in ``app.api.server`` (TM-1); this
module is a thin adapter over the loader report, the settings store and
``app.mcp.runtime``. The digest a record pins is always the loader's own
``manifest_sha256`` — a caller-supplied digest is a 422 (security F-1).
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.model_providers_router import (
    failure,
    read_body,
    require_if_revision,
    resolve_scope,
)
from app.extensions.manifest import ManifestInvalid, parse_manifest
from app.mcp.provision import Provisioner
from app.mcp.connection_keys import (
    CONNECTIONS_KEY,
    McpRefusal,
    POLICY_KEY,
    PUT_FIELDS,
    find,
    read_connections,
    validate_record,
)
from app.mcp.runtime import project_reason
from app.settings.store import StaleRevision

router = APIRouter(prefix="/mcp", tags=["mcp"])

#: Both keys this module resolves; resolving one the catalog lacks raises.
MCP_KEYS: tuple[str, ...] = (CONNECTIONS_KEY, POLICY_KEY)


def keys_registered(app: Any) -> bool:
    """This module is inert unless its catalog is installed (F-066-AC-1 guard).

    ``create_app()`` defaults to ``DEFAULT_SETTING_KEYS = ()``; resolving an
    unregistered key raises ``UnknownSettingKey``, so every *automatic* edge (boot
    apply, ``/healthz``) asks the catalog first — the ``_models_health`` pattern at
    ``server.py:200-203``. Without it a module that adds keys makes the whole
    service unbootable for every other module's suite (evidence audit
    REGRESSION_BOOT_UNGUARDED_KEY).
    """
    registry = getattr(app.state, "settings_registry", None)
    if registry is None:
        return False
    keys = {spec.key for spec in registry}
    return all(key in keys for key in MCP_KEYS)


def _settings(request: Request) -> Any:
    if not keys_registered(request.app):
        raise HTTPException(status_code=503, detail={"code": "not_registered"})
    return request.app.state.settings


def _runtime(request: Request) -> Any:
    return request.app.state.mcp_connections


def _policy_rules(request: Request) -> list[dict]:
    from app.mcp.policy import rules_of

    rv = _settings(request).resolve(key="mcp.policy", scope="global", scope_id="")
    return rules_of(rv.value if isinstance(rv.value, dict) else {})


def refuse(code: str, *, field: str | None = None, connection_id: str | None = None) -> JSONResponse:
    body = McpRefusal(code, field=field, connection_id=connection_id).as_dict()
    return JSONResponse(status_code=422, content=body)


def _record_refusal(exc: McpRefusal, connection_id: str) -> JSONResponse:
    """A malformed stored record is a 422 refusal, never an unhandled 500 (M-11)."""
    body = exc.as_dict()
    body.setdefault("connection_id", connection_id)
    return JSONResponse(status_code=422, content=body)


def _manifest_view(value: Any) -> dict[str, Any] | None:
    if hasattr(value, "model_dump"):
        data = value.model_dump(mode="json")
    elif isinstance(value, dict):
        data = dict(value)
    else:
        return None
    if not isinstance(data, dict):
        return None
    # ``restart`` is a validated tuning field: the F-064 boundary oracle varies
    # it on a valid body manifest. The spawn identity (argv, env, command, id,
    # transport, permissions) must match the loaded manifest exactly (M-12).
    data.pop("restart", None)
    return data


def _manifest_matches(entry: Any, parsed: Any, provided: Any, runtime: Any) -> bool:
    loaded_view = _manifest_view(getattr(entry, "manifest", None))
    provided_view = _manifest_view(parsed)
    if loaded_view is not None and provided_view is not None:
        return loaded_view == provided_view
    import hashlib

    raw = json.dumps(provided, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest() == runtime.digest_of(entry)


def _state_of(state: str) -> str:
    """The wire state: the registry's ``healthy`` is ``running`` to the UI."""
    return "running" if state == "healthy" else state


def _item(
    runtime: Any,
    record: dict[str, Any],
    entry: Any,
    revision: int,
    gate_reason: str | None = None,
) -> dict[str, Any]:
    registry = getattr(runtime, "registry", None)
    live = registry.server(record["id"]) if registry is not None else None
    message = None
    if live is not None:
        detail = live.detail or {}
        state = _state_of(live.state)
        tools_count = len(live.tools)
        restarts = live.restarts
        reason = detail.get("reason") or gate_reason
        last_error = detail.get("error")
        # The registry's own sentence for the failure: which binary is absent and
        # what installs it. Without it the row shows a bare reason code and the
        # person has nothing to act on (F-066 keeps ``reason`` a closed set).
        message = detail.get("hint")
    else:
        state = "declared"
        tools_count = 0
        restarts = 0
        reason = gate_reason
        last_error = runtime.last_error.get(record["id"])
    reason = project_reason(reason)  # closed reason set (F-066), design L29
    return {
        "id": record["id"],
        "name": record["name"],
        "level": getattr(entry, "level", None),
        "enabled": record["enabled"],
        "manifest_sha256": record["manifest_sha256"],
        "state": state,
        "tools_count": tools_count,
        "restarts": restarts,
        "reason": reason,
        "last_error": last_error,
        "message": message,
        "revision": revision,
    }


@router.get("/connections")
def list_connections(request: Request, scope: str = "global", scope_id: str = "") -> JSONResponse:
    ctx = resolve_scope(request, {"scope": scope, "scope_id": scope_id})
    runtime = _runtime(request)
    records, revision = read_connections(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    loaded = runtime.loaded()
    valid: list[dict[str, Any]] = []
    for raw in records:
        try:
            record = validate_record(raw, label="connections")
        except McpRefusal:
            continue
        valid.append(record)
    # A manifest that is declared but never opted in is still a connection: it
    # surfaces with ``enabled=false`` (F-064 list contract), digest from the report.
    stored = {record["id"] for record in valid}
    for ident, entry in loaded.items():
        if ident in stored:
            continue
        declared = {
            "id": ident,
            "name": str(getattr(entry, "name", None) or ident),
            "enabled": False,
            "manifest_sha256": runtime.digest_of(entry),
        }
        valid.append(declared)
    _, rejected = runtime.refusals(valid, _policy_rules(request))
    reasons = {row["id"]: row["decision"] for row in rejected}
    items = [
        _item(runtime, record, loaded.get(record["id"]), revision, reasons.get(record["id"]))
        for record in valid
    ]
    # A refused row carries a closed reason code, so the explanation travels on
    # the row; since ADR-012's bound was removed the only refusals left are an
    # unknown id, a duplicate, or a server the operator never opted into.
    notes = {row["id"]: row.get("message") for row in rejected if row.get("message")}
    for item in items:
        if not item.get("message") and item["id"] in notes:
            item["message"] = notes[item["id"]]
    etag = f'"{revision}"'
    return JSONResponse(
        status_code=200,
        content={
            "items": items,
            "revision": revision,
            "etag": etag,
            "rejected": rejected,
        },
        headers={"ETag": etag},
    )


@router.get("/connections/{connection_id}")
def get_connection(connection_id: str, request: Request) -> JSONResponse:
    ctx = resolve_scope(request, {})
    runtime = _runtime(request)
    records, revision = read_connections(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    index = find(records, connection_id)
    if index < 0:
        raise HTTPException(status_code=404, detail={"code": "unknown_connection", "id": connection_id})
    try:
        record = validate_record(records[index], label="connections")
    except McpRefusal as exc:
        return _record_refusal(exc, connection_id)
    entry = runtime.loaded().get(connection_id)
    return JSONResponse(status_code=200, content={"item": _item(runtime, record, entry, revision)})


@router.put("/connections/{connection_id}")
async def put_connection(connection_id: str, request: Request) -> JSONResponse:
    body = await read_body(request)
    unknown = sorted(set(body) - PUT_FIELDS)
    if unknown:
        return refuse("unknown_field", field=unknown[0], connection_id=connection_id)
    ctx = resolve_scope(request, body)
    runtime = _runtime(request)
    provided = body.get("manifest")
    parsed_manifest = None
    if provided is not None:
        try:
            parsed_manifest = parse_manifest(json.dumps(provided).encode("utf-8"), suffix=".json")
        except ManifestInvalid as exc:
            return refuse(exc.reason_code, field=exc.field, connection_id=connection_id)
    entry = runtime.loaded().get(connection_id)
    if entry is None:
        # An id the loader never reported is not a connection: a body manifest can
        # never conjure one into existence (security M18-1).
        raise HTTPException(status_code=404, detail={"code": "unknown_connection", "id": connection_id})
    if parsed_manifest is not None and not _manifest_matches(entry, parsed_manifest, provided, runtime):
        return refuse("manifest_mismatch", field="manifest", connection_id=connection_id)
    try:
        if_revision = require_if_revision(request, body)
    except HTTPException as exc:
        raise exc
    records, revision = read_connections(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    index = find(records, connection_id)
    current = None
    if index >= 0:
        try:
            current = validate_record(records[index], label="connections")
        except McpRefusal as exc:
            return _record_refusal(exc, connection_id)
    enabled = body.get("enabled", current["enabled"] if current else False)
    if not isinstance(enabled, bool):
        return refuse("invalid_type", field="enabled", connection_id=connection_id)
    if "name" in body:
        name = body["name"]
    else:
        name = current["name"] if current else connection_id
    if not isinstance(name, str) or not name.strip():
        return refuse("invalid_type", field="name", connection_id=connection_id)
    # The pin is the loader's own digest for the bytes it actually parsed. A body
    # ``manifest`` was validated above and matched against the loaded manifest
    # (M-12), then discarded: it is never stored and never becomes argv
    # (security M18-1).
    digest = runtime.digest_of(entry)
    record = {
        "id": connection_id,
        "name": name,
        "enabled": enabled,
        "manifest_sha256": digest,
    }
    updated = [dict(item) for item in records]
    if index >= 0:
        updated[index] = record
    else:
        updated.append(record)
    try:
        result = _settings(request).put(
            key=CONNECTIONS_KEY,
            scope=ctx.scope,
            scope_id=ctx.scope_id,
            value=updated,
            if_revision=if_revision,
        )
    except StaleRevision:
        raise HTTPException(status_code=409, detail={"code": "stale_revision", "field": "if_revision"}) from None
    except Exception as exc:  # noqa: BLE001 - store refusals keep their wire answer
        raise failure(exc) from None
    revision = int(getattr(result, "revision", revision + 1) or 0)
    etag = getattr(result, "etag", f'"{revision}"')
    # Spawn input is the global layer, whatever scope the write targeted (M18-3).
    applied = runtime.apply(*runtime.spawn_input())
    return JSONResponse(
        status_code=200,
        content={
            "item": _item(runtime, record, entry, revision),
            "revision": revision,
            "etag": etag,
            "applied": connection_id in applied,
        },
        headers={"ETag": etag},
    )


@router.delete("/connections/{connection_id}")
def delete_connection(connection_id: str, request: Request) -> JSONResponse:
    ctx = resolve_scope(request, {})
    body: dict[str, Any] = {"if_revision": request.query_params.get("if_revision")}
    if body["if_revision"] is None:
        body.pop("if_revision")
    try:
        if_revision = require_if_revision(request, body)
    except HTTPException as exc:
        raise exc
    records, _revision = read_connections(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    index = find(records, connection_id)
    if index < 0:
        raise HTTPException(status_code=404, detail={"code": "unknown_connection", "id": connection_id})
    updated = [dict(item) for item in records if item.get("id") != connection_id]
    try:
        _settings(request).put(
            key=CONNECTIONS_KEY,
            scope=ctx.scope,
            scope_id=ctx.scope_id,
            value=updated,
            if_revision=if_revision,
        )
    except StaleRevision:
        raise HTTPException(status_code=409, detail={"code": "stale_revision", "field": "if_revision"}) from None
    runtime = _runtime(request)
    runtime.apply(*runtime.spawn_input())  # the global layer is the spawn set (M18-3)
    return JSONResponse(status_code=204, content=None)


def _policy_rules_of(app: Any) -> list[dict]:
    from app.mcp.policy import rules_of

    rv = app.state.settings.resolve(key="mcp.policy", scope="global", scope_id="")
    return rules_of(rv.value if isinstance(rv.value, dict) else {})


def health_rows(app: Any) -> list[dict[str, Any]]:
    """``/healthz`` ``mcp.connections``: the same projection, one row per connection."""
    if not keys_registered(app):
        return []
    runtime = app.state.mcp_connections
    records, _revision = read_connections(app.state.settings, scope="global", scope_id="")
    loaded = runtime.loaded()
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in records:
        try:
            record = validate_record(raw, label="connections")
        except McpRefusal:
            continue
        rows.append(record)
        seen.add(record["id"])
    for ident, entry in loaded.items():
        if ident in seen:
            continue
        rows.append(
            {
                "id": ident,
                "name": str(getattr(entry, "name", None) or ident),
                "enabled": False,
                "manifest_sha256": runtime.digest_of(entry),
            }
        )
    _, rejected = runtime.refusals(rows, _policy_rules_of(app))
    reasons = {row["id"]: row["decision"] for row in rejected}
    out: list[dict[str, Any]] = []
    for record in rows:
        item = _item(runtime, record, loaded.get(record["id"]), 0, reasons.get(record["id"]))
        out.append(
            {
                "id": item["id"],
                "state": item["state"],
                "restarts": item["restarts"],
                "reason": item["reason"],
                "enabled": item["enabled"],
            }
        )
    return out


# -- provisioning (F-048): the third-party launchers, downloaded on request ----

_provisioner = Provisioner()


@router.get("/provision")
def read_provision(_request: Request) -> JSONResponse:
    """The live job (or the last one), for the panel's poll."""
    return JSONResponse(status_code=200, content=Provisioner.summary(_provisioner.latest()))


@router.post("/provision")
def start_provision(_request: Request) -> JSONResponse:
    """Start (or join) the one job that fetches uv, the tools, Node and Chromium."""
    job = _provisioner.start()
    return JSONResponse(status_code=202, content=Provisioner.summary(job))


@router.get("/provision/{job_id}")
def read_provision_job(job_id: str, _request: Request) -> JSONResponse:
    job = _provisioner.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail={"code": "unknown_provision_job"})
    return JSONResponse(status_code=200, content=Provisioner.summary(job))


@router.post("/provision/{job_id}/retry")
def retry_provision(job_id: str, _request: Request) -> JSONResponse:
    """Run the job again after a failure; steps already on disk are skipped."""
    job = _provisioner.retry(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail={"code": "unknown_provision_job"})
    return JSONResponse(status_code=202, content=Provisioner.summary(job))
