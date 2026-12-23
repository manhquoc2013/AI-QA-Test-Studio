"""Recurrent failure optimizer (M-035 / F-116).

Consumes the M-013/F-119 classification (outcome ``recurrent_healing`` or the
``repeat:v1:`` envelope rows returned by ``Repository.list_healing_patches``)
and records one masked learning entry per ``(project, patch_kind,
failure_signature)`` in ``project_memories`` via :class:`LearningStore`
(0 DDL, no new dependency). The mapping ``locator -> selector``, ``logic ->
convention``, ``data -> fact`` follows OD-3.

F-116 never classifies, creates/edits/approves ``healing_patches``, changes a
run verdict or a case payload, and never calls an LLM.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from app.learning.settings import is_learning_enabled
from app.learning.store import RECURRENT_FAILURE_SOURCE_KIND, LearningStore
from app.security.secret_masker import mask, mask_value

KIND_BY_PATCH_KIND: dict[str, str] = {
    "locator": "selector",
    "logic": "convention",
    "data": "fact",
}
ADVICE_BY_PATCH_KIND: dict[str, str] = {
    "locator": "prefer stable role/test-id locators over brittle CSS paths",
    "logic": "re-check generated step order and assertions before rerunning",
    "data": "re-check test_data values and placeholders before rerunning",
}
PATCH_KINDS: tuple[str, ...] = tuple(KIND_BY_PATCH_KIND)


def _error(
    status: str,
    project_id: str,
    code: str,
    message: str,
) -> dict[str, Any]:
    return {
        "status": status,
        "project_id": project_id,
        "created": False,
        "entry": None,
        "error": {"code": code, "message": mask(str(message))[:300]},
    }


def _text(source: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = source.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _patch_kind(source: Mapping[str, Any]) -> str | None:
    value = _text(source, "patch_kind", "label")
    if value in KIND_BY_PATCH_KIND:
        return value
    return None


REPEAT_ENVELOPE_PREFIX = "repeat:v1:"


def _decode_repeat_row(row: Mapping[str, Any]) -> dict[str, Any] | None:
    """Decode a ``repeat:v1:`` healing row, including ``locator`` rows.

    ``Repository.list_healing_patches`` only widens the F-119 kinds
    (``logic``/``data``); F-116 also consumes ``locator`` rows, so the envelope
    is decoded from ``new_selector`` when the widened keys are absent.
    """
    if row.get("patch_kind") in KIND_BY_PATCH_KIND:
        return dict(row)
    selector = row.get("new_selector")
    if not isinstance(selector, str) or not selector.startswith(REPEAT_ENVELOPE_PREFIX):
        return None
    try:
        envelope = json.loads(selector[len(REPEAT_ENVELOPE_PREFIX):])
    except (TypeError, ValueError):
        return None
    if not isinstance(envelope, Mapping):
        return None
    kind = envelope.get("kind")
    signature = envelope.get("signature")
    refs = envelope.get("evidence_refs")
    if kind not in KIND_BY_PATCH_KIND or not isinstance(signature, str) or not isinstance(refs, list):
        return None
    return {
        "patch_id": row.get("patch_id"),
        "run_id": row.get("run_id"),
        "case_id": row.get("case_id"),
        "patch_kind": kind,
        "failure_signature": signature,
        "target": row.get("target") if row.get("target") is not None else row.get("old_selector"),
        "evidence_refs": refs,
    }


def _repeat_patches(repository: Any) -> list[dict[str, Any]]:
    rows = repository.list_healing_patches() or []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        decoded = _decode_repeat_row(row)
        if decoded is not None:
            out.append(decoded)
    return out


def _project_case_ids(repository: Any, project_id: str) -> set[str]:
    rows = repository.list_project_test_cases(project_id) or []
    return {
        str(row.get("id"))
        for row in rows
        if isinstance(row, Mapping) and row.get("id") is not None
    }


def _evidence_dir(connection: Any, project_id: str, run_id: str) -> str | None:
    try:
        row = connection.execute(
            "SELECT project_id, evidence_dir FROM execution_runs WHERE id = ?",
            (run_id,),
        ).fetchone()
    except Exception:
        return None
    if row is None:
        return None
    try:
        run_project, directory = row[0], row[1]
    except Exception:
        return None
    if str(run_project) != project_id:
        return None
    if not isinstance(directory, str) or not directory.strip():
        return None
    return directory


def _resolve_refs(
    connection: Any,
    project_id: str,
    run_id: str,
    refs: Any,
) -> tuple[list[dict[str, Any]] | None, str]:
    """Verify every evidence ref against the run's evidence directory."""
    if not isinstance(refs, (list, tuple)) or not refs:
        return None, "evidence_refs must be a non-empty list"
    directory = _evidence_dir(connection, project_id, run_id)
    if directory is None:
        return None, "run evidence directory could not be resolved"
    try:
        base = Path(directory).resolve()
    except OSError:
        return None, "run evidence directory is unreadable"
    resolved_refs: list[dict[str, Any]] = []
    for ref in refs:
        if not isinstance(ref, Mapping):
            return None, "evidence ref must be an object"
        filename = ref.get("file")
        digest = ref.get("sha256")
        if not isinstance(filename, str) or not filename.strip():
            return None, "evidence ref is missing its file"
        if not isinstance(digest, str) or not digest.strip():
            return None, "evidence ref is missing its sha256"
        try:
            target = (base / filename.strip()).resolve()
        except OSError:
            return None, "evidence ref path is invalid"
        if target != base and base not in target.parents:
            return None, "evidence ref escapes the run evidence directory"
        if not target.is_file():
            return None, f"evidence file is missing: {filename}"
        try:
            actual = hashlib.sha256(target.read_bytes()).hexdigest()
        except OSError:
            return None, f"evidence file is unreadable: {filename}"
        if actual.lower() != digest.strip().lower():
            return None, f"evidence file sha256 mismatch: {filename}"
        masked_ref = {
            str(key): mask(value) if isinstance(value, str) else value
            for key, value in ref.items()
        }
        masked_ref["file"] = mask(filename.strip())
        masked_ref["sha256"] = actual
        resolved_refs.append(masked_ref)
    return resolved_refs, ""


