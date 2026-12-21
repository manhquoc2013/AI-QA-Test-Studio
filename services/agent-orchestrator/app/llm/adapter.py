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
import base64
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol, Sequence

from app.security.secret_masker import mask, mask_value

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


class ProviderUnavailable(LLMError):
    """M-029 / F-098: no provider may serve this call (breaker open, no fallback).

    The runtime maps it to ``StepFailed(reason="provider_unavailable")`` with no
    retry, so a step never burns requests against a provider that is cooling down.
    """

    reason = "provider_unavailable"


@dataclass(frozen=True)
class LLMUsage:
    """M-029 / F-096: the provider's own token counts for one call.

    ``None`` on a reply means the provider did not report usage; the ledger then
    estimates from the prompt length (AC-2) and marks the row ``tokens_estimated``.
    """

    prompt_tokens: int
    completion_tokens: int


#: The usage field names gateways actually use; both spellings are accepted.
_USAGE_IN_FIELDS = ("prompt_tokens", "input_tokens", "tokens_in")
_USAGE_OUT_FIELDS = ("completion_tokens", "output_tokens", "tokens_out")


def _usage_int(payload: Any, names: Sequence[str]) -> int | None:
    """One non-negative int count; bool, str, float and negatives are refused."""
    if not isinstance(payload, dict):
        return None
    for name in names:
        value = payload.get(name)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            continue
        return value
    return None


def parse_usage(payload: Any) -> LLMUsage | None:
    """The ``usage`` object of a chat completion, or ``None`` when absent/unusable."""
    if not isinstance(payload, dict):
        return None
    raw = payload.get("usage")
    prompt = _usage_int(raw, _USAGE_IN_FIELDS)
    completion = _usage_int(raw, _USAGE_OUT_FIELDS)
    if prompt is None or completion is None:
        return None
    return LLMUsage(prompt_tokens=prompt, completion_tokens=completion)


