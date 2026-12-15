"""Provider HTTP routes (M-016 / F-057): three routes over the M-015 store.

The token gate is *not* here: it is attached once, at the mount in
``app.api.server``, so a 401 is raised before any route body runs a statement
(TM-1). The record is validated by :mod:`app.models.providers` first and written
exactly once through ``SettingsStore.put`` — the compare-and-set, the audit row
and ``settings.changed`` all come from that one call, so a refusal leaves zeros.

The body/scope/precondition helpers below are public because the binding and
probe routes share them: one spelling of "one precondition, one layer, one wire
error shape" across the whole ``/models`` subtree.
"""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.models.providers import (
    PROVIDERS_KEY,
    find_index,
    is_masked_secret_ref,
    mask_key_preview,
    mask_provider,
    validate_provider,
    validate_provider_id,
)
from app.models.bindings import read_providers
from app.settings.registry import SettingValueError, UnknownSettingKey
from app.settings.resolve import ScopeContext, ScopeError, check_scope
from app.settings.store import MissingRow, SettingsStore, StaleRevision

router = APIRouter(tags=["models"])

_BODY_REFUSED = {"code": "invalid_type", "field": "body", "expected": "object"}


def failure(exc: Exception) -> HTTPException:
    """Map a store/validation exception onto its wire answer."""
    if isinstance(exc, SettingValueError):
        detail = exc.as_dict()
        detail.setdefault("message", str(exc))
        return HTTPException(status_code=422, detail=detail)
    if isinstance(exc, ScopeError):
        detail = {"code": getattr(exc, "code", "unknown_scope")}
        for name in ("scope", "scope_id", "expected"):
            value = getattr(exc, name, None)
            if value is not None:
                detail[name] = value
        detail.setdefault("message", str(exc))
        return HTTPException(status_code=422, detail=detail)
    if isinstance(exc, UnknownSettingKey):
        return HTTPException(status_code=422, detail={"code": "unknown_key", "key": exc.key})
    if isinstance(exc, StaleRevision):
        return HTTPException(
            status_code=409,
            detail={
                "code": "stale_revision",
                "current_revision": exc.current_revision,
                "etag": exc.etag,
                "message": "if_revision is behind the stored revision; re-read and retry",
            },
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


#: F-3: bounded JSON request body shared by the provider, MCP policy,
#: connection and binding routers. Oversized bodies are refused with 413 before
#: parsing, whether or not Content-Length was supplied (streams are counted).
MAX_BODY_BYTES = 256 * 1024


def _body_too_large() -> HTTPException:
    return HTTPException(
        status_code=413,
        detail={
            "code": "payload_too_large",
            "field": "body",
            "max_bytes": MAX_BODY_BYTES,
        },
    )


async def read_body(request: Request, *, optional: bool = False) -> dict[str, Any]:
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            declared_size = int(declared)
        except ValueError:
            declared_size = -1
        if declared_size > MAX_BODY_BYTES:
            raise _body_too_large()
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_BODY_BYTES:
            raise _body_too_large()
        chunks.append(chunk)
    raw = b"".join(chunks)
    if not raw.strip():
        if optional:
            return {}
        raise HTTPException(status_code=422, detail=dict(_BODY_REFUSED))
    try:
        body = json.loads(raw)
    except ValueError:
        raise HTTPException(status_code=422, detail=dict(_BODY_REFUSED)) from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=422, detail=dict(_BODY_REFUSED))
    return body


def _parse_if_revision(raw: Any) -> int:
    if isinstance(raw, bool):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "field": "if_revision", "expected": "int >= 0"},
        )
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "field": "if_revision", "expected": "int >= 0"},
        ) from None
    if value < 0:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "field": "if_revision", "expected": "int >= 0"},
        )
    return value


