"""F-054 acceptance oracle — typed settings registry and the schema-v6 step.

Wave-1 red oracle for M-015/F-054 (F-054-AC-1..7). Every check drives a public
seam — the ratified registry catalog, the real ASGI app through ``TestClient``
(the app the desktop shell talks to) and ``app.storage.migrations`` — never a
helper only a test calls.

The contract this file holds the developer to is
``design/00-design-plan.md`` §3 (registry + schema v6) and §6 (acceptance map):

* ``app.settings.registry`` — ``SettingKey``, ``SETTING_TYPES``,
  ``RegistryCatalog``, ``RegistryError`` / ``DuplicateSettingKey`` /
  ``UntypedSettingKey``, ``SETTING_SCOPES``;
* ``create_app(..., settings_keys=Iterable[SettingKey])`` — the catalog is built
  before any file is touched, so a bad registry never serves ``/healthz``.

A missing seam fails with "missing implementation seam ..." rather than a bare
ImportError, so a red run names the contract it is waiting for.
"""
from __future__ import annotations

import importlib
import json
import sqlite3
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient

from app.storage import initialize_schema, open_connection

STAMP = "2026-12-10T00:00:00Z"
COLUMNS_V6 = {
    "key",
    "scope",
    "scope_id",
    "value_json",
    "revision",
    "updated_at",
    "updated_by",
}


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def _registry() -> Any:
    return _module("app.settings.registry")


def _key(**field: Any) -> Any:
    return _registry().SettingKey(**field)


def _catalog(keys: list[Any]) -> Any:
    return _registry().RegistryCatalog(keys)


def _create_app(conn: Any, keys: list[Any]) -> Any:
    from app.api.server import create_app

    try:
        return create_app(connection=conn, settings_keys=keys)
    except TypeError as exc:
        pytest.fail(
            "missing implementation seam create_app(settings_keys=...): " f"{exc}",
            pytrace=False,
        )


def _app(conn: Any, keys: list[Any]) -> Any:
    return _create_app(conn, keys)


# -- fixtures ----------------------------------------------------------------


def _conn() -> sqlite3.Connection:
    conn = open_connection(":memory:")
    initialize_schema(conn)
    return conn


def _seed_project(conn: Any, project_id: str = "P1", workspace: str | None = None) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, ?, ?, ?)",
        (project_id, project_id, STAMP, STAMP, workspace or f"d:/ws/{project_id}"),
    )
    conn.commit()


def _keys() -> list[Any]:
    return [
        _key(key="svc.int", type="int", default=5),
        _key(key="svc.enum", type="enum", default="a", enum=("a", "b")),
        _key(key="svc.obj", type="object", default={}),
        _key(key="svc.secret", type="secret", secret=True, default=None),
    ]


# -- response helpers --------------------------------------------------------


def _payload(response: Any) -> Any:
    body = response.json()
    if isinstance(body, dict) and isinstance(body.get("detail"), dict):
        return body["detail"]
    return body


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


def _code(response: Any) -> str | None:
    body = _payload(response)
    if isinstance(body, dict):
        return body.get("code") or body.get("error_code")
    return None


def _put(client: TestClient, key: str, value: Any, if_revision: Any = 0) -> Any:
    body: dict[str, Any] = {"scope": "project", "scope_id": "P1", "value": value}
    if if_revision is not None:
        body["if_revision"] = if_revision
    return client.put(f"/settings/{key}", json=body)


def _rows(conn: Any) -> tuple[int, int]:
    return (
        conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0],
        conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0],
    )


def _schema_objects(conn: Any) -> dict[str, str]:
    return {
        row[0]: row[1]
        for row in conn.execute("SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL")
    }


# -- F-054-AC-1 --------------------------------------------------------------


def test_schema_returns_every_registered_key_once_with_a_closed_type_set():
    conn = _conn()
    try:
        _seed_project(conn)
        app = _app(conn, _keys())
        with TestClient(app) as client:
            response = client.get("/settings/schema")
            assert response.status_code == 200, response.text
            items = _items(response)
            by_key = {entry["key"]: entry for entry in items}
            assert len(items) == len(by_key) == 4, items
            assert set(by_key) == {"svc.int", "svc.enum", "svc.obj", "svc.secret"}

            # F-054-AC-1 pins the literal set: reading it back from the product
            # stayed green under a narrowed or reordered declaration (evidence
            # audit ORACLE_NOT_DISCRIMINATING). The shipped tuple is this literal.
            declared = tuple(_registry().SETTING_TYPES)
            assert declared == (
                "string",
                "int",
                "number",
                "bool",
                "enum",
                "object",
                "list",
                "secret",
            ), declared
            closed_types = set(declared)
            for entry in items:
                assert entry["type"] in closed_types, entry
                assert entry.get("allowed_scopes"), entry
                assert "default" in entry, entry
                assert isinstance(entry.get("secret", False), bool), entry
                assert isinstance(entry.get("restart", False), bool), entry
                if entry["type"] != "enum":
                    assert not entry.get("enum"), entry
            assert by_key["svc.enum"]["enum"] == ["a", "b"]
            assert by_key["svc.secret"]["secret"] is True
            # A schema read is not a write.
            assert _rows(conn) == (0, 0)
    finally:
        conn.close()