@dataclass(frozen=True)
class ToolCall:
    """One function the model asked for; ``arguments`` is already parsed JSON."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class LLMReply:
    """One assistant turn: text, tool calls, and (M-029) usage + latency.

    ``usage`` and ``latency_ms`` are optional so every pre-M-029 constructor call
    stays valid; ``None`` usage means the provider reported no counts.
    """

    content: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    usage: LLMUsage | None = None
    latency_ms: int | None = None


def _parse_tool_calls(raw: Any) -> tuple[ToolCall, ...]:
    """Normalise ``message.tool_calls``; a malformed call fails the turn.

    Arguments arrive as a JSON *string* in the OpenAI shape and as an object in
    some compatible servers, so both are accepted. A call with no usable name or
    unparsable arguments is an ``LLMError`` (the runtime retries the step) rather
    than a silently dropped call.
    """
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise LLMError("tool calls payload is not a list")
    calls: list[ToolCall] = []
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise LLMError("tool call entry is not an object")
        function = item.get("function")
        if not isinstance(function, dict):
            raise LLMError("tool call has no function object")
        name = function.get("name")
        if not isinstance(name, str) or not name:
            raise LLMError("tool call has no name")
        arguments = function.get("arguments")
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments or "{}")
            except json.JSONDecodeError as exc:
                raise LLMError("tool call arguments are not JSON") from exc
        if not isinstance(arguments, dict):
            raise LLMError("tool call arguments are not an object")
        calls.append(
            ToolCall(
                id=str(item.get("id") or f"call_{index}"),
                name=name,
                arguments=arguments,
            )
        )
    return tuple(calls)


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
        temperature: float | None = None,
    ) -> str:
        """Return the assistant text for one completion call."""
        ...


class ScriptedLLM:
    """Offline deterministic client for tests and local demos.

    An exhausted script raises LLMError, so a test that forgets a continuation
    fails loudly instead of looping or returning garbage.
    """

    def __init__(
        self,
        responses: Sequence[str | LLMReply],
        *,
        usage: LLMUsage | None = None,
    ) -> None:
        self._responses = list(responses)
        #: M-029 / F-096: a default usage stamped on replies that carry none, so
        #: a fixture can script token counts without spelling an LLMReply.
        self._usage = usage
        self.last_reply: LLMReply | None = None
        self.calls: list[dict[str, Any]] = []
        #: The tool-aware record (messages + offered tools); ``calls`` keeps its
        #: long-standing four-key shape so older contracts still pin it.
        self.chat_calls: list[dict[str, Any]] = []

    def chat(
        self,
        *,
        messages: Sequence[Any],
        tools: Sequence[Any] | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
    ) -> LLMReply:
        """Pop the next scripted turn; a bare string is a plain text turn."""
        if not self._responses:
            raise LLMError("ScriptedLLM: no scripted response left")
        rows = [dict(row) for row in messages]
        system = rows[0].get("content", "") if rows else ""
        user = rows[-1].get("content", "") if rows else ""
        self.calls.append(
            {"system": system, "user": user, "model": model, "max_tokens": max_tokens}
        )
        self.chat_calls.append(
            {
                "system": system,
                "user": user,
                "model": model,
                "max_tokens": max_tokens,
                "messages": rows,
                "tools": list(tools or ()),
            }
        )
        item = self._responses.pop(0)
        if isinstance(item, LLMReply):
            if self._usage is not None and item.usage is None:
                item = LLMReply(
                    content=item.content,
                    tool_calls=item.tool_calls,
                    usage=self._usage,
                    latency_ms=item.latency_ms,
                )
            reply = item
        else:
            reply = LLMReply(content=str(item), usage=self._usage)
        self.last_reply = reply
        return reply

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        reply = self.chat(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return reply.content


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
        provider_id: str = "",
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        #: An injected transport (``opener.open(request, timeout=...)``) wins.
        self._opener = opener
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        #: M-029 / F-096: which provider record this client belongs to, so the
        #: usage ledger can attribute a row without re-reading the binding.
        self.provider_id = provider_id

    @property
    def model(self) -> str | None:
        """The configured model id (M-029 ledger attribution)."""
        return self._model

    def complete(
        self,
        *,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
    ) -> str:
        """Text-only completion: the surface every pre-tool caller already uses."""
        return self.chat(
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            model=model,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            temperature=temperature,
        ).content

    def chat(
        self,
        *,
        messages: Sequence[Any],
        tools: Sequence[Any] | None = None,
        model: str | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
    ) -> LLMReply:
        """One chat completion, optionally offering tool definitions.

        ``tools`` is the OpenAI function-definition list; only the caller's
        per-step set is ever passed. A response carrying ``tool_calls`` comes back
        as ``LLMReply`` so the caller can dispatch them and ask again.
        """
        resolved_model = model or self._model
        if resolved_model is None:
            raise LLMError("no model configured (Q-03: model comes from config)")
        payload: dict[str, Any] = {
            "model": resolved_model,
            "messages": mask_messages([dict(row) for row in messages]),
            # M-028 / F-093: the profile temperature reaches the wire; absent
            # keeps the long-standing 0.0 default.
            "temperature": 0.0 if temperature is None else float(temperature),
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if reasoning_effort is not None:
            payload["reasoning_effort"] = reasoning_effort
        if tools:
            payload["tools"] = mask_value([dict(item) for item in tools])
            payload["tool_choice"] = "auto"
        request = urllib.request.Request(
            self._url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        started = time.monotonic()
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
        # M-029 / F-096: latency is measured around the one outbound call only.
        latency_ms = max(0, int(round((time.monotonic() - started) * 1000)))
        try:
            data = json.loads(body)
            message = data["choices"][0]["message"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
            raise LLMError("unexpected chat completion response shape") from exc
        if not isinstance(message, dict):
            raise LLMError("unexpected chat completion response shape")
        content = message.get("content")
        calls = _parse_tool_calls(message.get("tool_calls"))
        if content is None:
            content = ""
        if not isinstance(content, str):
            raise LLMError("chat completion content is not a string")
        if not content and not calls:
            # AC-14: a 200 with neither text nor a tool call is malformed, not an
            # empty answer — returning "" here would silently succeed an empty step.
            raise LLMError("chat completion has neither content nor tool calls")
        reply = LLMReply(
            content=content,
            tool_calls=calls,
            usage=parse_usage(data),
            latency_ms=latency_ms,
        )
        self.last_reply = reply
        return reply


def mask_messages(messages: Sequence[Any]) -> list[Any]:
    """Mask text content while keeping multimodal image data URIs verbatim.

    Text-only callers keep the exact ``mask_value`` shape. For a content list,
    every text part is masked; an ``image_url`` data URI is verified to be
    unmaskable (a match refuses the call) and forwarded byte-for-byte.
    """
    out: list[Any] = []
    for row in messages:
        if not isinstance(row, dict):
            out.append(mask_value(row))
            continue
        new_row: dict[str, Any] = {}
        for key, value in row.items():
            if key != "content":
                placeholder_checked = mask_value({key: value})
                new_row[key] = placeholder_checked.get(key) if isinstance(placeholder_checked, dict) else value
                continue
            if isinstance(value, str):
                new_row[key] = mask(value)
            elif isinstance(value, list):
                parts: list[Any] = []
                for part in value:
                    if isinstance(part, dict) and part.get("type") == "image_url":
                        image_obj = part.get("image_url")
                        url = image_obj.get("url") if isinstance(image_obj, dict) else None
                        if isinstance(url, str) and url.lower().startswith("data:image/"):
                            if mask(url) != url:
                                raise LLMError(
                                    "vision image data URI contains a maskable pattern"
                                )
                            parts.append(dict(part))
                            continue
                    if isinstance(part, dict) and part.get("type") == "text":
                        new_part = dict(part)
                        if isinstance(part.get("text"), str):
                            new_part["text"] = mask(part["text"])
                        parts.append(new_part)
                        continue
                    parts.append(mask_value(part))
                new_row[key] = parts
            elif value is None:
                new_row[key] = None
            else:
                new_row[key] = mask_value(value)
        out.append(new_row)
    return out


def build_vision_messages(
    *,
    text: str,
    image: bytes | bytearray | memoryview | str,
    system: str = "",
    mime: str = "image/png",
) -> list[dict[str, Any]]:
    """Build the OpenAI-style multimodal content-list messages (D4).

    Raw DOM markup is stripped and secrets/PII are masked before the payload is
    built; the image travels as a base64 data URI.
    """
    from app.vision.redact import mask_vision_text

    if isinstance(image, (bytes, bytearray, memoryview)):
        data_uri = f"data:{mime};base64," + base64.b64encode(bytes(image)).decode("ascii")
    else:
        data_uri = str(image)
    content: list[dict[str, Any]] = [
        {"type": "text", "text": mask_vision_text(text)},
        {"type": "image_url", "image_url": {"url": data_uri}},
    ]
    messages: list[dict[str, Any]] = []
    if system:
        messages.append({"role": "system", "content": mask_vision_text(system)})
    messages.append({"role": "user", "content": content})
    return messages


def chat_vision(
    client: Any,
    *,
    system: str,
    text: str,
    image_data_uri: str,
    model: str,
    max_tokens: int | None = None,
) -> LLMReply:
    """Single multimodal chat helper over the shared adapter surface."""
    messages = build_vision_messages(text=text, image=image_data_uri, system=system)
    return client.chat(messages=messages, model=model, max_tokens=max_tokens, tools=[])