def require_if_revision(request: Request, body: dict[str, Any]) -> int:
    """One precondition per write: body ``if_revision``, ``If-Match``, or query."""
    if "if_revision" in body:
        raw: Any = body["if_revision"]
    elif request.headers.get("if-match"):
        raw = request.headers["if-match"].strip().strip('"')
    elif "if_revision" in request.query_params:
        raw = request.query_params["if_revision"]
    else:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_type",
                "field": "if_revision",
                "expected": "If-Match header or if_revision (one is required)",
            },
        )
    return _parse_if_revision(raw)


def optional_if_revision(request: Request, body: dict[str, Any]) -> int | None:
    """The write precondition when one was sent, else ``None`` (H-09)."""
    raw: Any
    if body.get("if_revision") is not None:
        raw = body["if_revision"]
    else:
        headers = getattr(request, "headers", None)
        query = getattr(request, "query_params", None)
        if headers is not None and headers.get("if-match"):
            raw = headers["if-match"].strip().strip('"')
        elif query is not None and "if_revision" in query:
            raw = query["if_revision"]
        else:
            return None
    return _parse_if_revision(raw)


def resolve_scope(request: Request, body: dict[str, Any]) -> ScopeContext:
    scope = body.get("scope", request.query_params.get("scope", "global"))
    scope_id = body.get("scope_id", request.query_params.get("scope_id", ""))
    if not isinstance(scope, str) or not isinstance(scope_id, str):
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_type", "field": "scope", "expected": "string"},
        )
    try:
        return check_scope(request.app.state.connection, scope, scope_id)
    except ScopeError as exc:
        raise failure(exc) from None


def _store(request: Request) -> SettingsStore:
    return request.app.state.settings


def current_layer(request: Request, ctx: ScopeContext) -> tuple[list[Any], int]:
    """The value and revision of *this* layer of ``models.providers``."""
    row = request.app.state.connection.execute(
        "SELECT value_json, revision FROM app_settings"
        " WHERE key = ? AND scope = ? AND scope_id = ?",
        (PROVIDERS_KEY, ctx.scope, ctx.scope_id),
    ).fetchone()
    if row is None:
        return [], 0
    value = json.loads(row[0])
    return (value if isinstance(value, list) else []), int(row[1])


def layer_revision(request: Request, ctx: ScopeContext, key: str) -> int:
    """The revision of one exact ``(key, scope, scope_id)`` row — the CAS cursor.

    A read may serve a value inherited from a wider layer, but the revision it
    publishes must be the one the following ``PUT`` compares against, or a
    scoped read -> write cycle would be refused with ``current_revision=0``.
    """
    row = request.app.state.connection.execute(
        "SELECT revision FROM app_settings WHERE key = ? AND scope = ? AND scope_id = ?",
        (key, ctx.scope, ctx.scope_id),
    ).fetchone()
    return int(row[0]) if row is not None else 0


@router.get("/providers")
async def list_providers(request: Request) -> JSONResponse:
    """Every provider the ladder resolves here, each ref reduced to its scheme.

    The list comes from the resolve ladder (a provider stored at ``global`` is
    visible at project scope, which is what the factory uses), the revision from
    this layer — the precondition the next ``PUT`` will CAS.
    """
    ctx = resolve_scope(request, {})
    items, _ = read_providers(_store(request), scope=ctx.scope, scope_id=ctx.scope_id)
    revision = layer_revision(request, ctx, PROVIDERS_KEY)
    etag = f'"{revision}"'
    return JSONResponse(
        status_code=200,
        content={
            "items": [_listed_provider(item) for item in items],
            "revision": revision,
            "etag": etag,
            "scope": ctx.scope,
            "scope_id": ctx.scope_id,
        },
        headers={"ETag": etag},
    )


