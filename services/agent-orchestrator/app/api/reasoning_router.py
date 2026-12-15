"""Reasoning read routes (M-017 / F-062-AC-5): a read-only decision model.

Two routes, both mounted behind the same loopback token gate as every other
router (TM-1), both answering without calling a provider and without writing a
row (BR-7):

* ``POST /reasoning/preview`` — what the next step *would* decide for a prompt:
  level, score, reason, effort and the factors behind the score.
* ``GET /reasoning/status`` — which ``reasoning.override`` row wins for the
  active project/workspace, so the settings screen can name the layer that
  supplied the level. No parameters: the scope pair comes from the session.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.agents.complexity import (
    MAX_TOKENS_MULTIPLIER,
    SUPPORTED_EFFORTS,
    TaskSignals,
    decide_effort,
    declared_efforts,
    factor_rows,
    remap_effort,
)
from app.agents.reasoning_settings import (
    ReasoningReason,
    UnknownReasonError,
    active_scope_ids,
    parse_reason,
    read_override,
)
from app.agents.runtime import kill_switch_enabled
from app.security.secret_masker import mask

router = APIRouter(prefix="/reasoning", tags=["reasoning"])

#: TM-1: a preview body is scored in memory; keep it small enough to be cheap.
MAX_PREVIEW_CHARS = 100_000


class PreviewRequest(BaseModel):
    """The two fields a caller may send; anything else is a 422 (F-062-AC-5)."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=MAX_PREVIEW_CHARS)
    task_type: str = ""
    #: Optional caller-named cause: refused with 422 `unknown_reason` when it is
    #: outside the closed set (F-063-AC-6), never echoed into the body.
    reason: str | None = None


@router.post("/preview")
def preview(
    body: PreviewRequest,
    request: Request,
    scope: str | None = None,
    scope_id: str = "",
) -> dict[str, Any]:
    """The effective decision for this prompt, with no provider call and no write."""
    state = request.app.state
    if body.reason is not None:
        try:
            parse_reason(body.reason)
        except UnknownReasonError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "unknown_reason", "field": "reason"},
            ) from exc.__cause__
    project_id, workspace_id = active_scope_ids(getattr(state, "connection", None))
    if scope == "project":
        # An explicit scope on the query wins over the session's default pair.
        project_id, workspace_id = (scope_id or None), None
    elif scope == "workspace":
        project_id, workspace_id = None, (scope_id or None)
    elif scope == "global":
        project_id, workspace_id = None, None
    override = read_override(
        getattr(state, "settings", None),
        project_id=project_id,
        workspace_id=workspace_id,
    )
    signals = TaskSignals(
        prompt_chars=len(mask(body.text)), task_class=body.task_type or ""
    )
    # No role is named and no secret is opened here: with no client in scope the
    # provider is assumed to declare the whole scale (design-plan risk note). A
    # client exposed on the app state is honoured, so the preview tracks the
    # same declared-efforts and remap path the runtime takes.
    client = getattr(state, "llm_client", None)
    declared = declared_efforts(client) if client is not None else SUPPORTED_EFFORTS
    decision = decide_effort(task_signals=signals, supported=declared)
    level = override.level if override is not None else decision.level
    reason = (
        override.reason.value
        if override is not None
        else ReasoningReason.AUTO_COMPLEXITY.value
    )
    effort = remap_effort(level, declared)
    kill = kill_switch_enabled()
    if kill:
        reason = ReasoningReason.KILL_SWITCH.value
    effort_sent = None if kill or not declared else effort
    return {
        "level": level,
        "score": decision.score,
        "reason": reason,
        "effort": effort,
        "effort_sent": effort_sent,
        "max_tokens_multiplier": MAX_TOKENS_MULTIPLIER[level],
        "factors": factor_rows(signals),
        "policy_version": decision.policy_version,
    }


@router.get("/status")
def status(request: Request) -> dict[str, Any]:
    """The override row that wins for the active scope pair (F-062-AC-5).

    Read-only by construction: no query parameter (so no caller-named scope), no
    write, no provider call, no prompt text. ``is_set`` false is the automatic
    path — the settings line keeps its automatic copy.
    """
    state = request.app.state
    project_id, workspace_id = active_scope_ids(getattr(state, "connection", None))
    override = read_override(
        getattr(state, "settings", None),
        project_id=project_id,
        workspace_id=workspace_id,
    )
    if override is None:
        return {
            "is_set": False,
            "level": None,
            "scope": None,
            "scope_id": None,
            "reason": None,
        }
    return {
        "is_set": True,
        "level": override.level,
        "scope": override.scope,
        "scope_id": override.scope_id,
        "reason": override.reason.value,
    }
