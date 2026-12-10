"""F-056 acceptance oracle — settings API, append-only audit, secret refs, refresh.

Wave-1 red oracle for M-015/F-056 (F-056-AC-1..7) plus the deterministic halves of
NFR-1/NFR-5. Every check drives the real ASGI app through ``TestClient`` plus the
database it writes, so each critical claim has two oracles: the HTTP answer and
the persisted row.

Contract: ``design/00-design-plan.md`` §3 (routes, status map, audit append-only,
secret refs, event) and §6. Seams:

* ``app.settings.registry`` — ``SettingKey`` / ``RegistryCatalog``;
* ``create_app(..., settings_keys=..., events=...)`` and the seven ``/settings*``
  routes; ``GET /settings?...&key=`` returns exactly one item and an ETag.

AC-F056-5 was amended after the wave-1 review: ``{"$secret":
"env://OPENAI_API_KEY"}`` now orders 422 ``invalid_secret_ref``, because
BR-F056-4 reuses ``parse_secret_ref`` whose ``ENV_KEY_DENY``
(``app/security/secrets.py:26-27``, M-012 security R3/T2) refuses ``OPENAI``,
and the AC forbids "fixing" that by loosening the deny list. This file also
holds the §6 security-gate oracles TM-5 (credential literal on a non-secret
key) and TM-6 (the request cannot choose the audit actor).
"""
from __future__ import annotations

import asyncio
import importlib
import json
import logging
import sqlite3
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient

from app.api.events import EventBus, UnknownEventError, WS_EVENT_NAMES
from app.storage import initialize_schema, open_connection

STAMP = "2026-12-10T00:00:00Z"
#: A credential literal of the shape the outbound masker redacts, used as fixture
#: data to prove it never reaches a row, a response, a log or the audit. Spelled
#: from parts so no tool sees a whole token.
RAW_SECRET = "s" + "k-qaoracle-9f3c2b7d1e"
KEYRING_REF = "keyring://qa-studio/openai/api_key"
ENV_REF = "env://QA_STUDIO_MODEL"
AUDIT_COLUMNS = (
    "key",
    "scope",
    "scope_id",
    "revision",
    "old_value_json",
    "new_value_json",
    "actor",
    "at",
)


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def _key(**field: Any) -> Any:
    return _module("app.settings.registry").SettingKey(**field)


def _app(conn: Any, keys: list[Any], events: Any = None) -> Any:
    from app.api.server import create_app

    extra: dict[str, Any] = {}
    if events is not None:
        extra["events"] = events
    try:
        return create_app(connection=conn, settings_keys=keys, **extra)
    except TypeError as exc:
        pytest.fail(
            "missing implementation seam create_app(settings_keys=...): " f"{exc}",
            pytrace=False,
        )


# -- fixtures ----------------------------------------------------------------


def _conn(path: Any = ":memory:") -> Any:
    conn = open_connection(path)
    initialize_schema(conn)
    return conn


def _seed_project(conn: Any, project_id: str = "P1") -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, ?, ?, ?)",
        (project_id, project_id, STAMP, STAMP, f"d:/ws/{project_id}"),
    )
    conn.commit()


def _keys() -> list[Any]:
    return [
        _key(key="svc.grad", type="string", default="g-default"),
        _key(key="svc.count", type="int", default=0),
        _key(key="svc.mode", type="enum", default="a", enum=("a", "b")),
        _key(key="svc.obj", type="object", default={}),
        _key(key="svc.secret", type="secret", secret=True, default=None),
        _key(key="svc.none", type="string", default=None),
    ]


# -- helpers -----------------------------------------------------------------


def _payload(response: Any) -> Any:
    body = response.json()
    if isinstance(body, dict) and isinstance(body.get("detail"), dict):
        return body["detail"]
    return body


def _code(response: Any) -> str | None:
    body = _payload(response)
    if isinstance(body, dict):
        return body.get("code") or body.get("error_code")
    return None


def _items(response: Any) -> list[dict[str, Any]]:
    body = response.json()
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for name in ("items", "settings", "results", "values"):
            if isinstance(body.get(name), list):
                return body[name]
    pytest.fail(f"no settings list in {body!r}", pytrace=False)


def _item(response: Any, key: str) -> dict[str, Any]:
    for entry in _items(response):
        if entry.get("key") == key:
            return entry
    pytest.fail(f"key {key!r} missing from {response.json()!r}", pytrace=False)