# -- TM-3: a secret default is a ref, or the catalog never builds -------------


def test_a_secret_default_must_be_a_ref_and_a_legal_one_leaves_masked():
    """TM-3/§6: a literal secret default fails at boot; a ref default is masked."""
    api = _registry()
    literal = _key(key="svc.bad", type="secret", secret=True, default="sk-live-abc")

    with pytest.raises(api.SecretDefaultNotAllowed) as raised:
        _catalog([literal])
    assert "svc.bad" in str(raised.value)

    conn = _conn()
    try:
        with pytest.raises(api.SecretDefaultNotAllowed):
            _create_app(conn, [literal])
    finally:
        conn.close()

    legal = _key(
        key="svc.secret",
        type="secret",
        secret=True,
        default={"$secret": "env://QA_STUDIO_MODEL"},
    )
    entry = {item["key"]: item for item in _catalog([legal]).schema()}["svc.secret"]
    assert entry["default"] == {"$secret": "env://***", "is_set": True}, entry
    assert "QA_STUDIO_MODEL" not in str(entry), entry


# -- F-054-AC-2 --------------------------------------------------------------


def test_a_duplicate_key_fails_fast_naming_the_key_and_no_app_serves():
    conn = _conn()
    try:
        api = _registry()
        first = _key(key="dup.key", type="int", default=1)
        last = _key(key="dup.key", type="string", default="x")

        with pytest.raises(api.RegistryError) as raised:
            _catalog([first, last])
        assert "dup.key" in str(raised.value)

        # Not a silent last-wins overwrite: an app built from the same list never
        # reaches /healthz, so no route can serve the ambiguous catalog.
        with pytest.raises(api.RegistryError):
            _create_app(conn, [first, last])
    finally:
        conn.close()


# -- F-054-AC-3 --------------------------------------------------------------


@pytest.mark.parametrize(
    "field, needles",
    [
        ({"key": "bad.no_type", "type": ""}, ("type",)),
        ({"key": "bad.no_scopes", "type": "string", "allowed_scopes": ()}, ("scope",)),
        ({"key": "bad.open_type", "type": "decimal"}, ("type",)),
    ],
)
def test_a_key_without_type_missing_scopes_or_an_open_type_is_refused(
    field: dict[str, Any], needles: tuple[str, ...]
) -> None:
    api = _registry()
    with pytest.raises(api.RegistryError) as raised:
        _catalog([_key(**field)])
    message = str(raised.value).lower()
    assert field["key"] in message, message
    for needle in needles:
        assert needle in message, message

    conn = _conn()
    try:
        with pytest.raises(api.RegistryError):
            _create_app(conn, [_key(**field)])
    finally:
        conn.close()


# -- F-054-AC-4 --------------------------------------------------------------


