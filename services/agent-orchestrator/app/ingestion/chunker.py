"""Document chunking & token estimation (§3 Bước 2) + batch planning (§3 Bước 3)
and D-04 deterministic idempotency keys."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_FENCE_OPEN_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
_FENCE_CLOSE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[ \t]*$")


@dataclass(frozen=True)
class Chunk:
    section_path: str
    content: str
    token_estimate: int


def estimate_tokens(text: str) -> int:
    """Rough token estimate: 4 characters ≈ 1 token.

    SIMPLIFICATION: GĐ1 uses the length heuristic; upgrade path is a real
    tokenizer (tiktoken / local model tokenizer) once LLM budget control (D-05)
    lands.
    """
    return len(text) // 4


def chunk_markdown(text: str) -> list[Chunk]:
    """Split markdown on headings; each heading owns its body until the next.

    Text before the first heading becomes a preamble chunk with an empty
    section_path. SIMPLIFICATION: GĐ1 records the immediate heading only; the
    full breadcrumb (parent headings joined by '/') upgrades later.
    """
    if not text:
        return []
    headings: list[tuple[int, str, str]] = []
    fence_char = ""
    fence_len = 0
    offset = 0
    for raw_line in text.splitlines(keepends=True):
        line = raw_line.rstrip("\r\n")
        if fence_char:
            closing = _FENCE_CLOSE_RE.match(line)
            if (
                closing
                and closing.group(1)[0] == fence_char
                and len(closing.group(1)) >= fence_len
            ):
                fence_char = ""
                fence_len = 0
        else:
            opening = _FENCE_OPEN_RE.match(line)
            if opening:
                marker = opening.group(1)
                fence_char = marker[0]
                fence_len = len(marker)
            else:
                heading = _HEADING_RE.match(line)
                if heading:
                    headings.append((offset, heading.group(1), heading.group(2)))
        offset += len(raw_line)
    if not headings:
        content = text.strip()
        return [Chunk("", content, estimate_tokens(content))] if content else []
    chunks: list[Chunk] = []
    cursor = 0
    for i, (start, hashes, title) in enumerate(headings):
        if start > cursor:
            preamble = text[cursor:start].strip()
            if preamble:
                chunks.append(Chunk("", preamble, estimate_tokens(preamble)))
        end = headings[i + 1][0] if i + 1 < len(headings) else len(text)
        content = text[start:end].strip()
        section_path = f"{hashes} {title}"
        chunks.append(Chunk(section_path, content, estimate_tokens(content)))
        cursor = end
    return chunks


def plan_batches(n: int, min: int = 15, max: int = 25) -> list[int]:
    """Plan case-generation batch sizes (§3 Bước 3).

    Invariants: every batch ≤ `max` and the sizes sum exactly to `n`. Batches are
    as balanced as possible; `min` is a soft floor — a batch falls below it only
    when the `max` ceiling forces it (n < min × ceil(n/max)).
    """
    if n <= 0:
        return []
    if n <= max:
        return [n]
    count = -(-n // max)  # ceil(n / max)
    base, remainder = divmod(n, count)
    return [base + 1] * remainder + [base] * (count - remainder)


def batch_key(doc_id: str, batch_index: int, content_prefix: str = "") -> str:
    """D-04 idempotency key for a generation batch: deterministic sha256."""
    payload = f"{doc_id}|batch|{batch_index}|{content_prefix}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def step_key(batch_key_value: str, step_index: int, step_name: str = "") -> str:
    """D-04 idempotency key for a step inside a batch; chained from the batch key."""
    payload = f"{batch_key_value}|step|{step_index}|{step_name}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
