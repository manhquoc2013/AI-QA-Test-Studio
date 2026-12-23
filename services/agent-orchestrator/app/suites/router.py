"""TestSuite HTTP routes (M-032 / F-108, design DR-1).

Mounted once in ``app.api.server`` behind ``_require_settings_token`` (TM-1),
so an anonymous call is 401 before the request stream is read or any SQL runs.
Every refusal carries a static ``{code, message}`` detail (plus ``field`` on
422); submitted values are never echoed back.
"""
from __future__ import annotations

import json
from typing import Any, Iterable, Optional

from fastapi import APIRouter, HTTPException, Request

from app.suites.service import SuiteError, SuiteService

router = APIRouter(tags=["suites"])

MAX_BODY_BYTES = 256 * 1024
MAX_CASE_IDS = 1000
MAX_NAME_CHARS = 200
MAX_DESCRIPTION_CHARS = 2000
MAX_CRITERIA_BYTES = 16 * 1024

_CREATE_FIELDS = frozenset({"name", "description", "criteria_json"})
_PATCH_FIELDS = frozenset({"project_id", "name", "description", "criteria_json"})
_CASES_FIELDS = frozenset({"project_id", "case_ids"})
_RUN_FIELDS = frozenset({"project_id"})


def _payload_too_large() -> HTTPException:
    return HTTPException(
        status_code=413,
        detail={
            "code": "payload_too_large",
            "message": "request body exceeds the 256 KiB cap",
        },
    )


def _invalid(field: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={"code": "invalid_request", "message": message, "field": field},
    )


def _refusal(exc: SuiteError) -> HTTPException:
    detail: dict[str, Any] = {"code": exc.code, "message": exc.message}
    if exc.status == 422 and exc.field:
        detail["field"] = exc.field
    return HTTPException(status_code=exc.status, detail=detail)


def _service(request: Request) -> SuiteService:
    repository = getattr(request.app.state, "repository", None)
    if repository is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "storage_unavailable", "message": "no repository configured"},
        )
    return SuiteService(repository)


async def _read_body(request: Request, *, optional: bool = False) -> dict[str, Any]:
    """Read a bounded JSON object body; over-cap bodies raise 413 before parse."""
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            if int(declared) > MAX_BODY_BYTES:
                raise _payload_too_large()
        except ValueError:
            pass
    chunks: list[bytes] = []
    total = 0
    try:
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_BODY_BYTES:
                raise _payload_too_large()
            if chunk:
                chunks.append(chunk)
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001 - unreadable body is a client error
        raise _invalid("body", "request body could not be read") from None
    if not chunks:
        if optional:
            return {}
        raise _invalid("body", "request body must be a JSON object")
    try:
        parsed = json.loads(b"".join(chunks).decode("utf-8"))
    except (UnicodeError, ValueError):
        raise _invalid("body", "request body must be valid JSON") from None
    if not isinstance(parsed, dict):
        raise _invalid("body", "request body must be a JSON object")
    return parsed


def _reject_unknown(body: dict[str, Any], allowed: Iterable[str]) -> None:
    if set(body) - set(allowed):
        raise _invalid("body", "request body contains unknown fields")


def _text(
    value: Any,
    field: str,
    *,
    max_chars: int,
    allow_none: bool = False,
    strip: bool = False,
) -> Optional[str]:
    if value is None and allow_none:
        return None
    if not isinstance(value, str):
        raise _invalid(field, "field must be a string")
    resolved = value.strip() if strip else value
    if not resolved.strip():
        raise _invalid(field, "field must not be blank")
    if len(resolved) > max_chars:
        raise _invalid(field, "field exceeds its maximum length")
    return resolved


