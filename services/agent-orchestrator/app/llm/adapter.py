"""LLM adapter layer (Q-03): one protocol, two clients.

- ScriptedLLM: offline and deterministic — each call pops the next scripted
  response and records (system, user, model, max_tokens) so tests can assert
  exactly what the runtime sent.
- OpenAICompatibleClient: stdlib urllib POST to {base_url}/chat/completions —
  no SDK dependency (pyproject pins only pydantic), works with OpenAI, DeepSeek,
  Claude and local Ollama endpoints by configuration (Q-03).
"""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from typing import Any, Protocol, Sequence

DEFAULT_TIMEOUT_SECONDS = 60.0


class LLMError(RuntimeError):
    """Transport or payload failure from the LLM side; AgentRuntime retries it."""


class LLMTimeoutError(LLMError):
    """No answer inside the timeout (M-016/F-059-AC-4: fallback-eligible)."""


class LLMHTTPError(LLMError):
    """The endpoint answered a non-2xx status; the status is the classifier."""

    def __init__(self, status_code: int) -> None:
        self.status_code = status_code
        super().__init__(f"HTTP {status_code} from chat completions endpoint")


class LLMTransportError(LLMError):
    """DNS/TLS/socket/redirect failure; ``reason`` is the underlying exception."""

    def __init__(self, reason: Any) -> None:
        self.reason = reason
        super().__init__(f"chat completions request failed: {reason}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """TM-3: a 3xx is answered as-is — the request (and its Authorization header)
    is never re-sent to the redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        return None


_OPENER = urllib.request.build_opener(_NoRedirect())
#: The transport seam M-004's oracles replace (``urllib.request.urlopen``); kept
#: as a value so a replacement is detected instead of silently ignored.
_MODULE_URLOPEN = urllib.request.urlopen


class _UrlopenAdapter:
    """Adapts a bare ``urlopen`` callable to the opener surface (M-004's seam)."""

    def __init__(self, urlopen: Any) -> None:
        self._urlopen = urlopen

    def open(self, request: Any, timeout: float) -> Any:
        return self._urlopen(request, timeout=timeout)


class LLMClient(Protocol):
    """What AgentRuntime needs from a model backend (Q-02 interface)."""

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Return the assistant text for one completion call."""
        ...


class ScriptedLLM:
    """Offline deterministic client for tests and local demos.

    An exhausted script raises LLMError, so a test that forgets a continuation
    fails loudly instead of looping or returning garbage.
    """

    def __init__(self, responses: Sequence[str]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        if not self._responses:
            raise LLMError("ScriptedLLM: no scripted response left")
        self.calls.append(
            {"system": system, "user": user, "model": model, "max_tokens": max_tokens}
        )
        return self._responses.pop(0)


class OpenAICompatibleClient:
    """OpenAI-compatible chat completions over urllib (Q-03)."""

    #: The adapter can carry a provider reasoning-effort hint (M-017/F-063).
    supports_reasoning_effort = True

    def _transport(self) -> Any:
        """The opener used for the one outbound request.

        Order: an injected ``opener`` (M-004's seam, passed by a test), then a
        caller that replaced ``urllib.request.urlopen`` (the seam M-004 pinned),
        then the redirect-safe module opener (TM-3). The replacement path keeps
        the D6/AC-15 and AC-13 request-shape oracles observing the same call.
        """
        if self._opener is not None:
            return self._opener
        urlopen = urllib.request.urlopen
        if urlopen is not _MODULE_URLOPEN:
            return _UrlopenAdapter(urlopen)
        return _OPENER

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        opener: Any = None,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        #: An injected transport (``opener.open(request, timeout=...)``) wins.
        self._opener = opener
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        resolved_model = model or self._model
        if resolved_model is None:
            raise LLMError("no model configured (Q-03: model comes from config)")
        payload: dict[str, Any] = {
            "model": resolved_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.0,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort
        request = urllib.request.Request(
            self._url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        try:
            with self._transport().open(request, timeout=self._timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            # never echo the request (it carries the Authorization header)
            raise LLMHTTPError(exc.code) from exc
        except urllib.error.URLError as exc:
            reason = exc.reason
            if isinstance(reason, (TimeoutError, socket.timeout)):
                raise LLMTimeoutError(
                    f"chat completions request to {self._url} failed: {reason}"
                ) from exc
            raise LLMTransportError(reason) from exc
        except (TimeoutError,) as exc:
            # D6/AC-15: a read timeout escapes urllib un-wrapped. Map it here so
            # AgentRuntime (runtime.py:155) retries an LLMError instead of dying
            # on a TimeoutError. The URL names the endpoint; the key, the prompt
            # and the request body never appear.
            raise LLMTimeoutError(
                f"chat completions request to {self._url} failed: {exc}"
            ) from exc
        except ConnectionError as exc:
            raise LLMTransportError(exc) from exc
        try:
            data = json.loads(body)
            content = data["choices"][0]["message"]["content"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise LLMError("unexpected chat completion response shape") from exc
        if not isinstance(content, str):
            raise LLMError("chat completion content is not a string")
        return content
