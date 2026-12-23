"""Settings HTTP routes (M-015 / F-056): seven routes over the audited store.

The token gate is *not* here: it is attached once, at the mount in
``app.api.server`` (``include_router(..., dependencies=[...])``), so a 401 is
raised before any route body runs a statement (TM-1). This module reads the
catalog and the store from ``app.state`` and never opens a connection.

Routes are registered with ``add_api_route`` rather than decorators so the table
of seven is readable in one place and the mount order is explicit.
"""
from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from app.models.providers import PROVIDERS_KEY, validate_provider
from app.settings.registry import SettingValueError, UnknownSettingKey
from app.settings.resolve import ScopeError
from app.settings.store import MAX_AUDIT_LIMIT, MissingRow, SettingsStore, StaleRevision

router = APIRouter(prefix="/settings", tags=["settings"])

_MISSING = object()

#: Bounded JSON request body for settings writes/validation (M-37). Larger
#: bodies are refused with 413 before parsing, whether or not Content-Length
#: was supplied (streamed bodies are counted as they arrive).
MAX_SETTINGS_BODY_BYTES = 256 * 1024


def _validate_records(
    request: Request,
    key: str,
    value: Any,
    *,
    scope: str = "global",
    scope_id: str = "",
) -> None:
    """SEC-R1/TM-1: the generic write path may not store a record its own route
    would refuse.

    ``models.providers`` is a ``list`` setting, so the store's type check accepts
    any list of objects. The provider route validates each record (slug id, https
    off-box, reference-not-literal credential, allow-listed headers, bounded
    timeout/retry); a plain ``PUT /settings/models.providers`` skipped all of it
    and could persist a record the provider route would never have written. The
    same validator runs here, before the CAS write, so a refused record leaves no
    row and no audit entry.
    """
    if key == PROVIDERS_KEY:
        if not isinstance(value, list):
            return
        for index, item in enumerate(value):
            if not isinstance(item, dict):
                continue  # the store's list-of-objects check reports the shape
            record = {name: field for name, field in item.items() if name != "id"}
            try:
                validate_provider(item.get("id"), record)
            except SettingValueError as exc:
                # The wire carries no free-text message, so the record index rides on
                # the field name: `value[2].secret_ref` says which record and why.
                raise SettingValueError(
                    exc.code,
                    f"models.providers[{index}]: {exc}",
                    key=key,
                    field=f"value[{index}].{exc.field}" if exc.field else f"value[{index}]",
                    expected=exc.expected,
                    allowed=exc.allowed,
                ) from None
        return

    if key == "skills.limits":
        if not isinstance(value, dict):
            return
        from app.skills.install import InstallLimits

        allowed = ("max_bytes", "max_entries")
        unknown = sorted(set(value) - set(allowed))
        if unknown:
            raise SettingValueError(
                "unknown_field",
                f"skills.limits: unknown field {unknown[0]}",
                key=key,
                field=f"value.{unknown[0]}",
                allowed=list(allowed),
            )
        caps = {
            "max_bytes": InstallLimits.max_bytes,
            "max_entries": InstallLimits.max_entries,
        }
        for name, cap in caps.items():
            if name not in value:
                continue
            raw = value[name]
            if isinstance(raw, bool) or not isinstance(raw, int) or not 1 <= raw <= cap:
                raise SettingValueError(
                    "invalid_type",
                    f"skills.limits.{name} must be an integer in 1..{cap}",
                    key=key,
                    field=f"value.{name}",
                    expected=f"int 1..{cap}",
                )
        return

    if key == "agents.profiles":
        if not isinstance(value, dict):
            return
        from app.agents.profiles import validate_profile_map

        try:
            validate_profile_map(value)
        except SettingValueError as exc:
            raise SettingValueError(
                exc.code,
                f"agents.profiles: {exc}",
                key=key,
                field=exc.field,
                expected=exc.expected,
                allowed=exc.allowed,
            ) from None
        return

    if key == "agents.prompts":
        if not isinstance(value, dict):
            return
        from app.agents.prompts import validate_prompts_map

        try:
            validate_prompts_map(value)
        except SettingValueError as exc:
            raise SettingValueError(
                exc.code,
                f"agents.prompts: {exc}",
                key=key,
                field=exc.field,
                expected=exc.expected,
                allowed=exc.allowed,
            ) from None
        return

    if key == "models.bindings":
        if not isinstance(value, dict):
            return
        from app.models.bindings import validate_binding_map

        try:
            rv = _store(request).resolve(
                key=PROVIDERS_KEY, scope=scope, scope_id=scope_id
            )
            providers = rv.value if isinstance(rv.value, list) else []
        except UnknownSettingKey:
            providers = []
        try:
            validate_binding_map(
                value, [item for item in providers if isinstance(item, dict)]
            )
        except SettingValueError as exc:
            field = exc.field
            if field == "bindings":
                field = "value"
            elif field:
                field = f"value.{field}"
            else:
                field = "value"
            raise SettingValueError(
                exc.code,
                f"models.bindings: {exc}",
                key=key,
                field=field,
                expected=exc.expected,
                allowed=exc.allowed,
            ) from None
        return

    if key == "models.routing_bindings":
        if not isinstance(value, dict):
            return
        from app.llm.router import validate_tier_binding_map

        try:
            rv = _store(request).resolve(
                key=PROVIDERS_KEY, scope=scope, scope_id=scope_id
            )
            providers = rv.value if isinstance(rv.value, list) else []
        except UnknownSettingKey:
            providers = []
        try:
            validate_tier_binding_map(
                value, [item for item in providers if isinstance(item, dict)]
            )
        except SettingValueError as exc:
            field = exc.field
            if field and field.startswith("routing_bindings"):
                field = "value" + field[len("routing_bindings") :]
            elif field:
                field = f"value.{field}"
            else:
                field = "value"
            raise SettingValueError(
                exc.code,
                f"models.routing_bindings: {exc}",
                key=key,
                field=field,
                expected=exc.expected,
                allowed=exc.allowed,
            ) from None
        return

    if key in (
        "models.recommend.error_rate_threshold",
        "models.recommend.cost_usd_per_mtok_threshold",
        "models.recommend.min_saving_pct",
        "models.recommend.quality_tolerance",
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return
        cap = 100 if key == "models.recommend.min_saving_pct" else 1
        if value > cap:
            raise SettingValueError(
                "out_of_range",
                f"{key}: must be <= {cap}",
                key=key,
                field="value",
                expected=f"0..{cap}",
            )
        return

    if key == "mcp.connections":
        if not isinstance(value, list):
            return
        from app.mcp.connection_keys import McpRefusal, validate_record

        seen: set[str] = set()
        for index, item in enumerate(value):
            try:
                record = validate_record(item, label=f"value[{index}]")
            except McpRefusal as exc:
                raise SettingValueError(
                    exc.code,
                    f"mcp.connections[{index}]: {exc}",
                    key=key,
                    field=exc.field or f"value[{index}]",
                    expected=exc.expected,
                ) from None
            if record["id"] in seen:
                raise SettingValueError(
                    "duplicate_id",
                    f"mcp.connections[{index}]: duplicate connection id",
                    key=key,
                    field=f"value[{index}].id",
                    expected="unique connection id",
                )
            seen.add(record["id"])
        return

    if key == "mcp.policy":
        if not isinstance(value, dict):
            return
        from app.mcp.connection_keys import McpRefusal
        from app.mcp.policy import validate_policy

        try:
            validate_policy(value)
        except McpRefusal as exc:
            raise SettingValueError(
                exc.code,
                f"mcp.policy: {exc}",
                key=key,
                field=exc.field,
                expected=exc.expected,
            ) from None
        return

    if key == "skills.pins":
        if not isinstance(value, dict):
            return
        from app.extensions.manifest import _ID_RE

        for skill_id, version in value.items():
            if (
                not isinstance(skill_id, str)
                or not _ID_RE.match(skill_id)
                or ".." in skill_id
                or "/" in skill_id
                or "\\" in skill_id
            ):
                raise SettingValueError(
                    "invalid_type",
                    "skills.pins keys must be skill ids",
                    key=key,
                    field="value",
                    expected="skill id",
                )
            label = f"value.{skill_id}"
            if (
                not isinstance(version, str)
                or not version.strip()
                or len(version) > 64
            ):
                raise SettingValueError(
                    "invalid_type",
                    f"skills.pins.{skill_id} must be a version string",
                    key=key,
                    field=label,
                    expected="non-empty version string of at most 64 characters",
                )
        return


def get_schema(request: Request) -> dict[str, Any]:
    """F-054-AC-1: every declared key once, with type, default and scopes."""
    registry = request.app.state.settings_registry
    return {"items": registry.schema()}


def list_settings(
    request: Request,
    scope: str = "global",
    scope_id: str = "",
    key: str | None = None,
) -> Response:
    """F-055-AC-1/AC-2: the effective value of every key, or of one key."""
    store = _store(request)
    try:
        items = [
            item.as_dict()
            for item in store.resolve_all(scope=scope, scope_id=scope_id, key=key)
        ]
    except UnknownSettingKey:
        raise HTTPException(
            status_code=404, detail={"code": "not_found", "field": "key", "key": key}
        ) from None
    except ScopeError as exc:
        raise _failure(exc) from None
    headers = {"ETag": items[0]["etag"]} if len(items) == 1 else {}
    return JSONResponse(content={"items": items}, headers=headers)


def list_audit(
    request: Request,
    key: str | None = None,
    scope: str | None = None,
    scope_id: str | None = None,
    before: int | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """F-056-AC-5: one page of the append-only log, newest first."""
    if limit < 1 or limit > MAX_AUDIT_LIMIT:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "field": "limit", "expected": f"1..{MAX_AUDIT_LIMIT}"},
        )
    items, next_before = _store(request).audit(
        key=key, scope=scope, scope_id=scope_id, before=before, limit=limit
    )
    return {"items": items, "next_before": next_before}


