"""Learning entry store (M-035): reuses ``project_memories`` via MemoryStore.

No DDL, no new table: entries are ordinary memory rows with dot-namespaced
``source_kind`` values and a provenance key used for dedupe (``find_active``
before ``create``). Every row read back is masked by ``MemoryStore``.
"""
from __future__ import annotations

import json
from typing import Any

from app.memory.store import MemoryStore

MISUNDERSTANDING_SOURCE_KIND = "learning.misunderstanding"
RECURRENT_FAILURE_SOURCE_KIND = "learning.recurrent_failure"
LEARNING_SOURCE_KINDS: tuple[str, ...] = (
    MISUNDERSTANDING_SOURCE_KIND,
    RECURRENT_FAILURE_SOURCE_KIND,
)
_TRUE_SOURCE_KINDS: tuple[str, ...] = (
    *LEARNING_SOURCE_KINDS,
    "learning.guidance",
)


def _provenance(row: dict[str, Any]) -> dict[str, Any]:
    prov = row.get("provenance")
    if isinstance(prov, dict):
        return prov
    raw = row.get("provenance_json")
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except Exception:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


class LearningStore:
    """Thin wrapper over :class:`MemoryStore` with provenance dedupe."""

    def __init__(self, connection: Any, repository: Any = None) -> None:
        self._connection = connection
        self._memory = MemoryStore(connection, repository=repository)

    def find_active(
        self,
        project_id: str,
        *,
        source_kind: str | None = None,
        provenance: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Return the active entry for ``(project_id, source_kind, provenance)``."""
        wanted = provenance if isinstance(provenance, dict) else {}
        rows = self._connection.execute(
            "SELECT id FROM project_memories WHERE project_id = ? AND status = 'active'",
            (project_id,),
        ).fetchall()
        ids = {str(row[0]) for row in rows}
        if not ids:
            return None
        for row in self._memory.list(project_id):
            if str(row.get("id")) not in ids:
                continue
            if source_kind is not None and row.get("source_kind") != source_kind:
                continue
            data = _provenance(row)
            if all(str(data.get(key)) == str(value) for key, value in wanted.items()):
                return row
        return None

    def record_entry(
        self,
        project_id: str,
        kind: str,
        content: str,
        *,
        source_kind: str,
        provenance: dict[str, Any] | None = None,
        source_id: str | None = None,
        confidence: Any = None,
    ) -> dict[str, Any]:
        """Create one learning entry, replaying the existing active duplicate."""
        prov = dict(provenance or {})
        existing = self.find_active(
            project_id, source_kind=source_kind, provenance=prov
        )
        if existing is not None:
            return {"entry": existing, "created": False}
        kwargs: dict[str, Any] = {
            "source_kind": source_kind,
            "provenance": prov or None,
        }
        if source_id is not None:
            kwargs["source_id"] = source_id
        if confidence is not None:
            kwargs["confidence"] = confidence
        row, created = self._memory.create(project_id, kind, content, **kwargs)
        return {"entry": row, "created": bool(created)}

    def list_entries(
        self, project_id: str, *, source_kind: str | None = None
    ) -> list[dict[str, Any]]:
        """Project-scoped, masked learning entries only."""
        allowed = (source_kind,) if source_kind else _TRUE_SOURCE_KINDS
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for row in self._memory.list(project_id):
            if row.get("source_kind") not in allowed:
                continue
            row_id = str(row.get("id"))
            if row_id in seen:
                continue
            seen.add(row_id)
            out.append(row)
        return out


__all__ = [
    "LEARNING_SOURCE_KINDS",
    "MISUNDERSTANDING_SOURCE_KIND",
    "RECURRENT_FAILURE_SOURCE_KIND",
    "LearningStore",
]
