"""Learning HTTP routes (M-035 / F-114).

Mounted once in ``app.api.server`` behind ``_require_settings_token`` (TM-1), so
an anonymous call is 401 before the request stream is read. Every handler fails
closed: missing storage -> 503, unknown project -> 404, disabled flag ->
``status: "disabled"`` with zero writes.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.learning.coverage_gap import synthesize_coverage_gaps
from app.learning.store import LearningStore

router = APIRouter()


class CoverageGapBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1, max_length=128)
    max_targets: int = Field(default=10, ge=1, le=100)


def _state(request: Request) -> tuple[Any, Any, Any]:
    state = request.app.state
    return (
        getattr(state, "connection", None),
        getattr(state, "settings", None),
        getattr(state, "repository", None),
    )


def _require_storage(request: Request) -> tuple[Any, Any, Any]:
    connection, settings, repository = _state(request)
    if connection is None or repository is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no repository configured"},
        )
    return connection, settings, repository


def _require_project(repository: Any, project_id: str) -> None:
    try:
        project = repository.get_project(project_id)
    except Exception:
        project = None
    if not project:
        raise HTTPException(
            status_code=404,
            detail={"code": "project_not_found", "project_id": project_id},
        )


@router.post("/learning/coverage-gap")
def coverage_gap(body: CoverageGapBody, request: Request) -> dict[str, Any]:
    connection, settings, repository = _require_storage(request)
    _require_project(repository, body.project_id)
    return synthesize_coverage_gaps(
        connection,
        settings,
        repository,
        project_id=body.project_id,
        max_targets=body.max_targets,
    )


@router.get("/projects/{project_id}/learning")
def list_learning(project_id: str, request: Request) -> dict[str, Any]:
    connection, _settings, repository = _require_storage(request)
    _require_project(repository, project_id)
    items = LearningStore(connection, repository=repository).list_entries(project_id)
    return {"project_id": project_id, "items": items}


__all__ = ["router"]
