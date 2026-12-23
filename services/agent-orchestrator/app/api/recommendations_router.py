"""Model recommendations route (M-034 / F-113): ``GET /models/recommendations``.

Read-only: it never writes a setting, a binding or an audit row (GR-5). It is
mounted in ``app.api.server`` behind the single loopback token gate only when
the five ``models.recommend.*`` keys are in the settings catalog; a catalog
without them answers 404 (route absent) so the default app boots unchanged.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.agents import catalog
from app.llm.recommendation import recommend

router = APIRouter(prefix="/models", tags=["models"])


def _connection(request: Request) -> Any:
    state = request.app.state
    connection = getattr(state, "connection", None)
    if connection is None:
        repository = getattr(state, "repository", None)
        connection = getattr(repository, "_conn", None)
    if connection is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no database connection"},
        )
    return connection


@router.get("/recommendations")
def model_recommendations(request: Request, role: str | None = None) -> dict[str, Any]:
    """Compute suggestions for the current bindings (at most one per role)."""
    canonical: str | None = None
    if role is not None:
        canonical = catalog.normalize_role(role)
        if canonical is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "unknown_role",
                    "field": "role",
                    "expected": list(catalog.ROLES),
                },
            )
    connection = _connection(request)
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no settings store"},
        )
    return recommend(connection, settings, scope="global", scope_id="", role=canonical)
