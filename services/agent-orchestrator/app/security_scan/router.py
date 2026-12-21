"""Security scan HTTP routes (M-024 / F-082): scopes, scans, findings.

Mounted once in ``app.api.server`` behind ``_require_settings_token`` (TM-1), so
an anonymous call gets 401 before the request stream is read. Every handler
reads a bounded body (413 before parse), never a Pydantic body model, and maps
every refusal through ``ScanError.http_status`` (D-1).
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.security.secret_masker import mask_value

from .errors import ScanError, status_for
from .service import SecurityScanService

router = APIRouter(prefix="/security")

MAX_SCAN_BODY_BYTES = 256 * 1024


class _PayloadTooLarge(Exception):
    """Body exceeded the route cap; mapped to 413 before any parse."""


def _error(exc: ScanError) -> JSONResponse:
    return JSONResponse(
        status_code=status_for(exc.code),
        content={
            "detail": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


def _too_large() -> JSONResponse:
    return JSONResponse(
        status_code=413,
        content={
            "detail": {
                "code": "PAYLOAD_TOO_LARGE",
                "message": "payload_too_large: request body exceeds the route cap",
            }
        },
    )


async def _read_json(request: Request, limit: int) -> dict[str, Any]:
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            if int(declared) > limit:
                raise _PayloadTooLarge()
        except ValueError:
            pass
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise _PayloadTooLarge()
        chunks.append(chunk)
    if total == 0:
        return {}
    try:
        parsed = json.loads(b"".join(chunks).decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ScanError("INVALID_ARGS", "request body must be a JSON object") from None
    if not isinstance(parsed, dict):
        raise ScanError("INVALID_ARGS", "request body must be a JSON object")
    return parsed


def _service(request: Request) -> SecurityScanService:
    state = request.app.state
    return SecurityScanService(
        state.repository.connection,
        settings=getattr(state, "settings", None),
        evidence_store=getattr(state, "evidence_store", None),
        active_adapter=getattr(state, "security_scan_adapter", None),
        active_approval=getattr(state, "security_scan_approval", None),
    )


@router.get("/scopes")
async def list_security_scopes(request: Request, project_id: str = "") -> Any:
    try:
        scopes = _service(request).list_scopes(project_id)
    except ScanError as exc:
        return _error(exc)
    return {"scopes": scopes}


@router.post("/scopes")
async def create_security_scope(request: Request) -> Any:
    try:
        body = await _read_json(request, MAX_SCAN_BODY_BYTES)
        scope = _service(request).create_scope(
            body.get("project_id"), body.get("origin"), body.get("opt_in", 0)
        )
    except _PayloadTooLarge:
        return _too_large()
    except ScanError as exc:
        return _error(exc)
    return JSONResponse(status_code=201, content={"scope": scope})


@router.get("/scans")
async def list_security_scans(request: Request, project_id: str = "") -> Any:
    try:
        runs = _service(request).list_runs(project_id)
    except ScanError as exc:
        return _error(exc)
    return {"runs": runs}


@router.post("/scans")
async def start_security_scan(request: Request) -> Any:
    try:
        body = await _read_json(request, MAX_SCAN_BODY_BYTES)
        service = _service(request)
        run = service.begin_scan(
            body.get("project_id"),
            body.get("scope_id"),
            mode=body.get("mode", "passive"),
            budget=body.get("budget", 0),
        )
        run = service.run_scan(run["id"])
    except _PayloadTooLarge:
        return _too_large()
    except ScanError as exc:
        return _error(exc)
    return JSONResponse(status_code=201, content={"run": run})


@router.get("/findings")
async def list_security_findings(
    request: Request, project_id: str = "", scan_run_id: str = ""
) -> Any:
    try:
        findings = _service(request).list_findings(
            project_id, scan_run_id or None
        )
    except ScanError as exc:
        return _error(exc)
    return {"findings": [mask_value(item) for item in findings]}
