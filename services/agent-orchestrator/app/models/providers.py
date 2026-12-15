"""Provider records inside ``models.providers`` (M-016 / F-057).

One provider is one *element* of the ``list`` value M-015 stores, so this module
is the validation surface for that element and nothing else: the record schema,
the base-URL rule mirrored from the desktop draft validator
(``apps/desktop-ui/src/components/settings/providers.ts``), the closed header
allowlist, and the two credential refusals — a literal anywhere in the record, or
a ref outside the M-012 namespace.

Nothing here opens a connection. The route validates the whole record first and
only then writes once through ``SettingsStore.put``, so a refusal leaves zero
rows, zero audit entries and no keyring lookup (F-057-AC-2, F-058-AC-1..2).
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

from app.security.secret_masker import mask_value
from app.security.secrets import (
    InvalidSecretRefError,
    SecretLeakDetectedError,
    assert_clean_text,
    parse_secret_ref,
)
from app.settings.registry import SettingValueError, canonical_json, mask_ref

PROVIDERS_KEY = "models.providers"
BINDINGS_KEY = "models.bindings"

PROVIDER_KINDS: tuple[str, ...] = (
    "openai",
    "anthropic",
    "google",
    "azure",
    "openrouter",
    "kilo",
    "freellmapi",
    "ollama",
    "custom",
)

#: Gateways the UI can offer by name: one OpenAI-compatible endpoint.
#: ``kilo`` is the Kilo AI Gateway (drop-in ``/chat/completions``); the key is
#: never stored here — the record points at an ``env://`` name the launcher sets.
PROVIDER_PRESETS: dict[str, dict[str, str]] = {
    "kilo": {
        "name": "Kilo AI Gateway",
        "base_url": "https://ai-gateway.kilo.ai/api/v1",
        "secret_ref": "env://QA_KILO_API_KEY",
        # The gateway's free router ("Auto Free", isFree: true, no credits): a
        # first connection costs nothing. Swap to a paid id for real workloads —
        # the free tier may log prompts upstream.
        "model": "kilo-auto/free",
    },
    # FreeLLMAPI (github.com/tashfeenahmed/freellmapi) is a local, self-hosted
    # OpenAI-compatible router in front of many free-tier providers: one unified
    # `freellmapi-…` bearer key, base URL `<host>:3001/v1` (the desktop tray app
    # listens on 127.0.0.1:31415 instead), model "auto" lets the router pick and
    # fail over on 429/5xx. Personal experimentation only, per its README.
    # No secret_ref here: the person pastes the API key directly in the provider
    # form, it goes to the OS keyring, and the record keeps the keyring:// ref
    # the secret route hands back — never an env:// reference.
    "freellmapi": {
        "name": "FreeLLMAPI (router cục bộ)",
        "base_url": "http://127.0.0.1:3001/v1",
        "model": "auto",
    },
}


def preset_for(kind: str) -> dict[str, str]:
    """The prefilled record fields for a preset kind, ``{}`` for a plain kind."""
    return dict(PROVIDER_PRESETS.get(kind, {}))


#: Kinds the UI may prefill instead of asking for a base URL by hand.
PRESET_KINDS: tuple[str, ...] = tuple(PROVIDER_PRESETS)
#: F-057-AC-4: a *declared* set, not an ``x-*`` prefix — ``x-evil`` is refused.
HEADER_ALLOWLIST: frozenset[str] = frozenset(
    {"x-tenant", "x-organization", "x-project", "x-region", "x-api-version"}
)
RECORD_FIELDS: tuple[str, ...] = (
    "id",
    "kind",
    "name",
    "base_url",
    "model",
    "models",
    "secret_ref",
    # Server-derived only: first 3 + last 3 characters of the stored key, so the
    # UI can show which key is saved without ever handing the value back.
    "secret_hint",
    "timeout",
    "retry",
    "headers",
    "enabled",
)
#: What a PUT body may carry: the record minus the path id and the derived hint,
#: plus the CAS field. A client can never write ``secret_hint`` itself.
WRITABLE_FIELDS: frozenset[str] = (
    frozenset(RECORD_FIELDS) - {"id", "secret_hint"}
) | {"if_revision"}


def mask_key_preview(secret: str) -> str:
    """The only form a stored API key may ever be shown in: ``abc…xyz``.

    First three and last three characters, for a key long enough that those six
    reveal nothing useful; a short value is reduced to a bare placeholder. The
    middle is never part of the string, so no consumer can "unmask" it.
    """
    value = secret.strip()
    if len(value) < 10:
        return "•••"
    return f"{value[:3]}…{value[-3:]}"

TIMEOUT_RANGE = (1, 120)
RETRY_RANGE = (0, 3)
MAX_HEADERS = 10
MAX_TEXT = 2048
#: One endpoint and one key can serve many model ids; the record keeps them all
#: and names the default first, so every reader that wants "the model" still
#: gets one string.
MAX_MODELS = 20
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
_SAFE_LABEL_RE = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})

_BASE_URL_MESSAGE = (
    "base_url must be an absolute http(s) URL with an API path and no userinfo, "
    "query or fragment; plain http:// is accepted only for localhost, 127.0.0.1, "
    "::1 or a *.local host"
)
_SECRET_REF_MESSAGE = (
    "secret_ref must be a ref: env://<NAME> where NAME starts with QA_, TEST_ or "
    "E2E_ (segments ORCH, APP, HOST, AWS, OPENAI and ANTHROPIC are denied) or "
    "keyring://<service>/<key>; a literal credential is never accepted"
)


def refuse(
    code: str,
    message: str,
    *,
    field: str | None = None,
    provider_id: str | None = None,
    expected: Any = None,
    allowed: Any = None,
) -> SettingValueError:
    """A refusal with the wire ``code``; no client value is ever echoed."""
    detail = f"provider {provider_id}: {message}" if provider_id else message
    return SettingValueError(
        code, detail, key=PROVIDERS_KEY, field=field, expected=expected, allowed=allowed
    )


def _label(name: Any) -> str:
    """A field name safe to echo: anything else is reported as ``body``."""
    return str(name) if isinstance(name, str) and _SAFE_LABEL_RE.match(name) else "body"


def refuse_if_literal(value: Any, *, field: str, provider_id: str | None = None) -> None:
    """Refuse a value the masker would redact (F-057-AC-4, F-058-AC-1)."""
    try:
        assert_clean_text(canonical_json(value), f"{PROVIDERS_KEY}.{field}")
    except SecretLeakDetectedError:
        raise refuse(
            "secret_literal",
            "a credential literal is refused: store a ref (env:// or keyring://) "
            "and keep the value out of the record",
            field=field,
            provider_id=provider_id,
            expected="ref",
        ) from None


def validate_provider_id(raw: Any) -> str:
    """The record id is the slug in the path (F-057-AC-5: unique)."""
    if not isinstance(raw, str) or not _ID_RE.match(raw):
        raise refuse(
            "invalid_type",
            "id must be a slug: lower-case letters, digits and dashes, at most 40 "
            "characters, starting with a letter or digit",
            field="id",
            expected="slug",
        )
    return raw


def is_local_host(host: str) -> bool:
    """Same predicate as the desktop draft validator, so UI and API agree."""
    name = host.lower().strip("[]")
    return name in _LOCAL_HOSTS or name.endswith(".local")


def validate_base_url(raw: Any, provider_id: str | None = None) -> str:
    """Absolute URL, no credentials/query/fragment, and a service path."""
    if not isinstance(raw, str):
        raise refuse("invalid_base_url", _BASE_URL_MESSAGE, field="base_url", provider_id=provider_id)
    text = raw.strip()
    if not text or len(text) > MAX_TEXT or any(ch in text for ch in " \t\r\n"):
        raise refuse("invalid_base_url", _BASE_URL_MESSAGE, field="base_url", provider_id=provider_id)
    try:
        parts = urlsplit(text)
        host = parts.hostname or ""
    except ValueError:
        raise refuse(
            "invalid_base_url", _BASE_URL_MESSAGE, field="base_url", provider_id=provider_id
        ) from None
    bad = (
        parts.scheme not in ("https", "http")
        or not host
        or bool(parts.username)
        or bool(parts.password)
        or bool(parts.query)
        or bool(parts.fragment)
        or parts.path in ("", "/")
        or (parts.scheme == "http" and not is_local_host(host))
    )
    if bad:
        raise refuse("invalid_base_url", _BASE_URL_MESSAGE, field="base_url", provider_id=provider_id)
    return text


def validate_headers(raw: Any, provider_id: str | None = None) -> dict[str, Any]:
    """The closed allowlist of extra request headers (F-057-AC-4)."""
    if raw is None:
        return {}
    if not isinstance(raw, dict) or len(raw) > MAX_HEADERS:
        raise refuse(
            "invalid_type",
            f"headers must be an object of at most {MAX_HEADERS} entries",
            field="headers",
            provider_id=provider_id,
            expected="object",
        )
    out: dict[str, Any] = {}
    for name, value in raw.items():
        label = str(name).lower() if isinstance(name, str) else ""
        if label not in HEADER_ALLOWLIST:
            raise refuse(
                "header_not_allowed",
                "header name is not in the declared allowlist",
                field="headers",
                provider_id=provider_id,
                allowed=sorted(HEADER_ALLOWLIST),
            )
        # Inside the allowlist the value is inspected; outside it the name already
        # refused the header, so no value is read (nor echoed).
        if label in out:
            raise refuse(
                "invalid_type",
                "the same header name appears twice",
                field="headers",
                provider_id=provider_id,
            )
        out[label] = _header_value(value, provider_id)
    return out


#: A bare header value that is long and drawn from one alphabet looks like a key
#: rather than configuration: 16+ hex chars, or 32+ chars of base64/64-url.
_HEX_VALUE = re.compile(r"^[0-9a-fA-F]{16,}$")
_OPAQUE_VALUE = re.compile(r"^[A-Za-z0-9+/=_.-]{32,}$")


def _header_value(value: Any, provider_id: str | None) -> Any:
    """A header value is a ref object or mask-clean plain configuration.

    F-057-AC-4 / BR-F057-4: the value passes through the masker and a
    credential-shaped plain string is refused outright, so no raw credential can
    reach ``app_settings.value_json`` or its audit copy — not even one the
    masker's patterns miss (a 32-char hex key under ``x-tenant``).
    """
    if isinstance(value, dict):
        if set(value) != {"$secret"} or not isinstance(value.get("$secret"), str):
            raise refuse(
                "invalid_secret_ref",
                'a header value object must be {"$secret": "<env|keyring>://<key>"}',
                field="headers",
                provider_id=provider_id,
                expected="secret_ref",
            )
        try:
            locator = parse_secret_ref(value["$secret"])
        except InvalidSecretRefError:
            raise refuse(
                "invalid_secret_ref",
                "the header secret ref must be env://<NAME> or keyring://<service>/<key>",
                field="headers",
                provider_id=provider_id,
                expected="secret_ref",
            ) from None
        return {"$secret": f"{locator.scheme}://{locator.key}"}
    if not isinstance(value, str):
        raise refuse(
            "invalid_type",
            "a header value must be one line of 1..2048 characters",
            field="headers",
            provider_id=provider_id,
            expected="string",
        )
    text = value.strip()
    if not text or len(text) > MAX_TEXT or any(ch in text for ch in "\r\n"):
        raise refuse(
            "invalid_type",
            "a header value must be one line of 1..2048 characters",
            field="headers",
            provider_id=provider_id,
            expected="string",
        )
    if "://" in text:
        # A ref spelling that is not a ref: never store it as if it were plain.
        raise refuse(
            "invalid_secret_ref",
            "a header value with a scheme must be a valid env:// or keyring:// ref",
            field="headers",
            provider_id=provider_id,
            expected="secret_ref",
        )
    refuse_if_literal({"value": text}, field="headers", provider_id=provider_id)
    if _HEX_VALUE.match(text) or _OPAQUE_VALUE.match(text):
        raise refuse(
            "invalid_secret_ref",
            "a credential-shaped header value is refused: send it as a ref "
            '({"$secret": "env://<NAME>"}) instead of a literal',
            field="headers",
            provider_id=provider_id,
            expected="secret_ref",
        )
    return text


def validate_secret_ref(raw: Any, provider_id: str | None = None) -> str:
    """A ref in the M-012 namespace; the credential itself never crosses the wire."""
    if not isinstance(raw, str) or not raw.strip():
        raise refuse(
            "invalid_secret_ref",
            _SECRET_REF_MESSAGE,
            field="secret_ref",
            provider_id=provider_id,
            expected="secret_ref",
        )
    text = raw.strip()
    try:
        locator = parse_secret_ref(text)
    except InvalidSecretRefError:
        code = "secret_literal" if mask_value(text) != text else "invalid_secret_ref"
        raise refuse(
            code,
            _SECRET_REF_MESSAGE,
            field="secret_ref",
            provider_id=provider_id,
            expected="secret_ref",
        ) from None
    return f"{locator.scheme}://{locator.key}"


def _text(raw: Any, field: str, provider_id: str) -> str:
    if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_TEXT:
        raise refuse(
            "invalid_type",
            f"{field} must be 1..{MAX_TEXT} characters",
            field=field,
            provider_id=provider_id,
            expected="string",
        )
    return raw.strip()


def _models(raw_models: Any, raw_default: Any, provider_id: str) -> list[str]:
    """The record's model list, default first, deduped; at least one model.

    Backward compatible: a body that sends only ``model`` gets ``[model]``. A
    body that sends both puts the named default first, so ``model`` and
    ``models[0]`` never disagree.
    """
    default = ""
    if raw_default not in (None, ""):
        default = _text(raw_default, "model", provider_id)
    ordered: list[str] = [default] if default else []
    if raw_models is not None:
        if not isinstance(raw_models, list) or not 1 <= len(raw_models) <= MAX_MODELS:
            raise refuse(
                "invalid_type",
                f"models must be a list of 1..{MAX_MODELS} model names",
                field="models",
                provider_id=provider_id,
                expected="list",
            )
        for item in raw_models:
            name = _text(item, "models", provider_id)
            if name not in ordered:
                ordered.append(name)
    if not ordered:
        raise refuse(
            "invalid_type",
            "a provider needs at least one model",
            field="model",
            provider_id=provider_id,
            expected="string",
        )
    return ordered


def _bounded_int(raw: Any, field: str, bounds: tuple[int, int], provider_id: str) -> int:
    low, high = bounds
    if isinstance(raw, bool) or not isinstance(raw, int) or not low <= raw <= high:
        raise refuse(
            "invalid_type",
            f"{field} must be an integer in {low}..{high}",
            field=field,
            provider_id=provider_id,
            expected=f"int {low}..{high}",
        )
    return raw


def validate_provider(
    provider_id: Any, payload: Any, *, secret_hint: str | None = None
) -> dict[str, Any]:
    """Return the canonical record or raise :class:`SettingValueError` (422).

    Order matters for the oracle: the whole value is validated before the CAS
    read, so a refused record never reaches the store (zero rows, zero audit).
    """
    pid = validate_provider_id(provider_id)
    if not isinstance(payload, dict):
        raise refuse(
            "invalid_type", "the body must be a JSON object", field="body", expected="object"
        )
    for name, value in payload.items():
        if name in WRITABLE_FIELDS:
            continue
        refuse_if_literal(value, field=_label(name), provider_id=pid)
        raise refuse(
            "unknown_field",
            "the provider record has no such field",
            field=_label(name),
            provider_id=pid,
            allowed=sorted(RECORD_FIELDS),
        )

    kind = payload.get("kind")
    if kind not in PROVIDER_KINDS:
        raise refuse(
            "invalid_type",
            "kind must be one of the declared provider kinds",
            field="kind",
            provider_id=pid,
            expected="enum",
            allowed=list(PROVIDER_KINDS),
        )
    secret_ref = validate_secret_ref(payload.get("secret_ref"), pid)
    if kind == "freellmapi" and secret_ref.startswith("env://"):
        raise refuse(
            "invalid_secret_ref",
            "the FreeLLMAPI API key is entered directly and kept in the OS "
            "keyring; env:// references are not accepted for this provider",
            field="secret_ref",
            provider_id=pid,
            expected="keyring://<service>/<key>",
        )
    record: dict[str, Any] = {
        "id": pid,
        "kind": kind,
        "name": _text(payload.get("name"), "name", pid),
        "base_url": validate_base_url(payload.get("base_url"), pid),
        "model": "",  # replaced below by the first entry of the model list
        "models": _models(payload.get("models"), payload.get("model"), pid),
        "secret_ref": secret_ref,
        "secret_hint": secret_hint,
        "timeout": _bounded_int(payload.get("timeout", 60), "timeout", TIMEOUT_RANGE, pid),
        "retry": _bounded_int(payload.get("retry", 0), "retry", RETRY_RANGE, pid),
        "headers": validate_headers(payload.get("headers", {}), pid),
        "enabled": payload.get("enabled", True),
    }
    # One spelling of the default: the first model the record carries.
    record["model"] = record["models"][0]
    if not isinstance(record["enabled"], bool):
        raise refuse(
            "invalid_type",
            "enabled must be a boolean",
            field="enabled",
            provider_id=pid,
            expected="boolean",
        )
    # Belt and braces: the canonical record is re-scanned as one text.
    refuse_if_literal(record, field="record", provider_id=pid)
    return record


def mask_provider(record: dict[str, Any]) -> dict[str, Any]:
    """The only shape a provider leaves in: every ref is reduced to its scheme."""
    masked = dict(record)
    masked["secret_ref"] = mask_ref(record.get("secret_ref"))
    masked["secret_hint"] = record.get("secret_hint")
    headers = record.get("headers")
    if isinstance(headers, dict):
        masked["headers"] = {
            name: (mask_ref(value["$secret"]) if isinstance(value, dict) and "$secret" in value else value)
            for name, value in headers.items()
        }
    return masked


_MASKED_REF_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://\*\*\*$")


def is_masked_secret_ref(value: Any) -> bool:
    """True for the scheme-only object GET/list publishes for a stored ref.

    ``{"$secret": "env://***", "is_set": True}`` carries the scheme and nothing
    else, so a reopened form has no usable ref to send back. The edit path
    treats it as "unchanged" for an existing record; a new record still refuses
    it (H-02). Anything else — including a literal hidden under ``$secret`` —
    is not a mask.
    """
    if not isinstance(value, dict) or not set(value) <= {"$secret", "is_set"}:
        return False
    secret = value.get("$secret")
    if not isinstance(secret, str) or not _MASKED_REF_RE.match(secret):
        return False
    return value.get("is_set", True) is True


def find_index(items: list[Any], provider_id: str) -> int:
    for index, item in enumerate(items):
        if isinstance(item, dict) and item.get("id") == provider_id:
            return index
    return -1
