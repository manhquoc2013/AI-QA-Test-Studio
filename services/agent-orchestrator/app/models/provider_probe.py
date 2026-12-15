"""Bounded connection probe for one provider record (M-016 / F-058).

One outbound request, a 5 s wall-clock ceiling, no redirect following (TM-3: the
request carries the credential, so it must never be replayed at another host),
and a result that never echoes the key, the endpoint or the request.

The 60 s cache is keyed by :func:`provider_cache_key` on the scope pair, the
provider id, the layer revision and a digest of the provider record: a changed
endpoint/ref/model in another scope or at the same revision is never answered
from a stale entry, while an operator reload does not spend another request.
"""
from __future__ import annotations

import hashlib
import json
import socket
import ssl
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from app.data.secrets import default_store
from app.llm.adapter import (
    LLMError,
    LLMHTTPError,
    LLMTimeoutError,
    LLMTransportError,
    OpenAICompatibleClient,
)
from app.security.secrets import UnresolvableSecretRefError, parse_secret_ref, resolve_secret

#: The wall clock the route promises (5 s) with headroom for the request's own
#: overhead, so a hung endpoint is answered strictly inside the budget.
PROBE_DEADLINE_SECONDS = 4.5
CACHE_TTL_SECONDS = 60.0

#: Bound on live probe/catalogue workers. A worker that hits the wall clock is
#: aborted (its response/socket closed best-effort) and frees its slot as soon
#: as the blocked call unwinds; when every slot is held a probe answers TIMEOUT
#: instead of piling up threads.
MAX_INFLIGHT_PROBES = 8
_INFLIGHT = threading.BoundedSemaphore(MAX_INFLIGHT_PROBES)

#: Token budget for the probe turn. A reasoning backend spends its first ~100
#: completion tokens thinking: at 8 the gateway (kilo-auto/free among them)
#: returns ``finish_reason=length`` with ``content: null`` — a healthy endpoint
#: reported as a failure, and at temperature 0 the request stalls to the wall
#: clock. 256 leaves room for the thought plus a one-word answer.
PROBE_MAX_TOKENS = 256

#: The closed taxonomy a caller may branch on.
AUTH = "AUTH"
HTTP_4XX = "HTTP_4xx"
TIMEOUT = "TIMEOUT"
TLS = "TLS"
DNS = "DNS"
TRANSPORT = "TRANSPORT"
PROBE_CODES: tuple[str, ...] = (AUTH, HTTP_4XX, TIMEOUT, TLS, DNS, TRANSPORT)

_MESSAGES = {
    AUTH: "the provider rejected the credential (HTTP 401/403)",
    TIMEOUT: "the endpoint did not answer within 5 s",
    TLS: "the TLS handshake to the endpoint failed",
    DNS: "the endpoint host did not resolve",
    TRANSPORT: "the request to the endpoint failed in transport",
}


@dataclass(frozen=True)
class ProbeResult:
    ok: bool
    code: str | None
    http_status: int | None
    latency_ms: int
    checked_at: str
    message: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "code": self.code,
            "http_status": self.http_status,
            "latency_ms": self.latency_ms,
            "checked_at": self.checked_at,
            "message": self.message,
        }


class ProbeCache:
    """In-process result cache; entries expire by wall clock, not by request."""

    def __init__(self, ttl: float = CACHE_TTL_SECONDS) -> None:
        self._ttl = ttl
        self._items: dict[tuple[str, ...], tuple[float, ProbeResult]] = {}

    def get(self, key: tuple[str, ...]) -> ProbeResult | None:
        item = self._items.get(key)
        if item is None:
            return None
        stored_at, result = item
        if time.monotonic() - stored_at > self._ttl:
            self._items.pop(key, None)
            return None
        return result

    def put(self, key: tuple[str, ...], result: ProbeResult) -> None:
        self._items[key] = (time.monotonic(), result)

    def clear(self) -> None:
        self._items.clear()


def provider_cache_key(
    *,
    scope: str,
    scope_id: str,
    provider_id: str,
    revision: int,
    provider: dict[str, Any],
) -> tuple[str, ...]:
    """Scope-aware, record-specific key for the 60 s probe cache.

    The cache is app-wide and revisions are per scope, so the key pins the
    scope pair and the provider id besides the layer revision, plus a digest of
    the whole record (``base_url``, ``secret_ref``, ``model``/``models``,
    ``headers``, ...). The record stores a ref, never the secret itself.
    """
    canonical = json.dumps(
        provider, sort_keys=True, default=str, separators=(",", ":")
    )
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return (
        str(scope),
        str(scope_id),
        str(provider_id),
        str(revision),
        digest,
    )


def _close_quietly(response: Any) -> None:
    """Best-effort socket shutdown + close; never raises on a timed-out worker."""
    sock = None
    try:
        sock = response.fp.raw._sock  # urllib HTTPResponse
    except Exception:  # noqa: BLE001 - optional attribute on test doubles
        sock = None
    if sock is not None:
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except Exception:  # noqa: BLE001 - already closed / fake socket
            pass
    close = getattr(response, "close", None)
    if callable(close):
        try:
            close()
        except Exception:  # noqa: BLE001 - closing a broken stream must not raise
            pass


