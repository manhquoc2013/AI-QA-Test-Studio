"""Token-budgeted recall over project memory (M-023 / F-081 AC-3, AC-8, AC-9).

Disabled memory returns ``[]`` without touching the connection. When enabled,
due rows are swept, the query is quoted token-by-token for FTS5 MATCH, results
are ordered by relevance (bm25) then confidence then recency, capped at
``recall_top_k`` and packed greedily under ``min(max_tokens, recall_max_tokens)``
using the shared ``ceil(len(content)/4)`` estimate — an item that does not fit
is dropped whole. Recall never increments ``use_count`` / ``last_used_at``.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from app.memory.errors import MemoryError
from app.memory.settings import (
    read_enabled,
    read_recall_max_tokens,
    read_recall_top_k,
)
from app.memory.store import MemoryStore, _as_row, _fts_query, _now
from app.security.secret_masker import mask_value


def estimate_tokens(text: str) -> int:
    """Shared rough token estimate: ``ceil(len(text)/4)``."""
    return (len(text) + 3) // 4


def recall(
    connection: sqlite3.Connection,
    project_id: str,
    query: str,
    max_tokens: int | None = None,
    *,
    settings: Any = None,
) -> list[dict[str, Any]]:
    """Return whole memory rows matching ``query`` within the token budget."""
    if not read_enabled(settings, project_id=project_id):
        return []
    if not isinstance(project_id, str) or not project_id:
        return []
    if not isinstance(query, str) or not query.strip():
        return []
    if max_tokens is not None:
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int):
            raise MemoryError("INVALID_ARGS")
        if max_tokens <= 0:
            return []
    match = _fts_query(query)
    if not match:
        return []
    store = MemoryStore(connection, settings=settings)
    store.sweep(project_id)
    top_k = read_recall_top_k(settings, project_id=project_id)
    ceiling = read_recall_max_tokens(settings, project_id=project_id)
    if max_tokens is not None:
        ceiling = min(ceiling, max_tokens)
    now = _now()
    try:
        rows = connection.execute(
            "SELECT m.* FROM project_memories_fts"
            " JOIN project_memories m ON m.id = project_memories_fts.memory_id"
            " WHERE project_memories_fts MATCH ?"
            " AND project_memories_fts.project_id = ? AND m.project_id = ?"
            " AND m.status = 'active'"
            " AND (m.expires_at IS NULL OR m.expires_at > ?)"
            " ORDER BY bm25(project_memories_fts) ASC, m.confidence DESC,"
            " m.updated_at DESC, m.id ASC LIMIT ?",
            (match, project_id, project_id, now, top_k),
        ).fetchall()
    except sqlite3.OperationalError:
        raise MemoryError("INVALID_ARGS") from None
    results: list[dict[str, Any]] = []
    used = 0
    for row in rows:
        item = mask_value(_as_row(row))
        cost = estimate_tokens(str(item.get("content") or ""))
        if used + cost > ceiling:
            continue
        used += cost
        results.append(item)
    return results


__all__ = ["estimate_tokens", "recall"]
