"""F-055 acceptance oracle — scope ladder (global < workspace < project).

Wave-1 red oracle for M-015/F-055 (F-055-AC-1..7). Every check reads through the
real ASGI app (``TestClient``), so the ladder the desktop shell sees is the one
under test. The contract is ``design/00-design-plan.md`` §3 (``resolve.py`` +
routes) and §6:

* ``app.settings.registry`` — ``SettingKey`` / ``RegistryCatalog``;
* ``create_app(..., settings_keys=...)`` and the ``/settings*`` routes;
* workspace ``scope_id`` is the **normalized** ``projects.workspace_path``
  (``normalize_workspace_id``: lower-case, one separator, no trailing slash), so
  this file seeds already-normalized paths such as ``d:/ws/shared``.
"""
from __future__ import annotations

import importlib
import sqlite3
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient

from app.storage import initialize_schema, open_connection

STAMP = "2026-12-10T00:00:00Z"
SHARED_WS = "d:/ws/shared"


# -- seams -------------------------------------------------------------------


def _module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam {name} ({exc})", pytrace=False)


def _key(**field: Any) -> Any:
    return _module("app.settings.registry").SettingKey(**field)


def _app(conn: Any, keys: list[Any]) -> Any:
    from app.api.server import create_app

    try:
        return create_app(connection=conn, settings_keys=keys)
    except TypeError as exc:
        pytest.fail(
            "missing implementation seam create_app(settings_keys=...): " f"{exc}",
            pytrace=False,
        )


# -- fixtures ----------------------------------------------------------------


def _conn() -> Any:
    conn = open_connection(":memory:")
    initialize_schema(conn)
    return conn


def _seed_project(conn: Any, project_id: str, workspace: str) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at, workspace_path)"
        " VALUES (?, ?, ?, ?, ?)",
        (project_id, project_id, STAMP, STAMP, workspace),
    )
    conn.commit()


def _keys() -> list[Any]:
    return [
        _key(key="svc.grad", type="string", default="g-default"),
        _key(key="svc.only_p2", type="string", default=None),
        _key(key="svc.nullable", type="string", default=None),
        _key(key="svc.global_only", type="string", default="x", allowed_scopes=("global",)),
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


def _source(item: dict[str, Any]) -> tuple[Any, Any]:
    source = item.get("source")
    if isinstance(source, dict):
        return (source.get("scope"), source.get("scope_id"))
    return (source, None)


def _put(
    client: TestClient,
    key: str,
    value: Any,
    scope: str,
    scope_id: str,
    if_revision: Any = 0,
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
    client: TestClient, key: str, value: Any, scope: str, scope_id: str, target: int
) -> int:
    """Write ``value`` until the row reaches ``target`` revisions (AC-F056-1 ETag).

    Seeded from the stored revision: a second write to a row already at revision 1
    must send ``if_revision=1``; starting the pump at 0 gets the product's 409.
    """
    revision = _stored_revision(client, key, scope, scope_id)
    while revision < target:
        response = _put(client, key, value, scope, scope_id, if_revision=revision)
        assert response.status_code == 200, response.text
        revision = response.json().get("revision", revision + 1)
    return revision


def _resolve(client: TestClient, scope: str, scope_id: str) -> Any:
    return client.get("/settings", params={"scope": scope, "scope_id": scope_id})


def _explain(client: TestClient, key: str, scope: str, scope_id: str) -> dict[str, Any]:
    response = client.get(
        f"/settings/explain/{key}", params={"scope": scope, "scope_id": scope_id}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body, dict), body
    assert len(_layers(body)) == 3, body
    return body


def _layers(body: dict[str, Any]) -> list[dict[str, Any]]:
    for name in ("items", "layers", "entries"):
        layers = body.get(name)
        if isinstance(layers, list):
            return layers
    pytest.fail(f"no explain entries in {body!r}", pytrace=False)


def _audit_count(conn: Any) -> int:
    return conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]


# -- F-055-AC-1 --------------------------------------------------------------


