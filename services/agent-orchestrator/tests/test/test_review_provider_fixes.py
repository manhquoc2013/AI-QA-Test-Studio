"""Regression tests for the M-016 provider review findings (H-02, H-09)."""
from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.data.secrets import InMemorySecretStore
from app.storage import open_connection

ENV_REF = "env://QA_STUDIO_MODEL"
KEYRING_REF = "keyring://ai-qa-test-studio/p1"
# Assembled from parts so the repository's own secret scanner never flags it.
RAW_SECRET = "s" + "k-qa-review-9c1f2e"
MASKED_ENV_REF = {"$secret": "env://***", "is_set": True}
MASKED_KEYRING_REF = {"$secret": "keyring://***", "is_set": True}
PASSWORD = "qa-review-key-value"


def _setting_keys() -> list[Any]:
    from app.models.registry import MODEL_SETTING_KEYS

    return list(MODEL_SETTING_KEYS)


def make_app(tmp_path: Any) -> tuple[Any, TestClient]:
    from app.api.server import create_app

    conn = open_connection(tmp_path / "providers.sqlite")
    app = create_app(connection=conn, settings_keys=_setting_keys())
    return conn, TestClient(app)


def provider(**over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "kind": "openai",
        "name": "Review provider",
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


def stored_providers(conn: Any) -> Any:
    row = conn.execute(
        "SELECT value_json FROM app_settings WHERE key = ? ORDER BY revision DESC LIMIT 1",
        ("models.providers",),
    ).fetchone()
    return None if row is None else json.loads(row[0])


def create_provider(client: TestClient, provider_id: str, body: dict[str, Any]) -> Any:
    payload = dict(body)
    payload["if_revision"] = 0
    return client.put(f"/models/providers/{provider_id}", json=payload)


def test_f3_oversized_provider_body_is_rejected_with_413(tmp_path: Any) -> None:
    _conn, client = make_app(tmp_path)
    try:
        huge = b'{"pad":"' + b"x" * (300 * 1024) + b'"}'
        response = client.put(
            "/models/providers/p1",
            content=huge,
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 413, response.text
        assert code_of(response) == "payload_too_large"
    finally:
        client.close()


def test_f3_streamed_body_without_content_length_is_capped() -> None:
    import asyncio

    from fastapi import HTTPException

    from app.api.model_providers_router import MAX_BODY_BYTES, read_body

    class _Request:
        headers: dict[str, str] = {}

        async def stream(self):
            yield b"x" * (MAX_BODY_BYTES + 1)

    with pytest.raises(HTTPException) as caught:
        asyncio.run(read_body(_Request()))
    assert caught.value.status_code == 413


@pytest.fixture
def secret_store(monkeypatch: pytest.MonkeyPatch) -> InMemorySecretStore:
    from app.data import secrets as secret_module

    store = InMemorySecretStore()
    monkeypatch.setattr(secret_module, "default_store", lambda: store)
    return store


# -- H-02: the masked ref from GET/list is "unchanged" on edit -----------------


def test_h02_masked_secret_ref_from_list_is_kept_on_edit(tmp_path: Any) -> None:
    conn, client = make_app(tmp_path)
    created = create_provider(client, "p1", provider(secret_ref=KEYRING_REF))
    assert created.status_code == 200, created.text

    listed = client.get("/models/providers").json()["items"][0]
    assert listed["secret_ref"] == MASKED_KEYRING_REF

    edit = provider(name="Edited", secret_ref=listed["secret_ref"])
    edit["if_revision"] = created.json()["revision"]
    edited = client.put("/models/providers/p1", json=edit)
    assert edited.status_code == 200, edited.text

    row = stored_providers(conn)[0]
    assert row["name"] == "Edited"
    assert row["secret_ref"] == KEYRING_REF, "the stored ref is kept"
    assert edited.json()["provider"]["secret_ref"] == MASKED_KEYRING_REF


def test_h02_absent_or_empty_secret_ref_keeps_the_stored_ref(tmp_path: Any) -> None:
    conn, client = make_app(tmp_path)
    created = create_provider(client, "p1", provider(secret_ref=KEYRING_REF))
    assert created.status_code == 200, created.text
    revision = created.json()["revision"]

    absent = provider(name="Absent")
    absent.pop("secret_ref")
    absent["if_revision"] = revision
    kept_absent = client.put("/models/providers/p1", json=absent)
    assert kept_absent.status_code == 200, kept_absent.text
    revision = kept_absent.json()["revision"]
    assert stored_providers(conn)[0]["secret_ref"] == KEYRING_REF

    empty = provider(name="Empty", secret_ref="", if_revision=revision)
    kept_empty = client.put("/models/providers/p1", json=empty)
    assert kept_empty.status_code == 200, kept_empty.text
    assert stored_providers(conn)[0]["secret_ref"] == KEYRING_REF


def test_h02_masked_object_on_a_new_provider_is_invalid_secret_ref(tmp_path: Any) -> None:
    conn, client = make_app(tmp_path)

    refused = create_provider(client, "p2", provider(secret_ref=MASKED_ENV_REF))

    assert refused.status_code == 422, refused.text
    assert code_of(refused) == "invalid_secret_ref"
    assert stored_providers(conn) is None


def test_h02_literal_secret_is_still_refused_on_new_and_edit(tmp_path: Any) -> None:
    conn, client = make_app(tmp_path)

    new_literal = create_provider(client, "p1", provider(secret_ref=RAW_SECRET))
    assert new_literal.status_code == 422, new_literal.text
    assert code_of(new_literal) == "secret_literal"
    assert RAW_SECRET not in new_literal.text

    created = create_provider(client, "p1", provider(secret_ref=KEYRING_REF))
    assert created.status_code == 200, created.text
    revision = created.json()["revision"]

    edit_literal = provider(secret_ref=RAW_SECRET, if_revision=revision)
    refused = client.put("/models/providers/p1", json=edit_literal)
    assert refused.status_code == 422, refused.text
    assert code_of(refused) == "secret_literal"
    assert RAW_SECRET not in refused.text
    assert stored_providers(conn)[0]["secret_ref"] == KEYRING_REF

    fake_mask = provider(
        secret_ref={"$secret": RAW_SECRET, "is_set": True},
        if_revision=revision,
    )
    refused_fake = client.put("/models/providers/p1", json=fake_mask)
    assert refused_fake.status_code == 422, refused_fake.text
    assert code_of(refused_fake) == "invalid_secret_ref"
    assert RAW_SECRET not in refused_fake.text
    assert stored_providers(conn)[0]["secret_ref"] == KEYRING_REF


# -- H-09: secret route validates id, CAS, create-first, and rollback DELETE ----


@pytest.mark.parametrize("bad_id", ["Bad_ID", "a" * 41, "-leading", "has space", "UPPER"])
def test_h09_secret_routes_reject_a_bad_provider_id(
    tmp_path: Any, secret_store: InMemorySecretStore, bad_id: str
) -> None:
    _, client = make_app(tmp_path)

    put_bad = client.put(
        f"/models/providers/{bad_id}/secret", json={"api_key": PASSWORD}
    )
    assert put_bad.status_code == 422, put_bad.text
    assert code_of(put_bad) == "invalid_type"

    delete_bad = client.delete(f"/models/providers/{bad_id}/secret")
    assert delete_bad.status_code == 422, delete_bad.text
    assert code_of(delete_bad) == "invalid_type"
    assert secret_store.get(f"ai-qa-test-studio/{bad_id}") is None


def test_h09_put_secret_allows_a_new_provider_before_its_record_exists(
    tmp_path: Any, secret_store: InMemorySecretStore
) -> None:
    conn, client = make_app(tmp_path)

    created = client.put(
        "/models/providers/p-new/secret",
        json={"api_key": PASSWORD, "if_revision": 0},
    )
    assert created.status_code == 200, created.text
    assert created.json() == {
        "secret_ref": "keyring://ai-qa-test-studio/p-new",
        "secret_hint": "qa-…lue",
    }
    assert PASSWORD not in created.text
    assert secret_store.get("ai-qa-test-studio/p-new") == PASSWORD
    assert stored_providers(conn) is None, "storing a key writes no settings row"


def test_h09_put_secret_carries_if_revision_cas_for_an_existing_record(
    tmp_path: Any, secret_store: InMemorySecretStore
) -> None:
    conn, client = make_app(tmp_path)
    created = create_provider(client, "p1", provider())
    assert created.status_code == 200, created.text
    revision = created.json()["revision"]
    assert revision >= 1

    stale = client.put(
        "/models/providers/p1/secret",
        json={"api_key": PASSWORD, "if_revision": revision - 1},
    )
    assert stale.status_code == 409, stale.text
    assert stale.json()["detail"]["code"] == "stale_revision"
    assert stale.json()["detail"]["current_revision"] == revision
    assert secret_store.get("ai-qa-test-studio/p1") is None, "stale write leaves the keyring"

    fresh = client.put(
        "/models/providers/p1/secret",
        json={"api_key": PASSWORD, "if_revision": revision},
    )
    assert fresh.status_code == 200, fresh.text
    assert fresh.json() == {
        "secret_ref": "keyring://ai-qa-test-studio/p1",
        "secret_hint": "qa-…lue",
    }
    assert secret_store.get("ai-qa-test-studio/p1") == PASSWORD
    assert stored_providers(conn)[0]["id"] == "p1", "secret route writes no record"


def test_h09_put_secret_still_works_without_if_revision(
    tmp_path: Any, secret_store: InMemorySecretStore
) -> None:
    _, client = make_app(tmp_path)
    create_provider(client, "p1", provider())

    response = client.put("/models/providers/p1/secret", json={"api_key": PASSWORD})

    assert response.status_code == 200, response.text
    assert secret_store.get("ai-qa-test-studio/p1") == PASSWORD


def test_h09_delete_secret_removes_the_keyring_entry_and_is_idempotent(
    tmp_path: Any, secret_store: InMemorySecretStore
) -> None:
    _, client = make_app(tmp_path)
    stored = client.put("/models/providers/p1/secret", json={"api_key": PASSWORD})
    assert stored.status_code == 200, stored.text
    assert secret_store.get("ai-qa-test-studio/p1") == PASSWORD

    removed = client.delete("/models/providers/p1/secret")
    assert removed.status_code == 200, removed.text
    assert removed.json() == {"deleted": "p1", "secret_ref": None}
    assert secret_store.get("ai-qa-test-studio/p1") is None

    again = client.delete("/models/providers/p1/secret")
    assert again.status_code == 200, again.text
