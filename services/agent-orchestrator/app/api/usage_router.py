"""Usage HTTP routes (M-029 / F-096, F-097): ``GET /usage/summary`` and ``/usage/budget``.

The token gate is attached once at the mount in ``app.api.server`` (so a 401 is
raised before any route body runs a statement, TM-1). Both routes mirror
``agents_router._require_key``: a bare ``create_app()`` (``DEFAULT_SETTING_KEYS ==
()``) still boots and answers 503 ``not_registered`` before reading the ledger;
the shipped catalog with no rows applies defaults (unlimited budget), never 503.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from app.llm.usage import MAX_COST_KEY, MAX_TOKENS_KEY, budget_status, summary

router = APIRouter(tags=["usage"])

#: Both budget keys must be registered before either route may read the ledger.
_USAGE_KEYS: tuple[str, ...] = (MAX_TOKENS_KEY, MAX_COST_KEY)


def _registered_keys(request: Request) -> set[str]:
    registry = getattr(request.app.state, "settings_registry", None)
    return {spec.key for spec in registry} if registry is not None else set()


def _require_usage_keys(request: Request) -> Any:
    """The settings store; 503 ``not_registered`` until both usage keys exist."""
    registered = _registered_keys(request)
    for key in _USAGE_KEYS:
        if key not in registered:
            raise HTTPException(
                status_code=503,
                detail={"code": "not_registered", "key": key},
            )
    return request.app.state.settings


@router.get("/usage/summary")
def get_usage_summary(
    request: Request,
    project_id: str | None = Query(default=None),
    run_id: str | None = Query(default=None),
    role: str | None = Query(default=None),
) -> dict[str, Any]:
    """Aggregated usage over the ledger; parameterised, content-free (AC-4)."""
    _require_usage_keys(request)
    return summary(
        request.app.state.connection,
        project_id=project_id,
        run_id=run_id,
        role=role,
    )


@router.get("/usage/budget")
def get_usage_budget(
    request: Request,
    run_id: str | None = Query(default=None),
) -> dict[str, Any]:
    """The effective limits, what a run has spent, and what remains (AC-12)."""
    store = _require_usage_keys(request)
    return budget_status(request.app.state.connection, store, run_id=run_id)


__all__ = ["router"]