def test_the_ladder_prefers_project_over_workspace_over_global():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            _write(client, "svc.grad", "g", "global", "", 3)
            _write(client, "svc.grad", "w", "workspace", SHARED_WS, 2)
            _write(client, "svc.grad", "p", "project", "P1", 1)

            top = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert top["value"] == "p"
            assert _source(top) == ("project", "P1")
            assert top["revision"] == 1

            removed = client.delete(
                "/settings/svc.grad",
                params={"scope": "project", "scope_id": "P1"},
                headers={"If-Match": '"1"'},
            )
            assert removed.status_code == 204, removed.text
            middle = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert middle["value"] == "w"
            assert _source(middle) == ("workspace", SHARED_WS)
            assert middle["revision"] == 2

            removed = client.delete(
                "/settings/svc.grad",
                params={"scope": "workspace", "scope_id": SHARED_WS},
                headers={"If-Match": '"2"'},
            )
            assert removed.status_code == 204, removed.text
            bottom = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert bottom["value"] == "g"
            assert _source(bottom)[0] == "global"
            assert bottom["revision"] == 3
    finally:
        conn.close()


def test_the_ladder_result_does_not_depend_on_write_order():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            # Same three rows, opposite creation order: the project row is oldest.
            _write(client, "svc.grad", "p", "project", "P1", 1)
            _write(client, "svc.grad", "w", "workspace", SHARED_WS, 1)
            _write(client, "svc.grad", "g", "global", "", 1)

            top = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert top["value"] == "p"
            assert _source(top) == ("project", "P1")
            # The narrower read reports its own layer, not the global row.
            workspace = _item(_resolve(client, "workspace", SHARED_WS), "svc.grad")
            assert workspace["value"] == "w"
            assert _source(workspace) == ("workspace", SHARED_WS)
    finally:
        conn.close()


# -- F-055-AC-2 --------------------------------------------------------------


def test_explain_lists_three_layers_in_order_with_exactly_one_effective():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            _write(client, "svc.grad", "g", "global", "", 1)
            _write(client, "svc.grad", "w", "workspace", SHARED_WS, 1)
            _write(client, "svc.grad", "p", "project", "P1", 1)

            body = _explain(client, "svc.grad", "project", "P1")
            layers = _layers(body)
            assert [layer["scope"] for layer in layers] == [
                "global",
                "workspace",
                "project",
            ]
            for layer in layers:
                for field in ("scope", "scope_id", "present", "value", "set_at"):
                    assert field in layer, layer
                assert layer["present"] is True, layer
                assert layer["set_at"], layer

            effective = [layer for layer in layers if layer.get("effective")]
            assert len(effective) == 1, layers
            assert effective[0]["scope"] == "project"
            assert effective[0]["value"] == "p"
            resolved = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert effective[0]["value"] == resolved["value"]

            # An absent layer is still listed, with present=false and value=null.
            client.delete(
                "/settings/svc.grad",
                params={"scope": "workspace", "scope_id": SHARED_WS},
                headers={"If-Match": '"1"'},
            )
            layers = _layers(_explain(client, "svc.grad", "project", "P1"))
            workspace_layer = next(layer for layer in layers if layer["scope"] == "workspace")
            assert workspace_layer["present"] is False
            assert workspace_layer["value"] is None
    finally:
        conn.close()


# -- F-055-AC-3 --------------------------------------------------------------


def test_removing_an_override_returns_the_inherited_value_and_one_audit_row():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            _write(client, "svc.grad", "g", "global", "", 1)
            _write(client, "svc.grad", "w", "workspace", SHARED_WS, 1)
            _write(client, "svc.grad", "p", "project", "P1", 1)

            for scope, scope_id, expected, expected_source in (
                ("project", "P1", "w", ("workspace", SHARED_WS)),
                ("workspace", SHARED_WS, "g", ("global", None)),
                ("global", "", "g-default", ("default", None)),
            ):
                before = _audit_count(conn)
                removed = client.delete(
                    "/settings/svc.grad",
                    params={"scope": scope, "scope_id": scope_id},
                    headers={"If-Match": '"1"'},
                )
                assert removed.status_code == 204, removed.text
                assert _audit_count(conn) == before + 1, f"{scope} delete audit rows"
                entry = _item(_resolve(client, "project", "P1"), "svc.grad")
                assert entry["value"] == expected, scope
                source = _source(entry)
                assert source[0] == expected_source[0], (scope, source)
                if expected_source[1] is not None:
                    assert source[1] == expected_source[1], (scope, source)
    finally:
        conn.close()


# -- F-055-AC-4 --------------------------------------------------------------


