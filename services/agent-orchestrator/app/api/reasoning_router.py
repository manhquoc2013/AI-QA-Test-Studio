"""Reasoning preview route (M-017 / F-062-AC-5): a read-only decision model.

One route, mounted behind the same loopback token gate as every other router
(TM-1). It answers what the next step *would* decide — level, score, reason,
effort, the factors that produced the score — without calling a provider and
without writing a row (BR-7).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from app.agents.complexity import (
    MAX_TOKENS_MULTIPLIER,
    TaskSignals,
    decide_effort,
    factor_breakdown,
)
from app.agents.reasoning_settings import active_scope_ids, read_override

router = APIRouter(prefix="/reasoning", tags=["reasoning"])

#: TM-1: a preview body is scored in memory; keep it small enough to be cheap.
MAX_PREVIEW_CHARS = 100_000


class PreviewRequest(BaseModel):
    """The two fields a caller may send; anything else is a 422 (F-062-AC-5)."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(default="", max_length=MAX_PREVIEW_CHARS)
    task_type: str = ""


@router.post("/preview")
def preview(body: PreviewRequest, request: Request) -> dict[str, Any]:
    """The effective decision for this prompt, with no provider call and no write."""
    state = request.app.state
    connection = getattr(state, "connection", None)
    project_id, workspace_id = active_scope_ids(connection)
    override = read_override(
        getattr(state, "settings", None),
        project_id=project_id,
        workspace_id=workspace_id,
    )
    signals = TaskSignals(prompt_chars=len(body.text), task_class=body.task_type or "")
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
        "factors": [
            {"factor": name, "points": points}
            for name, points in factor_breakdown(signals)
        ],
        "policy_version": decision.policy_version,
    }
