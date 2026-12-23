"""Model recommendations route (M-034 / F-113): ``GET /models/recommendations``.

Read-only: it never writes a setting, a binding or an audit row (GR-5). It is
mounted in ``app.api.server`` behind the single loopback token gate only when
the five ``models.recommend.*`` keys are in the settings catalog; a catalog
without them answers 404 (route absent) so the default app boots unchanged.

Query (all optional, AC-11): ``project_id``, ``run_id``, ``role``. A wrong type
or value is a typed 422 before any data read; a ``project_id`` that names no
project is a 422 from the settings scope check.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.agents import catalog
from app.llm.recommendation import recommend
from app.settings.resolve import ScopeError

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


def _query_text(name: str, value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    if not text:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_type",
                "field": name,
                "expected": "non-empty string",
            },
        )
    return text


@router.get("/recommendations")
def model_recommendations(
    request: Request,
    project_id: str | None = None,
    run_id: str | None = None,
    role: str | None = None,
) -> dict[str, Any]:
    """Compute suggestions for the current bindings (at most one per role)."""
    project = _query_text("project_id", project_id)
    run = _query_text("run_id", run_id)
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
    try:
        return recommend(
            connection,
            settings,
            project_id=project,
            run_id=run,
            role=canonical,
        )
    except ScopeError as exc:
        raise HTTPException(status_code=422, detail=exc.as_dict()) from None