class _ResponseHolder:
    """Opener wrapper that exposes the live response for deadline abort.

    The adapter/test opener stays the transport; this wrapper only keeps a
    reference so the caller's thread can close the response/socket when the
    wall clock wins instead of leaving the worker holding it open.
    """

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self._lock = threading.Lock()
        self._response: Any = None
        self._aborted = False

    def open(self, request: Any, timeout: float) -> Any:
        with self._lock:
            if self._aborted:
                raise TimeoutError("deadline exceeded")
        response = self._inner.open(request, timeout=timeout)
        with self._lock:
            if self._aborted:
                _close_quietly(response)
                raise TimeoutError("deadline exceeded")
            self._response = response
        return response

    def release(self) -> None:
        with self._lock:
            self._response = None

    def abort(self) -> None:
        with self._lock:
            self._aborted = True
            response = self._response
            self._response = None
        if response is not None:
            _close_quietly(response)


def run_bounded(
    target: Callable[[dict[str, Any]], None],
    *,
    timeout: float,
    abort: Callable[[], None] | None = None,
) -> tuple[bool, dict[str, Any]]:
    """Run ``target(box)`` on a bounded daemon worker and wait at most ``timeout``.

    ``target`` captures every failure into ``box``. When the wall clock wins,
    ``abort`` closes the worker's live response/socket best-effort, its slot is
    freed as soon as it unwinds, and ``(False, box)`` is returned. When all
    ``MAX_INFLIGHT_PROBES`` slots are held, no thread is started and the call
    reports a timeout instead of accumulating threads.
    """
    box: dict[str, Any] = {}
    if not _INFLIGHT.acquire(blocking=False):
        if abort is not None:
            abort()
        return False, box

    def _run() -> None:
        try:
            target(box)
        finally:
            _INFLIGHT.release()

    worker = threading.Thread(target=_run, daemon=True, name="provider-probe")
    worker.start()
    worker.join(max(0.0, timeout))
    if worker.is_alive():
        if abort is not None:
            abort()
        return False, box
    return True, box


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _result(code: str | None, *, http_status: int | None = None, elapsed: float = 0.0) -> ProbeResult:
    return ProbeResult(
        ok=code is None,
        code=code,
        http_status=http_status,
        latency_ms=int(elapsed * 1000),
        checked_at=_now(),
        message=_MESSAGES.get(code or "", "the endpoint answered a chat completion"),
    )


def _classify(exc: BaseException) -> ProbeResult:
    if isinstance(exc, LLMHTTPError):
        if exc.status_code in (401, 403):
            return _result(AUTH, http_status=exc.status_code)
        if 300 <= exc.status_code < 400:
            # TM-3: a redirect is never followed, so the credential never leaves
            # for another host; the first hop is reported as a transport refusal.
            return _result(TRANSPORT, http_status=exc.status_code)
        return _result(HTTP_4XX, http_status=exc.status_code)
    if isinstance(exc, LLMTimeoutError):
        return _result(TIMEOUT)
    if isinstance(exc, LLMTransportError):
        reason = exc.reason
        if isinstance(reason, ssl.SSLError):
            return _result(TLS)
        if isinstance(reason, socket.gaierror):
            return _result(DNS)
        if isinstance(reason, (TimeoutError, socket.timeout)):
            return _result(TIMEOUT)
        return _result(TRANSPORT)
    if isinstance(exc, LLMError):
        return _result(TRANSPORT)
    return _result(TRANSPORT)


def open_provider_secret(provider: dict[str, Any], secret_store: Any = None) -> str:
    """Resolve the record's ref; any failure to open it is an AUTH answer."""
    ref = provider.get("secret_ref")
    locator = parse_secret_ref(ref)
    store = secret_store
    if store is None and locator.scheme == "keyring":
        store = default_store()
    return resolve_secret(locator, store)


def probe_provider(
    provider: dict[str, Any],
    *,
    timeout: float = PROBE_DEADLINE_SECONDS,
    secret_store: Any = None,
) -> ProbeResult:
    """One bounded chat completion against the provider's own endpoint."""
    started = time.monotonic()
    try:
        api_key = open_provider_secret(provider, secret_store)
    except (UnresolvableSecretRefError, ValueError, ImportError, OSError):
        # An unopenable ref is an auth answer, never an exception on the wire.
        return _result(AUTH)
    client = OpenAICompatibleClient(
        str(provider.get("base_url", "")),
        api_key,
        str(provider.get("model", "")),
        timeout=timeout,
    )
    holder = _ResponseHolder(client._transport())
    client._opener = holder
    box: dict[str, Any] = {}

    def _call(box: dict[str, Any]) -> None:
        try:
            client.complete(system="ping", user="reply with pong", max_tokens=PROBE_MAX_TOKENS)
        except BaseException as exc:  # noqa: BLE001 - classified below, never re-raised
            box["error"] = exc
        else:
            box["answer"] = True

    remaining = timeout - (time.monotonic() - started)
    finished, box = run_bounded(_call, timeout=remaining, abort=holder.abort)
    holder.release()
    elapsed = time.monotonic() - started
    if not finished:
        # The socket timeout and the wall clock disagree; the wall clock wins.
        return _result(TIMEOUT, elapsed=elapsed)
    error = box.get("error")
    if error is not None:
        result = _classify(error)
        return ProbeResult(
            ok=result.ok,
            code=result.code,
            http_status=result.http_status,
            latency_ms=int(elapsed * 1000),
            checked_at=result.checked_at,
            message=result.message,
        )
    return _result(None, http_status=200, elapsed=elapsed)