def _put(
    client: TestClient,
    key: str,
    value: Any,
    if_revision: Any = 0,
    scope: str = "project",
    scope_id: str = "P1",
) -> Any:
    body: dict[str, Any] = {"scope": scope, "scope_id": scope_id, "value": value}
    if if_revision is not None:
        body["if_revision"] = if_revision
    return client.put(f"/settings/{key}", json=body)


def _stored_revision(client: TestClient, key: str, scope: str, scope_id: str) -> int:
    """The row's current revision, 0 when the row does not exist yet."""
    row = cast(Any, client).app.state.connection.execute(
        "SELECT revision FROM app_settings WHERE key = ? AND scope = ? AND scope_id = ?",
        (key, scope, scope_id),
    ).fetchone()
    return 0 if row is None else int(row[0])


def _write(
    client: TestClient,
    key: str,
    value: Any,
    target: int,
    scope: str = "project",
    scope_id: str = "P1",
) -> int:
    """Write ``value`` until the row reaches ``target`` revisions.

    Seeded from the stored revision: a second write to a row already at revision 1
    must send ``if_revision=1``; starting the pump at 0 gets the product's 409.
    """
    revision = _stored_revision(client, key, scope, scope_id)
    while revision < target:
        response = _put(client, key, value, if_revision=revision, scope=scope, scope_id=scope_id)
        assert response.status_code == 200, response.text
        revision = response.json().get("revision", revision + 1)
    return revision


def _assert_etag(response: Any, revision: int) -> None:
    raw = response.headers.get("etag")
    assert raw, f"no ETag on {response.status_code} {response.text}"
    assert str(raw).strip("W/").strip('"') == str(revision), raw


def _audit(conn: Any) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT key, scope, scope_id, revision, old_value_json, new_value_json, actor, at"
        " FROM app_settings_audit ORDER BY rowid"
    ).fetchall()
    return [dict(zip(AUDIT_COLUMNS, row)) for row in rows]


def _row_count(conn: Any) -> int:
    return conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]


def _resolve(client: TestClient, key: str = "svc.grad") -> Any:
    return client.get(
        "/settings", params={"scope": "project", "scope_id": "P1", "key": key}
    )


def _entry(client: TestClient, key: str = "svc.grad") -> dict[str, Any]:
    response = _resolve(client, key)
    assert response.status_code == 200, response.text
    return _item(response, key)


# -- F-056-AC-1 --------------------------------------------------------------


def test_the_etag_tracks_the_revision_and_a_stale_write_is_409():
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            assert _write(client, "svc.grad", "v3", 3) == 3

            current = _resolve(client)
            assert current.status_code == 200, current.text
            entry = _item(current, "svc.grad")
            assert entry["revision"] == 3
            _assert_etag(current, 3)

            audit_before = len(_audit(conn))
            stale = _put(client, "svc.grad", "stale", if_revision=2)
            assert stale.status_code == 409, stale.text
            assert _payload(stale).get("current_revision") == 3, stale.text
            _assert_etag(stale, 3)
            assert _entry(client)["value"] == "v3"
            assert len(_audit(conn)) == audit_before

            fresh = _put(client, "svc.grad", "v4", if_revision=3)
            assert fresh.status_code == 200, fresh.text
            assert fresh.json()["revision"] == 4
            _assert_etag(fresh, 4)
            assert _entry(client)["value"] == "v4"
    finally:
        conn.close()


def test_a_missing_negative_or_fractional_if_revision_is_422():
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            assert _write(client, "svc.grad", "v1", 1) == 1
            for bad in (None, -1, 1.5):
                response = _put(client, "svc.grad", "x", if_revision=bad)
                assert response.status_code == 422, (bad, response.text)
            assert _entry(client)["value"] == "v1"
            assert len(_audit(conn)) == 1
    finally:
        conn.close()


def test_if_revision_zero_creates_a_row_and_then_conflicts():
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            created = _put(client, "svc.count", 1, if_revision=0)
            assert created.status_code == 200, created.text
            assert created.json()["revision"] == 1

            conflict = _put(client, "svc.count", 2, if_revision=0)
            assert conflict.status_code == 409, conflict.text
            assert _payload(conflict).get("current_revision") == 1, conflict.text
            assert _entry(client, "svc.count")["value"] == 1
    finally:
        conn.close()


