"""F-059 acceptance oracle — role→model bindings and the single fallback.

Wave-1 red oracle for M-016/F-059 (F-059-AC-1..AC-6). The closed role list is the
spec's, taken from the code the brief names (`app/agents/*.py`):
``test_architect, analyzer, optimizer, runner_healer, orchestrator``. Fallback is
observed where the request lands: two loopback endpoints count their own hits, so
"at most once" and "only on 5xx/timeout" are counts, not log assertions.

Contracts pinned here, all from F-059's Flow Summary:
``GET /models/bindings`` → ``{bindings, revision, etag, missing_roles}`` with every
role present (unbound = ``null``); ``PUT /models/bindings`` takes the whole map as
``{bindings, if_revision}``; validation codes ``unknown_role / provider_unknown /
provider_disabled / invalid_fallback``; stale write → 409. There is **no**
per-role route and **no** resolve route in the brief: F-059-AC-3 is proven at the
factory seam (``LLMFactory.resolve_binding``).
"""
from __future__ import annotations

import importlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.storage import open_connection

ENV_REF = "env://QA_STUDIO_MODEL"
RAW_SECRET = "s" + "k-qaoracle-6e1f0c2a"

#: the closed role list of F-059-AC-1 (verbatim from the brief, sourced at app/agents/*.py)
ROLES = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")
MAX_TOKENS_CEILING = 32768


# -- a loopback endpoint the test owns --------------------------------------


class _Endpoint:
    """A loopback OpenAI-compatible endpoint with a scripted status."""

    def __init__(self, status: int = 200, delay: float = 0.0) -> None:
        self.status = status
        self.delay = delay
        self.hits = 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802 - http.server protocol
                outer.hits += 1
                # Drain the request body before answering: a close with unread bytes
                # in the receive buffer turns into a RST on Windows.
                length = int(self.headers.get("Content-Length") or 0)
                if length:
                    self.rfile.read(length)
                if outer.delay:
                    time.sleep(outer.delay)
                payload = json.dumps({"choices": [{"message": {"content": "pong"}}]}).encode()
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(payload)
                self.close_connection = True

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        # Deterministic teardown: non-daemon handler threads, joined by server_close().
        self._server.daemon_threads = False
        self._server.block_on_close = True
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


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


def provider(base_url: str = "https://api.example.com/v1", **over: Any) -> dict[str, Any]:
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


def binding(provider_id: str, **over: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "provider_id": provider_id,
        "model": "gpt-4o-mini",
        "max_tokens": 1024,
        "fallback": None,
    }
    item.update(over)
    return item


def put_provider(client: Any, provider_id: str, body: dict[str, Any]) -> Any:
    """PUT one provider on the ``models.providers`` key with the current revision."""
    payload = dict(body)
    payload["if_revision"] = payload.pop("if_revision", _PROV_REV["n"])
    response = client.put(f"/models/providers/{provider_id}", json=payload)
    if response.status_code == 200:
        _PROV_REV["n"] = response.json()["revision"]
    return response


def seed_providers(client: Any, base_urls: dict[str, str] | None = None, **over: Any) -> None:
    for provider_id, base_url in (base_urls or {"p1": "https://api.example.com/v1"}).items():
        response = put_provider(client, provider_id, provider(base_url, **over))
        assert response.status_code == 200, response.text


def put_bindings(client: Any, mapping: dict[str, Any], if_revision: int = 0) -> Any:
    return client.put("/models/bindings", json={"bindings": mapping, "if_revision": if_revision})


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


def binding_rows(conn: Any) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM app_settings WHERE key='models.bindings'"
    ).fetchone()[0]


@pytest.fixture(autouse=True)
def _model_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QA_STUDIO_MODEL", RAW_SECRET)


# -- F-059-AC-1 --------------------------------------------------------------


