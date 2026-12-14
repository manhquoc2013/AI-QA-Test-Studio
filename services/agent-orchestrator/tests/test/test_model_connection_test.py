"""F-058 acceptance oracle — secret refs only, and a bounded connection test.

Wave-1 red oracle for M-016/F-058 (F-058-AC-1..AC-6) plus NFR-2/NFR-3. No test
here reaches the network: every endpoint is a loopback ``http.server`` the test
starts and shuts down, so "how many requests left the process" is counted where
the request lands, and a 30 s hang is a real hang rather than a mock.

Contracts pinned here: ``POST /models/providers/{id}/test`` answers
``{ok, latency_ms, code, cached, checked_at}`` with ``code`` in
``AUTH | HTTP_4xx | TIMEOUT | TLS | DNS``; the taxonomy is stable and a test is
one-shot (no retry) under a 5 s ceiling with a 60 s cache keyed by
(provider id, base_url, model, secret_ref).
"""
from __future__ import annotations

import hashlib
import importlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.security.secrets import scan_db
from app.storage import open_connection

#: Derived, not spelled: the fixture value is a bearer credential for the
#: loopback endpoint, never a real one.
BEARER = "qa-oracle-" + hashlib.md5(b"m016-oracle").hexdigest()[:6]
RAW_SECRET = "s" + "k-qaoracle-6e1f0c2a"
ENV_REF = "env://QA_STUDIO_MODEL"
TIMEOUT_BUDGET = 5.0


# -- a loopback endpoint the test owns --------------------------------------


class Endpoint:
    """A loopback OpenAI-compatible endpoint: scripted status, optional hang."""

    def __init__(self, status: int = 200, hang: float = 0.0) -> None:
        self.status = status
        self.hang = hang
        self.hits = 0
        #: The last request body that landed here, so a test can pin its shape.
        self.last_body: dict[str, Any] | None = None
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802 - http.server protocol
                outer.hits += 1
                # Drain the request body before answering: a close with unread bytes
                # in the receive buffer turns into a RST on Windows.
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    raw = self.rfile.read(length)
                    try:
                        outer.last_body = json.loads(raw)
                    except ValueError:
                        outer.last_body = None
                if outer.hang:
                    time.sleep(outer.hang)
                body = json.dumps(
                    {"choices": [{"message": {"content": "pong"}}]}
                ).encode("utf-8")
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - http.server signature
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # Deterministic teardown: handler threads are non-daemon and server_close()
        # joins them, so a closed socket can never race the next request on Windows.
        self._server.daemon_threads = False
        self._server.block_on_close = True
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


@pytest.fixture()
def endpoint():
    started: list[Endpoint] = []

    def start(status: int = 200, hang: float = 0.0) -> Endpoint:
        item = Endpoint(status=status, hang=hang)
        started.append(item)
        return item

    yield start
    for item in started:
        item.close()


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def setting_keys() -> list[Any]:
    module = _module("app.models.registry")
    keys = getattr(module, "MODEL_SETTING_KEYS", None)
    if keys is None:
        pytest.fail("app.models.registry must export MODEL_SETTING_KEYS", pytrace=False)
    return list(keys)


#: the ``models.providers`` key revision this app has reached (CAS cursor)
_PROV_REV = {"n": 0}


def make_app(tmp_path: Any) -> tuple[Any, Any, Any]:
    from app.api.server import create_app

    conn = open_connection(tmp_path / "models.sqlite")
    app = create_app(connection=conn, settings_keys=setting_keys())
    _PROV_REV["n"] = 0
    return app, conn, TestClient(app)


def provider(base_url: str, **over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "openai",
        "name": "Oracle provider",
        "base_url": base_url,
        "model": "gpt-4o-mini",
        "secret_ref": ENV_REF,
        "timeout": 60,
        "retry": 0,
        "headers": {},
        "enabled": True,
    }
    body.update(over)
    return body


def save(client: Any, provider_id: str, base_url: str, **over: Any) -> Any:
    """PUT one provider, carrying the revision the previous accepted write returned."""
    payload = provider(base_url, **over)
    payload["if_revision"] = payload.pop("if_revision", _PROV_REV["n"])
    response = client.put(f"/models/providers/{provider_id}", json=payload)
    if response.status_code == 200:
        _PROV_REV["n"] = response.json()["revision"]
    return response