def test_an_unregistered_key_is_422_unknown_key_and_writes_nothing():
    conn = _conn()
    try:
        _seed_project(conn)
        app = _app(conn, _keys())
        with TestClient(app) as client:
            # F-054-AC-4 / design §3: the refusal happens before a transaction
            # exists, so no statement runs first (fix at 5a4b4fe85). The trace is
            # the oracle: an empty list here, a live `BEGIN` in the control below.
            statements: list[str] = []
            connection = cast(Any, client).app.state.connection
            connection.set_trace_callback(statements.append)
            try:
                changed = _put(client, "svc.no_such_key", 1)
                assert changed.status_code == 422, changed.text
                assert _code(changed) == "unknown_key", changed.text
                assert "svc.no_such_key" in changed.text
                assert statements == [], f"a statement ran before the 422: {statements}"

                removed = client.delete(
                    "/settings/no_such_key",
                    params={"scope": "project", "scope_id": "P1"},
                    headers={"If-Match": '"0"'},
                )
                assert removed.status_code == 422, removed.text
                assert _code(removed) == "unknown_key", removed.text
                assert statements == [], f"a statement ran before the 422: {statements}"
            finally:
                connection.set_trace_callback(None)

            dry = client.post(
                "/settings/validate",
                json={
                    "key": "svc.no_such_key",
                    "scope": "project",
                    "scope_id": "P1",
                    "value": 1,
                },
            )
            assert dry.status_code == 422, dry.text
            assert _code(dry) == "unknown_key", dry.text
            assert _rows(conn) == (0, 0)

            # Control: the same trace on an accepted write must see a transaction,
            # otherwise "no statements" would be a dead probe.
            connection.set_trace_callback(statements.append)
            try:
                accepted = _put(client, "svc.int", 1)
                assert accepted.status_code == 200, accepted.text
                assert statements, "the trace saw nothing: the probe is dead"
                assert statements[0].lstrip().upper().startswith("BEGIN"), statements
            finally:
                connection.set_trace_callback(None)
            assert _rows(conn) == (1, 1)
    finally:
        conn.close()


# -- F-054-AC-5 --------------------------------------------------------------


def test_the_type_gate_refuses_422_and_stores_one_canonical_value():
    conn = _conn()
    try:
        _seed_project(conn)
        app = _app(conn, _keys())
        with TestClient(app) as client:
            not_an_int = _put(client, "svc.int", "abc")
            assert not_an_int.status_code == 422, not_an_int.text
            body = _payload(not_an_int)
            assert body.get("key") == "svc.int", body
            assert body.get("expected") in {"int", "integer"}, body
            assert body.get("field"), body

            bool_is_not_int = _put(client, "svc.int", True)
            assert bool_is_not_int.status_code == 422, bool_is_not_int.text

            outside_enum = _put(client, "svc.enum", "c")
            assert outside_enum.status_code == 422, outside_enum.text
            assert _payload(outside_enum).get("allowed") == ["a", "b"], outside_enum.text
            assert _rows(conn) == (0, 0)

            accepted = _put(client, "svc.int", 7)
            assert accepted.status_code == 200, accepted.text
            listing = client.get("/settings", params={"scope": "project", "scope_id": "P1"})
            assert _item(listing, "svc.int")["value"] == 7
            stored = conn.execute(
                "SELECT value_json FROM app_settings WHERE key = 'svc.int'"
            ).fetchone()[0]
            assert json.loads(stored) == 7
            # Canonical JSON: sort_keys + compact separators (design §3).
            assert stored == json.dumps(7, sort_keys=True, separators=(",", ":"))

            # Canonical form: the same object written in another key order leaves
            # identical bytes, so an ETag never moves for an equal value.
            first = _put(client, "svc.obj", {"b": 1, "a": 2})
            assert first.status_code == 200, first.text
            first_bytes = conn.execute(
                "SELECT value_json FROM app_settings WHERE key = 'svc.obj'"
            ).fetchone()[0]
            second = _put(client, "svc.obj", {"a": 2, "b": 1}, if_revision=1)
            assert second.status_code == 200, second.text
            second_bytes = conn.execute(
                "SELECT value_json FROM app_settings WHERE key = 'svc.obj'"
            ).fetchone()[0]
            assert first_bytes == second_bytes == '{"a":2,"b":1}'
    finally:
        conn.close()


# -- F-054-AC-6 --------------------------------------------------------------


def test_the_default_is_a_registry_property_and_reading_creates_no_row():
    conn = _conn()
    try:
        _seed_project(conn)
        app = _app(conn, _keys())
        with TestClient(app) as client:
            response = client.get("/settings", params={"scope": "project", "scope_id": "P1"})
            assert response.status_code == 200, response.text
            entry = _item(response, "svc.int")
            assert entry["value"] == 5
            assert entry["source"] == "default"
            assert entry.get("revision") is None
            assert _rows(conn) == (0, 0)
    finally:
        conn.close()


# -- F-054-AC-7 --------------------------------------------------------------