def _listed_provider(item: dict[str, Any]) -> dict[str, Any]:
    """A record as the list shows it: ref masked, plus whether its key opens.

    ``secret_ready`` only answers the yes/no — the value is dropped at once and
    never put on the wire — so a form can tell a provider whose key is present
    from one whose ``env://`` name is unset, without ever seeing either key.
    """
    row = mask_provider(item)
    try:
        from app.models.provider_probe import open_provider_secret

        row["secret_ready"] = bool(open_provider_secret(item))
    except Exception:  # noqa: BLE001 - an unopenable ref is simply "not ready"
        row["secret_ready"] = False
    if not row.get("secret_hint") and isinstance(item.get("secret_ref"), str) and item.get("secret_ref"):
        row["secret_hint"] = _secret_hint_for(item.get("secret_ref"))
    return row


@router.put("/providers/{provider_id}")
async def put_provider(provider_id: str, request: Request) -> JSONResponse:
    """Upsert one record: validate the whole value, then one CAS write."""
    body = await read_body(request)
    ctx = resolve_scope(request, body)
    if_revision = require_if_revision(request, body)
    items, _ = current_layer(request, ctx)
    body = _keep_secret_on_edit(body, items, provider_id)
    try:
        record = validate_provider(
            provider_id, body, secret_hint=_secret_hint_for(body.get("secret_ref"))
        )
    except SettingValueError as exc:
        raise failure(exc) from None
    index = find_index(items, record["id"])
    if index >= 0:
        items[index] = record
    else:
        items.append(record)
    try:
        result = _store(request).put(
            key=PROVIDERS_KEY,
            scope=ctx.scope,
            scope_id=ctx.scope_id,
            value=items,
            if_revision=if_revision,
        )
    except (SettingValueError, ScopeError, UnknownSettingKey, StaleRevision, MissingRow) as exc:
        raise failure(exc) from None
    return JSONResponse(
        status_code=200,
        content={
            "provider": mask_provider(record),
            "revision": result.revision,
            "etag": result.etag,
        },
        headers={"ETag": result.etag},
    )


def _secret_hint_for(secret_ref: Any) -> str | None:
    """The masked preview of a keyring-backed ref: first 3 … last 3 characters.

    Derived here, at write time, from the value the keyring actually holds; a
    ``null`` for env refs, an unreadable entry or a missing backend. The full
    value never leaves this function — only the already-masked preview is put on
    the record, and ``secret_hint`` is not a writable field.
    """
    if not isinstance(secret_ref, str) or not secret_ref.startswith("keyring://"):
        return None
    try:
        from app.data.secrets import default_store
        from app.security.secrets import parse_secret_ref, resolve_secret

        value = resolve_secret(parse_secret_ref(secret_ref), default_store())
    except Exception:  # noqa: BLE001 - an unreadable key just means no preview
        return None
    return mask_key_preview(value) if isinstance(value, str) else None


def _keep_secret_on_edit(
    body: dict[str, Any], items: list[Any], provider_id: str
) -> dict[str, Any]:
    """An update that omits the credential keeps the one already stored.

    The list never echoes a ref value — ``mask_provider`` reduces it to its
    scheme — so a form that reopens a saved provider has nothing valid to send
    back. An absent or empty ``secret_ref`` for an existing id therefore means
    "unchanged": the stored ref is reused as-is. A new provider still needs one,
    and the client never supplies a value here — it only decides to keep it.
    """
    raw_ref = body.get("secret_ref")
    if raw_ref not in (None, "") and not is_masked_secret_ref(raw_ref):
        return body
    index = find_index(items, provider_id)
    if index < 0:
        return body
    existing = items[index].get("secret_ref")
    if isinstance(existing, str) and existing:
        merged = dict(body)
        merged["secret_ref"] = existing
        return merged
    return body


KEYRING_SERVICE = "ai-qa-test-studio"


def _keyring_ref(provider_id: str) -> str:
    return f"keyring://{KEYRING_SERVICE}/{provider_id}"