def test_only_the_five_closed_roles_are_accepted_with_bounded_max_tokens(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    seed_providers(client)

    accepted = put_bindings(client, {role: binding("p1") for role in ROLES})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["revision"] >= 1

    for unknown in ("reviewer", "generator", "healer", "explorer", "TEST_ARCHITECT", ""):
        mapping = {role: binding("p1") for role in ROLES}
        mapping[unknown] = binding("p1")
        response = put_bindings(client, mapping, if_revision=1)
        assert response.status_code == 422, (unknown, response.text)
        assert code_of(response) == "unknown_role", unknown

    # max_tokens is 1..32768 inclusive (F-059-AC-1); each accepted leg advances the CAS cursor
    rev = 1
    for max_tokens, expected in (
        (0, 422),
        (1, 200),
        (MAX_TOKENS_CEILING, 200),
        (MAX_TOKENS_CEILING + 1, 422),
        (-5, 422),
    ):
        response = put_bindings(client, {"analyzer": binding("p1", max_tokens=max_tokens)}, if_revision=rev)
        assert response.status_code == expected, (max_tokens, response.text)
        if expected == 200:
            rev = response.json()["revision"]

    literal = put_bindings(client, {"analyzer": binding("p1", api_key=RAW_SECRET)}, if_revision=2)
    assert literal.status_code == 422
    assert RAW_SECRET not in literal.text
    stored = conn.execute(
        "SELECT value_json FROM app_settings WHERE key='models.bindings'"
    ).fetchone()[0]
    assert RAW_SECRET not in stored
    assert "api_key" not in stored


# -- F-059-AC-2 --------------------------------------------------------------


def test_an_unbound_role_names_itself_and_is_listed_missing(tmp_path: Any) -> None:
    app, _, client = make_app(tmp_path)
    seed_providers(client)
    partial = {role: binding("p1") for role in ROLES if role != "runner_healer"}
    assert put_bindings(client, partial).status_code == 200

    listed = client.get("/models/bindings")
    assert listed.status_code == 200
    body = listed.json()
    assert set(body["bindings"]) == set(ROLES), "GET must return every role, unbound ones as null"
    assert body["bindings"]["runner_healer"] is None
    assert body["missing_roles"] == ["runner_healer"]
    assert body["revision"] >= 1
    assert body["etag"]

    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    for role in ROLES:
        if role == "runner_healer":
            continue
        assert factory.resolve_binding(role).provider_id == "p1", role
    with pytest.raises(Exception) as raised:  # ModelNotConfigured
        factory.resolve_binding("runner_healer")
    message = str(raised.value)
    assert "runner_healer" in message
    assert RAW_SECRET not in message


# -- F-059-AC-3 --------------------------------------------------------------


def test_a_binding_resolves_the_providers_base_url_model_timeout_and_secret_ref(tmp_path: Any) -> None:
    app, _, client = make_app(tmp_path)
    assert put_provider(
        client, "p1", provider("https://api.example.com/v1", timeout=45)
    ).status_code == 200
    assert put_bindings(
        client, {"analyzer": binding("p1", model="gpt-4o")}
    ).status_code == 200

    from app.llm.factory import LLMFactory

    config = LLMFactory(app.state.settings).resolve_binding("analyzer")
    assert config.role == "analyzer"
    assert config.provider_id == "p1"
    assert config.kind == "openai"
    assert config.base_url == "https://api.example.com/v1"
    assert config.model == "gpt-4o", "the binding's model wins over the provider default"
    assert config.max_tokens == 1024
    assert config.timeout == 45
    assert config.secret_ref == ENV_REF
    assert config.fallback is None
    assert RAW_SECRET not in json.dumps(
        {k: str(v) for k, v in vars(config).items()}, default=str
    )


# -- F-059-AC-4 --------------------------------------------------------------


def test_fallback_runs_at_most_once_and_only_on_5xx_or_timeout(tmp_path: Any) -> None:
    _, _, client = make_app(tmp_path)
    primary = _Endpoint(status=500)
    fallback = _Endpoint(status=200)
    auth = _Endpoint(status=401)
    try:
        seed_providers(client, {"primary": primary.url, "backup": fallback.url, "auth": auth.url})
        assert put_bindings(
            client,
            {
                "optimizer": binding(
                    "primary", fallback={"provider_id": "backup", "model": "gpt-4o-mini"}
                )
            },
        ).status_code == 200

        from app.llm.factory import LLMFactory

        factory = LLMFactory(client.app.state.settings)
        runtime = factory.runtime_for("optimizer")
        complete = getattr(runtime, "complete", None) or getattr(runtime, "llm").complete
        answer = complete(system="s", user="u")
        assert str(answer).strip()
        assert primary.hits == 1
        assert fallback.hits == 1, "exactly one fallback attempt"

        # 401 is not a fallback trigger
        assert put_bindings(
            client,
            {
                "runner_healer": binding(
                    "auth", fallback={"provider_id": "backup", "model": "gpt-4o-mini"}
                )
            },
            if_revision=1,
        ).status_code == 200
        before = fallback.hits
        runtime = factory.runtime_for("runner_healer")
        complete = getattr(runtime, "complete", None) or getattr(runtime, "llm").complete
        with pytest.raises(Exception):
            complete(system="s", user="u")
        assert auth.hits == 1
        assert fallback.hits == before, "AUTH must not trigger the fallback"

        # fallback also failing ends the step: no third attempt
        dead = _Endpoint(status=503)
        try:
            assert put_provider(client, "dead", provider(dead.url)).status_code == 200
            assert put_bindings(
                client,
                {
                    "test_architect": binding(
                        "primary", fallback={"provider_id": "dead", "model": "gpt-4o-mini"}
                    )
                },
                if_revision=2,
            ).status_code == 200
            primary_before, dead_before = primary.hits, dead.hits
            runtime = factory.runtime_for("test_architect")
            complete = getattr(runtime, "complete", None) or getattr(runtime, "llm").complete
            with pytest.raises(Exception):
                complete(system="s", user="u")
            assert primary.hits == primary_before + 1
            assert dead.hits == dead_before + 1
        finally:
            dead.close()
    finally:
        primary.close()
        fallback.close()
        auth.close()


def test_fallback_runs_once_when_the_primary_times_out(tmp_path: Any) -> None:
    """F-059-AC-4, positive trigger: a timeout (not just a 5xx) fails over once."""
    _, _, client = make_app(tmp_path)
    slow = _Endpoint(status=200, delay=2.5)
    backup = _Endpoint(status=200)
    try:
        # provider timeout=1 is the spec's allowed minimum; the endpoint answers at 2.5 s
        seed_providers(client, {"slow": slow.url, "backup": backup.url}, timeout=1)
        assert put_bindings(
            client,
            {
                "optimizer": binding(
                    "slow", fallback={"provider_id": "backup", "model": "gpt-4o-mini"}
                )
            },
        ).status_code == 200

        from app.llm.factory import LLMFactory

        factory = LLMFactory(client.app.state.settings)
        runtime = factory.runtime_for("optimizer")
        complete = getattr(runtime, "complete", None) or getattr(runtime, "llm").complete
        answer = complete(system="s", user="u")
        assert str(answer).strip()
        assert slow.hits == 1, "the primary was tried exactly once"
        assert backup.hits == 1, "a timeout triggers exactly one fallback attempt"
    finally:
        slow.close()
        backup.close()


# -- reviewer blocker 1: a scoped GET etag must be accepted by the scoped PUT --


def _seed_project(conn: Any, project_id: str = "P1") -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, ?, ?, ?)",
        (project_id, project_id, "2026-12-10T00:00:00Z", "2026-12-10T00:00:00Z", f"d:/ws/{project_id}"),
    )
    conn.commit()


