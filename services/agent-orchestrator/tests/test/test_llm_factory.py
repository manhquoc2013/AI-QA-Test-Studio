"""F-060 acceptance oracle — LLMFactory wiring and the /healthz models block.

Wave-1 red oracle for M-016/F-060 (F-060-AC-1..AC-6). The frozen healthz test
(``tests/test/api/test_f026_*.py``) is reused, not rewritten: this file asserts
only the additive ``models`` block the AC names, so the existing probe contract
stays its oracle.

Contracts pinned here: ``app.llm.factory.LLMFactory(settings)`` with
``resolve_binding(role)`` and ``runtime_for(role)``; ``create_app`` builds
``app.state.llm_factory``; ``GET /healthz`` keeps HTTP 200 and adds
``models: {status, missing_roles, providers, message}``. Roles are the closed list
of F-059: ``test_architect, analyzer, optimizer, runner_healer, orchestrator``.
"""
from __future__ import annotations

import importlib
import json
import logging
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.security.secrets import scan_db
from app.storage import open_connection

ENV_REF = "env://QA_STUDIO_MODEL"
RAW_SECRET = "s" + "k-qaoracle-6e1f0c2a"
ROLES = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")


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


def provider(**over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "openai",
        "name": "Oracle provider",
        "base_url": "https://api.example.com/v1",
        "model": "gpt-4o-mini",
        "secret_ref": ENV_REF,
        "timeout": 60,
        "retry": 0,
        "headers": {},
        "enabled": True,
    }
    body.update(over)
    return body


def save_provider(client: Any, provider_id: str, body: dict[str, Any]) -> Any:
    """PUT one provider on the ``models.providers`` key with the current revision."""
    payload = dict(body)
    payload["if_revision"] = payload.pop("if_revision", _PROV_REV["n"])
    response = client.put(f"/models/providers/{provider_id}", json=payload)
    if response.status_code == 200:
        _PROV_REV["n"] = response.json()["revision"]
    return response


def provision_all_roles(client: Any) -> None:
    assert save_provider(client, "p1", provider()).status_code == 200
    mapping = {
        role: {"provider_id": "p1", "model": "gpt-4o-mini", "max_tokens": 1024, "fallback": None}
        for role in ROLES
    }
    response = client.put("/models/bindings", json={"bindings": mapping, "if_revision": 0})
    assert response.status_code == 200, response.text


@pytest.fixture(autouse=True)
def _model_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QA_STUDIO_MODEL", RAW_SECRET)


# -- F-060-AC-1 --------------------------------------------------------------


def test_the_factory_builds_an_openai_compatible_client_with_the_binding_and_provider(
    tmp_path: Any,
) -> None:
    app, _, client = make_app(tmp_path)
    provision_all_roles(client)

    from app.llm.adapter import OpenAICompatibleClient
    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    runtime = factory.runtime_for("analyzer")
    llm = getattr(runtime, "llm", None) or getattr(runtime, "client", None) or runtime
    assert isinstance(llm, OpenAICompatibleClient), type(llm)
    assert "https://api.example.com/v1" in json.dumps(
        {k: str(v) for k, v in vars(llm).items()}, default=str
    )
    assert app.state.llm_factory is not None


# -- F-060-AC-2 --------------------------------------------------------------


def test_every_role_resolves_from_settings_with_an_empty_environment(tmp_path: Any) -> None:
    app, _, client = make_app(tmp_path)
    provision_all_roles(client)

    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    for role in ROLES:
        runtime = factory.runtime_for(role)
        assert runtime is not None, role
        assert hasattr(runtime, "llm") or type(runtime).__name__ in {"AgentRuntime", "LLMRuntime"}, role
    with pytest.raises(Exception) as raised:
        factory.runtime_for("reviewer")
    assert "reviewer" in str(raised.value)


# -- F-060-AC-3 --------------------------------------------------------------


def test_boot_without_configuration_succeeds_and_resolve_names_the_role(tmp_path: Any) -> None:
    app, _, client = make_app(tmp_path)  # nothing configured: boot must not raise
    assert client.get("/healthz").status_code == 200

    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    for role in ROLES:
        with pytest.raises(Exception) as raised:
            factory.runtime_for(role)
        message = str(raised.value)
        assert role in message
        assert "configure" in message.lower() or "unbound" in message.lower(), role


# -- F-060-AC-4 --------------------------------------------------------------


def test_healthz_reports_degraded_with_the_five_missing_roles_then_ready(tmp_path: Any) -> None:
    _, _, client = make_app(tmp_path)
    cold = client.get("/healthz")
    assert cold.status_code == 200, cold.text
    body = cold.json()
    assert body["status"] == "degraded", body
    models = body["models"]
    assert models["status"] == "unconfigured"
    # M-028 / F-094-AC-9: only the catalog roles with uses_llm=true gate readiness
    assert sorted(models["missing_roles"]) == sorted(("test_architect", "optimizer"))
    assert models["providers"] == 0
    message = models.get("message", "")
    assert message, "an actionable message is required"
    assert all(term in message for term in ("provider", "binding"))
    assert RAW_SECRET not in cold.text

    provision_all_roles(client)
    warm = client.get("/healthz")
    assert warm.status_code == 200
    body = warm.json()
    assert body["status"] == "ok", body
    assert body["models"]["status"] == "ready"
    assert body["models"]["missing_roles"] == []
    assert body["models"]["providers"] == 1


# -- F-060-AC-5 --------------------------------------------------------------


