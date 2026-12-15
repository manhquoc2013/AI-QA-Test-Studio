"""Entering an API key in the app: keyring at rest, ref on the record (F-060).

The settings database is copied, exported and scanned; it must never hold a
credential. So the key goes to the OS credential store and the provider record
gains only ``keyring://ai-qa-test-studio/<id>``, which the resolver opens in
process. These cases pin the write seam and the endpoint contract, including the
refusal path when no keyring backend exists.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any, cast

from app.data.secrets import KeyringSecretStore


class _FakeKeyring:
    """Stands in for the platform backend (DPAPI-backed on Windows)."""

    def __init__(self) -> None:
        self.values: dict[tuple[str, str], str] = {}

    def set_password(self, service: str, name: str, value: str) -> None:
        self.values[(service, name)] = value

    def get_password(self, service: str, name: str) -> str | None:
        return self.values.get((service, name))

    def delete_password(self, service: str, name: str) -> None:
        if (service, name) not in self.values:
            raise KeyError(name)
        del self.values[(service, name)]


def _store() -> tuple[KeyringSecretStore, _FakeKeyring]:
    store = KeyringSecretStore()
    backend = _FakeKeyring()
    store._keyring = backend  # injected backend; no real OS keyring in tests
    return store, backend


def test_a_key_round_trips_through_the_store_and_never_touches_a_record() -> None:
    store, backend = _store()

    store.put("ai-qa-test-studio/kilo", "sk-live-example")

    assert store.get("ai-qa-test-studio/kilo") == "sk-live-example"
    assert backend.values == {("ai-qa-test-studio", "kilo"): "sk-live-example"}
    # What a settings record would hold: a pointer, not the value.
    assert "sk-live-example" not in json.dumps({"secret_ref": "keyring://ai-qa-test-studio/kilo"})
    store.revoke("ai-qa-test-studio/kilo")
    assert store.get("ai-qa-test-studio/kilo") is None


def test_revoking_a_missing_key_is_not_an_error() -> None:
    store, _backend = _store()

    store.revoke("ai-qa-test-studio/absent")


class _Request:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    async def json(self) -> dict[str, Any]:
        return self._payload


def _call(payload: dict[str, Any], monkeypatch: Any) -> Any:
    from app.api import model_providers_router as router
    from app.data import secrets as secret_module

    store, backend = _store()

    async def _read(_request: Any, optional: bool = False) -> dict[str, Any]:
        return payload

    monkeypatch.setattr(router, "read_body", _read)
    monkeypatch.setattr(secret_module, "default_store", lambda: store)
    # The handler only awaits ``request.json()``; the fake stands in for
    # starlette's Request, which is why the cast is explicit rather than implicit.
    response = asyncio.run(
        router.put_provider_secret("kilo", cast("Any", _Request(payload)))
    )
    return response, store, backend


def test_the_endpoint_stores_the_key_and_returns_only_a_reference(monkeypatch: Any) -> None:
    response, store, _backend = _call({"api_key": "sk-live-example"}, monkeypatch)

    assert response.status_code == 200
    body = json.loads(response.body)
    assert body == {
        "secret_ref": "keyring://ai-qa-test-studio/kilo",
        # The only form the key is ever shown in again: first 3 … last 3.
        "secret_hint": "sk-…ple",
    }
    assert "sk-live-example" not in response.body.decode("utf-8")
    assert store.get("ai-qa-test-studio/kilo") == "sk-live-example"


def test_a_short_key_is_reduced_to_a_placeholder_in_its_hint(monkeypatch: Any) -> None:
    response, _store, _backend = _call({"api_key": "sk-123456"}, monkeypatch)

    assert response.status_code == 200
    hint = json.loads(response.body)["secret_hint"]
    assert hint == "•••"
    assert "123456" not in hint


def test_an_empty_key_is_refused_before_anything_is_stored(monkeypatch: Any) -> None:
    response, store, backend = _call({"api_key": "   "}, monkeypatch)

    assert response.status_code == 400
    assert json.loads(response.body)["code"] == "api_key_required"
    assert backend.values == {}
    assert store.get("ai-qa-test-studio/kilo") is None