def test_a_scoped_bindings_read_etag_is_accepted_by_the_scoped_put(tmp_path: Any) -> None:
    """Blocker `bindings-etag-cas`: the GET at project scope publishes the *layer's*
    revision, so the following PUT must succeed instead of 409-ing on `current_revision=0`."""
    _, conn, client = make_app(tmp_path)
    _seed_project(conn)
    seed_providers(client)
    assert put_bindings(client, {role: binding("p1") for role in ROLES}).status_code == 200

    params = {"scope": "project", "scope_id": "P1"}
    read = client.get("/models/bindings", params=params)
    assert read.status_code == 200, read.text
    body = read.json()
    # the value is inherited from global, the precondition is the project layer's row
    assert body["bindings"]["analyzer"]["provider_id"] == "p1"
    assert body["revision"] == 0, body
    assert body["etag"] == '"0"', body

    written = client.put(
        "/models/bindings",
        json={
            "bindings": {role: binding("p1", max_tokens=2048) for role in ROLES},
            "if_revision": body["revision"],
            **params,
        },
    )
    assert written.status_code == 200, written.text
    assert written.json()["revision"] == 1

    again = client.get("/models/bindings", params=params).json()
    assert again["revision"] == 1
    assert again["bindings"]["analyzer"]["max_tokens"] == 2048


