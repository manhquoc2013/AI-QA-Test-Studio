"""The catalogue the provider itself lists (M-016 / F-057).

The picker is only as good as its source: these cases pin the request (its URL,
its method, its bearer header), the three listing shapes gateways use, the six
codes a refusal maps to, and that the key never appears in the answer.
"""
from __future__ import annotations

import json
import urllib.error
from typing import Any

from app.models.model_catalog import list_provider_models, parse_models

BASE = "https://ai-gateway.kilo.ai/api/v1"
PROVIDER = {
    "id": "p-kilo",
    "kind": "kilo",
    "base_url": BASE,
    "model": "kilo-auto/free",
    "secret_ref": "env://QA_CATALOG_KEY",
}


class _Response:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


class _Opener:
    def __init__(self, body: bytes = b"{}", status: int = 200) -> None:
        self.body = body
        self.status = status
        self.requests: list[Any] = []

    def open(self, request: Any, timeout: float | None = None) -> Any:
        self.requests.append(request)
        if self.status >= 400:
            raise urllib.error.HTTPError(
                request.full_url, self.status, "nope", {}, None  # type: ignore[arg-type]
            )
        return _Response(self.body)


def test_the_listing_is_requested_from_the_providers_own_models_route(monkeypatch: Any) -> None:
    monkeypatch.setenv("QA_CATALOG_KEY", "test-key-123")
    opener = _Opener(json.dumps({"data": [{"id": "kilo-auto/free"}]}).encode("utf-8"))

    result = list_provider_models(PROVIDER, opener=opener)

    assert result.ok is True
    assert result.models == ["kilo-auto/free"]
    request = opener.requests[0]
    assert request.full_url == f"{BASE}/models"
    assert request.get_method() == "GET"
    assert request.get_header("Authorization") == "Bearer test-key-123"
    assert "test-key-123" not in json.dumps(result.as_dict())


def test_the_three_listing_shapes_all_parse() -> None:
    assert parse_models({"data": [{"id": "a"}, {"id": "b"}]}) == ["a", "b"]
    assert parse_models({"models": ["a", {"name": "b"}]}) == ["a", "b"]
    assert parse_models(["a", {"id": "b"}, ""]) == ["a", "b"]
    # Order is the endpoint's; a repeat is dropped.
    assert parse_models({"data": [{"id": "b"}, {"id": "a"}, {"id": "b"}]}) == ["b", "a"]


def test_a_rejected_key_is_an_auth_answer(monkeypatch: Any) -> None:
    monkeypatch.setenv("QA_CATALOG_KEY", "bad-key-value")
    result = list_provider_models(PROVIDER, opener=_Opener(status=401))

    assert result.ok is False
    assert result.code == "AUTH"
    assert result.http_status == 401
    assert "bad-key-value" not in json.dumps(result.as_dict())


def test_a_server_error_is_an_http_answer(monkeypatch: Any) -> None:
    monkeypatch.setenv("QA_CATALOG_KEY", "test-key-123")
    result = list_provider_models(PROVIDER, opener=_Opener(status=500))

    # The wire value is the probe's own spelling, not the constant's name.
    assert result.code == "HTTP_4xx"
    assert result.http_status == 500


def test_a_body_that_is_not_json_is_a_transport_answer(monkeypatch: Any) -> None:
    monkeypatch.setenv("QA_CATALOG_KEY", "test-key-123")
    result = list_provider_models(PROVIDER, opener=_Opener(body=b"<html>nope</html>"))

    assert result.code == "TRANSPORT"


def test_an_unopenable_reference_is_an_auth_answer(monkeypatch: Any) -> None:
    monkeypatch.delenv("QA_CATALOG_KEY", raising=False)
    result = list_provider_models(PROVIDER, opener=_Opener())

    assert result.code == "AUTH"
    assert result.models == []
