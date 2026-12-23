"""Misunderstanding detection (M-035 / F-115).

Thin loop over the M-030/F-127 cross-model evaluator seam: ``evaluate_cases``
is the only judge path (F-115 never calls an LLM or picks a model itself and
never edits ``review_flag``). Only low verdicts (``status == "flagged"``)
produce one active learning entry in ``project_memories`` via ``MemoryStore``;
``aligned`` / ``no_requirement_context`` / errors write nothing. Regeneration
hints are returned as advice only and never applied to the stored case.
"""
from __future__ import annotations

from typing import Any, Sequence

from app.evaluation.cross_model import evaluate_cases
from app.learning.settings import is_learning_enabled
from app.learning.store import MISUNDERSTANDING_SOURCE_KIND, LearningStore
from app.security.secret_masker import mask, mask_value

ENTRY_KIND = "decision"
HINT_MAX_CHARS = 300


def _empty(status: str, project_id: str) -> dict[str, Any]:
    return {
        "status": status,
        "project_id": project_id,
        "scanned": 0,
        "counts": {},
        "entries": [],
        "proposals": [],
    }


def _case_ids(
    repository: Any,
    project_id: str,
    case_ids: Sequence[str] | None,
) -> list[str]:
    if case_ids is not None:
        if isinstance(case_ids, (str, bytes)):
            raise ValueError("case_ids must be a list of case ids")
        return [str(item) for item in case_ids]
    rows = repository.list_project_test_cases(project_id) or []
    return [
        str(row.get("id"))
        for row in rows
        if isinstance(row, dict) and row.get("id") is not None
    ]


def _confidence(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _int_chunk_ids(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item) for item in value if str(item)]


def scan_misunderstandings(
    connection: Any,
    settings: Any,
    repository: Any,
    llm_factory: Any = None,
    *,
    project_id: str,
    case_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Scan one project's cases via F-127 and record low verdicts (F-115)."""
    project = str(project_id or "").strip()
    if not project:
        raise ValueError("project_id is required")
    if not is_learning_enabled(settings, project_id=project):
        return _empty("disabled", project)

    ids = _case_ids(repository, project, case_ids)
    if not ids:
        return _empty("no_cases", project)

    evaluation = evaluate_cases(
        project_id=project,
        case_ids=ids,
        settings=settings,
        repository=repository,
        llm_factory=llm_factory,
    )
    if not isinstance(evaluation, dict):
        return _empty("error", project)
    if str(evaluation.get("status")) == "disabled":
        return _empty("disabled", project)

    store = LearningStore(connection, repository=repository)
    results = [item for item in (evaluation.get("results") or []) if isinstance(item, dict)]
    top_generator = evaluation.get("generator_model")
    top_evaluator = evaluation.get("evaluator_model")

    counts: dict[str, int] = {}
    entries: list[dict[str, Any]] = []
    proposals: list[dict[str, Any]] = []

    for item in results:
        case_id = str(item.get("case_id") or "")
        status = str(item.get("status") or "")
        verdict = item.get("verdict")
        bucket = str(verdict) if status == "flagged" and verdict else status or "unknown"
        counts[bucket] = counts.get(bucket, 0) + 1
        if status != "flagged":
            continue

        chunk_ids = _int_chunk_ids(item.get("requirement_chunk_ids"))
        sorted_ids = sorted(chunk_ids)
        hint = mask(str(item.get("regeneration_hint") or ""))[:HINT_MAX_CHARS]
        generator_model = item.get("generator_model") or top_generator
        evaluator_model = item.get("evaluator_model") or top_evaluator
        confidence = _confidence(item.get("confidence"))
        verdict_text = str(verdict or "")

        key = {
            "case_id": case_id,
            "requirement_chunk_ids": sorted_ids,
            "verdict": verdict_text,
        }
        content = (
            f"[misunderstanding] case={case_id} verdict={verdict_text} "
            f"confidence={confidence:.2f} refs={','.join(sorted_ids)} "
            f"| hint: {hint}"
        )
        provenance = {
            "key": key,
            "case_id": case_id,
            "requirement_chunk_ids": sorted_ids,
            "verdict": verdict_text,
            "confidence": confidence,
            "generator_model": generator_model,
            "evaluator_model": evaluator_model,
        }

        existing = store.find_active(
            project, source_kind=MISUNDERSTANDING_SOURCE_KIND, provenance=key
        )
        if existing is not None:
            row, created = existing, False
        else:
            outcome = store.record_entry(
                project,
                ENTRY_KIND,
                content,
                source_kind=MISUNDERSTANDING_SOURCE_KIND,
                provenance=provenance,
            )
            row, created = outcome["entry"], bool(outcome["created"])

        entries.append(
            {
                "case_id": case_id,
                "memory_id": str(row.get("id")),
                "created": created,
                "verdict": verdict_text,
                "confidence": confidence,
            }
        )
        proposals.append(
            {
                "case_id": case_id,
                "requirement_chunk_ids": chunk_ids,
                "regeneration_hint": hint,
                "evaluator_model": evaluator_model,
            }
        )

    result = {
        "status": "ok",
        "project_id": project,
        "scanned": len(results) if results else len(ids),
        "counts": counts,
        "entries": entries,
        "proposals": proposals,
    }
    return mask_value(result)


__all__ = [
    "ENTRY_KIND",
    "HINT_MAX_CHARS",
    "scan_misunderstandings",
]
