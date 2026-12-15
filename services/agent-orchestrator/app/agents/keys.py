"""D-04 idempotency keys for agent steps (F-013).

One shape per key, and every key delegates to the frozen M-003 helpers in
`app/ingestion/chunker.py` — this module composes an *identity* with a batch and
step index, it never re-implements the payload frame (D1):

- batch key : ``chunker.batch_key(identity, batch_index)`` = sha256 of
  ``{identity}|batch|{index}|{prefix}`` (prefix stays "" outside ingestion)
- step key  : ``chunker.step_key(batch_key, step_index, step_name)`` = sha256 of
  ``{batch_key}|step|{step_index}|{step_name}``

The identity always carries ``project_id``: the replay cache lives inside one
AgentRuntime instance (`self._replay`, runtime.py:111) and is therefore not
tenant-scoped, so two
projects must never derive the same key from the same document or chat text (D2).

- chat     : ``chat:{project_id}:{sha256(text)}``
- document : ``document:{project_id}:{sha256(frame(title) + frame(text))}``
             (length-prefixed parts: no boundary can be forged), or
             ``document:{project_id}:{doc_id}`` when the caller supplies the
             persisted document id (DD-2: same doc id in two tenants, two keys)
"""
from __future__ import annotations

import hashlib

from app.ingestion import chunker

CHAT_STEP_NAME = "generate"
DOCUMENT_STEP_NAME = "generate_batch"
_STEP_INDEX = 0  # one generation step per batch; a validate step takes index 1

# D-04 frame characters (chunker.py:75,81) plus the line breaks that would split a
# key across log lines. `:` is refused in doc_id only: it is the identity
# separator, so a doc_id carrying it would forge the ``project:doc`` split.
_FRAME_CHARS = ("|", "\x00", "\n", "\r")
_IDENTITY_SEPARATOR = ":"


def _non_empty(value: object, kind: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{kind} must be a non-empty string, got {value!r}")
    return value


def validate_doc_id(doc_id: str) -> str:
    """Return `doc_id` unchanged, or refuse it before any key is derived from it."""
    _non_empty(doc_id, "doc_id")
    for char in (*_FRAME_CHARS, _IDENTITY_SEPARATOR):
        if char in doc_id:
            raise ValueError(
                f"doc_id must not carry {char!r} (it frames the D-04 key): {doc_id!r}"
            )
    return doc_id


def _project_id(project_id: str) -> str:
    _non_empty(project_id, "project_id")
    for char in _FRAME_CHARS:
        if char in project_id:
            raise ValueError(
                f"project_id must not carry {char!r} (it frames the D-04 key): "
                f"{project_id!r}"
            )
    return project_id


def _identity_digest(*parts: str) -> str:
    """The only digest computed here: identities are hashed, keys are delegated.

    Each part is length-prefixed (bytes, deterministic) so a NUL or any other
    character in one part cannot forge the boundary with the next (CWE-20).
    """
    framed = "".join(
        f"{len(part.encode('utf-8'))}:{part}" for part in parts
    )
    return hashlib.sha256(framed.encode("utf-8")).hexdigest()


def chat_identity(project_id: str, text: str) -> str:
    """Document identity of a chat requirement, tenant inside it."""
    return f"chat:{_project_id(project_id)}:{_identity_digest(text)}"


def document_identity(
    project_id: str,
    title: str,
    text: str,
    *,
    doc_id: str | None = None,
) -> str:
    """Identity of a document: the caller's `doc_id` when supplied, else derived."""
    project = _project_id(project_id)
    if doc_id is not None:
        return f"document:{project}:{validate_doc_id(doc_id)}"
    return f"document:{project}:{_identity_digest(title, text)}"


def batch_key_for(identity: str, batch_index: int) -> str:
    """Batch key for an identity — the frozen chunker shape, content prefix empty."""
    return chunker.batch_key(identity, batch_index)


def step_key_for(batch_key_value: str, step_index: int, step_name: str) -> str:
    """Step key chained from a batch key — the frozen chunker shape."""
    return chunker.step_key(batch_key_value, step_index, step_name)


def chat_step_key(project_id: str, text: str) -> str:
    """Idempotency key of the single CHAT_QUICK_CASE generation step."""
    identity = chat_identity(project_id, text)
    return step_key_for(batch_key_for(identity, 0), _STEP_INDEX, CHAT_STEP_NAME)


def document_step_key(
    project_id: str,
    title: str,
    text: str,
    batch_index: int,
    *,
    doc_id: str | None = None,
) -> str:
    """Idempotency key of the generation step of `batch_index` (D2)."""
    identity = document_identity(project_id, title, text, doc_id=doc_id)
    return step_key_for(
        batch_key_for(identity, batch_index), _STEP_INDEX, DOCUMENT_STEP_NAME
    )
