"""Host hooks for M-035 (F-116): advisory, never break the host call site.

Every hook fails closed: flag off -> typed ``disabled`` / unchanged prompt;
any store or downstream error -> typed ``error`` dict or the baseline prompt.
"""
from __future__ import annotations

from typing import Any, Mapping

from app.learning.guidance import apply_guidance, guidance_block
from app.learning.settings import is_learning_enabled


def guided_heal_prompt(
    baseline_prompt: str,
    connection: Any,
    settings: Any,
    *,
    project_id: str,
    query: str,
) -> str:
    """Append learned guidance to a heal prompt; any failure returns baseline."""
    if not is_learning_enabled(settings, project_id=project_id):
        return baseline_prompt
    try:
        block = guidance_block(
            connection, settings, project_id=project_id, query=query
        )
    except Exception:
        return baseline_prompt
    return apply_guidance(baseline_prompt, block)


def after_generation_batch(
    connection: Any,
    settings: Any,
    repository: Any,
    llm_factory: Any = None,
    *,
    project_id: str,
    max_targets: int = 10,
) -> dict[str, Any]:
    """Synthesize coverage gaps after a generation batch; advisory on failure."""
    if not is_learning_enabled(settings, project_id=project_id):
        return {
            "status": "disabled",
            "project_id": project_id,
            "targets": [],
            "llm_calls": 0,
        }
    try:
        from app.learning.coverage_gap import synthesize_coverage_gaps
    except Exception as exc:
        return {
            "status": "error",
            "project_id": project_id,
            "error": {"code": "learning_unavailable", "message": str(exc)},
        }
    try:
        result = synthesize_coverage_gaps(
            connection,
            settings,
            repository,
            llm_factory,
            project_id=project_id,
            max_targets=max_targets,
        )
    except Exception as exc:
        return {
            "status": "error",
            "project_id": project_id,
            "error": {"code": "learning_gap_error", "message": str(exc)},
        }
    return result if isinstance(result, dict) else {"status": "error"}


def after_recurrent_heal(
    connection: Any,
    settings: Any,
    repository: Any,
    *,
    project_id: str,
    outcome: Any = None,
    patch_id: str | None = None,
    case_id: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Ingest a successful heal into the learning store; advisory on failure.

    The F-119 ``recurrent_healing`` outcome omits ``case_id``/``run_id``
    (``runner_healer.py``), so the host call site passes them here; they are
    merged only when the outcome itself does not carry them.
    """
    if not is_learning_enabled(settings, project_id=project_id):
        return {"status": "disabled", "created": False, "entry": None}
    try:
        from app.learning.recurrent import ingest_recurrent_failure
    except Exception as exc:
        return {
            "status": "error",
            "created": False,
            "entry": None,
            "error": {"code": "learning_unavailable", "message": str(exc)},
        }
    effective_outcome = outcome
    if isinstance(outcome, Mapping):
        merged = dict(outcome)
        if case_id is not None and not merged.get("case_id"):
            merged["case_id"] = case_id
        if run_id is not None and not merged.get("run_id"):
            merged["run_id"] = run_id
        effective_outcome = merged
    try:
        result = ingest_recurrent_failure(
            connection,
            settings,
            repository,
            project_id=project_id,
            outcome=effective_outcome,
            patch_id=patch_id,
        )
    except Exception as exc:
        return {
            "status": "error",
            "created": False,
            "entry": None,
            "error": {"code": "learning_store_error", "message": str(exc)},
        }
    if not isinstance(result, dict):
        return {"status": "error", "created": False, "entry": None}
    return result


__all__ = [
    "after_generation_batch",
    "after_recurrent_heal",
    "guided_heal_prompt",
]