# -- F-056-AC-2 --------------------------------------------------------------


def test_delete_answers_204_on_match_409_when_stale_428_without_a_header_and_404():
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            assert _write(client, "svc.grad", "v1", 1) == 1
            params = {"scope": "project", "scope_id": "P1"}

            stale = client.delete("/settings/svc.grad", params=params, headers={"If-Match": '"0"'})
            assert stale.status_code == 409, stale.text
            assert _row_count(conn) == 1

            missing = client.delete("/settings/svc.grad", params=params)
            assert missing.status_code == 428, missing.text
            assert _code(missing) == "precondition_required", missing.text
            assert _row_count(conn) == 1

            done = client.delete("/settings/svc.grad", params=params, headers={"If-Match": '"1"'})
            assert done.status_code == 204, done.text
            assert _row_count(conn) == 0
            assert _entry(client)["source"] == "default"

            gone = client.delete("/settings/svc.grad", params=params, headers={"If-Match": '"1"'})
            assert gone.status_code == 404, gone.text
            assert _code(gone) == "not_found", gone.text
    finally:
        conn.close()


# -- F-056-AC-3 --------------------------------------------------------------


def test_every_change_appends_one_audit_row_with_old_and_new_values():
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            created = _put(client, "svc.grad", "one", if_revision=0)
            assert created.status_code == 200, created.text
            updated = _put(client, "svc.grad", "two", if_revision=1)
            assert updated.status_code == 200, updated.text
            removed = client.delete(
                "/settings/svc.grad",
                params={"scope": "project", "scope_id": "P1"},
                headers={"If-Match": '"2"'},
            )
            assert removed.status_code == 204, removed.text

            rows = _audit(conn)
            assert len(rows) == 3, rows
            create, update, delete = rows

            assert create["old_value_json"] is None
            assert json.loads(create["new_value_json"]) == "one"
            assert create["revision"] == 1
            assert update["old_value_json"] is not None and update["new_value_json"] is not None
            assert json.loads(update["old_value_json"]) == "one"
            assert json.loads(update["new_value_json"]) == "two"
            assert update["revision"] == 2
            assert json.loads(delete["old_value_json"]) == "two"
            assert delete["new_value_json"] is None

            for row in rows:
                assert row["key"] == "svc.grad"
                assert row["scope"] == "project" and row["scope_id"] == "P1"
                assert row["actor"] == "local:operator", row
                assert row["at"], row
    finally:
        conn.close()


def test_refusals_and_reads_append_no_audit_row():
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            assert _write(client, "svc.grad", "v1", 1) == 1
            before = len(_audit(conn))

            requests = [
                _put(client, "svc.grad", "stale", if_revision=0),  # 409
                _put(client, "svc.count", "abc", if_revision=0),  # 422 type
                _put(client, "svc.absent", 1, if_revision=0),  # 422 unknown key
                client.delete(
                    "/settings/svc.count",
                    params={"scope": "project", "scope_id": "P1"},
                ),  # 428
                client.delete(
                    "/settings/svc.count",
                    params={"scope": "project", "scope_id": "P1"},
                    headers={"If-Match": '"1"'},
                ),  # 404
                client.get("/settings", params={"scope": "project", "scope_id": "P1"}),
                client.get(
                    "/settings/explain/svc.grad",
                    params={"scope": "project", "scope_id": "P1"},
                ),
                client.get("/settings/schema"),
                client.get("/settings/audit"),
                client.post(
                    "/settings/validate",
                    json={
                        "key": "svc.count",
                        "scope": "project",
                        "scope_id": "P1",
                        "value": "abc",
                    },
                ),
            ]
            codes = [response.status_code for response in requests]
            assert codes[0] == 409, codes
            assert codes[1] == 422 and codes[2] == 422, codes
            assert codes[3] == 428 and codes[4] == 404, codes
            assert len(_audit(conn)) == before, codes
            assert _row_count(conn) == 1
    finally:
        conn.close()


def test_an_audit_write_failure_rolls_the_change_back():
    conn = _conn()
    try:
        _seed_project(conn)
        app = _app(conn, _keys())
        with TestClient(app, raise_server_exceptions=False) as client:
            conn.execute(
                "CREATE TRIGGER settings_audit_boom BEFORE INSERT ON app_settings_audit"
                " BEGIN SELECT RAISE(ABORT, 'audit down'); END"
            )
            conn.commit()
            try:
                response = _put(client, "svc.grad", "v1", if_revision=0)
                assert response.status_code >= 500, response.text
                assert _row_count(conn) == 0, "the settings row must not survive a failed audit"
                assert _audit(conn) == []
            finally:
                conn.execute("DROP TRIGGER settings_audit_boom")
                conn.commit()
    finally:
        conn.close()


