"""Learned guidance injection (M-035 / F-116 AC-16).

Read-only: selects same-project active learning entries relevant to a query
(tightening to ``top_k`` entries within a token budget), renders a block that
starts with ``## Learned guidance``, and appends it to a baseline prompt.
Disabled flag or an empty query returns ``""`` without touching storage.
"""
from __future__ import annotations

from typing import Any

from app.learning.settings import is_learning_enabled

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
    for row in rows:
        if len(lines) >= limit:
            break
        if str(row.get("status") or "active") != "active":
            continue
        source_kind = str(row.get("source_kind") or "")
        if not source_kind.startswith("learning."):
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
