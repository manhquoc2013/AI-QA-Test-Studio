"""``/agents`` routes (M-028): role catalog, profiles and prompt refs.

``GET /agents/roles`` lists every catalog role with its effective profile refs
(prompt id/version, policy role) and model-binding state; ``GET|PUT
/agents/profiles`` reads and whole-map-writes the ``agents.profiles`` ladder
(global -> workspace -> project, deepest layer wins, defaults fill gaps). The
role vocabulary comes from :mod:`app.agents.catalog` only; every route is
mounted behind the single settings token gate in ``app.api.server`` (401 before
any statement) and answers 503 ``not_registered`` until its keys are shipped,
so the default app (``DEFAULT_SETTING_KEYS == ()``) stays bootable.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.agents import catalog
from app.agents.profiles import (
    PROFILES_KEY,
    effective_profiles,
    validate_profile_map,
)
from app.api.model_providers_router import (
    failure,
    layer_revision,
    read_body,
    require_if_revision,
    resolve_scope,
)
from app.llm.factory import binding_usable
from app.models.bindings import read_bindings, read_providers
from app.models.model_keys import BINDINGS_KEY
from app.settings.registry import SettingValueError

router = APIRouter(tags=["agents"])


def _registered_keys(request: Request) -> set[str]:
    registry = getattr(request.app.state, "settings_registry", None)
    return {spec.key for spec in registry} if registry is not None else set()


def _require_key(request: Request, key: str) -> Any:
    """The settings store; 503 ``not_registered`` until ``key`` is in the catalog."""
    if key not in _registered_keys(request):
        raise HTTPException(
            status_code=503,
            detail={"code": "not_registered", "key": key},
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
    store = _require_key(request, BINDINGS_KEY)
    _require_key(request, PROFILES_KEY)
    ctx = resolve_scope(request, {})
    bindings, _ = read_bindings(store, scope=ctx.scope, scope_id=ctx.scope_id)
    providers, _ = read_providers(store, scope=ctx.scope, scope_id=ctx.scope_id)
    by_id = {item.get("id"): item for item in providers if isinstance(item, dict)}
    effective, _rev, _etag = effective_profiles(
        store, project_id=ctx.project_id, workspace_id=ctx.workspace_id
    )
    rows = []
    for entry in catalog.CATALOG:
        profile = effective.get(entry.role) if entry.uses_llm else None
        rows.append(
            {
                "role": entry.role,
                "uses_llm": entry.uses_llm,
                "mcp_policy_role": (
                    profile.get("mcp_policy_role")
                    if isinstance(profile, dict) and profile.get("mcp_policy_role")
                    else entry.mcp_policy_role
                ),
                "prompt_id": profile.get("prompt_id") if isinstance(profile, dict) else None,
                "prompt_version": (
                    profile.get("prompt_version") if isinstance(profile, dict) else None
                ),
                "binding": _binding_view(bindings, by_id, entry.role),
            }
        )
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


def _profiles_view(
    request: Request, ctx: Any, *, revision: int, etag: str | None = None
) -> dict[str, Any]:
    store = request.app.state.settings
    profiles, _layer_rev, _layer_etag = effective_profiles(
        store, project_id=ctx.project_id, workspace_id=ctx.workspace_id
    )
    return {
        "profiles": profiles,
        "roles": list(catalog.LLM_ROLES),
        "revision": revision,
        "etag": etag if etag else f'"{revision}"',
        "scope": ctx.scope,
        "scope_id": ctx.scope_id,
    }


def get_profiles(request: Request) -> JSONResponse:
    """The effective ``agents.profiles`` map at the requested scope."""
    _require_key(request, PROFILES_KEY)
    ctx = resolve_scope(request, {})
    revision = layer_revision(request, ctx, PROFILES_KEY)
    body = _profiles_view(request, ctx, revision=revision)
    return JSONResponse(status_code=200, content=body, headers={"ETag": body["etag"]})


async def put_profiles(request: Request) -> JSONResponse:
    """Validate the whole map, then one compare-and-set write (one audit row)."""
    store = _require_key(request, PROFILES_KEY)
    body = await read_body(request)
    ctx = resolve_scope(request, body)
    if_revision = require_if_revision(request, body)
    raw = body.get("profiles")
    try:
        validated = validate_profile_map(raw)
    except SettingValueError as exc:
        raise failure(exc) from None
    try:
        result = store.put(
            key=PROFILES_KEY,
            scope=ctx.scope,
            scope_id=ctx.scope_id,
            value=validated,
            if_revision=if_revision,
        )
    except Exception as exc:  # noqa: BLE001 - mapped onto its typed wire answer
        raise failure(exc) from None
    view = _profiles_view(request, ctx, revision=result.revision, etag=result.etag)
    return JSONResponse(status_code=200, content=view, headers={"ETag": result.etag})


router.add_api_route("/agents/roles", list_roles, methods=["GET"])
router.add_api_route("/agents/profiles", get_profiles, methods=["GET"])
router.add_api_route("/agents/profiles", put_profiles, methods=["PUT"])