# -- TM-6: the audit actor is the store's, never the request's ----------------


def test_the_request_cannot_choose_the_audit_actor():
    """TM-6/§6: there is no wire field for the actor; the store stamps its own."""
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            response = client.put(
                "/settings/svc.grad",
                json={
                    "scope": "project",
                    "scope_id": "P1",
                    "value": "x",
                    "if_revision": 0,
                    "actor": "mallory",
                    "updated_by": "mallory",
                },
            )
            assert response.status_code == 200, response.text
            rows = _audit(conn)
            assert len(rows) == 1, rows
            assert rows[0]["actor"] == "local:operator", rows
            assert "mallory" not in json.dumps(rows), rows
    finally:
        conn.close()


# -- F-056-AC-4 + NFR-5 ------------------------------------------------------


def test_the_audit_table_refuses_update_and_delete_from_any_connection(tmp_path: Any):
    db_path = tmp_path / "settings.db"
    conn = _conn(db_path)
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            for revision in range(1, 21):
                assert _write(client, "svc.grad", f"v{revision}", revision) == revision
            before = _audit(conn)
            assert len(before) == 20, "one audit row per change (NFR-5)"

            raw = sqlite3.connect(str(db_path))
            try:
                attempts = 0
                for _ in range(20):
                    with pytest.raises(sqlite3.IntegrityError) as update_error:
                        raw.execute("UPDATE app_settings_audit SET actor = 'tampered'")
                    assert "append-only" in str(update_error.value), update_error.value
                    raw.rollback()
                    with pytest.raises(sqlite3.IntegrityError) as delete_error:
                        raw.execute("DELETE FROM app_settings_audit")
                    assert "append-only" in str(delete_error.value), delete_error.value
                    raw.rollback()
                    attempts += 2
                assert attempts == 40
            finally:
                raw.close()

            with pytest.raises(sqlite3.IntegrityError):
                conn.execute("UPDATE app_settings_audit SET actor = 'tampered'")
            conn.rollback()
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM app_settings_audit")
            conn.rollback()

            assert _audit(conn) == before

            # A new row is still allowed: append-only, not frozen.
            raw = sqlite3.connect(str(db_path))
            try:
                raw.execute(
                    "INSERT INTO app_settings_audit"
                    " (key, scope, scope_id, revision, actor, at)"
                    " VALUES ('svc.grad', 'project', 'P1', 99, 'second-writer', 't')"
                )
                raw.commit()
            finally:
                raw.close()
            assert len(_audit(conn)) == 21

            assert conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'index'"
                " AND name = 'app_settings_audit_key_at'"
            ).fetchone(), "audit key/at index is missing"
    finally:
        conn.close()


# -- F-056-AC-5 --------------------------------------------------------------