def test_an_unresolvable_ref_names_the_provider_and_scheme_but_never_the_key(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, conn, client = make_app(tmp_path)
    monkeypatch.delenv("QA_STUDIO_MODEL", raising=False)
    assert save_provider(client, "p1", provider()).status_code == 200
    assert client.put(
        "/models/bindings",
        json={
            "bindings": {"analyzer": {"provider_id": "p1", "model": "gpt-4o-mini",
                                      "max_tokens": 1024, "fallback": None}},
            "if_revision": 0,
        },
    ).status_code == 200

    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    with pytest.raises(Exception) as raised:
        factory.runtime_for("analyzer")
    text = str(raised.value)
    assert "p1" in text
    assert "env" in text.lower()
    assert RAW_SECRET not in text  # the key name may appear, the value never does
    receipt = scan_db(conn, raise_on_findings=False)
    assert receipt.clean is True


# -- F-060-AC-6 --------------------------------------------------------------


def test_a_binding_change_takes_effect_on_the_next_resolve_without_restart(
    tmp_path: Any,
) -> None:
    app, _, client = make_app(tmp_path)
    assert save_provider(client, "p1", provider(model="model-a")).status_code == 200
    assert save_provider(client, "p2", provider(model="model-b")).status_code == 200
    assert client.put(
        "/models/bindings",
        json={"bindings": {"analyzer": {"provider_id": "p1", "model": "model-a",
                                        "max_tokens": 1024, "fallback": None}},
              "if_revision": 0},
    ).status_code == 200

    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    assert factory.resolve_binding("analyzer").model == "model-a"

    assert client.put(
        "/models/bindings",
        json={"bindings": {"analyzer": {"provider_id": "p2", "model": "model-b",
                                        "max_tokens": 2048, "fallback": None}},
              "if_revision": 1},
    ).status_code == 200

    after = factory.resolve_binding("analyzer")
    assert after.model == "model-b"
    assert after.provider_id == "p2"
    assert after.max_tokens == 2048


# -- cross-cutting: no secret in logs ---------------------------------------


def test_no_resolved_secret_reaches_any_log_record(
    tmp_path: Any, caplog: pytest.LogCaptureFixture
) -> None:
    app, conn, client = make_app(tmp_path)
    provision_all_roles(client)
    caplog.set_level(logging.DEBUG)

    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    factory.resolve_binding("analyzer")
    try:
        factory.runtime_for("analyzer")
    except Exception:  # resolving is enough; a live call is another file's oracle
        pass
    client.get("/healthz")
    client.get("/models/bindings")
    assert RAW_SECRET not in caplog.text
    assert scan_db(conn, raise_on_findings=False).clean is True


# -- TM-5: a missing keyring backend is a configuration answer ---------------


def test_tm5_a_missing_keyring_backend_is_model_not_configured(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    app, _, client = make_app(tmp_path)
    ref = "keyring://qa-studio/openai/api_key"
    assert save_provider(client, "p1", provider(secret_ref=ref)).status_code == 200
    assert client.put(
        "/models/bindings",
        json={"bindings": {"analyzer": {"provider_id": "p1", "model": "gpt-4o-mini",
                                        "max_tokens": 1024, "fallback": None}},
              "if_revision": 0},
    ).status_code == 200

    import app.data.secrets as data_secrets

    def _missing_keyring(self: Any) -> Any:
        raise ImportError("No module named 'keyring'")

    monkeypatch.setattr(data_secrets.KeyringSecretStore, "_backend", _missing_keyring)

    from app.llm.binding_resolver import ModelNotConfigured
    from app.llm.factory import LLMFactory

    factory = LLMFactory(app.state.settings)
    with pytest.raises(ModelNotConfigured) as raised:
        factory.runtime_for("analyzer")
    text = str(raised.value)
    assert "analyzer" in text, text
    assert "p1" in text, text
    assert "keyring" in text, text
    assert RAW_SECRET not in text


# -- N-3: the resolve projection, and reads that never open a secret ---------


def test_the_resolve_route_projects_one_role_and_names_no_key(tmp_path: Any) -> None:
    _, _, client = make_app(tmp_path)
    provision_all_roles(client)

    resolved = client.get("/models/bindings/resolve", params={"role": "analyzer"})
    assert resolved.status_code == 200, resolved.text
    body = resolved.json()
    assert body["role"] == "analyzer", body
    assert body["provider_id"] == "p1", body
    assert body["model"] == "gpt-4o-mini", body
    assert body["secret_ref"] == {"$secret": "env://***"}, body
    assert "fallback" in body, body
    assert RAW_SECRET not in resolved.text
    assert ENV_REF not in resolved.text, "the projection republished the ref verbatim"


def test_the_resolve_route_answers_404_unbound_and_422_unknown_role(tmp_path: Any) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    _, _, client = make_app(empty)

    unbound = client.get("/models/bindings/resolve", params={"role": "analyzer"})
    assert unbound.status_code == 404, unbound.text
    assert unbound.json()["detail"]["code"] == "binding_unbound", unbound.text

    unknown = client.get("/models/bindings/resolve", params={"role": "reviewer"})
    assert unknown.status_code == 422, unknown.text
    assert unknown.json()["detail"]["code"] == "unknown_role", unknown.text


def test_healthz_never_resolves_a_secret(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """TM-4: a read of /healthz must not open the keyring or the environment."""
    _, _, client = make_app(tmp_path)
    provision_all_roles(client)

    import app.llm.factory as factory_module
    import app.security.secrets as secrets_module

    calls: list[Any] = []

    def _spy(*args: Any, **kwargs: Any) -> Any:
        calls.append((args, kwargs))
        raise AssertionError("a read path resolved a secret")

    monkeypatch.setattr(secrets_module, "resolve_secret", _spy)
    monkeypatch.setattr(factory_module, "resolve_secret", _spy)

    health = client.get("/healthz")
    assert health.status_code == 200, health.text
    assert calls == [], "a read of /healthz resolved a secret"
    assert health.json()["models"]["status"] == "ready", health.text