def _source_from_outcome(outcome: Any) -> Mapping[str, Any] | None:
    if not isinstance(outcome, Mapping):
        return None
    return outcome


def _source_from_patch(
    repository: Any, patch_id: str
) -> Mapping[str, Any] | None:
    for row in _repeat_patches(repository):
        if str(row.get("patch_id")) == patch_id:
            return {
                "patch_kind": row.get("patch_kind"),
                "failure_signature": row.get("failure_signature"),
                "case_id": row.get("case_id"),
                "run_id": row.get("run_id"),
                "patch_id": row.get("patch_id"),
                "target": row.get("target"),
                "evidence_refs": row.get("evidence_refs"),
            }
    return None


def _ok(
    project_id: str,
    row: dict[str, Any],
    *,
    created: bool,
    patch_kind: str,
    failure_signature: str,
    case_id: str,
    run_id: str,
    patch_id: str | None,
) -> dict[str, Any]:
    return mask_value(
        {
            "status": "ok",
            "project_id": project_id,
            "created": created,
            "entry": row,
            "patch_kind": patch_kind,
            "failure_signature": failure_signature,
            "case_id": case_id,
            "run_id": run_id,
            "patch_id": patch_id,
        }
    )


def ingest_recurrent_failure(
    connection: Any,
    settings: Any,
    repository: Any,
    *,
    project_id: str,
    outcome: Mapping[str, Any] | None = None,
    patch_id: str | None = None,
) -> dict[str, Any]:
    """Record one recurrent-failure pattern as a masked learning entry."""
    project = str(project_id or "").strip()
    if not project:
        raise ValueError("project_id is required")
    if not is_learning_enabled(settings, project_id=project):
        return {
            "status": "disabled",
            "project_id": project,
            "created": False,
            "entry": None,
        }

    if outcome is not None:
        source = _source_from_outcome(outcome)
        if source is None:
            return _error(
                "insufficient_evidence", project, "invalid_outcome", "outcome must be an object"
            )
    elif patch_id is not None:
        source = _source_from_patch(repository, str(patch_id))
        if source is None:
            return _error(
                "not_found", project, "patch_not_found", f"repeat patch {patch_id!r} not found"
            )
    else:
        return _error(
            "insufficient_evidence", project, "insufficient_evidence", "no outcome or patch_id supplied"
        )

    kind = _patch_kind(source)
    if kind is None:
        return _error(
            "insufficient_evidence",
            project,
            "insufficient_evidence",
            "classification label/patch_kind must be locator, logic or data",
        )
    signature = _text(source, "failure_signature", "signature")
    if signature is None:
        return _error(
            "insufficient_evidence", project, "insufficient_evidence", "failure signature is missing"
        )
    case_id = _text(source, "case_id")
    run_id = _text(source, "run_id")
    if case_id is None or run_id is None:
        return _error(
            "insufficient_evidence", project, "insufficient_evidence", "case_id and run_id are required"
        )

    case_ids = _project_case_ids(repository, project)
    if case_id not in case_ids:
        return _error(
            "not_found", project, "case_not_found", f"case {case_id!r} is not in project {project!r}"
        )

    refs, reason = _resolve_refs(connection, project, run_id, source.get("evidence_refs"))
    if refs is None:
        return _error("insufficient_evidence", project, "insufficient_evidence", reason)

    raw_patch_id = source.get("patch_id")
    patch_ref = str(raw_patch_id) if isinstance(raw_patch_id, str) and raw_patch_id.strip() else None
    target = _text(source, "target") or "-"
    masked_signature = mask(signature)
    masked_target = mask(target)

    key = {"patch_kind": kind, "failure_signature": masked_signature}
    provenance = {
        "key": key,
        "case_id": case_id,
        "run_id": run_id,
        "patch_id": patch_ref,
        "patch_kind": kind,
        "failure_signature": masked_signature,
        "evidence_refs": refs,
    }
    content = (
        f"[recurrent-failure] kind={kind} signature={masked_signature} "
        f"target={masked_target} | avoid: {ADVICE_BY_PATCH_KIND[kind]}"
    )

    store = LearningStore(connection, repository=repository)
    existing = store.find_active(
        project, source_kind=RECURRENT_FAILURE_SOURCE_KIND, provenance=key
    )
    if existing is not None:
        return _ok(
            project,
            existing,
            created=False,
            patch_kind=kind,
            failure_signature=masked_signature,
            case_id=case_id,
            run_id=run_id,
            patch_id=patch_ref,
        )
    recorded = store.record_entry(
        project,
        KIND_BY_PATCH_KIND[kind],
        content,
        source_kind=RECURRENT_FAILURE_SOURCE_KIND,
        provenance=provenance,
    )
    row = recorded.get("entry") if isinstance(recorded, Mapping) else None
    if not isinstance(row, dict):
        row = {}
    return _ok(
        project,
        row,
        created=bool(recorded.get("created")) if isinstance(recorded, Mapping) else False,
        patch_kind=kind,
        failure_signature=masked_signature,
        case_id=case_id,
        run_id=run_id,
        patch_id=patch_ref,
    )