def test_secret_refs_are_stored_as_refs_and_a_literal_is_refused(caplog: Any):
    caplog.set_level(logging.DEBUG)
    conn = _conn()
    try:
        _seed_project(conn)
        secrets_module = _module("app.security.secrets")
        with TestClient(_app(conn, _keys())) as client:
            refused = _put(client, "svc.secret", RAW_SECRET, if_revision=0)
            assert refused.status_code == 422, refused.text
            assert RAW_SECRET not in refused.text, refused.text
            assert _row_count(conn) == 0 and _audit(conn) == []

            locator = secrets_module.parse_secret_ref(KEYRING_REF)
            assert locator.scheme == "keyring"

            accepted = _put(client, "svc.secret", {"$secret": KEYRING_REF}, if_revision=0)
            assert accepted.status_code == 200, accepted.text
            stored = conn.execute(
                "SELECT value_json FROM app_settings WHERE key = 'svc.secret'"
            ).fetchone()[0]
            assert json.loads(stored) == {"$secret": KEYRING_REF}

            # AC-F056-5 (amended): the denied namespace is refused with the named
            # code, and the refusal writes nothing — no row bump, no audit row.
            denied = _put(
                client,
                "svc.secret",
                {"$secret": "env://OPENAI_API_KEY"},
                if_revision=1,
            )
            assert denied.status_code == 422, denied.text
            assert _code(denied) == "invalid_secret_ref", denied.text
            assert _row_count(conn) == 1 and len(_audit(conn)) == 1, "a refusal wrote"

            legal_env = _put(client, "svc.secret", {"$secret": ENV_REF}, if_revision=1)
            assert legal_env.status_code == 200, legal_env.text
            assert json.loads(
                conn.execute(
                    "SELECT value_json FROM app_settings WHERE key = 'svc.secret'"
                ).fetchone()[0]
            ) == {"$secret": ENV_REF}, "the stored value must be the ref itself"

            # A non-secret key never accepts a ref object.
            mismatched = _put(client, "svc.grad", {"$secret": ENV_REF}, if_revision=0)
            assert mismatched.status_code == 422, mismatched.text

            # Twenty more secret writes: the raw value never lands, never leaks.
            revision = conn.execute(
                "SELECT revision FROM app_settings WHERE key = 'svc.secret'"
            ).fetchone()[0]
            last_ref = ""
            for index in range(20):
                ref = {"$secret": f"env://QA_STUDIO_MODEL_{index}"}
                response = _put(client, "svc.secret", ref, if_revision=revision)
                assert response.status_code == 200, response.text
                revision = response.json()["revision"]
                last_ref = ref["$secret"]
                assert RAW_SECRET not in response.text

            listing = _resolve(client, "svc.secret")
            explain = client.get(
                "/settings/explain/svc.secret",
                params={"scope": "project", "scope_id": "P1"},
            )
            audit = client.get("/settings/audit")

            # The ref in the row *now* must be absent from every read and the masked
            # form present. Checking a locator the twenty writes overwrote would pass
            # vacuously: the string is no longer in the database at all.
            for response in (listing, explain, audit):
                assert response.status_code == 200, response.text
                assert last_ref not in response.text, response.text
                assert RAW_SECRET not in response.text, response.text
            secret_entry = _item(listing, "svc.secret")
            assert "env://***" in json.dumps(secret_entry), secret_entry
            assert last_ref not in json.dumps(secret_entry), secret_entry

            receipt = secrets_module.scan_db(conn, raise_on_findings=False)
            assert receipt.clean is True, receipt.findings
            assert receipt.scanned > 0, "no TEXT column scanned: the leak oracle is vacuous"
            assert RAW_SECRET not in caplog.text

            # A read must not open the keyring: resolve the ref out of band only.
            original = secrets_module.resolve_secret

            def _explode(*_args: Any, **_kwargs: Any) -> Any:
                raise AssertionError("a settings read must not resolve a secret")

            secrets_module.resolve_secret = _explode
            try:
                assert _resolve(client, "svc.secret").status_code == 200
            finally:
                secrets_module.resolve_secret = original
    finally:
        conn.close()


# -- TM-5: a credential literal is refused whatever the key's type ------------


def test_a_maskable_literal_on_a_non_secret_key_is_refused_as_secret_literal():
    """TM-5/§6: the probe runs on the value, not on the key's ``secret`` flag."""
    conn = _conn()
    try:
        _seed_project(conn)
        with TestClient(_app(conn, _keys())) as client:
            response = _put(
                client,
                "svc.obj",
                {"password": "hunter2-not-in-the-env"},
                if_revision=0,
            )
            assert response.status_code == 422, response.text
            assert _code(response) == "secret_literal", response.text
            assert "hunter2" not in response.text, response.text
            assert _row_count(conn) == 0 and _audit(conn) == []
    finally:
        conn.close()


# -- F-056-AC-6 --------------------------------------------------------------