# -- F-059-AC-5 --------------------------------------------------------------


def test_an_invalid_fallback_target_is_refused_with_zero_rows(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    seed_providers(client, {"p1": "https://api.example.com/v1", "off": "https://off.example.com/v1"})
    assert put_provider(client, "off", provider(enabled=False)).status_code == 200
    before = audit_rows(conn)

    cases = (
        ({"provider_id": "missing", "model": "m"}, "provider_unknown"),
        ({"provider_id": "off", "model": "m"}, "provider_disabled"),
        ({"provider_id": "p1", "model": "m"}, "invalid_fallback"),  # points at itself
        ({"provider_id": "p1"}, "invalid_fallback"),  # no model
    )
    for fallback, expected in cases:
        response = put_bindings(client, {"analyzer": binding("p1", fallback=fallback)}, if_revision=0)
        assert response.status_code == 422, (fallback, response.text)
        assert code_of(response) == expected, (fallback, response.text)
    assert binding_rows(conn) == 0, "a refused binding map must write no row"
    assert audit_rows(conn) == before


# -- F-059-AC-6 --------------------------------------------------------------


def test_a_stale_binding_write_is_409_with_one_audit_row_per_accepted_write(tmp_path: Any) -> None:
    _, conn, client = make_app(tmp_path)
    seed_providers(client)
    first = put_bindings(client, {"analyzer": binding("p1")})
    assert first.status_code == 200
    revision = first.json()["revision"]
    audit_before = audit_rows(conn)

    stale = put_bindings(
        client, {"analyzer": binding("p1", max_tokens=2048)}, if_revision=revision - 1
    )
    assert stale.status_code == 409, stale.text
    assert stale.json()["detail"]["current_revision"] == revision
    assert audit_rows(conn) == audit_before

    second = put_bindings(
        client, {"analyzer": binding("p1", max_tokens=2048)}, if_revision=revision
    )
    assert second.status_code == 200
    assert audit_rows(conn) == audit_before + 1
    listed = client.get("/models/bindings").json()
    assert listed["bindings"]["analyzer"]["max_tokens"] == 2048
    assert listed["revision"] == second.json()["revision"]
    assert listed["etag"]


def test_get_bindings_travels_with_the_service_role_vocabulary(tmp_path: Any) -> None:
    _, _, client = make_app(tmp_path)
    body = client.get("/models/bindings").json()
    assert body["roles"] == [
        "test_architect",
        "analyzer",
        "optimizer",
        "runner_healer",
        "orchestrator",
    ]


def test_health_readiness_flags_a_binding_whose_provider_is_disabled(tmp_path: Any) -> None:
    """A bound role whose provider was switched off is not "ready".

    The old status only asked whether the map entry was null, so a binding to a
    disabled or deleted provider reported ready while resolve_binding would raise.
    """
    from app.llm.factory import LLMFactory

    app, _conn, client = make_app(tmp_path)
    seed_providers(client, {"p1": "https://api.example.com/v1"})
    roles = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")
    put = put_bindings(client, {role: binding("p1") for role in roles})
    assert put.status_code == 200, put.text
    assert LLMFactory(app.state.settings).status()["status"] == "ready"

    # Switch the provider off: the map is untouched but no role resolves now.
    disabled = put_provider(client, "p1", provider(enabled=False))
    assert disabled.status_code == 200, disabled.text
    status = LLMFactory(app.state.settings).status()
    assert status["status"] == "degraded"
    # M-028 / F-094-AC-9: readiness gates only the catalog roles with uses_llm=true
    # (test_architect, optimizer); the three deterministic roles never gate readiness.
    assert sorted(status["missing_roles"]) == sorted(("test_architect", "optimizer"))
    health = client.get("/healthz").json()["models"]
    assert health["status"] == "degraded"