def ingest_project_recurrent_failures(
    connection: Any,
    settings: Any,
    repository: Any,
    *,
    project_id: str,
) -> dict[str, Any]:
    """Ingest every repeat:v1 patch row whose case belongs to ``project_id``."""
    project = str(project_id or "").strip()
    if not project:
        raise ValueError("project_id is required")
    if not is_learning_enabled(settings, project_id=project):
        return {
            "status": "disabled",
            "project_id": project,
            "created": 0,
            "entries": [],
            "entry": None,
        }

    case_ids = _project_case_ids(repository, project)
    ingested: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    created_count = 0
    for row in _repeat_patches(repository):
        case_id = str(row.get("case_id") or "")
        if case_id not in case_ids:
            continue
        patch_id = str(row.get("patch_id") or "")
        try:
            result = ingest_recurrent_failure(
                connection, settings, repository, project_id=project, patch_id=patch_id
            )
        except Exception as exc:
            skipped.append(
                {"patch_id": patch_id, "status": "error", "error": mask(str(exc))[:300]}
            )
            continue
        if result.get("status") == "ok":
            if result.get("created"):
                created_count += 1
            ingested.append(
                {
                    "patch_id": patch_id,
                    "case_id": case_id,
                    "created": bool(result.get("created")),
                    "entry_id": str((result.get("entry") or {}).get("id") or ""),
                    "patch_kind": result.get("patch_kind"),
                }
            )
        else:
            skipped.append(
                {
                    "patch_id": patch_id,
                    "case_id": case_id,
                    "status": result.get("status"),
                }
            )
    return mask_value(
        {
            "status": "ok",
            "project_id": project,
            "created": created_count,
            "ingested": ingested,
            "skipped": skipped,
            "entries": ingested,
            "entry": None,
        }
    )


__all__ = [
    "ADVICE_BY_PATCH_KIND",
    "KIND_BY_PATCH_KIND",
    "PATCH_KINDS",
    "ingest_project_recurrent_failures",
    "ingest_recurrent_failure",
]