def test_settings_changed_fires_once_after_commit_and_never_on_rollback():
    conn = _conn()
    loop = asyncio.new_event_loop()
    try:
        _seed_project(conn)
        bus = EventBus()
        app = _app(conn, _keys(), events=bus)
        with TestClient(app, raise_server_exceptions=False) as client:
            names = client.get("/healthz").json()["event_names"]
            assert "settings.changed" in names, names
            assert len(names) == 8, names
            assert len(WS_EVENT_NAMES) == 8, WS_EVENT_NAMES

            with pytest.raises(UnknownEventError):
                bus.publish("settings.unknown")

            assert _write(client, "svc.grad", "v1", 1) == 1

            subscription = bus.subscribe(loop)
            response = _put(client, "svc.grad", "v2", if_revision=1)
            assert response.status_code == 200, response.text
            envelope = loop.run_until_complete(
                asyncio.wait_for(subscription.queue.get(), 1.0)
            )
            assert envelope["event"] == "settings.changed", envelope
            payload = envelope["payload"]
            assert payload["key"] == "svc.grad"
            assert payload["revision"] == response.json()["revision"]
            # At receipt the committed value is already readable.
            assert _entry(client)["revision"] >= payload["revision"]

            with pytest.raises(asyncio.TimeoutError):
                loop.run_until_complete(asyncio.wait_for(subscription.queue.get(), 0.15))

            # Zero subscribers is a no-op, never a failed write.
            bus.unsubscribe(subscription)
            assert _put(client, "svc.grad", "v3", if_revision=2).status_code == 200

            # A rolled-back change publishes nothing.
            subscription = bus.subscribe(loop)
            conn.execute(
                "CREATE TRIGGER settings_audit_boom2 BEFORE INSERT ON app_settings_audit"
                " BEGIN SELECT RAISE(ABORT, 'audit down'); END"
            )
            conn.commit()
            try:
                assert _put(client, "svc.grad", "v4", if_revision=3).status_code >= 500
                with pytest.raises(asyncio.TimeoutError):
                    loop.run_until_complete(asyncio.wait_for(subscription.queue.get(), 0.2))
            finally:
                conn.execute("DROP TRIGGER settings_audit_boom2")
                conn.commit()
                bus.unsubscribe(subscription)
    finally:
        loop.close()
        conn.close()


# -- F-056-AC-7 --------------------------------------------------------------


def test_validate_is_a_dry_run_that_reports_instead_of_writing():
    conn = _conn()
    try:
        _seed_project(conn)
        secrets_module = _module("app.security.secrets")
        with TestClient(_app(conn, _keys())) as client:
            valid = client.post(
                "/settings/validate",
                json={"key": "svc.count", "scope": "project", "scope_id": "P1", "value": 7},
            )
            assert valid.status_code == 200, valid.text
            body = valid.json()
            assert body["valid"] is True, body
            assert body["normalized_value"] == 7, body

            for key, value in (
                ("svc.count", "abc"),
                ("svc.mode", "c"),
                ("svc.secret", RAW_SECRET),
                ("svc.secret", {"$secret": "plain-text"}),
            ):
                response = client.post(
                    "/settings/validate",
                    json={"key": key, "scope": "project", "scope_id": "P1", "value": value},
                )
                assert response.status_code == 200, (key, response.text)
                result = response.json()
                assert result["valid"] is False, (key, result)
                assert result.get("errors"), (key, result)

            unknown = client.post(
                "/settings/validate",
                json={"key": "svc.absent", "scope": "project", "scope_id": "P1", "value": 1},
            )
            assert unknown.status_code == 422, unknown.text
            # AC-F056-7 names both absent fields: no ``key`` and no ``value``.
            no_key = client.post(
                "/settings/validate",
                json={"scope": "project", "scope_id": "P1", "value": 1},
            )
            assert no_key.status_code == 422, no_key.text
            no_value = client.post(
                "/settings/validate",
                json={"key": "svc.count", "scope": "project", "scope_id": "P1"},
            )
            assert no_value.status_code == 422, no_value.text

            assert _row_count(conn) == 0 and _audit(conn) == []

            original = secrets_module.resolve_secret

            def _explode(*_args: Any, **_kwargs: Any) -> Any:
                raise AssertionError("validate must not open the secret store")

            secrets_module.resolve_secret = _explode
            try:
                again = client.post(
                    "/settings/validate",
                    json={
                        "key": "svc.secret",
                        "scope": "project",
                        "scope_id": "P1",
                        "value": {"$secret": KEYRING_REF},
                    },
                )
                assert again.status_code == 200, again.text
                assert again.json()["valid"] is True, again.text
            finally:
                secrets_module.resolve_secret = original
            assert _row_count(conn) == 0 and _audit(conn) == []
    finally:
        conn.close()


# -- BR-F056-7 / TM-1: the token gate ---------------------------------------

