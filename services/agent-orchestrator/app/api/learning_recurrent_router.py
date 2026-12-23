"""Recurrent-failure learning route (M-035 / F-116).

Mounted under ``app.api.learning_router`` (itself behind the loopback token
gate ``_require_settings_token`` in ``app.api.server``), so an anonymous call
is 401 before the request body is read. Fails closed: missing storage -> 503,
unknown project/patch -> 404, disabled flag -> ``status: "disabled"`` with zero
writes, and never calls an LLM.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.learning.recurrent import (
    ingest_project_recurrent_failures,
    ingest_recurrent_failure,
)
from app.security.secret_masker import mask_value

router = APIRouter()


class RecurrentIngestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1, max_length=128)
    patch_id: str | None = Field(default=None, min_length=1, max_length=128)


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


@router.post("/learning/recurrent-failures/ingest")
def ingest_recurrent_failures(
    body: RecurrentIngestBody, request: Request
) -> dict[str, Any]:
    connection, settings, repository = _require_storage(request)
    _require_project(repository, body.project_id)
    if body.patch_id is not None:
        result = ingest_recurrent_failure(
            connection,
            settings,
            repository,
            project_id=body.project_id,
            patch_id=body.patch_id,
        )
        status = result.get("status")
        if status == "not_found":
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "learning_not_found",
                    "message": "repeat patch not found for this project",
                },
            )
        if status == "insufficient_evidence":
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "insufficient_evidence",
                    "message": "repeat patch evidence could not be resolved",
                },
            )
        return mask_value(result)
    return mask_value(
        ingest_project_recurrent_failures(
            connection, settings, repository, project_id=body.project_id
        )
    )


__all__ = ["RecurrentIngestBody", "router"]
