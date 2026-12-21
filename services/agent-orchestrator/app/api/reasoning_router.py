"""Reasoning read routes (M-017 / F-062-AC-5, M-030 / F-101): a read-only decision model.

Two routes, both mounted behind the same loopback token gate as every other
router (TM-1), both answering without calling a provider and without writing a
row (BR-7):

* ``POST /reasoning/preview`` — what the next step *would* decide for a prompt:
  level, score, reason, effort and the seven clamped factors behind the score.
* ``GET /reasoning/status`` — which ``reasoning.override`` row wins for the
  active project/workspace plus the v2 policy version and signal names.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.agents.complexity import (
    LEVEL_ORDER,
    MAX_TOKENS_MULTIPLIER,
    POLICY_VERSION,
    SUPPORTED_EFFORTS,
    TaskSignals,
    decide_effort,
    declared_efforts,
    factor_rows,
    remap_effort,
)
from app.agents.profiles import read_profile
from app.agents.reasoning_calibration import calibration_from_connection
from app.agents.reasoning_settings import (
    ReasoningReason,
    UnknownReasonError,
    active_scope_ids,
    parse_reason,
    read_calibrated,
    read_override,
)
from app.agents.runtime import kill_switch_enabled
from app.security.secret_masker import mask

router = APIRouter(prefix="/reasoning", tags=["reasoning"])

#: TM-1: a preview body is scored in memory; keep it small enough to be cheap.
MAX_PREVIEW_CHARS = 100_000
MAX_SIGNAL_COUNT = 100_000
MAX_SIGNAL_LABEL = 64

#: The seven v2 local signals reported by ``GET /reasoning/status`` (defaults).
SIGNAL_DEFAULTS: dict[str, Any] = {
    "prompt_chars": 0,
    "context_items": 0,
    "required_tools": 0,
    "ambiguity_markers": 0,
    "task_class": "",
    "retry_count": 0,
    "artifact_kind": "",
}


class PreviewSignals(BaseModel):
    """Optional nested spellings of the v2 local signal overrides."""

    model_config = ConfigDict(extra="forbid")

    context_items: int = Field(default=0, ge=0, le=MAX_SIGNAL_COUNT, strict=True)
    required_tools: int = Field(default=0, ge=0, le=10_000, strict=True)
    ambiguity_markers: int = Field(default=0, ge=0, le=MAX_SIGNAL_COUNT, strict=True)
    retry_count: int = Field(default=0, ge=0, le=100, strict=True)
    artifact_kind: str = Field(default="", max_length=MAX_SIGNAL_LABEL)


class PreviewRequest(BaseModel):
    """The closed preview body; anything else is a 422 (SEC-M030-05 bounds)."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=MAX_PREVIEW_CHARS)
    task_type: str = Field(default="", max_length=MAX_SIGNAL_LABEL)
    #: Optional caller-named cause: refused with 422 `unknown_reason` when it is
    #: outside the closed set (F-063-AC-6), never echoed into the body.
    reason: str | None = None
    #: M-030 / F-101: optional local signal overrides (flat, bounded, non-bool).
    context_items: int = Field(default=0, ge=0, le=MAX_SIGNAL_COUNT, strict=True)
    required_tools: int = Field(default=0, ge=0, le=10_000, strict=True)
    ambiguity_markers: int = Field(default=0, ge=0, le=MAX_SIGNAL_COUNT, strict=True)
    retry_count: int = Field(default=0, ge=0, le=100, strict=True)
    artifact_kind: str = Field(default="", max_length=MAX_SIGNAL_LABEL)
    #: Optional role whose profile effort floor/ceiling clamps the preview.
    role: str | None = Field(default=None, max_length=MAX_SIGNAL_LABEL)
    signals: PreviewSignals | None = None


def _profile_bounds(profile: Any) -> tuple[str, str] | None:
    if not isinstance(profile, dict):
        return None
    low = profile.get("effort_min")
    high = profile.get("effort_max")
    low = low if isinstance(low, str) and low in LEVEL_ORDER else None
    high = high if isinstance(high, str) and high in LEVEL_ORDER else None
    if low is None and high is None:
        return None
    low = low or "minimal"
    high = high or "high"
    if LEVEL_ORDER[low] > LEVEL_ORDER[high]:
        return None
    return low, high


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
    connection = getattr(state, "connection", None)
    settings = getattr(state, "settings", None)
    project_id, workspace_id = active_scope_ids(connection)
    if scope == "project":
        # An explicit scope on the query wins over the session's default pair.
        project_id, workspace_id = (scope_id or None), None
    elif scope == "workspace":
        project_id, workspace_id = None, (scope_id or None)
    elif scope == "global":
        project_id, workspace_id = None, None
    override = read_override(
        settings,
        project_id=project_id,
        workspace_id=workspace_id,
    )
    nested = body.signals
    context_items = body.context_items or (nested.context_items if nested else 0)
    required_tools = body.required_tools or (nested.required_tools if nested else 0)
    ambiguity_markers = body.ambiguity_markers or (
        nested.ambiguity_markers if nested else 0
    )
    retry_count = body.retry_count or (nested.retry_count if nested else 0)
    artifact_kind = body.artifact_kind or (nested.artifact_kind if nested else "")
    signals = TaskSignals(
        prompt_chars=len(mask(body.text)),
        context_items=int(context_items),
        required_tools=int(required_tools),
        ambiguity_markers=int(ambiguity_markers),
        retry_count=int(retry_count),
        task_class=body.task_type or "",
        artifact_kind=artifact_kind or "",
    )
    # No role is named and no secret is opened here: with no client in scope the
    # provider is assumed to declare the whole scale (design-plan risk note). A
    # client exposed on the app state is honoured, so the preview tracks the
    # same declared-efforts and remap path the runtime takes.
    client = getattr(state, "llm_client", None)
    declared = declared_efforts(client) if client is not None else SUPPORTED_EFFORTS
    thresholds: tuple[int, int, int] | None = None
    if (
        settings is not None
        and connection is not None
        and read_calibrated(settings, project_id=project_id, workspace_id=workspace_id)
    ):
        calibration = calibration_from_connection(connection)
        if calibration.score is not None:
            thresholds = calibration.thresholds
    decision = decide_effort(
        task_signals=signals, supported=declared, band_thresholds=thresholds
    )
    level = override.level if override is not None else decision.level
    reason = (
        override.reason.value
        if override is not None
        else ReasoningReason.AUTO_COMPLEXITY.value
    )
    if body.role and settings is not None:
        profile = read_profile(
            settings, body.role, project_id=project_id, workspace_id=workspace_id
        )
        bounds = _profile_bounds(profile)
        if bounds is not None:
            low_effort, high_effort = bounds
            clamped = level
            if LEVEL_ORDER[clamped] < LEVEL_ORDER[low_effort]:
                clamped = low_effort
            elif LEVEL_ORDER[clamped] > LEVEL_ORDER[high_effort]:
                clamped = high_effort
            if clamped != level:
                level = clamped
                reason = ReasoningReason.PROFILE_CLAMP.value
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
            "policy_version": POLICY_VERSION,
            "signals_json": dict(SIGNAL_DEFAULTS),
        }
    return {
        "is_set": True,
        "level": override.level,
        "scope": override.scope,
        "scope_id": override.scope_id,
        "reason": override.reason.value,
        "policy_version": POLICY_VERSION,
        "signals_json": dict(SIGNAL_DEFAULTS),
    }
