"""``/agents`` routes (M-028): role catalog now, profiles/prompts in the next waves.

Wave 1 ships ``GET /agents/roles`` — every catalog role with its default prompt
ref and the effective model-binding state of the caller's scope. The role list
comes from :mod:`app.agents.catalog` only (never a second table); the route is
mounted behind the single settings token gate in ``app.api.server`` (401 before
any statement) and answers 503 ``not_registered`` until ``models.bindings`` is
in the shipped catalog, so the default app (``DEFAULT_SETTING_KEYS == ()``)
stays bootable.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.agents import catalog
from app.api.model_providers_router import layer_revision, resolve_scope
from app.llm.factory import binding_usable
from app.models.bindings import read_bindings, read_providers
from app.models.model_keys import BINDINGS_KEY

router = APIRouter(tags=["agents"])


def _store(request: Request) -> Any:
    """The effective settings store; 503 until the keys this route reads are declared."""
    registry = getattr(request.app.state, "settings_registry", None)
    keys = {spec.key for spec in registry} if registry is not None else set()
    if BINDINGS_KEY not in keys:
        raise HTTPException(
            status_code=503,
            detail={"code": "not_registered", "key": BINDINGS_KEY},
        )
    return request.app.state.settings


def _binding_view(bindings: dict[str, Any], by_id: dict[Any, Any], role: str) -> dict[str, Any]:
    """``{bound, provider_id, model}``: ``bound`` means usable, not merely present."""
    entry = bindings.get(role)
    if not isinstance(entry, dict):
        return {"bound": False, "provider_id": None, "model": None}
    return {
        "bound": binding_usable(entry, by_id),
        "provider_id": entry.get("provider_id"),
        "model": entry.get("model"),
    }


def list_roles(request: Request) -> JSONResponse:
    """F-094-AC-7: the 5-role catalog, its LLM readiness and its binding state."""
    store = _store(request)
    ctx = resolve_scope(request, {})
    bindings, _ = read_bindings(store, scope=ctx.scope, scope_id=ctx.scope_id)
    providers, _ = read_providers(store, scope=ctx.scope, scope_id=ctx.scope_id)
    by_id = {item.get("id"): item for item in providers if isinstance(item, dict)}
    rows = [
        {
            "role": entry.role,
            "uses_llm": entry.uses_llm,
            "mcp_policy_role": entry.mcp_policy_role,
            "prompt_id": entry.prompt_id,
            "prompt_version": entry.prompt_version,
            "binding": _binding_view(bindings, by_id, entry.role),
        }
        for entry in catalog.CATALOG
    ]
    missing = [
        entry.role
        for entry in catalog.CATALOG
        if entry.uses_llm and not binding_usable(bindings.get(entry.role), by_id)
    ]
    revision = layer_revision(request, ctx, BINDINGS_KEY)
    etag = f'"{revision}"'
    return JSONResponse(
        status_code=200,
        content={
            "roles": rows,
            "missing_roles": missing,
            "revision": revision,
            "etag": etag,
            "scope": ctx.scope,
            "scope_id": ctx.scope_id,
        },
        headers={"ETag": etag},
    )


router.add_api_route("/agents/roles", list_roles, methods=["GET"])