@router.put("/providers/{provider_id}/secret")
async def put_provider_secret(provider_id: str, request: Request) -> JSONResponse:
    """Store an API key in the OS credential store and hand back its reference.

    The value is never echoed, never audited and never written to settings: the
    provider record only gains ``keyring://ai-qa-test-studio/<provider_id>``,
    which :func:`app.security.secrets.resolve_secret` opens in-process. At rest
    the value is encrypted by the platform (DPAPI on Windows, Keychain on macOS,
    libsecret on Linux), so a copied settings database carries no credential.

    The id is the same slug the record route accepts (H-09). ``if_revision`` is
    optional: when sent it is the layer revision CAS the key write against, so a
    stale form is refused with 409 before the keyring is touched; a provider
    with no record yet may still store its key first, which is the create flow.
    """
    try:
        pid = validate_provider_id(provider_id)
    except SettingValueError as exc:
        raise failure(exc) from None
    body = await read_body(request)
    api_key = body.get("api_key")
    if not isinstance(api_key, str) or not api_key.strip():
        return JSONResponse(status_code=400, content={"code": "api_key_required"})
    if_revision = optional_if_revision(request, body)
    if if_revision is not None:
        ctx = resolve_scope(request, body)
        current = layer_revision(request, ctx, PROVIDERS_KEY)
        if if_revision != current:
            raise failure(StaleRevision(current))
    from app.data.secrets import default_store

    try:
        default_store().put(f"{KEYRING_SERVICE}/{pid}", api_key.strip())
    except Exception:  # no keyring backend: refuse rather than store plaintext
        return JSONResponse(status_code=503, content={"code": "secret_store_unavailable"})
    return JSONResponse(
        status_code=200,
        content={
            "secret_ref": _keyring_ref(pid),
            "secret_hint": mask_key_preview(api_key.strip()),
        },
    )


@router.delete("/providers/{provider_id}/secret")
async def delete_provider_secret(provider_id: str, request: Request) -> JSONResponse:
    """Remove a keyring entry (UI rollback when the following record save fails)."""
    try:
        pid = validate_provider_id(provider_id)
    except SettingValueError as exc:
        raise failure(exc) from None
    from app.data.secrets import default_store

    try:
        default_store().revoke(f"{KEYRING_SERVICE}/{pid}")
    except Exception:  # no keyring backend: nothing could have been stored there
        return JSONResponse(status_code=503, content={"code": "secret_store_unavailable"})
    return JSONResponse(status_code=200, content={"deleted": pid, "secret_ref": None})


@router.delete("/providers/{provider_id}")
async def delete_provider(provider_id: str, request: Request) -> JSONResponse:
    """Remove one record; the last removal drops the row and leaves one audit entry."""
    body = await read_body(request, optional=True)
    ctx = resolve_scope(request, body)
    if_revision = require_if_revision(request, body)
    try:
        pid = validate_provider_id(provider_id)
    except SettingValueError as exc:
        raise failure(exc) from None
    items, _ = current_layer(request, ctx)
    index = find_index(items, pid)
    if index < 0:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "not_found",
                "key": PROVIDERS_KEY,
                "scope": ctx.scope,
                "scope_id": ctx.scope_id,
                "id": pid,
            },
        )
    remaining = items[:index] + items[index + 1 :]
    try:
        if remaining:
            result = _store(request).put(
                key=PROVIDERS_KEY,
                scope=ctx.scope,
                scope_id=ctx.scope_id,
                value=remaining,
                if_revision=if_revision,
            )
            revision, etag = result.revision, result.etag
        else:
            _store(request).delete(
                key=PROVIDERS_KEY,
                scope=ctx.scope,
                scope_id=ctx.scope_id,
                if_revision=if_revision,
            )
            revision, etag = 0, '"0"'
    except (SettingValueError, ScopeError, UnknownSettingKey, StaleRevision, MissingRow) as exc:
        raise failure(exc) from None
    return JSONResponse(
        status_code=200,
        content={"deleted": pid, "revision": revision, "etag": etag},
        headers={"ETag": etag},
    )
