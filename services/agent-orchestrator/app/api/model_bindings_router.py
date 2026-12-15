"""Role -> model bindings HTTP routes (M-016 / F-059): one whole map.

``GET /models/bindings`` returns ``{bindings, revision, etag, missing_roles}``
with ``null`` for an unbound role; ``PUT`` writes ``{bindings, if_revision}`` and
**replaces** the map, so a ``null`` entry (or a role left out) is the unbind path.
Both routes are mounted behind the settings token gate in ``app.api.server``.

``GET /models/bindings/resolve?role=`` is the read-only projection of what a role
would call (design DR-7): it reuses :func:`app.llm.binding_resolver.resolve_binding`
so it cannot drift from the factory, and it returns the ref object — never the
resolved value, so an authenticated read never reaches the keyring.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.model_providers_router import (
    failure,
    layer_revision,
    read_body,
    require_if_revision,
    resolve_scope,
)
from app.llm.binding_resolver import ModelNotConfigured, resolve_binding
from app.models.bindings import (
    ROLES,
    missing_roles,
    plain_map,
    read_bindings,
    read_providers,
    validate_binding_map,
)
from app.models.model_keys import BINDINGS_KEY
from app.settings.registry import SettingValueError

router = APIRouter(tags=["models"])


def _store(request: Request) -> Any:
    return request.app.state.settings


def _view(bindings: dict[str, Any], revision: int) -> dict[str, Any]:
    """Every role, in the pinned order, ``null`` when unbound."""
    return {
        "bindings": {role: bindings.get(role) for role in ROLES},
        # The pinned role vocabulary travels with the map, so a client renders
        # whatever roles the service defines instead of keeping its own copy.
        "roles": list(ROLES),
        "revision": revision,
        "etag": f'"{revision}"',
        "missing_roles": missing_roles(bindings),
    }


@router.get("/bindings")
async def get_bindings(request: Request) -> JSONResponse:
    """The effective map, with the *layer's* revision as the write precondition.

    The value comes from the ladder (an inherited global map is visible), but
    ``revision``/``ETag`` describe the exact ``(key, scope, scope_id)`` row the
    ``PUT`` will CAS, so a scoped read -> write cycle cannot livelock on 409.
    """
    ctx = resolve_scope(request, {})
    bindings, _ = read_bindings(_store(request), scope=ctx.scope, scope_id=ctx.scope_id)
    revision = layer_revision(request, ctx, BINDINGS_KEY)
    etag = f'"{revision}"'
    body = _view(bindings, revision)
    body["scope"] = ctx.scope
    body["scope_id"] = ctx.scope_id
    return JSONResponse(status_code=200, content=body, headers={"ETag": etag})


@router.put("/bindings")
async def put_bindings(request: Request) -> JSONResponse:
    """Validate the whole map, then one compare-and-set write."""
    body = await read_body(request)
    ctx = resolve_scope(request, body)
    if_revision = require_if_revision(request, body)
    providers, _ = read_providers(_store(request), scope=ctx.scope, scope_id=ctx.scope_id)
    try:
        validated = validate_binding_map(body.get("bindings"), providers)
    except SettingValueError as exc:
        raise failure(exc) from None
    value = plain_map(validated)
    try:
        result = _store(request).put(
            key=BINDINGS_KEY,
            scope=ctx.scope,
            scope_id=ctx.scope_id,
            value=value,
            if_revision=if_revision,
        )
    except Exception as exc:  # noqa: BLE001 - mapped to its wire answer below
        raise failure(exc) from None
    view = _view(value, result.revision)
    view["etag"] = result.etag
    return JSONResponse(status_code=200, content=view, headers={"ETag": result.etag})


@router.get("/bindings/resolve")
async def resolve_role(request: Request, role: str) -> JSONResponse:
    """What ``role`` would call right now; the ref stays a ref (no keyring read)."""
    ctx = resolve_scope(request, {})
    try:
        resolved = resolve_binding(
            _store(request), role, scope=ctx.scope, scope_id=ctx.scope_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "unknown_role", "message": str(exc)}) from None
    except ModelNotConfigured as exc:
        status = 404 if exc.code == "binding_unbound" else 422
        raise HTTPException(
            status_code=status,
            detail={"code": exc.code, "role": exc.role, "message": str(exc)},
        ) from None

    def _one(item: Any) -> dict[str, Any]:
        return {
            "provider_id": item.provider_id,
            "kind": item.kind,
            "base_url": item.base_url,
            "model": item.model,
            "max_tokens": item.max_tokens,
            "timeout": item.timeout,
            "secret_ref": {"$secret": f"{item.secret_ref.split('://', 1)[0]}://***"},
        }

    body = _one(resolved)
    body["role"] = resolved.role
    body["fallback"] = _one(resolved.fallback) if resolved.fallback is not None else None
    return JSONResponse(status_code=200, content=body)