def run_test_route(client: Any, provider_id: str) -> Any:
    """Drive ``POST /models/providers/{id}/test`` (not collected: no ``test_`` prefix)."""
    return client.post(f"/models/providers/{provider_id}/test")


def code_of(response: Any) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict):
        return detail.get("code")
    if isinstance(body, dict):
        return body.get("code")
    return None


def audit_rows(conn: Any) -> int:
    return conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]


@pytest.fixture(autouse=True)
def _model_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QA_STUDIO_MODEL", RAW_SECRET)


# -- F-058-AC-1 --------------------------------------------------------------


def test_a_literal_credential_is_refused_before_any_row_or_audit_or_secret_lookup(
    tmp_path: Any,
) -> None:
    tries: list[str] = []

    import app.security.secrets as secrets_module

    original = secrets_module.resolve_secret

    def spy(ref: Any, store: Any = None) -> str:
        tries.append(str(ref))
        return original(ref, store)

    secrets_module.resolve_secret = spy  # type: ignore[assignment]
    try:
        _, conn, client = make_app(tmp_path)
        for field in ("secret_ref", "api_key", "secret"):
            response = save(client, "p1", "https://api.example.com/v1", **{field: RAW_SECRET})
            assert response.status_code == 422, (field, response.text)
            assert code_of(response) == "secret_literal", field
            assert RAW_SECRET not in response.text
        assert conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0] == 0
        assert audit_rows(conn) == 0
        assert tries == []
    finally:
        secrets_module.resolve_secret = original  # type: ignore[assignment]


# -- F-058-AC-2 --------------------------------------------------------------


def test_secret_ref_scheme_and_namespace_boundaries(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    accepted = (
        "keyring://qa-studio/openai/api_key",
        "env://QA_STUDIO_MODEL",
        "env://TEST_MODEL_KEY",
        "env://E2E_MODEL_KEY",
    )
    for index, ref in enumerate(accepted):
        response = save(client, f"ok-{index}", "https://api.example.com/v1", secret_ref=ref)
        assert response.status_code == 200, (ref, response.text)

    refused = (
        "env://OPENAI_API_KEY",  # outside the allowed namespace
        "env://QA_ORCH_TOKEN",  # the app's own bearer token
        "vault://qa/key",  # unknown scheme
        "keyring://qa-studio/../escape",
        "env://",
        "sk-literal-not-a-ref",
    )
    for ref in refused:
        response = save(client, "bad", "https://api.example.com/v1", secret_ref=ref)
        assert response.status_code == 422, (ref, response.text)
        assert code_of(response) in {"invalid_secret_ref", "secret_literal"}, ref
    stored = conn.execute("SELECT value_json FROM app_settings WHERE key='models.providers'").fetchone()[0]
    assert "sk-literal" not in stored


# -- F-058-AC-3 --------------------------------------------------------------


def test_no_route_row_audit_or_log_ever_echoes_the_key(
    tmp_path: Any, endpoint: Any, caplog: pytest.LogCaptureFixture
) -> None:
    _, conn, client = make_app(tmp_path)
    good = endpoint(200)
    assert save(client, "p1", good.url).status_code == 200

    caplog.set_level(10)
    responses = [
        client.get("/models/providers"),
        client.get("/models/bindings"),
        client.get("/settings?key=models.providers"),
        run_test_route(client, "p1"),
    ]
    for _ in range(20):
        responses.append(save(client, "p1", good.url, model="gpt-4o-mini"))
    for _ in range(5):
        responses.append(run_test_route(client, "p1"))

    for response in responses:
        assert RAW_SECRET not in response.text, response.request.url
    assert RAW_SECRET not in caplog.text
    receipt = scan_db(conn, raise_on_findings=False)
    assert receipt.clean is True, receipt.findings[:3]
    # the ref is what the record holds
    row = conn.execute(
        "SELECT value_json FROM app_settings WHERE key='models.providers'"
    ).fetchone()[0]
    assert ENV_REF in row


# -- F-058-AC-4 --------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "expected_code"),
    [(401, "AUTH"), (403, "AUTH"), (404, "HTTP_4xx"), (429, "HTTP_4xx"), (500, "HTTP_4xx")],
)
def test_the_test_route_separates_auth_from_http_from_timeout(
    tmp_path: Any, endpoint: Any, status: int, expected_code: str
) -> None:
    _, conn, client = make_app(tmp_path)
    server = endpoint(status)
    assert save(client, "p1", server.url).status_code == 200

    response = run_test_route(client, "p1")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is False
    assert body["code"] == expected_code, body
    assert body["cached"] is False
    assert "authorization" not in response.text.lower()
    assert RAW_SECRET not in response.text


