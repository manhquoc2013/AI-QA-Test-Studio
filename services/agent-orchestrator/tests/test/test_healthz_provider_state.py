"""F-104 AC-14 — /healthz reflects provider delete/disable without leaking ids.

Verify-only / regression oracle: M-016 F-060 already reports degraded readiness
(provider deleted or disabled counts as missing); wave 1 locks the contract that
F-104 names: HTTP 200 + status "degraded", models.status degraded/unconfigured,
missing_roles names only role names, and recovery returns "ok". Offline, no
keyring read, no sleeps.
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

ALL_ROLES = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")
LLM_ROLES = ("test_architect", "optimizer")
ENV_NAME = "QA_STUDIO_M031_PROVIDER"
RAW_SECRET = "sk-" + "m031-oracle-" + "0" * 8
BASE_URL = "https://api.example.com/v1"


def _storage_keys() -> tuple[Any, ...]:
    from app.models.registry import MODEL_SETTING_KEYS

    return tuple(MODEL_SETTING_KEYS)


def _connect(tmp_path: Any) -> Any:
    from app.storage import initialize_schema, open_connection
    from app.storage.migrations import migrate

    conn = open_connection(tmp_path / "healthz.sqlite")
    initialize_schema(conn)
    migrate(conn)
    return conn


def _provider_body(*, enabled: bool = True) -> dict[str, Any]:
    return {
        "kind": "openai",
        "name": "M031 oracle provider",
        "base_url": BASE_URL,
        "model": "gpt-4o-mini",
        "secret_ref": f"env://{ENV_NAME}",
        "enabled": enabled,
    }


class _ModelsApi:
    def __init__(self, client: TestClient) -> None:
        self.client = client
        self.revision = 0

    def put_provider(self, provider_id: str, *, enabled: bool = True) -> None:
        response = self.client.put(
            f"/models/providers/{provider_id}",
            json={**_provider_body(enabled=enabled), "if_revision": self.revision},
        )
        assert response.status_code == 200, response.text
        self.revision = int(response.json()["revision"])

    def delete_provider(self, provider_id: str) -> None:
        response = self.client.request(
            "DELETE",
            f"/models/providers/{provider_id}",
            json={"if_revision": self.revision},
        )
        assert response.status_code == 200, response.text
        self.revision = int(response.json()["revision"])

    def bind_roles(self) -> None:
        bindings = {
            role: {
                "provider_id": "p1" if role != "optimizer" else "p2",
                "model": "gpt-4o-mini",
                "fallback": None,
            }
            for role in ALL_ROLES
        }
        response = self.client.put(
            "/models/bindings", json={"bindings": bindings, "if_revision": 0}
        )
        assert response.status_code == 200, response.text


def test_f104_ac14_healthz_degraded_when_provider_deleted_or_disabled_then_ok(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(ENV_NAME, RAW_SECRET)
    from app.api.server import create_app

    conn = _connect(tmp_path)
    try:
        app = create_app(connection=conn, settings_keys=_storage_keys())
        client = TestClient(app)
        api = _ModelsApi(client)
        api.put_provider("p1", enabled=True)
        api.put_provider("p2", enabled=True)
        api.bind_roles()

        health = client.get("/healthz")
        assert health.status_code == 200, health.text
        assert health.json()["status"] == "ok", health.text
        assert health.json()["models"]["status"] == "ready", health.text
        assert health.json()["models"]["missing_roles"] == []

        # (a) disable p2: only p2-bound roles become missing; health stays HTTP 200.
        api.put_provider("p2", enabled=False)
        body = _check_health(client, expected_status="degraded")
        assert body["models"]["status"] == "degraded", body["models"]
        assert body["models"]["missing_roles"] == ["optimizer"], body["models"]
        _assert_no_leak(body)

        # (b) delete p2 entirely: same degraded answer, still only role names.
        api.delete_provider("p2")
        body = _check_health(client, expected_status="degraded")
        assert body["models"]["status"] == "degraded", body["models"]
        assert body["models"]["missing_roles"] == ["optimizer"], body["models"]
        _assert_no_leak(body)

        # (c) disable the remaining provider: p1-bound roles now miss too.
        api.put_provider("p1", enabled=False)
        body = _check_health(client, expected_status="degraded")
        assert body["models"]["status"] == "degraded", body["models"]
        assert body["models"]["missing_roles"] == list(LLM_ROLES), body["models"]
        _assert_no_leak(body)

        # (d) delete every provider: readiness reports "unconfigured", health still 200.
        api.delete_provider("p1")
        body = _check_health(client, expected_status="degraded")
        assert body["models"]["status"] == "unconfigured", body["models"]
        assert body["models"]["missing_roles"] == list(LLM_ROLES), body["models"]
        _assert_no_leak(body)

        # (e) reconfigure both providers (bindings survived): /healthz returns ok.
        api.put_provider("p1", enabled=True)
        api.put_provider("p2", enabled=True)
        body = _check_health(client, expected_status="ok")
        assert body["models"]["status"] == "ready", body["models"]
        assert body["models"]["missing_roles"] == [], body["models"]
        _assert_no_leak(body)
    finally:
        conn.close()


def _check_health(client: TestClient, *, expected_status: str) -> dict[str, Any]:
    health = client.get("/healthz")
    assert health.status_code == 200, (
        f"/healthz must stay HTTP 200 in every readiness state; got {health.status_code}"
    )
    body = health.json()
    assert body["status"] == expected_status, body
    return body


def _assert_no_leak(body: dict[str, Any]) -> None:
    models_text = json.dumps(body.get("models", {}), ensure_ascii=False)
    for needle in (RAW_SECRET, BASE_URL, "api.example.com", "p1", "p2"):
        assert needle not in models_text, (
            f"/healthz models block leaked {needle!r}: {models_text}"
        )
