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
import urllib.error
import urllib.request
from typing import Any, Protocol, Sequence

DEFAULT_TIMEOUT_SECONDS = 60.0


class LLMError(RuntimeError):
    """Transport or payload failure from the LLM side; AgentRuntime retries it."""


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

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/chat/completions"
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
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            # never echo the request (it carries the Authorization header)
            raise LLMError(f"HTTP {exc.code} from chat completions endpoint") from exc
        except urllib.error.URLError as exc:
            raise LLMError(f"chat completions request failed: {exc.reason}") from exc
        except (TimeoutError, ConnectionError) as exc:
            # D6/AC-15: a read timeout or a dropped connection escapes urllib
            # un-wrapped. Map it here so AgentRuntime (runtime.py:155) retries an
            # LLMError instead of dying on a TimeoutError. The URL names the
            # endpoint; the key, the prompt and the request body never appear.
            raise LLMError(
                f"chat completions request to {self._url} failed: {exc}"
            ) from exc
        try:
            data = json.loads(body)
            content = data["choices"][0]["message"]["content"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise LLMError("unexpected chat completion response shape") from exc
        if not isinstance(content, str):
            raise LLMError("chat completion content is not a string")
        return content
