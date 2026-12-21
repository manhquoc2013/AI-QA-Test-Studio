"""Project memory HTTP routes (M-023 / F-081).

Mounted once in ``app.api.server`` behind ``_require_settings_token`` (TM-1), so
an anonymous call is 401 before the request stream is read. Guard order in each
handler: 403 ``MEMORY_DISABLED`` (opt-in, fail closed) → 404 unknown project or
memory → 413 body cap → 422 validation. Every handler reads a bounded body and
never uses a Pydantic body model; every refusal maps through
``MemoryError.http_status`` with no request value echoed.
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.memory import MemoryError, MemoryStore, read_enabled

router = APIRouter()

#: Hard cap on a memory request body, checked before any parse (TM-6 / 413).
MAX_MEMORY_BODY_BYTES = 256 * 1024


class _PayloadTooLarge(Exception):
    """Body exceeded the route cap; mapped to 413 before any parse."""


def _error(exc: MemoryError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "detail": {
                "code": exc.code,
                "message": exc.message,
                "details": {},
            }
        },
    )


def _too_large() -> JSONResponse:
    exc = MemoryError("PAYLOAD_TOO_LARGE")
    return JSONResponse(
        status_code=413,
        content={"detail": {"code": exc.code, "message": exc.message, "details": {}}},
    )


async def _read_json(request: Request, cap: int) -> dict[str, Any]:
    """Read a bounded JSON object body or raise ``_PayloadTooLarge``/``MemoryError``."""
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > cap:
            raise _PayloadTooLarge()
        chunks.append(chunk)
    raw = b"".join(chunks)
    if not raw.strip():
        return {}
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise MemoryError("INVALID_ARGS") from None
    if not isinstance(parsed, dict):
        raise MemoryError("INVALID_ARGS")
    return parsed


def _store(request: Request) -> MemoryStore:
    state = request.app.state
    return MemoryStore(
        state.connection,
        settings=state.settings,
        repository=state.repository,
    )


def _require_enabled(request: Request, project_id: str | None = None) -> None:
    if not read_enabled(request.app.state.settings, project_id=project_id):
        raise MemoryError("MEMORY_DISABLED")


def _memory_project(store: MemoryStore, memory_id: str) -> str | None:
    """Project that owns ``memory_id``; an absent row resolves to the global layer."""
    row = store.get(memory_id)
    if row is None:
        return None
    project_id = row.get("project_id")
    return project_id if isinstance(project_id, str) and project_id else None


@router.post("/projects/{project_id}/memories")
async def create_memory(project_id: str, request: Request) -> Any:
    try:
        _require_enabled(request, project_id)
        if not request.app.state.repository.get_project(project_id):
            raise MemoryError("NOT_FOUND")
        body = await _read_json(request, MAX_MEMORY_BODY_BYTES)
        row, created = _store(request).create(
            project_id,
            body.get("kind"),
            body.get("content"),
            confidence=body.get("confidence", 5),
            expires_at=body.get("expires_at"),
            provenance=body.get("provenance"),
            source_kind=body.get("source_kind", "manual"),
            source_id=body.get("source_id"),
            supersedes=body.get("supersedes"),
        )
    except _PayloadTooLarge:
        return _too_large()
    except MemoryError as exc:
        return _error(exc)
    return JSONResponse(status_code=201 if created else 200, content=row)


@router.get("/projects/{project_id}/memories")
async def list_memories(
    project_id: str,
    request: Request,
    kind: str | None = None,
    q: str | None = None,
) -> Any:
    try:
        _require_enabled(request, project_id)
        if not request.app.state.repository.get_project(project_id):
            raise MemoryError("NOT_FOUND")
        items = _store(request).list(project_id, kind=kind, q=q)
    except MemoryError as exc:
        return _error(exc)
    return {"items": items, "memories": items}


@router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str, request: Request) -> Any:
    try:
        store = _store(request)
        _require_enabled(request, _memory_project(store, memory_id))
        result = store.delete(memory_id)
    except MemoryError as exc:
        return _error(exc)
    return JSONResponse(status_code=200, content=result)


@router.post("/memories/{memory_id}/feedback")
async def feedback_memory(memory_id: str, request: Request) -> Any:
    try:
        store = _store(request)
        _require_enabled(request, _memory_project(store, memory_id))
        body = await _read_json(request, MAX_MEMORY_BODY_BYTES)
        row = store.feedback(memory_id, body.get("helpful"))
    except _PayloadTooLarge:
        return _too_large()
    except MemoryError as exc:
        return _error(exc)
    return JSONResponse(status_code=200, content=row)


__all__ = ["MAX_MEMORY_BODY_BYTES", "router"]