def explain_setting(
    key: str,
    request: Request,
    scope: str = "global",
    scope_id: str = "",
) -> dict[str, Any]:
    """BR-F055-6: the ladder layer by layer, agreeing with the resolved summary."""
    try:
        entries, summary = _store(request).explain(key=key, scope=scope, scope_id=scope_id)
    except (ScopeError, UnknownSettingKey) as exc:
        raise _failure(exc) from None
    body = summary.as_dict()
    body["items"] = [entry.as_dict() for entry in entries]
    return body


def get_setting(
    key: str,
    request: Request,
    scope: str = "global",
    scope_id: str = "",
) -> Response:
    """One key's effective value in the list-item shape (M-034 AC-3 read-back)."""
    store = _store(request)
    try:
        items = [
            item.as_dict()
            for item in store.resolve_all(scope=scope, scope_id=scope_id, key=key)
        ]
    except (ScopeError, UnknownSettingKey) as exc:
        raise _failure(exc) from None
    if not items:
        raise HTTPException(
            status_code=404, detail={"code": "not_found", "field": "key", "key": key}
        )
    headers = {"ETag": items[0]["etag"]}
    return JSONResponse(content=items[0], headers=headers)


async def validate_setting(request: Request) -> dict[str, Any]:
    """F-056-AC-7: a dry run that writes nothing and never echoes a secret."""
    body = await _body(request)
    key = body.get("key")
    if not isinstance(key, str) or not key:
        raise HTTPException(
            status_code=422, detail={"code": "unknown_key", "key": key, "field": "key"}
        )
    if "value" not in body:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "key": key, "field": "value", "expected": "json"},
        )
    scope = body.get("scope", "global")
    scope_id = body.get("scope_id", "")
    if not isinstance(scope, str) or not isinstance(scope_id, str):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "field": "scope", "expected": "string"},
        )
    try:
        _validate_records(request, key, body["value"], scope=scope, scope_id=scope_id)
        valid, errors, normalized = _store(request).validate(
            key=key, scope=scope, scope_id=scope_id, value=body["value"]
        )
    except (ScopeError, UnknownSettingKey, SettingValueError) as exc:
        raise _failure(exc) from None
    return {"valid": valid, "errors": errors, "normalized_value": normalized}


