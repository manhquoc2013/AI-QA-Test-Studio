"""Kilo AI Gateway is a first-class provider kind (M-016).

Kilo publishes an OpenAI-compatible endpoint (``https://ai-gateway.kilo.ai/api/v1``,
"drop-in replacement for /chat/completions"), so integrating it is the existing
adapter plus a preset record: a kind the closed set accepts, the gateway URL, and
an ``env://`` secret ref — the key is never stored in the record.

The live call needs a key the process can read. Nothing here bakes one in; the
transport is faked so the URL, the method and the auth header are provable
offline, and a real key is supplied at run time as ``QA_KILO_API_KEY``.
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from app.llm.adapter import LLMError, OpenAICompatibleClient
from app.models.providers import PRESET_KINDS, PROVIDER_KINDS, preset_for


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


def test_kilo_is_an_offered_kind_with_a_preset() -> None:
    assert "kilo" in PROVIDER_KINDS
    assert "kilo" in PRESET_KINDS

    preset = preset_for("kilo")

    assert preset["base_url"] == "https://ai-gateway.kilo.ai/api/v1"
    assert preset["secret_ref"] == "env://QA_KILO_API_KEY"
    # The key is a reference, never a value.
    assert "sk-" not in json.dumps(preset)


def test_a_plain_kind_has_no_preset() -> None:
    assert preset_for("openai") == {}


def test_the_adapter_calls_the_kilo_gateway_with_bearer_auth() -> None:
    opener = _Opener({"choices": [{"message": {"content": '{"ok": true}'}}]})
    preset = preset_for("kilo")
    client = OpenAICompatibleClient(
        preset["base_url"], "test-key", preset["model"], opener=opener
    )

    content = client.complete(system="s", user="u", max_tokens=16)

    assert content == '{"ok": true}'
    request = opener.requests[0]
    assert request.full_url == "https://ai-gateway.kilo.ai/api/v1/chat/completions"
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer test-key"
    body = json.loads(request.data.decode("utf-8"))
    assert body["model"] == "anthropic/claude-sonnet-4.5"


def test_a_rejected_key_is_an_llm_error_that_echoes_nothing() -> None:
    opener = _Opener({}, status=401)
    preset = preset_for("kilo")
    client = OpenAICompatibleClient(
        preset["base_url"], "bad-key-value", preset["model"], opener=opener
    )

    with pytest.raises(LLMError) as caught:
        client.complete(system="s", user="u")

    assert "bad-key-value" not in str(caught.value)
    assert "401" in str(caught.value)
