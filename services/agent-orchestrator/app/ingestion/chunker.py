"""Document chunking & token estimation (§3 Bước 2) + batch planning (§3 Bước 3)
and D-04 deterministic idempotency keys."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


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
    matches = list(_HEADING_RE.finditer(text))
    if not matches:
        content = text.strip()
        return [Chunk("", content, estimate_tokens(content))] if content else []
    chunks: list[Chunk] = []
    cursor = 0
    for i, match in enumerate(matches):
        if match.start() > cursor:
            preamble = text[cursor:match.start()].strip()
            if preamble:
                chunks.append(Chunk("", preamble, estimate_tokens(preamble)))
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[match.start():end].strip()
        section_path = f"{match.group(1)} {match.group(2)}"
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
