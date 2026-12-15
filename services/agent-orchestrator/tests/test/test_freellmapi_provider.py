"""FreeLLMAPI is a provider kind plus quota-aware fallback (M-016).

FreeLLMAPI (https://github.com/tashfeenahmed/freellmapi) is a self-hosted,
OpenAI-compatible router in front of many free-tier providers: one unified
``freellmapi-…`` bearer key, base URL ``http://127.0.0.1:3001/v1`` and model
``auto``, which lets the router pick a provider and fail over on upstream
429/5xx. Integrating it needs no adapter change — only a preset record — and
the existing single fallback now also triggers on the two HTTP statuses that
mean "this provider is out of quota": 429 and 402.

Everything here is offline: the transport is faked, and the fallback clients
are scripted.
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from app.llm.adapter import LLMHTTPError, LLMReply, OpenAICompatibleClient
from app.llm.factory import FallbackClient
from app.models.providers import (
    PRESET_KINDS,
    PROVIDER_KINDS,
    preset_for,
    validate_provider,
)
from app.settings.registry import SettingValueError


class _Opener:
    def __init__(self, payload: dict[str, Any], status: int = 200) -> None:
        self.payload = payload
        self.status = status
        self.requests: list[Any] = []

    def open(self, request: Any, timeout: float | None = None) -> Any:
        self.requests.append(request)
        if self.status >= 400:
            import urllib.error

            raise urllib.error.HTTPError(
                request.full_url, self.status, "nope", {}, None  # type: ignore[arg-type]
            )
        return _Response(self.payload)


class _Response:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


class _Scripted:
    """A minimal LLM client: answers with ``reply`` or raises ``exc``."""

    def __init__(self, reply: str = "from-primary", exc: Exception | None = None) -> None:
        self.reply = reply
        self.exc = exc
        self.calls = 0

    def complete(self, **_kwargs: Any) -> str:
        self.calls += 1
        if self.exc is not None:
            raise self.exc
        return self.reply

    def chat(self, **_kwargs: Any) -> LLMReply:
        self.calls += 1
        if self.exc is not None:
            raise self.exc
        return LLMReply(content=self.reply)


def test_freellmapi_is_an_offered_kind_with_a_local_preset() -> None:
    assert "freellmapi" in PROVIDER_KINDS
    assert "freellmapi" in PRESET_KINDS

    preset = preset_for("freellmapi")

    assert preset["base_url"] == "http://127.0.0.1:3001/v1"
    assert preset["model"] == "auto"
    # The person enters the API key directly; the preset carries no reference
    # (no env:// default, no literal).
    assert "secret_ref" not in preset
    assert "env://" not in json.dumps(preset)
    assert "freellmapi-" not in json.dumps(preset)


def _freellmapi_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "kind": "freellmapi",
        "name": "FreeLLMAPI (router cục bộ)",
        "base_url": "http://127.0.0.1:3001/v1",
        "model": "auto",
        "models": ["auto"],
        "secret_ref": "keyring://ai-qa-test-studio/freellmapi",
        "timeout": 60,
        "retry": 0,
        "enabled": True,
    }
    payload.update(overrides)
    return payload


def test_freellmapi_takes_a_keyring_key_and_refuses_an_env_reference() -> None:
    record = validate_provider("freellmapi", _freellmapi_payload())
    assert record["secret_ref"] == "keyring://ai-qa-test-studio/freellmapi"

    with pytest.raises(SettingValueError) as caught:
        validate_provider(
            "freellmapi",
            _freellmapi_payload(secret_ref="env://QA_FREELLMAPI_API_KEY"),
        )
    assert caught.value.code == "invalid_secret_ref"


def test_the_adapter_calls_the_freellmapi_router_with_auto_model() -> None:
    opener = _Opener({"choices": [{"message": {"content": '{"ok": true}'}}]})
    preset = preset_for("freellmapi")
    client = OpenAICompatibleClient(
        preset["base_url"], "test-key", preset["model"], opener=opener
    )

    content = client.complete(system="s", user="u", max_tokens=16)

    assert content == '{"ok": true}'
    request = opener.requests[0]
    assert request.full_url == "http://127.0.0.1:3001/v1/chat/completions"
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer test-key"
    body = json.loads(request.data.decode("utf-8"))
    assert body["model"] == "auto"


@pytest.mark.parametrize("status", [429, 402])
def test_quota_refusals_move_both_calls_to_the_fallback(status: int) -> None:
    primary = _Scripted(exc=LLMHTTPError(status))
    secondary = _Scripted(reply="from-fallback", exc=None)
    client = FallbackClient(primary, secondary)  # type: ignore[arg-type]

    assert client.complete(system="s", user="u") == "from-fallback"
    assert client.chat(messages=[], tools=None).content == "from-fallback"
    assert primary.calls == 2
    assert secondary.calls == 2


@pytest.mark.parametrize("status", [400, 401, 403, 404])
def test_a_non_quota_refusal_still_propagates(status: int) -> None:
    primary = _Scripted(exc=LLMHTTPError(status))
    secondary = _Scripted(reply="from-fallback")
    client = FallbackClient(primary, secondary)  # type: ignore[arg-type]

    with pytest.raises(LLMHTTPError) as caught:
        client.complete(system="s", user="u")
    assert caught.value.status_code == status
    assert secondary.calls == 0


def test_a_successful_primary_never_touches_the_fallback() -> None:
    primary = _Scripted(reply="primary")
    secondary = _Scripted(reply="fallback")
    client = FallbackClient(primary, secondary)  # type: ignore[arg-type]

    assert client.complete(system="s", user="u") == "primary"
    assert secondary.calls == 0