def _criteria(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise _invalid("criteria_json", "criteria_json must be a JSON object")
    try:
        encoded = json.dumps(value)
    except (TypeError, ValueError):
        raise _invalid("criteria_json", "criteria_json must be JSON-serialisable") from None
    if len(encoded) > MAX_CRITERIA_BYTES:
        raise _invalid("criteria_json", "criteria_json exceeds its maximum size")
    return value


def _body_project_id(body: dict[str, Any]) -> str:
    if "project_id" not in body:
        raise _invalid("project_id", "project_id is required")
    value = _text(body.get("project_id"), "project_id", max_chars=200, strip=True)
    assert value is not None
    return value


def _query_project_id(project_id: Optional[str], *, required: bool) -> Optional[str]:
    if project_id is None or not project_id.strip():
        if required:
            raise _invalid("project_id", "project_id query parameter is required")
        if project_id is not None:
            raise _invalid("project_id", "project_id must not be blank")
        return None
    return project_id.strip()


def _case_ids(value: Any) -> list[str]:
    if not isinstance(value, list):
        raise _invalid("case_ids", "case_ids must be a list of strings")
    if not value:
        raise _invalid("case_ids", "case_ids must not be empty")
    if len(value) > MAX_CASE_IDS:
        raise _invalid("case_ids", "case_ids exceeds its maximum length")
    resolved: list[str] = []
    for entry in value:
        if not isinstance(entry, str) or not entry.strip():
            raise _invalid("case_ids", "case_ids must be non-blank strings")
        resolved.append(entry)
    if len(resolved) != len(set(resolved)):
        raise _invalid("case_ids", "case_ids must not repeat a case id")
    return resolved


@router.get("/projects/{project_id}/suites")
def list_suites(project_id: str, request: Request) -> dict[str, Any]:
    try:
        suites = _service(request).list_suites(project_id)
    except SuiteError as exc:
        raise _refusal(exc) from None
    return {"items": suites}


@router.post("/projects/{project_id}/suites", status_code=201)
async def create_suite(project_id: str, request: Request) -> dict[str, Any]:
    body = await _read_body(request)
    _reject_unknown(body, _CREATE_FIELDS)
    if "name" not in body:
        raise _invalid("name", "name is required")
    name = _text(body.get("name"), "name", max_chars=MAX_NAME_CHARS, strip=True)
    description: Optional[str] = None
    if "description" in body:
        description = _text(
            body.get("description"),
            "description",
            max_chars=MAX_DESCRIPTION_CHARS,
            allow_none=True,
        )
    criteria: Optional[dict[str, Any]] = None
    if body.get("criteria_json") is not None:
        criteria = _criteria(body.get("criteria_json"))
    assert name is not None
    try:
        return _service(request).create_suite(
            project_id,
            name=name,
            description=description,
            criteria_json=criteria,
        )
    except SuiteError as exc:
        raise _refusal(exc) from None


@router.get("/suites/{suite_id}")
def get_suite(suite_id: str, request: Request, project_id: Optional[str] = None) -> dict[str, Any]:
    scope = _query_project_id(project_id, required=False)
    try:
        return _service(request).get_suite(suite_id, scope)
    except SuiteError as exc:
        raise _refusal(exc) from None


@router.patch("/suites/{suite_id}")
async def update_suite(suite_id: str, request: Request) -> dict[str, Any]:
    body = await _read_body(request)
    _reject_unknown(body, _PATCH_FIELDS)
    project_id = _body_project_id(body)
    fields: dict[str, Any] = {}
    if "name" in body:
        fields["name"] = _text(body.get("name"), "name", max_chars=MAX_NAME_CHARS, strip=True)
    if "description" in body:
        fields["description"] = _text(
            body.get("description"),
            "description",
            max_chars=MAX_DESCRIPTION_CHARS,
            allow_none=True,
        )
    if "criteria_json" in body:
        fields["criteria_json"] = _criteria(body.get("criteria_json"))
    if not fields:
        raise _invalid(
            "body", "at least one of name, description or criteria_json is required"
        )
    try:
        return _service(request).update_suite(suite_id, project_id=project_id, fields=fields)
    except SuiteError as exc:
        raise _refusal(exc) from None


@router.delete("/suites/{suite_id}")
def delete_suite(suite_id: str, request: Request, project_id: Optional[str] = None) -> dict[str, Any]:
    scope = _query_project_id(project_id, required=True)
    assert scope is not None
    try:
        deleted = _service(request).delete_suite(suite_id, project_id=scope)
    except SuiteError as exc:
        raise _refusal(exc) from None
    return {"deleted": deleted}


@router.post("/suites/{suite_id}/cases", status_code=201)
async def add_suite_cases(suite_id: str, request: Request) -> dict[str, Any]:
    body = await _read_body(request)
    _reject_unknown(body, _CASES_FIELDS)
    project_id = _body_project_id(body)
    case_ids = _case_ids(body.get("case_ids"))
    try:
        return _service(request).add_cases(suite_id, project_id=project_id, case_ids=case_ids)
    except SuiteError as exc:
        raise _refusal(exc) from None


@router.delete("/suites/{suite_id}/cases/{case_id}")
def remove_suite_case(
    suite_id: str,
    case_id: str,
    request: Request,
    project_id: Optional[str] = None,
) -> dict[str, Any]:
    scope = _query_project_id(project_id, required=True)
    assert scope is not None
    try:
        return _service(request).remove_case(suite_id, project_id=scope, case_id=case_id)
    except SuiteError as exc:
        raise _refusal(exc) from None


@router.put("/suites/{suite_id}/cases")
async def reorder_suite_cases(suite_id: str, request: Request) -> dict[str, Any]:
    body = await _read_body(request)
    _reject_unknown(body, _CASES_FIELDS)
    project_id = _body_project_id(body)
    case_ids = _case_ids(body.get("case_ids"))
    try:
        return _service(request).reorder_cases(
            suite_id, project_id=project_id, case_ids=case_ids
        )
    except SuiteError as exc:
        raise _refusal(exc) from None


@router.post("/suites/{suite_id}/run", status_code=201)
async def run_suite(suite_id: str, request: Request) -> dict[str, Any]:
    body = await _read_body(request, optional=True)
    _reject_unknown(body, _RUN_FIELDS)
    project_id: Optional[str] = None
    if "project_id" in body:
        project_id = _text(body.get("project_id"), "project_id", max_chars=200, strip=True)
    try:
        return _service(request).run_suite(suite_id, project_id=project_id)
    except SuiteError as exc:
        raise _refusal(exc) from None
