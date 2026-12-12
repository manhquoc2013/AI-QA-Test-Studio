"""AC-16 wiring oracle — ``ui.theme`` is a declared, shipped settings key.

Owner contract (M-015 registry + M-020/F-072 AC-16, open decision OD-1):

* ``app.settings.registry.UI_SETTING_KEYS`` — exactly one key, ``ui.theme``: a
  non-secret closed set ``system | light | dark`` whose default is ``system``;
* ``create_app(settings_keys=...)`` installs it, so ``PUT /settings/ui.theme`` is a
  typed write carrying ``if_revision`` and a later read returns the stored value
  (a value outside the set is refused by the store, not by the router);
* ``DEFAULT_SETTING_KEYS`` stays ``()`` — a bare ``create_app()`` declares no UI
  key, so every other module's suite keeps booting with an empty catalog;
* ``app.api.server.SHIPPED_SETTING_KEYS``, the composition ``run()`` installs,
  contains the UI tuple (the registration the desktop shell actually reaches).

Every check drives the real ASGI app through ``TestClient`` plus the row it
writes, so the claim has two oracles: the HTTP answer and the database.
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.settings.registry import (
    DEFAULT_SETTING_KEYS,
    SETTING_TYPES,
    UI_SETTING_KEYS,
)
from app.storage import open_connection

THEME_KEY = "ui.theme"
THEME_CHOICES = ("system", "light", "dark")


# -- seams -------------------------------------------------------------------


def _app(keys: Any) -> tuple[Any, Any]:
    """A real app over an in-memory database; returns ``(client, connection)``."""
    from app.api.server import create_app

    connection = open_connection(":memory:")
    app = create_app(connection=connection, settings_keys=keys)
    return TestClient(app), connection


def _schema(client: TestClient) -> list[dict[str, Any]]:
    response = client.get("/settings/schema")
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _item(client: TestClient, key: str = THEME_KEY, scope: str = "global") -> dict[str, Any]:
    response = client.get("/settings", params={"key": key, "scope": scope, "scope_id": ""})
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [entry["key"] for entry in items] == [key], items
    return items[0]


def _put(client: TestClient, value: Any, if_revision: Any = 0) -> Any:
    return client.put(
        f"/settings/{THEME_KEY}",
        json={"scope": "global", "scope_id": "", "value": value, "if_revision": if_revision},
    )


def _detail(response: Any) -> dict[str, Any]:
    body = response.json()
    return body["detail"] if isinstance(body, dict) and isinstance(body.get("detail"), dict) else body


def _rows(connection: Any) -> list[Any]:
    return connection.execute(
        "SELECT key, scope, scope_id, revision FROM app_settings WHERE key = ?", (THEME_KEY,)
    ).fetchall()


# -- F-072-AC-16: the declaration -------------------------------------------


def test_ui_theme_is_one_closed_non_secret_key() -> None:
    """The tuple holds one key: a ``system|light|dark`` enum, not a credential."""
    assert isinstance(UI_SETTING_KEYS, tuple)
    assert [spec.key for spec in UI_SETTING_KEYS] == [THEME_KEY]
    spec = UI_SETTING_KEYS[0]
    assert spec.type in SETTING_TYPES, spec.type
    assert set(spec.enum) == set(THEME_CHOICES), spec.enum
    assert spec.default == "system", spec.default
    assert spec.secret is False, "the theme choice is not a credential"
    assert spec.allowed_scopes, "a declared key needs at least one writable scope"


def test_default_catalogue_is_unchanged() -> None:
    """F-054/F-062-AC-6: the shipped default stays empty; module tuples install it."""
    assert DEFAULT_SETTING_KEYS == ()


# -- F-072-AC-16: create_app installs it ------------------------------------


def test_create_app_registers_ui_theme() -> None:
    """After ``create_app(settings_keys=UI_SETTING_KEYS)`` the key is in the catalog."""
    client, connection = _app(UI_SETTING_KEYS)
    try:
        with client:
            registry = client.app.state.settings_registry
            assert registry.has(THEME_KEY), registry.keys()
            schema = {item["key"]: item for item in _schema(client)}
            assert set(schema) == {THEME_KEY}, sorted(schema)
            item = schema[THEME_KEY]
            assert item["type"] == "enum", item
            assert set(item["enum"]) == set(THEME_CHOICES), item
            assert item["default"] == "system", item
            assert item["secret"] is False, item
    finally:
        connection.close()


def test_shipped_composition_installs_ui_theme() -> None:
    """``run()`` passes ``SHIPPED_SETTING_KEYS``: the UI key must be in that tuple."""
    from app.api.server import SHIPPED_SETTING_KEYS

    keys = [spec.key for spec in SHIPPED_SETTING_KEYS]
    assert keys.count(THEME_KEY) == 1, keys
    for sibling in ("skills.selection", "models.providers", "mcp.policy", "reasoning.override"):
        assert sibling in keys, f"{sibling} dropped from the shipped composition: {keys}"

    client, connection = _app(SHIPPED_SETTING_KEYS)
    try:
        with client:
            assert client.app.state.settings_registry.has(THEME_KEY)
    finally:
        connection.close()


def test_bare_create_app_declares_no_ui_key() -> None:
    """A default app (no ``settings_keys``) stays inert — other suites rely on it."""
    client, connection = _app(None)
    try:
        with client:
            assert client.app.state.settings_registry.keys() == ()
            assert _schema(client) == []
    finally:
        connection.close()


# -- F-072-AC-16: the write path --------------------------------------------


@pytest.mark.parametrize("choice", THEME_CHOICES)
def test_put_each_allowed_value_persists_and_reads_back(choice: str) -> None:
    """AC-16: ``PUT /settings/ui.theme`` with ``if_revision`` then a read returns it."""
    client, connection = _app(UI_SETTING_KEYS)
    try:
        with client:
            response = _put(client, choice)
            assert response.status_code == 200, response.text
            written = response.json()
            assert written["key"] == THEME_KEY, written
            assert written["revision"] == 1, written
            assert response.headers.get("etag", "").strip('"') == str(written["revision"])

            stored = _item(client)
            assert stored["value"] == choice, stored
            assert stored["source"] == {"scope": "global", "scope_id": ""}, stored
            assert stored["revision"] == written["revision"], stored
            assert stored["secret"] is False, stored

            # A second write is refused unless it names the revision it read.
            stale = _put(client, choice, if_revision=0)
            assert stale.status_code == 409, stale.text
            assert _detail(stale)["code"] == "stale_revision", stale.text

            rows = _rows(connection)
            assert len(rows) == 1 and rows[0][3] == 1, rows
    finally:
        connection.close()


def test_default_choice_is_system() -> None:
    """Before any write the resolved value is the declared default, not a row."""
    client, connection = _app(UI_SETTING_KEYS)
    try:
        with client:
            stored = _item(client)
            assert stored["value"] == "system", stored
            assert stored["source"] == "default", stored
            assert stored["revision"] is None, stored
            assert _rows(connection) == []
    finally:
        connection.close()


def test_value_outside_the_set_is_refused_with_no_row() -> None:
    """A value outside ``system|light|dark`` is the store's ``enum_violation``, 422."""
    client, connection = _app(UI_SETTING_KEYS)
    try:
        with client:
            for value in ("neon", "", "Dark", "system "):
                response = _put(client, value)
                assert response.status_code == 422, (value, response.text)
                detail = _detail(response)
                assert detail["code"] == "enum_violation", (value, detail)
                assert detail["key"] == THEME_KEY, (value, detail)
                assert detail["field"] == "value", (value, detail)
                assert set(detail["allowed"]) == set(THEME_CHOICES), (value, detail)

            # Nothing was written and the refusal did not disturb the default.
            assert _rows(connection) == []
            stored = _item(client)
            assert stored["value"] == "system", stored
            assert stored["source"] == "default", stored
    finally:
        connection.close()
