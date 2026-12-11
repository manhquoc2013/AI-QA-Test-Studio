"""M-015 / F-054 regression: v6 must reach a database built by the ladder alone.

``_APP_SETTINGS_V6`` ends with ``CREATE TRIGGER projects_clear_app_settings
AFTER DELETE ON projects``. SQLite resolves the trigger's table at creation
time, so on a ladder walked WITHOUT ``initialize_schema`` (v0, v1 or v2 ->
v6 — the ladder-only path ``_v4_campaigns`` already tolerates) v6 raised
``sqlite3.OperationalError: no such table: main.projects``.

The contract pinned here: every ladder path ends at v6 with ``projects`` and
``projects_clear_app_settings`` present, and deleting a project still clears
that project's scoped ``app_settings`` while the workspace/global layers and
other projects' rows survive. ``SCHEMA_VERSION`` stays 6 either way.
"""
from __future__ import annotations

import sqlite3

import pytest

from app.storage import initialize_schema, migrations, open_connection

PROJECTS_INSERT = (
    "INSERT INTO projects (id, name, created_at, updated_at)"
    " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
)
SETTINGS_INSERT = (
    "INSERT INTO app_settings (key, scope, scope_id, value_json, revision,"
    " updated_at, updated_by) VALUES ('svc.probe', ?, ?, '\"1\"', 1,"
    " '2026-01-01T00:00:00Z', 'local:operator')"
)


def _open(tmp_path, name: str) -> sqlite3.Connection:
    """A bare connection: §4.1 PRAGMAs only, no ``initialize_schema``."""
    return open_connection(tmp_path / name)


def _walk_to(conn: sqlite3.Connection, target: int) -> int:
    """Build the state at ``target`` with the product's own steps/transactions."""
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


def _exists(conn: sqlite3.Connection, kind: str, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = ? AND name = ?", (kind, name)
    ).fetchone()
    return row is not None


@pytest.mark.parametrize("start", [0, 1, 2])
def test_ladder_from_v0_v1_v2_reaches_v6_with_projects_and_the_trigger(tmp_path, start):
    """The old bytes raised ``no such table: main.projects`` on all three paths."""
    assert migrations.SCHEMA_VERSION == 6, "this case pins the v6 head; no new version"

    conn = _open(tmp_path, f"from-v{start}.sqlite3")
    try:
        assert _walk_to(conn, start) == start
        # A ladder-only database: the §4.1 base has never been initialized, so
        # v6 is the step that has to bring ``projects`` into existence.
        assert not _exists(conn, "table", "projects")

        assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
        assert migrations.current_version(conn) == 6
        assert _exists(conn, "table", "projects")
        assert _exists(conn, "trigger", "projects_clear_app_settings")

        # Re-running the ladder is a no-op: one trigger, not a duplicate.
        assert migrations.migrate(conn) == 6
        triggers = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master"
            " WHERE type = 'trigger' AND name = 'projects_clear_app_settings'"
        ).fetchone()[0]
        assert triggers == 1
    finally:
        conn.close()


def test_deleting_a_project_clears_only_its_scoped_settings(tmp_path):
    """TM-4 survives the ordering fix: the trigger really fires on a ladder DB."""
    conn = _open(tmp_path, "delete.sqlite3")
    try:
        assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
        assert _exists(conn, "trigger", "projects_clear_app_settings"), (
            "the trigger must come from the ladder, not from initialize_schema"
        )
        # A "fully migrated" database also carries the §4.1 base the ladder does
        # not own (campaign_cases references test_cases, so a DELETE needs it).
        # ``projects`` already exists here, so this only proves convergence.
        initialize_schema(conn)
        assert _exists(conn, "trigger", "projects_clear_app_settings")
        conn.execute(PROJECTS_INSERT, ("P1", "one"))
        conn.execute(PROJECTS_INSERT, ("P2", "two"))
        for scope, scope_id in (
            ("project", "P1"),
            ("project", "P2"),
            ("workspace", "d:/ws"),
            ("global", ""),
        ):
            conn.execute(SETTINGS_INSERT, (scope, scope_id))
        conn.commit()

        conn.execute("DELETE FROM projects WHERE id = 'P1'")
        conn.commit()

        left = {(row[0], row[1]) for row in conn.execute("SELECT scope, scope_id FROM app_settings")}
        assert ("project", "P1") not in left, "the deleted project's layer must be cleared"
        assert ("project", "P2") in left, "another project's layer must survive"
        assert ("workspace", "d:/ws") in left, "the shared workspace layer must survive"
        assert ("global", "") in left, "the global layer must survive"
    finally:
        conn.close()


def test_an_existing_projects_table_is_left_byte_identical(tmp_path):
    """The §4.1 shape stays single-sourced in ``storage.db``; v6 only creates it."""
    from app.storage import db

    conn = _open(tmp_path, "shape.sqlite3")
    try:
        for statement in db._DDL_STATEMENTS:
            if "TABLE IF NOT EXISTS projects " in statement:
                conn.execute(statement)
                break
        conn.commit()
        before = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'projects'"
        ).fetchone()[0]

        assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
        after = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'projects'"
        ).fetchone()[0]
        assert after == before
        assert _exists(conn, "trigger", "projects_clear_app_settings")
    finally:
        conn.close()
