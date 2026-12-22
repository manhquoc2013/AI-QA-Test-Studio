"""Evaluation HTTP routes (M-030 / F-099): ``POST /eval/run``, ``GET /eval/scorecards``.

Both routes are mounted behind the single loopback token gate in
``app.api.server`` (SEC-M030-01): a 401 is raised before any statement runs. The
harness never takes a fixtures directory from the request — only a suite name
validated against the strict allowlist (SEC-M030-03).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.evaluation import cross_model as cross_model_service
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


class CrossModelRequest(BaseModel):
    """The closed body of ``POST /eval/cross-model`` (F-127, AC-14..AC-20)."""

    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1, max_length=128)
    case_ids: list[str] = Field(min_length=1, max_length=100)
    generator_role: str = Field(default="test_architect", min_length=1, max_length=64)
    generator_model: str | None = Field(default=None, max_length=128)
    evaluator_role: str | None = Field(default=None, max_length=64)
    top_k: int = Field(default=5, ge=1, le=20)


def _typed(exc: Exception) -> HTTPException:
    if isinstance(exc, cross_model_service.CrossModelError):
        status = int(getattr(exc, "status", 502))
        code = exc.code
        message = exc.message
    elif isinstance(exc, FixtureError):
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


@router.post("/cross-model")
def cross_model(request: Request, payload: Any = Body(...)) -> dict[str, Any]:
    """Judge a case batch under a model different from the generator (F-127)."""
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_request", "message": "body must be a JSON object"},
        )
    try:
        body = CrossModelRequest.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_request",
                "message": mask(
                    f"invalid request body ({exc.error_count()} error(s))"
                )[:300],
            },
        ) from None
    state = request.app.state
    repository = getattr(state, "repository", None)
    if repository is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no repository"},
        )
    try:
        result = cross_model_service.evaluate_cases(
            project_id=body.project_id,
            case_ids=body.case_ids,
            settings=getattr(state, "settings", None),
            repository=repository,
            llm_factory=None,
            generator_role=body.generator_role,
            generator_model=body.generator_model,
            evaluator_role=body.evaluator_role,
            top_k=body.top_k,
            run_id=None,
        )
    except cross_model_service.CrossModelError as exc:
        raise _typed(exc) from None
    return result