async def put_setting(key: str, request: Request) -> Response:
    """F-056-AC-1/AC-3: compare-and-set against ``if_revision`` (mandatory)."""
    body = await _body(request)
    scope = body.get("scope", "global")
    scope_id = body.get("scope_id", "")
    if not isinstance(scope, str) or not isinstance(scope_id, str):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "key": key, "field": "scope", "expected": "string"},
        )
    if "value" not in body:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "key": key, "field": "value", "expected": "json"},
        )
    if_revision = body.get("if_revision", _MISSING)
    if (
        if_revision is _MISSING
        or isinstance(if_revision, bool)
        or not isinstance(if_revision, int)
        or if_revision < 0
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_type",
                "key": key,
                "field": "if_revision",
                "expected": "int >= 0",
            },
        )
    try:
        _validate_records(request, key, body["value"], scope=scope, scope_id=scope_id)
        result = _store(request).put(
            key=key,
            scope=scope,
            scope_id=scope_id,
            value=body["value"],
            if_revision=if_revision,
        )
    except (SettingValueError, ScopeError, UnknownSettingKey, StaleRevision, MissingRow) as exc:
        raise _failure(exc) from None
    body = result.as_dict()
    # M-15: the UI's SettingsRecord expects the resolved record shape in
    # addition to the write-result fields kept above (key/scope/scope_id/
    # revision/etag). Resolve after the commit so secret values stay masked.
    resolved = _store(request).resolve(
        key=result.key, scope=result.scope, scope_id=result.scope_id
    ).as_dict()
    for field in ("value", "source", "type", "secret", "restart", "is_set"):
        body[field] = resolved[field]
    return JSONResponse(status_code=200, content=body, headers={"ETag": result.etag})


