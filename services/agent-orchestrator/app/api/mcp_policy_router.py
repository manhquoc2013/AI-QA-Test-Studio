"""``/mcp`` policy and tool routes (F-065): policy, catalogue, simulate, call.

Context is server-bound (security F-2): a role enters only through
``runtime.begin_run(role)``; a wire ``role`` that cannot be verified is refused.
``simulate`` holds no registry or client handle (security F-3), so no frame can
reach a child from it.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.api.model_providers_router import failure, read_body, require_if_revision, resolve_scope
from app.mcp import gateway
from app.mcp.connection_keys import POLICY_KEY, McpRefusal, read_policy
from app.mcp.globs import is_valid_rule_id, is_valid_tool_name, split_target
from app.mcp.policy import evaluate, rules_of, validate_policy, visible_tools
from app.mcp.tool_calling import record_call, release_budget
from app.settings.store import StaleRevision

router = APIRouter(prefix="/mcp", tags=["mcp"])

SIMULATE_FIELDS = frozenset({"role", "run_id", "tools", "calls_used", "payloads"})
CALL_FIELDS = frozenset({"connection", "tool", "arguments", "run_id", "role"})


def _settings(request: Request) -> Any:
    from app.api.mcp_connections_router import keys_registered

    if not keys_registered(request.app):
        raise HTTPException(status_code=503, detail={"code": "not_registered"})
    return request.app.state.settings


def _refuse(code: str, *, field: str | None = None) -> JSONResponse:
    return JSONResponse(status_code=422, content={"code": code, "field": field})


def _identity(request: Request, run_id: Any, role: Any) -> tuple[str | None, str | None]:
    """Resolve the bound role; an unverifiable claim is a 403, never a grant."""
    runs = request.app.state.mcp_runs
    if run_id is None:
        if role is not None:
            raise HTTPException(status_code=403, detail={"code": "role_mismatch"})
        return None, None
    bound = runs.role_for(run_id)
    if bound is None:
        raise HTTPException(status_code=403, detail={"code": "unknown_run"})
    if role is not None and role != bound:
        raise HTTPException(status_code=403, detail={"code": "role_mismatch"})
    return str(run_id), bound


def _catalogue(runtime: Any) -> list[tuple[str, str]]:
    registry = getattr(runtime, "registry", None)
    pairs: list[tuple[str, str]] = []
    if registry is None:
        return pairs
    for record in registry.list_servers():
        for name in record.tools:
            split = split_target(name)
            if split is not None:
                pairs.append(split)
            else:
                pairs.append((record.id, str(name)))
    return pairs


def _declared(runtime: Any) -> list[tuple[str, str]]:
    """``simulate``'s default corpus: the registry's known catalogue, no child read.

    ``McpManifest`` forbids extra fields, so the load report carries no tool list;
    the only declared tool source is the registry catalogue (or tools supplied
    explicitly in the request body).
    """
    return _catalogue(runtime)


@router.get("/policy")
def get_policy(request: Request) -> JSONResponse:
    ctx = resolve_scope(request, {})
    value, revision = read_policy(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    etag = f'"{revision}"'
    return JSONResponse(
        status_code=200,
        content={"value": value, "revision": revision, "etag": etag},
        headers={"ETag": etag},
    )


@router.put("/policy")
async def put_policy(request: Request) -> JSONResponse:
    body = await read_body(request)
    unknown = sorted(set(body) - {"value", "rules", "if_revision", "scope", "scope_id"})
    if unknown:
        return _refuse("unknown_field", field=unknown[0])
    try:
        raw_value = body.get("value")
        if raw_value is None and isinstance(body.get("rules"), list):
            raw_value = {"version": 1, "rules": body["rules"]}
        value = validate_policy(raw_value)
    except McpRefusal as exc:
        return JSONResponse(status_code=422, content=exc.as_dict())
    ctx = resolve_scope(request, body)
    # Design L19: one CAS contract on the whole surface — a write without
    # ``if_revision`` is refused, exactly as on the connections route (review S4).
    if_revision = require_if_revision(request, body)
    try:
        result = _settings(request).put(
            key=POLICY_KEY,
            scope=ctx.scope,
            scope_id=ctx.scope_id,
            value=value,
            if_revision=if_revision,
        )
    except StaleRevision:
        raise HTTPException(status_code=409, detail={"code": "stale_revision", "field": "if_revision"}) from None
    except Exception as exc:  # noqa: BLE001 - a store refusal keeps its wire answer
        raise failure(exc) from None
    revision = int(getattr(result, "revision", 0) or 0)
    etag = getattr(result, "etag", f'"{revision}"')
    runtime = request.app.state.mcp_connections
    runtime.apply(*runtime.spawn_input())
    return JSONResponse(
        status_code=200,
        content={"value": value, "revision": revision, "etag": etag},
        headers={"ETag": etag},
    )


@router.get("/tools")
def get_tools(request: Request, run_id: str | None = None, role: str | None = None) -> JSONResponse:
    _bound_run, bound_role = _identity(request, run_id, role)
    ctx = resolve_scope(request, {})
    runtime = request.app.state.mcp_connections
    value, _revision = read_policy(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    rules = rules_of(value)
    if not rules:
        return JSONResponse(status_code=200, content={"items": [], "decisions": [], "reason": "no_policy"})
    decisions = visible_tools(rules, _catalogue(runtime), role=bound_role)
    items = [
        {"connection": row["connection"], "tool": row["tool"]}
        for row in decisions
        if row["decision"] == "allow"
    ]
    return JSONResponse(status_code=200, content={"items": items, "decisions": decisions, "reason": None})


@router.post("/policy/simulate")
async def simulate(request: Request) -> JSONResponse:
    body = await read_body(request)
    unknown = sorted(set(body) - SIMULATE_FIELDS)
    if unknown:
        return _refuse("unknown_field", field=unknown[0])
    run_id, bound_role = _identity(request, body.get("run_id"), body.get("role"))
    ctx = resolve_scope(request, {})
    runtime = request.app.state.mcp_connections
    value, _revision = read_policy(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    rules = rules_of(value)
    targets = _declared(runtime)
    supplied = body.get("tools")
    if supplied is not None:
        targets = []
        for item in supplied if isinstance(supplied, list) else []:
            split = split_target(item)
            if split is not None:
                targets.append(split)
    calls_used = body.get("calls_used")
    used = calls_used if isinstance(calls_used, int) and not isinstance(calls_used, bool) else None
    rows: list[dict[str, Any]] = []
    for connection, tool in targets:
        if not is_valid_rule_id(connection) or not is_valid_tool_name(tool):
            continue
        outcome = evaluate(
            rules,
            connection=connection,
            tool=tool,
            role=bound_role,
            run_id=run_id,
            used=used,
        )
        rows.append(
            {
                "connection": connection,
                "tool": tool,
                "decision": outcome["decision"],
                "reason": outcome["reason"],
                "rule_id": outcome["rule_id"],
            }
        )
    preview = gateway.preview(body.get("payloads"))
    return JSONResponse(
        status_code=200,
        content={"items": rows, "decisions": rows, "reason": None if rules else "no_policy", "result_preview": preview},
    )


@router.post("/tools/call")
async def call_tool(request: Request) -> JSONResponse:
    body = await read_body(request)
    unknown = sorted(set(body) - CALL_FIELDS)
    if unknown:
        return _refuse("unknown_field", field=unknown[0])
    connection = body.get("connection")
    tool = body.get("tool")
    if not isinstance(connection, str) or not is_valid_rule_id(connection):
        return _refuse("invalid_type", field="connection")
    if not is_valid_tool_name(tool):
        # F-4 / design L22: a name outside ``^[A-Za-z0-9_.-]{1,64}$`` is not a
        # tool at all, so it is refused before ``evaluate`` and never reaches the
        # child (security M18-4).
        return _refuse("invalid_type", field="tool")
    run_id, bound_role = _identity(request, body.get("run_id"), body.get("role"))
    ctx = resolve_scope(request, {})
    value, _revision = read_policy(_settings(request), scope=ctx.scope, scope_id=ctx.scope_id)
    rules = rules_of(value)
    runtime = request.app.state.mcp_connections
    registry = getattr(runtime, "registry", None)
    outcome = evaluate(
        rules,
        connection=str(connection),
        tool=str(tool),
        role=bound_role,
        run_id=run_id,
        ledger=request.app.state.mcp_ledger,
    )
    if outcome["decision"] != "allow":
        record_call(
            registry,
            connection=str(connection),
            tool=str(tool),
            ok=False,
            reason=outcome["reason"],
            run_id=run_id,
        )
        return JSONResponse(
            status_code=403,
            content={"code": "denied", "reason": outcome["reason"], "rule_id": outcome["rule_id"]},
        )
    clients = runtime.clients()
    client = clients.get(str(connection))
    if client is None:
        # F-1: evaluate() charged the budget before the live-client check; a
        # connection with no running client never reaches the child, so the
        # unit is refunded exactly like an upstream failure below (the oracle
        # test_call_budget_binds_without_a_run was updated to this semantics).
        release_budget(
            request.app.state.mcp_ledger,
            rules,
            outcome,
            connection=str(connection),
            run_id=run_id,
        )
        record_call(
            registry,
            connection=str(connection),
            tool=str(tool),
            ok=False,
            reason="unknown_tool",
            run_id=run_id,
        )
        raise HTTPException(status_code=404, detail={"code": "unknown_tool", "connection": connection})
    try:
        # H-08: gateway.call blocks up to 30s; keep the event loop free.
        result = await run_in_threadpool(
            gateway.call, client, str(tool), body.get("arguments")
        )
    except gateway.UpstreamFailed as exc:
        release_budget(
            request.app.state.mcp_ledger,
            rules,
            outcome,
            connection=str(connection),
            run_id=run_id,
        )
        record_call(
            registry,
            connection=str(connection),
            tool=str(tool),
            ok=False,
            reason="upstream_failed",
            run_id=run_id,
        )
        return JSONResponse(status_code=502, content=exc.as_dict())
    except Exception:
        release_budget(
            request.app.state.mcp_ledger,
            rules,
            outcome,
            connection=str(connection),
            run_id=run_id,
        )
        raise
    record_call(
        registry,
        connection=str(connection),
        tool=str(tool),
        ok=True,
        run_id=run_id,
    )
    return JSONResponse(status_code=200, content={"result": result})