def test_two_projects_sharing_a_workspace_never_read_each_others_values():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        _seed_project(conn, "P2", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            _write(client, "svc.grad", "p1", "project", "P1", 1)
            _write(client, "svc.grad", "p2", "project", "P2", 1)
            _write(client, "svc.only_p2", "p2-only", "project", "P2", 1)

            p1 = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert p1["value"] == "p1"
            assert p1["revision"] == 1
            assert _source(p1) == ("project", "P1")
            assert conn.execute(
                "SELECT COUNT(*) FROM app_settings WHERE scope = 'project' AND scope_id = 'P2'"
            ).fetchone()[0] == 2

            layers = _layers(_explain(client, "svc.grad", "project", "P1"))
            assert not [
                layer
                for layer in layers
                if layer.get("scope") == "project" and layer.get("scope_id") == "P2"
            ], layers

            # A value that exists only at P2 never surfaces at P1.
            only = _item(_resolve(client, "project", "P1"), "svc.only_p2")
            assert only["value"] is None
            assert _source(only)[0] in {"default", "none"}

            # A P2 write leaves P1's value and revision untouched.
            revision_before = _item(_resolve(client, "project", "P1"), "svc.grad")["revision"]
            _write(client, "svc.grad", "p2-b", "project", "P2", 2)
            after = _item(_resolve(client, "project", "P1"), "svc.grad")
            assert after["value"] == "p1"
            assert after["revision"] == revision_before
    finally:
        conn.close()


# -- F-055-AC-5 --------------------------------------------------------------


def test_scope_identity_is_validated_before_any_write():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            cases = [
                (("tenant", ""), {"unknown_scope"}),
                (("global", "not-empty"), {"invalid_scope_id"}),
                (("project", ""), {"invalid_scope_id"}),
                (("project", "P-missing"), {"unknown_scope_id"}),
                (("workspace", "d:/ws/not-a-project-path"), {"unknown_scope_id"}),
                # A path that normalizes to "" must be a 422, not the v6 CHECK as a
                # 500 (fix at 5a4b4fe85); no earlier case used such a scope_id.
                (("workspace", "/"), {"invalid_scope_id"}),
            ]
            for (scope, scope_id), allowed_codes in cases:
                response = _put(client, "svc.grad", "v", scope, scope_id)
                assert response.status_code == 422, (scope, scope_id, response.text)
                code = _code(response)
                assert code in allowed_codes, (scope, scope_id, code, response.text)
            assert conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0] == 0
            assert _audit_count(conn) == 0

            # The table refuses the same violations even by hand (F-054-AC-7 CHECKs).
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO app_settings (key, scope, scope_id, value_json, revision,"
                    " updated_at, updated_by)"
                    " VALUES ('x', 'global', 'P1', '1', 1, 't', 'local:operator')"
                )
            conn.rollback()
    finally:
        conn.close()


# -- F-055-AC-6 --------------------------------------------------------------


def test_a_key_allowed_scopes_restricts_where_it_may_be_written():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            refused = _put(client, "svc.global_only", "v", "project", "P1")
            assert refused.status_code == 422, refused.text
            assert _code(refused) == "scope_not_allowed", refused.text
            assert "svc.global_only" in refused.text and "project" in refused.text
            assert conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0] == 0
            assert _audit_count(conn) == 0

            accepted = _put(client, "svc.global_only", "v", "global", "")
            assert accepted.status_code == 200, accepted.text
            entry = _item(_resolve(client, "project", "P1"), "svc.global_only")
            assert entry["value"] == "v"
            assert _source(entry)[0] == "global"
    finally:
        conn.close()


# -- F-055-AC-7 --------------------------------------------------------------


def test_an_unset_key_with_a_null_default_resolves_null_and_source_none():
    conn = _conn()
    try:
        _seed_project(conn, "P1", SHARED_WS)
        with TestClient(_app(conn, _keys())) as client:
            entry = _item(_resolve(client, "project", "P1"), "svc.nullable")
            assert entry["value"] is None
            assert entry["source"] == "none"
            assert entry.get("revision") is None

            body = _explain(client, "svc.nullable", "project", "P1")
            layers = _layers(body)
            assert all(layer["present"] is False for layer in layers), layers
            assert all(layer["value"] is None for layer in layers), layers
            assert not [layer for layer in layers if layer.get("effective")], layers
            assert conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0] == 0
    finally:
        conn.close()
