"""Target HTTP routes (M-021 / F-074): profiles, snapshot, act over the core.

Mounted once in ``app.api.server`` behind ``_require_settings_token`` (TM-1), so
an anonymous call gets 401 before the request stream is read. Every handler reads
a bounded body (413 before parse), never a Pydantic body model, and maps every
refusal through ``TargetError.http_status`` (D-1).
"""
from __future__ import annotations

import json
from collections import OrderedDict
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.targets.core import TargetCore, is_targets_enabled  # noqa: F401 (re-export)
from app.targets.errors import TargetError, status_for
from app.targets.mobile_suite import generate_mobile_suite
from app.targets.scan import MobileScanService

router = APIRouter(prefix="/targets")

MAX_PROFILE_BODY_BYTES = 256 * 1024
MAX_ACT_BODY_BYTES = 256 * 1024
MAX_SNAPSHOT_BODY_BYTES = 1024 * 1024
MAX_MOBILE_BODY_BYTES = 16 * 1024


class _PayloadTooLarge(Exception):
    """Body exceeded the route cap; mapped to 413 before any parse."""


def _error(exc: TargetError) -> JSONResponse:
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
        raise TargetError("INVALID_ARGS", "request body must be a JSON object") from None
    if not isinstance(parsed, dict):
        raise TargetError("INVALID_ARGS", "request body must be a JSON object")
    return parsed


def _core(request: Request) -> TargetCore:
    state = request.app.state
    settings = getattr(state, "settings", None)
    snapshots = getattr(state, "target_snapshots", None)
    if snapshots is None:
        snapshots = OrderedDict()
        state.target_snapshots = snapshots
    return TargetCore(
        state.repository.connection, settings=settings, snapshots=snapshots
    )


@router.get("/profiles")
async def list_target_profiles(request: Request, project_id: str = "") -> Any:
    try:
        return {"profiles": _core(request).list_profiles(project_id)}
    except TargetError as exc:
        return _error(exc)


@router.post("/profiles")
async def create_target_profile(request: Request) -> Any:
    try:
        body = await _read_json(request, MAX_PROFILE_BODY_BYTES)
        profile = _core(request).create_profile(
            body.get("project_id"), body.get("kind"), body.get("name"), body.get("config")
        )
    except _PayloadTooLarge:
        return _too_large()
    except TargetError as exc:
        return _error(exc)
    return JSONResponse(status_code=201, content={"profile": profile})


@router.post("/snapshot")
async def take_target_snapshot(request: Request) -> Any:
    try:
        body = await _read_json(request, MAX_SNAPSHOT_BODY_BYTES)
        # SEC-R-1: the sync adapter call runs in a worker thread, never on the loop.
        snapshot = await run_in_threadpool(
            _core(request).snapshot,
            body.get("project_id"),
            target_kind=body.get("target_kind"),
            raw_tree=body.get("raw_tree"),
            root_ref=body.get("root_ref"),
            profile_id=body.get("profile_id"),
            run_id=body.get("run_id"),
            case_id=body.get("case_id"),
        )
    except _PayloadTooLarge:
        return _too_large()
    except TargetError as exc:
        return _error(exc)
    return {"snapshot": snapshot}


@router.post("/act")
async def act_on_target(request: Request) -> Any:
    try:
        body = await _read_json(request, MAX_ACT_BODY_BYTES)
        result = await run_in_threadpool(
            _core(request).act,
            body.get("snapshot_id"),
            body.get("ref"),
            body.get("action"),
            project_id=body.get("project_id"),
        )
    except _PayloadTooLarge:
        return _too_large()
    except TargetError as exc:
        return _error(exc)
    return {"result": result}


@router.post("/scan")
async def scan_mobile_target(request: Request) -> Any:
    """F-122: Android context scan into the 6 SiteModel tables (16 KiB body)."""
    try:
        body = await _read_json(request, MAX_MOBILE_BODY_BYTES)
        state = request.app.state
        settings = getattr(state, "settings", None)
        service = MobileScanService(state.repository.connection, settings=settings)
        result = await run_in_threadpool(
            service.scan,
            body.get("project_id"),
            body.get("profile_id"),
            max_screens=body.get("max_screens"),
            max_steps=body.get("max_steps"),
        )
    except _PayloadTooLarge:
        return _too_large()
    except TargetError as exc:
        return _error(exc)
    return {"scan": result}


@router.post("/suites")
async def generate_mobile_e2e_suite(request: Request) -> Any:
    """F-122: mobile E2E suite from one scanned SiteModel (16 KiB body)."""
    try:
        body = await _read_json(request, MAX_MOBILE_BODY_BYTES)
        state = request.app.state
        settings = getattr(state, "settings", None)
        result = await run_in_threadpool(
            generate_mobile_suite,
            state.repository,
            state.repository.connection,
            project_id=body.get("project_id"),
            profile_id=body.get("profile_id"),
            site_hash=body.get("site_hash"),
            site_model_id=body.get("site_model_id"),
            settings=settings,
        )
    except _PayloadTooLarge:
        return _too_large()
    except TargetError as exc:
        return _error(exc)
    return {"suite": result}