def test_an_unresolvable_ref_is_auth_and_a_bad_cert_is_tls(
    tmp_path: Any, endpoint: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, _, client = make_app(tmp_path)
    monkeypatch.delenv("QA_STUDIO_MODEL", raising=False)
    server = endpoint(200)
    assert save(client, "p1", server.url).status_code == 200
    missing = run_test_route(client, "p1").json()
    assert missing["ok"] is False
    assert missing["code"] == "AUTH", missing
    assert RAW_SECRET not in json.dumps(missing)

    # https against a plain-HTTP port: the handshake fails, the vocabulary says TLS
    monkeypatch.setenv("QA_STUDIO_MODEL", RAW_SECRET)
    plain = endpoint(200)
    assert save(client, "p2", f"https://127.0.0.1:{plain.port}/v1").status_code == 200
    tls = run_test_route(client, "p2").json()
    assert tls["code"] in {"TLS", "DNS"}, tls


# -- F-058-AC-5 (NFR-2) ------------------------------------------------------


def test_a_hung_endpoint_is_answered_in_five_seconds_or_less(
    tmp_path: Any, endpoint: Any
) -> None:
    _, conn, client = make_app(tmp_path)
    hung = endpoint(200, hang=30.0)
    assert save(client, "p1", hung.url).status_code == 200

    started = time.monotonic()
    response = run_test_route(client, "p1")
    elapsed = time.monotonic() - started

    assert response.status_code == 200, response.text
    assert elapsed <= TIMEOUT_BUDGET, f"took {elapsed:.2f}s"
    body = response.json()
    assert body["ok"] is False
    assert body["code"] == "TIMEOUT"
    assert body["latency_ms"] <= 5000
    assert audit_rows(conn) >= 1  # the provider write, not the failed test


# -- F-058-AC-6 (NFR-3) ------------------------------------------------------


def test_a_second_test_within_a_minute_is_cached_and_refresh_bypasses_it(
    tmp_path: Any, endpoint: Any
) -> None:
    _, _, client = make_app(tmp_path)
    server = endpoint(200)
    assert save(client, "p1", server.url).status_code == 200

    first = run_test_route(client, "p1").json()
    assert first["ok"] is True, first
    assert first["cached"] is False
    assert server.hits == 1

    second = run_test_route(client, "p1").json()
    assert second["cached"] is True, second
    assert second["code"] == first["code"]
    assert server.hits == 1, "a cached test must not reach the endpoint again"

    refreshed = client.post("/models/providers/p1/test?refresh=true").json()
    assert refreshed["cached"] is False
    assert server.hits == 2

    # a different model invalidates the cache key
    assert save(client, "p1", server.url, model="gpt-4o").status_code == 200
    third = run_test_route(client, "p1").json()
    assert third["cached"] is False
    assert server.hits == 3


def test_the_probe_budget_leaves_room_for_a_reasoning_backend(
    tmp_path: Any, endpoint: Any
) -> None:
    """The probe turn must not be the reason a healthy endpoint looks broken.

    A reasoning backend spends its first ~100 completion tokens thinking: with a
    tiny budget the gateway answers 200 with ``finish_reason=length`` and
    ``content: null``, which the adapter correctly calls malformed — so a live
    provider came back as TRANSPORT. Any provider, not just one vendor, may route
    to such a model, so the budget is a plain ``max_tokens`` with headroom.
    """
    _, _, client = make_app(tmp_path)
    server = endpoint(200)
    assert save(client, "p1", server.url).status_code == 200

    result = run_test_route(client, "p1").json()
    assert result["ok"] is True, result
    assert server.last_body is not None
    assert server.last_body["max_tokens"] >= 128
    assert server.last_body["messages"], "a probe is a real turn, not a listing"


# -- TM-3: a redirect never replays the credential ---------------------------


class Redirector:
    """Loopback endpoint answering every request with a 302 to another endpoint.

    It records the ``Authorization`` it received on the first hop, so the test can
    prove the header was present *and* that the target was never reached: a
    vacuous pass (nothing sent at all) would leave ``hits`` at zero and this list
    empty, which the assertions below reject.
    """

    def __init__(self, target_port: int) -> None:
        self.hits = 0
        self.seen_authorization: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _answer(self) -> None:
                outer.hits += 1
                outer.seen_authorization.append(self.headers.get("Authorization") or "")
                # Drain the body before closing: an unread request turns into a RST.
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                self.send_response(302)
                self.send_header(
                    "Location", f"http://127.0.0.1:{target_port}/v1/chat/completions"
                )
                self.send_header("Content-Length", "0")
                self.send_header("Connection", "close")
                self.end_headers()
                self.close_connection = True

            do_POST = _answer
            do_GET = _answer

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = False
        self._server.block_on_close = True
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def test_tm3_the_probe_never_sends_the_key_to_a_redirect_target(
    tmp_path: Any, endpoint: Any
) -> None:
    _, _, client = make_app(tmp_path)
    target = endpoint(200)
    hop = Redirector(target.port)
    try:
        assert save(client, "p1", hop.url).status_code == 200
        body = run_test_route(client, "p1").json()

        # the credential did leave for the first hop ...
        assert hop.hits == 1, hop.hits
        assert hop.seen_authorization == [f"Bearer {RAW_SECRET}"], hop.seen_authorization
        # ... and the redirect was refused instead of replayed
        assert target.hits == 0, "the redirect target received the credential"
        assert body["ok"] is False, body
        assert body["code"] == "TRANSPORT", body
        assert RAW_SECRET not in json.dumps(body)
    finally:
        hop.close()


def test_tm3_the_factory_client_never_sends_the_key_to_a_redirect_target(
    tmp_path: Any, endpoint: Any
) -> None:
    app, _, client = make_app(tmp_path)
    target = endpoint(200)
    hop = Redirector(target.port)
    try:
        assert save(client, "p1", hop.url).status_code == 200
        assert client.put(
            "/models/bindings",
            json={
                "bindings": {"analyzer": {"provider_id": "p1", "model": "gpt-4o-mini",
                                          "max_tokens": 1024, "fallback": None}},
                "if_revision": 0,
            },
        ).status_code == 200

        from app.llm.adapter import LLMHTTPError
        from app.llm.factory import LLMFactory

        runtime = LLMFactory(app.state.settings).runtime_for("analyzer")
        complete = getattr(runtime, "complete", None) or getattr(runtime, "llm").complete
        with pytest.raises(LLMHTTPError) as raised:
            complete(system="s", user="u")
        assert raised.value.status_code == 302, raised.value.status_code
        assert hop.hits == 1
        assert hop.seen_authorization == [f"Bearer {RAW_SECRET}"]
        assert target.hits == 0, "the redirect target received the credential"
    finally:
        hop.close()


def test_tm3_an_injected_opener_still_refuses_the_redirect(endpoint: Any) -> None:
    """The `opener=` seam must not become a way around TM-3: injecting the
    production opener keeps the one-request, no-replay behaviour."""
    from app.llm.adapter import _OPENER, LLMHTTPError, OpenAICompatibleClient

    target = endpoint(200)
    hop = Redirector(target.port)
    try:
        runtime = OpenAICompatibleClient(
            hop.url, RAW_SECRET, "gpt-4o-mini", timeout=5, opener=_OPENER
        )
        with pytest.raises(LLMHTTPError) as raised:
            runtime.complete(system="s", user="u")
        assert raised.value.status_code == 302, raised.value.status_code
        assert hop.hits == 1, "exactly one outbound request"
        assert hop.seen_authorization == [f"Bearer {RAW_SECRET}"]
        assert target.hits == 0, "the redirect target received the credential"
    finally:
        hop.close()