def _migrate_to(conn: Any, target: int) -> int:
    """Walk the product ladder up to ``target`` with ``migrate()``'s transaction."""
    migrations = _module("app.storage.migrations")
    version = migrations.current_version(conn)
    while version < target:
        step = migrations._LADDER[version + 1]
        conn.execute("BEGIN IMMEDIATE")
        try:
            step(conn)
            conn.execute(f"PRAGMA user_version = {version + 1}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        version += 1
    return version


def _refused(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql, params)
    conn.rollback()


INSERT_V6 = (
    "INSERT INTO app_settings (key, scope, scope_id, value_json, revision, updated_at,"
    " updated_by) VALUES ('probe', ?, ?, ?, ?, 't', 'local:operator')"
)


def test_schema_v6_is_one_additive_step_with_the_documented_table_shape():
    migrations = _module("app.storage.migrations")
    head = migrations.SCHEMA_VERSION
    conn = _conn()
    try:
        # Pinned, not derived: the step under test is v6, so "previous" is the last
        # version before _LADDER[6] creates app_settings (SCHEMA_VERSION is now 7).
        previous = 5
        assert _migrate_to(conn, previous) == previous
        _seed_project(conn, "P-legacy", "d:/ws/legacy")
        before = _schema_objects(conn)
        assert "app_settings" not in before, "the pre-step database must not have the table"

        # F-054-AC-7: the v6 step is one BEGIN IMMEDIATE ... COMMIT opened by the
        # product. `_migrate_to` opens its own transaction, so only tracing
        # migrate() can tell a transaction-less step from a correct one
        # (evidence audit ORACLE_NOT_DISCRIMINATING).
        statements: list[str] = []
        conn.set_trace_callback(statements.append)
        try:
            assert migrations.migrate(conn) == head
        finally:
            conn.set_trace_callback(None)
        begins = [
            index
            for index, sql in enumerate(statements)
            if sql.strip().upper().startswith("BEGIN IMMEDIATE")
        ]
        creates = [
            index
            for index, sql in enumerate(statements)
            if "CREATE TABLE" in sql.upper() and "APP_SETTINGS" in sql.upper()
        ]
        assert len(begins) == head - previous, statements
        assert creates and begins[0] < creates[0], (
            "the v6 CREATE TABLE must run inside the step's BEGIN IMMEDIATE",
            statements,
        )
        after = _schema_objects(conn)

        # 1. Every object that existed before keeps its exact DDL text.
        for name, sql in before.items():
            assert after.get(name) == sql, f"v{head} rewrote {name}"
        assert "app_settings" in after
        assert "app_settings_audit" in after

        # 2. Exactly the seven documented columns, PK (key, scope, scope_id).
        info = {row[1]: row for row in conn.execute("PRAGMA table_info(app_settings)")}
        assert set(info) == COLUMNS_V6, sorted(info)
        pk = {name: row[5] for name, row in info.items() if row[5]}
        assert pk == {"key": 1, "scope": 2, "scope_id": 3}

        # 3. The three CHECKs, proved by refusal rather than by reading DDL text.
        _refused(conn, INSERT_V6, ("tenant", "x", '1', 1))
        _refused(conn, INSERT_V6, ("global", "P-legacy", '1', 1))
        _refused(conn, INSERT_V6, ("project", "", '1', 1))
        _refused(conn, INSERT_V6, ("global", "", '1', 0))
        # Control: a conforming row is accepted, so the CHECKs are not over-broad.
        conn.execute(INSERT_V6, ("global", "", '1', 1))
        conn.commit()
        conn.execute("DELETE FROM app_settings WHERE key = 'probe'")
        conn.commit()

        # 4. Audit sink: its table, its key/at index and the two append-only triggers.
        audit = {row[1] for row in conn.execute("PRAGMA table_info(app_settings_audit)")}
        assert {"key", "scope", "scope_id", "revision", "old_value_json",
                "new_value_json", "actor", "at"} <= audit, sorted(audit)
        assert conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = 'app_settings_audit_key_at'"
        ).fetchone(), "audit key/at index is missing"
        triggers = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'trigger'"
            " AND tbl_name = 'app_settings_audit'"
        ).fetchall()
        assert len(triggers) == 2, triggers

        # 5. Re-running the ladder is a no-op: same version, same schema bytes.
        assert migrations.migrate(conn) == head
        assert _schema_objects(conn) == after
    finally:
        conn.close()


def test_a_database_newer_than_this_build_is_refused_before_any_ddl():
    migrations = _module("app.storage.migrations")
    conn = _conn()
    try:
        future = migrations.SCHEMA_VERSION + 1
        conn.execute(f"PRAGMA user_version = {future}")
        conn.commit()
        before = _schema_objects(conn)

        with pytest.raises(RuntimeError) as raised:
            migrations.migrate(conn)
        message = str(raised.value)
        assert f"v{future}" in message
        assert f"newer than this build (v{migrations.SCHEMA_VERSION})" in message
        assert migrations.current_version(conn) == future
        assert _schema_objects(conn) == before
    finally:
        conn.close()
