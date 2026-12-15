"""The model catalogue a provider itself publishes (M-016 / F-057).

One endpoint and one key serve many model ids, and every OpenAI-compatible
gateway answers ``GET {base_url}/models`` with the list — so the form offers what
the provider actually has instead of asking a person to type ids from memory.
No vendor table is baked in: the endpoint is the source.

Same discipline as the connection probe: one outbound request, a wall-clock
ceiling, redirects never followed (the request carries the credential), and an
answer that never echoes the key or the endpoint.
"""
from __future__ import annotations

import json
import socket
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from app.models.provider_probe import (
    AUTH,
    DNS,
    HTTP_4XX,
    PROBE_DEADLINE_SECONDS,
    TIMEOUT,
    TLS,
    TRANSPORT,
    _ResponseHolder,
    open_provider_secret,
    run_bounded,
)

#: A catalogue is a suggestion list, not a mirror; bound what one answer carries.
MAX_MODELS = 300

#: Bound on one listing response body (bytes): an oversized or endless listing
#: is refused as TRANSPORT instead of being read into memory without limit.
MAX_BODY = 512 * 1024

_MESSAGES = {
    AUTH: "the provider rejected the credential (HTTP 401/403)",
    TIMEOUT: "the endpoint did not answer within the deadline",
    TLS: "the TLS handshake to the endpoint failed",
    DNS: "the endpoint host did not resolve",
    TRANSPORT: "the request to the endpoint failed in transport",
    HTTP_4XX: "the endpoint refused the model listing",
}


@dataclass(frozen=True)
class ModelList:
    ok: bool
    code: str | None
    http_status: int | None
    latency_ms: int
    models: list[str]

    def as_dict(self) -> dict[str, Any]:
        listed = len(self.models)
        return {
            "ok": self.ok,
            "code": self.code,
            "http_status": self.http_status,
            "latency_ms": self.latency_ms,
            "models": list(self.models),
            "message": _MESSAGES.get(
                self.code or "",
                f"the endpoint listed {listed} model{'s' if listed != 1 else ''}",
            ),
        }


def _result(
    code: str | None, *, http_status: int | None = None, elapsed: float = 0.0,
    models: list[str] | None = None,
) -> ModelList:
    return ModelList(
        ok=code is None,
        code=code,
        http_status=http_status,
        latency_ms=int(elapsed * 1000),
        models=list(models or []),
    )


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """TM-3: the request carries the credential, so no hop is ever followed."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def _classify(exc: BaseException) -> ModelList:
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code in (401, 403):
            return _result(AUTH, http_status=exc.code)
        if 300 <= exc.code < 400:
            return _result(TRANSPORT, http_status=exc.code)
        return _result(HTTP_4XX, http_status=exc.code)
    if isinstance(exc, ssl.SSLError):
        return _result(TLS)
    if isinstance(exc, socket.gaierror):
        return _result(DNS)
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return _result(TIMEOUT)
    return _result(TRANSPORT)


def parse_models(payload: Any) -> list[str]:
    """The ids inside an OpenAI-shaped listing, in the order the endpoint gave.

    Accepts ``{"data": [{"id": ...}]}``, ``{"models": [...]}`` and a bare list,
    because gateways differ on the wrapper while agreeing on the ids.
    """
    entries: Any = payload
    if isinstance(payload, dict):
        entries = payload.get("data")
        if not isinstance(entries, list):
            entries = payload.get("models")
    names: list[str] = []
    for item in entries if isinstance(entries, list) else []:
        if isinstance(item, str):
            name = item
        elif isinstance(item, dict):
            name = item.get("id") or item.get("name") or ""
        else:
            name = ""
        text = str(name).strip()
        if text and text not in names:
            names.append(text)
        if len(names) >= MAX_MODELS:
            break
    return names


def _read_bounded(response: Any, limit: int) -> tuple[bytes, bool]:
    """Read at most ``limit`` bytes from ``response``: ``(body, truncated)``."""
    try:
        raw = response.read(limit + 1)
    except TypeError:
        # A bare fake whose read() takes no size argument (small fixed fixture).
        raw = response.read()
    if isinstance(raw, str):
        raw = raw.encode("utf-8", "replace")
    data = bytes(raw or b"")
    if len(data) > limit:
        return data[:limit], True
    return data, False


def list_provider_models(
    provider: dict[str, Any],
    *,
    timeout: float = PROBE_DEADLINE_SECONDS,
    opener: Any = None,
    secret_store: Any = None,
) -> ModelList:
    """One bounded ``GET {base_url}/models`` against the provider's own endpoint."""
    started = time.monotonic()
    try:
        api_key = open_provider_secret(provider, secret_store)
    except Exception:  # noqa: BLE001 - an unopenable ref is an auth answer
        return _result(AUTH)
    base = str(provider.get("base_url", "")).rstrip("/")
    request = urllib.request.Request(
        f"{base}/models",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        },
        method="GET",
    )
    holder = _ResponseHolder(opener or urllib.request.build_opener(_NoRedirect))
    box: dict[str, Any] = {}

    def _call(box: dict[str, Any]) -> None:
        try:
            with holder.open(request, timeout=timeout) as response:
                body, truncated = _read_bounded(response, MAX_BODY)
            if truncated:
                box["oversized"] = True
            else:
                box["body"] = body
        except BaseException as exc:  # noqa: BLE001 - classified below
            box["error"] = exc

    remaining = timeout - (time.monotonic() - started)
    finished, box = run_bounded(_call, timeout=remaining, abort=holder.abort)
    holder.release()
    elapsed = time.monotonic() - started
    if not finished:
        return _result(TIMEOUT, elapsed=elapsed)
    error = box.get("error")
    if error is not None:
        failed = _classify(error)
        return _result(failed.code, http_status=failed.http_status, elapsed=elapsed)
    if box.get("oversized"):
        return _result(TRANSPORT, elapsed=elapsed)
    try:
        payload = json.loads(box.get("body") or b"{}")
    except (ValueError, TypeError):
        return _result(TRANSPORT, elapsed=elapsed)
    return _result(None, http_status=200, elapsed=elapsed, models=parse_models(payload))
