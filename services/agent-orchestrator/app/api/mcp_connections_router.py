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
from app.extensions.manifest import ManifestInvalid, manifest_sha256, parse_manifest
from app.mcp.connection_keys import (
    BODY_FIELDS,
    CONNECTIONS_KEY,
    McpRefusal,
    find,
    read_connections,
    validate_record,
)
from app.mcp.runtime import NOT_STARTED_DECISIONS
from app.settings.store import StaleRevision

router = APIRouter(prefix="/mcp", tags=["mcp"])


def _settings(request: Request) -> Any:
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
    if live is not None:
        state = _state_of(live.state)
        tools_count = len(live.tools)
        restarts = live.restarts
        reason = (live.detail or {}).get("reason") or gate_reason
        last_error = (live.detail or {}).get("error")
    else:
        state = "declared"
        tools_count = 0
        restarts = 0
        reason = "not_loaded" if entry is None else gate_reason
        last_error = runtime.last_error.get(record["id"])
    if reason in NOT_STARTED_DECISIONS:  # a registry refusal, not a record reason
        reason = "not_started"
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
    etag = f'"{revision}"'
    return JSONResponse(
        status_code=200,
        content={"items": items, "revision": revision, "etag": etag, "rejected": rejected},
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
    record = validate_record(records[index], label="connections")
    entry = runtime.loaded().get(connection_id)
    return JSONResponse(status_code=200, content={"item": _item(runtime, record, entry, revision)})


@router.put("/connections/{connection_id}")
async def put_connection(connection_id: str, request: Request) -> JSONResponse:
    body = await read_body(request)
    unknown = sorted(set(body) - BODY_FIELDS)
    if unknown:
        return refuse("unknown_field", field=unknown[0], connection_id=connection_id)
    ctx = resolve_scope(request, body)
    runtime = _runtime(request)
    provided = body.get("manifest")
    if provided is not None:
        try:
            parse_manifest(json.dumps(provided).encode("utf-8"), suffix=".json")
        except ManifestInvalid as exc:
            return refuse(exc.reason_code, field=exc.field, connection_id=connection_id)
    entry = runtime.loaded().get(connection_id)
    if entry is None and provided is None:
        raise HTTPException(status_code=404, detail={"code": "unknown_connection", "id": connection_id})
    try:
        if_revision = require_if_revision(request, body)
    except HTTPException as exc:
        raise exc
    records, revision = read_connections(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    index = find(records, connection_id)
    current = validate_record(records[index], label="connections") if index >= 0 else None
    enabled = body.get("enabled", current["enabled"] if current else False)
    if not isinstance(enabled, bool):
        return refuse("invalid_type", field="enabled", connection_id=connection_id)
    name = body.get("name") or (current["name"] if current else connection_id)
    if not isinstance(name, str) or not name.strip():
        return refuse("invalid_type", field="name", connection_id=connection_id)
    digest = runtime.digest_of(entry) if entry is not None else ""
    if provided is not None:
        # The caller supplies content, never a digest: the pin is computed here.
        body_bytes = json.dumps(provided, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = manifest_sha256(body_bytes)
        from app.mcp.runtime import spec_of

        runtime.set_override(
            connection_id,
            digest=digest,
            spec={**spec_of(provided), "id": connection_id,
                  "level": getattr(entry, "level", None) if entry is not None else None},
        )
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
    applied = runtime.apply(updated, _policy_rules(request))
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
    _runtime(request).apply(updated, _policy_rules(request))
    return JSONResponse(status_code=204, content=None)


def _policy_rules_of(app: Any) -> list[dict]:
    from app.mcp.policy import rules_of

    rv = app.state.settings.resolve(key="mcp.policy", scope="global", scope_id="")
    return rules_of(rv.value if isinstance(rv.value, dict) else {})


def health_rows(app: Any) -> list[dict[str, Any]]:
    """``/healthz`` ``mcp.connections``: the same projection, one row per connection."""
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
