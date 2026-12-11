"""Reasoning preview route (M-017 / F-062-AC-5): a read-only decision model.

One route, mounted behind the same loopback token gate as every other router
(TM-1). It answers what the next step *would* decide — level, score, reason,
effort, the factors that produced the score — without calling a provider and
without writing a row (BR-7).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.agents.complexity import (
    MAX_TOKENS_MULTIPLIER,
    TaskSignals,
    decide_effort,
    factor_rows,
)
from app.agents.reasoning_settings import (
    UnknownReasonError,
    active_scope_ids,
    parse_reason,
    read_override,
)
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
    decision = decide_effort(task_signals=signals)
    level = override.level if override is not None else decision.level
    reason = override.reason.value if override is not None else "auto_complexity"
    return {
        "level": level,
        "score": decision.score,
        "reason": reason,
        "effort": level,
        "effort_sent": level,
        "max_tokens_multiplier": MAX_TOKENS_MULTIPLIER[level],
        "factors": factor_rows(signals),
        "policy_version": decision.policy_version,
    }