SEVEN_ROUTES = (
    ("GET", "/settings/schema", {}),
    ("GET", "/settings", {}),
    ("GET", "/settings/audit", {}),
    ("GET", "/settings/explain/svc.grad", {}),
    ("POST", "/settings/validate", {"json": {"key": "svc.grad", "value": "x"}}),
    (
        "PUT",
        "/settings/svc.grad",
        {
            "json": {
                "scope": "project",
                "scope_id": "P1",
                "value": "x",
                "if_revision": 0,
            }
        },
    ),
    ("DELETE", "/settings/svc.grad", {"headers": {"If-Match": '"1"'}}),
)


def test_all_seven_settings_routes_are_401_before_any_statement(tmp_path: Any):
    """BR-F056-7/TM-1: the gate is at the mount, so no body and no read runs first."""
    from app.api.server import create_app

    db_path = tmp_path / "gated.db"
    token = "t0ken-" + "qa"
    try:
        app = create_app(db_path=db_path, token=token, settings_keys=_keys())
    except TypeError as exc:
        pytest.fail(f"missing implementation seam create_app(token=...): {exc}", pytrace=False)

    with TestClient(app) as client:
        connection = cast(Any, client).app.state.connection
        statements: list[str] = []
        connection.set_trace_callback(statements.append)
        try:
            for method, path, extra in SEVEN_ROUTES:
                for headers in (
                    {},
                    {"Authorization": "Bearer wrong"},
                    {"Authorization": b"Bearer t\xc3\xb8ken-qa"},
                ):
                    kwargs = dict(extra)
                    merged = dict(kwargs.pop("headers", {}), **headers)
                    request = cast(Any, {"headers": merged, **kwargs})
                    response = client.request(method, path, **request)
                    assert response.status_code == 401, (method, path, headers, response.text)
                    assert response.headers.get("www-authenticate") == "Bearer", (method, path)
            assert statements == [], statements
        finally:
            connection.set_trace_callback(None)

        connection.set_trace_callback(statements.append)
        try:
            allowed = client.get(
                "/settings/schema", headers={"Authorization": f"Bearer {token}"}
            )
            assert allowed.status_code == 200, allowed.text
            # The schema is served from the catalog; a data read must hit the database.
            resolved = client.get(
                "/settings",
                headers={"Authorization": f"Bearer {token}"},
                params={"scope": "global", "scope_id": ""},
            )
            assert resolved.status_code == 200, resolved.text
        finally:
            connection.set_trace_callback(None)
        assert statements, "the authorised read must reach the database"


# -- F-056-AC-4 / TM-4: the project-cleanup trigger --------------------------


def test_deleting_a_project_clears_its_settings_rows_and_a_recreated_project_resolves_none():
    conn = _conn()
    try:
        _seed_project(conn, "P1")
        with TestClient(_app(conn, _keys())) as client:
            assert _write(client, "svc.none", "p1", 1) == 1
            project_rows = (
                "SELECT COUNT(*) FROM app_settings WHERE scope = 'project'"
                " AND scope_id = 'P1'"
            )
            assert conn.execute(project_rows).fetchone()[0] == 1

            cast(Any, client).app.state.repository.delete_project("P1")
            assert conn.execute(project_rows).fetchone()[0] == 0, (
                "the v6 projects_clear_app_settings trigger must clear the rows"
            )

            _seed_project(conn, "P1")
            entry = _entry(client, "svc.none")
            assert entry["source"] == "none"
            assert entry["value"] is None
    finally:
        conn.close()


# -- NFR-1 (deterministic half: statement count, not wall clock) -------------


def test_one_read_of_fifty_keys_stays_within_four_statements():
    conn = _conn()
    try:
        _seed_project(conn)
        keys = [_key(key=f"nfr.k{index:02d}", type="string", default="d") for index in range(50)]
        with TestClient(_app(conn, keys)) as client:
            for scope, scope_id in (("global", ""), ("workspace", "d:/ws/P1"), ("project", "P1")):
                for spec in keys:
                    written = _put(client, spec.key, scope, if_revision=0, scope=scope,
                                   scope_id=scope_id)
                    assert written.status_code == 200, written.text

            statements: list[str] = []
            conn.set_trace_callback(statements.append)
            try:
                response = client.get(
                    "/settings", params={"scope": "project", "scope_id": "P1"}
                )
            finally:
                conn.set_trace_callback(None)
            assert response.status_code == 200, response.text
            assert len(_items(response)) == 50

            selects = [sql for sql in statements if sql.lstrip().upper().startswith("SELECT")]
            assert len(selects) <= 4, selects
    finally:
        conn.close()
