"""Evaluation HTTP routes (M-030 / F-099): ``POST /eval/run``, ``GET /eval/scorecards``.

Both routes are mounted behind the single loopback token gate in
``app.api.server`` (SEC-M030-01): a 401 is raised before any statement runs. The
harness never takes a fixtures directory from the request — only a suite name
validated against the strict allowlist (SEC-M030-03).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.evaluation.fixtures import SUITE_NAME_RE, FixtureError
from app.evaluation.harness import (
    EvalError,
    comparison_for,
    list_scorecards,
    run_eval,
    store_scorecard,
)
from app.security.secret_masker import mask

router = APIRouter(prefix="/eval", tags=["eval"])


class EvalRunRequest(BaseModel):
    """The closed body a run may send; anything else is a 422."""

    model_config = ConfigDict(extra="forbid")

    suite: str = Field(min_length=1, max_length=64)
    variant: str = Field(default="baseline", min_length=1, max_length=64)
    prompt_version: str | None = Field(default=None, max_length=64)
    model_key: str | None = Field(default=None, max_length=64)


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


def _typed(exc: Exception) -> HTTPException:
    if isinstance(exc, FixtureError):
        status = 404 if exc.code == "suite_not_found" else 422
        code = exc.code
        message = exc.message
    elif isinstance(exc, EvalError):
        status = getattr(exc, "status", 422)
        code = exc.code
        message = exc.message
    else:  # pragma: no cover - defensive
        status, code, message = 422, "eval_error", str(exc)
    return HTTPException(
        status_code=status,
        detail={"code": code, "message": mask(message)[:300]},
    )


@router.post("/run")
def run(body: EvalRunRequest, request: Request) -> dict[str, Any]:
    """Score one fixture suite offline, persist one row and report the gate."""
    state = request.app.state
    connection = _connection(request)
    repository = getattr(state, "repository", None) or connection
    try:
        result = run_eval(
            body.suite,
            variant=body.variant,
            prompt_version=body.prompt_version,
            model_key=body.model_key,
        )
    except (FixtureError, EvalError) as exc:
        raise _typed(exc) from None
    store_scorecard(repository, result["scorecard"])
    return {"scorecard": result["public"], "gate": result["gate"]}


@router.get("/scorecards")
def scorecards(request: Request, suite: str | None = None) -> dict[str, Any]:
    """The stored scorecard rows (optionally filtered) plus a deterministic delta."""
    connection = _connection(request)
    if suite is not None and not SUITE_NAME_RE.match(suite):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_suite", "message": "suite must be a lowercase slug"},
        )
    items = list_scorecards(connection, suite)
    return {"items": items, "comparison": comparison_for(items)}
