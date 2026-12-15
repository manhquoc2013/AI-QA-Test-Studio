"""Bounded connection test route (M-016 / F-058).

``POST /models/providers/{id}/test`` answers in at most 5 s with one of the five
probe codes, caches for 60 s keyed on the provider's revision, and never echoes
the credential, the endpoint or the request (TM-4/F-058-AC-5). ``?refresh=true``
spends one more request; the write path is untouched, so a probe adds no row and
no audit entry (F-058-AC-6).
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.api.model_providers_router import resolve_scope
from app.models.bindings import read_providers
from app.models.model_catalog import ModelList, list_provider_models
from app.models.provider_probe import (
    ProbeCache,
    ProbeResult,
    probe_provider,
    provider_cache_key,
)

router = APIRouter(tags=["models"])


def _cache(request: Request) -> ProbeCache:
    cache = getattr(request.app.state, "probe_cache", None)
    if cache is None:
        cache = ProbeCache()
        request.app.state.probe_cache = cache
    return cache


@router.post("/providers/{provider_id}/test")
async def test_provider(
    provider_id: str, request: Request, refresh: bool = False
) -> JSONResponse:
    ctx = resolve_scope(request, {})
    providers, revision = read_providers(
        request.app.state.settings, scope=ctx.scope, scope_id=ctx.scope_id
    )
    provider = next(
        (item for item in providers if item.get("id") == provider_id),
        None,
    )
    if provider is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "not_found",
                "key": "models.providers",
                "scope": ctx.scope,
                "scope_id": ctx.scope_id,
                "id": provider_id,
            },
        )
    key = provider_cache_key(
        scope=ctx.scope,
        scope_id=ctx.scope_id,
        provider_id=provider_id,
        revision=revision,
        provider=provider,
    )
    cache = _cache(request)
    if not refresh:
        cached = cache.get(key)
        if cached is not None:
            body = cached.as_dict()
            body["cached"] = True
            return JSONResponse(status_code=200, content=body)
    result: ProbeResult = await run_in_threadpool(probe_provider, provider)
    cache.put(key, result)
    body = result.as_dict()
    body["cached"] = False
    return JSONResponse(status_code=200, content=body)


@router.get("/providers/{provider_id}/models")
async def provider_models(provider_id: str, request: Request) -> JSONResponse:
    """The catalogue the provider itself lists, so the form offers real ids.

    Reads the stored record (the key lives in the keyring), spends one bounded
    request, and answers with the same six codes the connection probe uses —
    a refused catalogue is data, never a 500.
    """
    ctx = resolve_scope(request, {})
    providers, _revision = read_providers(
        request.app.state.settings, scope=ctx.scope, scope_id=ctx.scope_id
    )
    provider = next(
        (item for item in providers if item.get("id") == provider_id),
        None,
    )
    if provider is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "not_found",
                "key": "models.providers",
                "scope": ctx.scope,
                "scope_id": ctx.scope_id,
                "id": provider_id,
            },
        )
    listed: ModelList = await run_in_threadpool(list_provider_models, provider)
    return JSONResponse(status_code=200, content=listed.as_dict())