async def delete_setting(
    key: str,
    request: Request,
    scope: str = "global",
    scope_id: str = "",
) -> Response:
    """F-056-AC-2: ``If-Match`` is mandatory; an absent row is a 404."""
    raw = request.headers.get("if-match")
    if raw is None:
        raise HTTPException(status_code=428, detail={"code": "precondition_required", "key": key})
    try:
        if_revision = _parse_if_match(raw)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "precondition_conflict",
                "key": key,
                "field": "if-match",
                "expected": '"<revision>" or *',
            },
        ) from None
    try:
        _store(request).delete(key=key, scope=scope, scope_id=scope_id, if_revision=if_revision)
    except (SettingValueError, ScopeError, UnknownSettingKey, StaleRevision, MissingRow) as exc:
        raise _failure(exc) from None
    return Response(status_code=204)


router.add_api_route("/schema", get_schema, methods=["GET"])
router.add_api_route("", list_settings, methods=["GET"], response_model=None)
router.add_api_route("/audit", list_audit, methods=["GET"])
router.add_api_route("/explain/{key}", explain_setting, methods=["GET"])
router.add_api_route("/{key}", get_setting, methods=["GET"], response_model=None)
router.add_api_route("/validate", validate_setting, methods=["POST"])
router.add_api_route("/{key}", put_setting, methods=["PUT"], response_model=None)
router.add_api_route("/{key}", delete_setting, methods=["DELETE"], response_model=None)


def _store(request: Request) -> SettingsStore:
    return request.app.state.settings


async def _body(request: Request) -> dict[str, Any]:
    """Read a bounded JSON object body; oversized bodies raise 413 (M-37)."""
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            declared_size = int(declared)
        except ValueError:
            declared_size = -1
        if declared_size > MAX_SETTINGS_BODY_BYTES:
            raise _payload_too_large()
    chunks: list[bytes] = []
    total = 0
    try:
        async for chunk in request.stream():
            total += len(chunk)
            if total > MAX_SETTINGS_BODY_BYTES:
                raise _payload_too_large()
            chunks.append(chunk)
        payload = json.loads(b"".join(chunks).decode("utf-8")) if chunks else None
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_body", "field": "body", "expected": "json object"},
        ) from None
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_body", "field": "body", "expected": "json object"},
        )
    return payload


def _payload_too_large() -> HTTPException:
    return HTTPException(
        status_code=413,
        detail={
            "code": "payload_too_large",
            "field": "body",
            "max_bytes": MAX_SETTINGS_BODY_BYTES,
        },
    )


def _parse_if_match(raw: str) -> int | None:
    """``"<n>"``/``W/"<n>"``/``<n>`` mean that revision; ``*`` means any existing."""
    text = raw.strip()
    if text == "*":
        return None
    # D-09: strict contract only — no sign, no padding, no doubled quotes.
    match = re.fullmatch(r'(?:W/)?"(0|[1-9][0-9]*)"|(0|[1-9][0-9]*)', text)
    if match is None:
        raise ValueError(f"not an ETag: {raw!r}")
    digits = match.group(1) if match.group(1) is not None else match.group(2)
    return int(digits)


def _failure(exc: BaseException) -> HTTPException:
    """Map a domain refusal to its wire status; an unmapped error stays a 500."""
    if isinstance(exc, (SettingValueError, ScopeError)):
        return HTTPException(status_code=422, detail=exc.as_dict())
    if isinstance(exc, UnknownSettingKey):
        return HTTPException(
            status_code=422, detail={"code": "unknown_key", "key": exc.key, "field": "key"}
        )
    if isinstance(exc, StaleRevision):
        return HTTPException(
            status_code=409,
            detail={
                "code": "stale_revision",
                "current_revision": exc.current_revision,
                "etag": exc.etag,
            },
            headers={"ETag": exc.etag},
        )
    if isinstance(exc, MissingRow):
        return HTTPException(
            status_code=404,
            detail={
                "code": "not_found",
                "key": exc.key,
                "scope": exc.scope,
                "scope_id": exc.scope_id,
            },
        )
    raise exc
