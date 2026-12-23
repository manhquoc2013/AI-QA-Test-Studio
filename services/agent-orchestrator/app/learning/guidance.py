"""Learned guidance injection (M-035 / F-116 AC-16).

Read-only: selects same-project active learning entries relevant to a query
(tightening to ``top_k`` entries within a token budget), renders a block that
starts with ``## Learned guidance``, and appends it to a baseline prompt.
Disabled flag or an empty query returns ``""`` without touching storage.
"""
from __future__ import annotations

from typing import Any

from app.learning.settings import is_learning_enabled
from app.learning.store import LEARNING_SOURCE_KINDS

GUIDANCE_HEADER = "## Learned guidance"


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def guidance_block(
    connection: Any,
    settings: Any,
    *,
    project_id: str,
    query: str,
    top_k: int = 5,
    max_tokens: int = 800,
) -> str:
    """Return the guidance block for ``query`` or ``""`` when nothing applies."""
    if not is_learning_enabled(settings, project_id=project_id):
        return ""
    text = (query or "").strip()
    if not text:
        return ""
    from app.memory.store import MemoryStore

    rows = MemoryStore(connection).list(project_id, q=text)
    limit = max(1, int(top_k))
    budget = max(1, int(max_tokens))
    used = _estimate_tokens(GUIDANCE_HEADER)
    lines: list[str] = []
    # Relevance is the FTS filter above; rank candidates by confidence and
    # recency so a freshly learned rule is never starved by older same-term rows.
    rowids: dict[str, int] = {}
    try:
        for entry_id, rid in connection.execute(
            "SELECT id, rowid FROM project_memories WHERE project_id = ?",
            (project_id,),
        ).fetchall():
            rowids[str(entry_id)] = int(rid)
    except Exception:
        rowids = {}
    rows = sorted(
        rows,
        key=lambda item: (
            int(item.get("confidence") or 0),
            str(item.get("updated_at") or ""),
            rowids.get(str(item.get("id")), 0),
        ),
        reverse=True,
    )
    for row in rows:
        if len(lines) >= limit:
            break
        if str(row.get("status") or "active") != "active":
            continue
        source_kind = str(row.get("source_kind") or "")
        if source_kind not in LEARNING_SOURCE_KINDS:
            continue
        content = str(row.get("content") or "").strip()
        if not content:
            continue
        line = f"- {content}"
        cost = _estimate_tokens(line)
        if used + cost > budget:
            break
        lines.append(line)
        used += cost
    if not lines:
        return ""
    return "\n".join([GUIDANCE_HEADER, *lines])


def apply_guidance(baseline: str, block: str) -> str:
    """Append a non-empty guidance block to the baseline prompt."""
    if not block or not block.strip():
        return baseline
    return baseline + "\n\n" + block.strip()


__all__ = ["GUIDANCE_HEADER", "apply_guidance", "guidance_block"]
