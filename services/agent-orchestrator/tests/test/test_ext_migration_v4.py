"""M-014 / F-051 acceptance oracle: the v4 ladder step (C4, ADR-011).

The build's version is read from ``migrations.SCHEMA_VERSION`` — never a literal —
so this file keeps its meaning when a later module adds v5. The step must be ONE
``BEGIN IMMEDIATE`` (DDL + version bump commit together), idempotent, refuse a
newer database, and create the append-only triggers that make UPDATE/DELETE fail.

AC: AC-F051-3, AC-F051-5. Security: T-11.
"""
from __future__ import annotations

import importlib
import sqlite3

import pytest

from app.storage import initialize_schema, migrations, open_connection


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _open(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    return conn


def _build_to(conn, target):
    """Build a database at ``target`` using the product's own ladder steps."""
    for version in range(1, target + 1):
        step = migrations._LADDER[version]
        conn.execute("BEGIN IMMEDIATE")
        try:
            step(conn)
            conn.execute(f"PRAGMA user_version = {version}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()


def _tables(conn):
    return {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }


def _triggers(conn):
    return [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'trigger' AND tbl_name = 'plugin_audit'"
        ).fetchall()
    ]


def test_ladder_step_transactional_idempotent_newer_refused(tmp_path):
    """AC-F051-5: one transaction, repeatable, and a newer DB is refused."""
    # Pinned, not derived: the step under test is v4, so "previous" is the last
    # version before _LADDER[5] creates plugin_audit. SCHEMA_VERSION - 1 is now v5.
    previous = 4
    assert previous >= 1, "the build must ship at least one ladder step"
    conn = _open(tmp_path)
    try:
        _build_to(conn, previous)
        assert migrations.current_version(conn) == previous
        assert "plugin_audit" not in _tables(conn)

        assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
        assert "plugin_audit" in _tables(conn)
        assert len(_triggers(conn)) == 2  # append-only: UPDATE + DELETE
        assert migrations._LADDER.get(migrations.SCHEMA_VERSION) is not None

        # idempotent: a second run is a no-op (same version, same trigger set)
        assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
        assert len(_triggers(conn)) == 2

        # an older build refuses to open a newer database
        conn.execute(f"PRAGMA user_version = {migrations.SCHEMA_VERSION + 1}")
        conn.commit()
        with pytest.raises(RuntimeError):
            migrations.migrate(conn)
    finally:
        conn.close()

def test_audit_table_rejects_update_and_delete(tmp_path):
    """AC-F051-3: append-only triggers; the stored row never changes."""
    conn = _open(tmp_path)
    try:
        migrations.migrate(conn)
        conn.execute(
            "INSERT INTO plugin_audit (plugin_id, event, target, decision, level, kind, plugin_version)"
            " VALUES ('R-1', 'loaded', 'rules/r1.json', 'allow', 'project', 'rule', '1.0.0')"
        )
        conn.commit()
        before = conn.execute("SELECT * FROM plugin_audit").fetchall()
        assert len(before) == 1

        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("UPDATE plugin_audit SET decision = 'tampered'")
        conn.rollback()
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute("DELETE FROM plugin_audit")
        conn.rollback()

        after = conn.execute("SELECT * FROM plugin_audit").fetchall()
        assert after == before  # byte-identical row
        conn.execute(
            "INSERT INTO plugin_audit (plugin_id, event, target, decision, level, kind, plugin_version)"
            " VALUES ('R-2', 'deny', 'src/x.py', 'deny', 'project', 'rule', '1.0.0')"
        )
        conn.commit()
        assert conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0] == 2
    finally:
        conn.close()


def test_v4_step_has_no_if_not_exists_and_rolls_back(tmp_path):
    """BR-F051-5: a pre-existing wrong-shaped table fails the step atomically."""
    # Pinned for the same reason as above: v5 already ships plugin_audit.
    previous = 4
    conn = _open(tmp_path)
    try:
        _build_to(conn, previous)
        conn.execute("CREATE TABLE plugin_audit (plugin_id TEXT)")
        conn.commit()
        with pytest.raises(Exception):
            migrations.migrate(conn)
        assert migrations.current_version(conn) == previous  # rolled back
        assert _triggers(conn) == []  # nothing half-created
    finally:
        conn.close()


def test_insert_via_writer_succeeds_on_v4(tmp_path):
    """AC-F051-3: the supported write path (the plugin_audit writer) still inserts."""
    from app.repository.repo import Repository

    conn = _open(tmp_path)
    try:
        migrations.migrate(conn)
        audit = _ext("audit")
        writer = audit.PluginAuditWriter(Repository(conn).write_tx)
        writer.append(
            "loaded",
            level="project",
            kind="rule",
            plugin_id="R-1",
            target="rules/r1.json",
            decision="allow",
        )
        assert conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0] == 1
    finally:
        conn.close()


def test_project_delete_keeps_audit_rows_and_no_drop_trigger(tmp_path):
    """T-11: audit rows outlive the project row, and product code never drops a trigger."""
    conn = _open(tmp_path)
    try:
        migrations.migrate(conn)
        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES ('P-1', 'demo', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
        )
        conn.execute(
            "INSERT INTO plugin_audit (plugin_id, event, target, decision, level, kind, plugin_version)"
            " VALUES ('R-1', 'loaded', 'rules/r1.json', 'allow', 'project', 'rule', '1.0.0')"
        )
        conn.commit()
        conn.execute("DELETE FROM projects WHERE id = 'P-1'")
        conn.commit()
        assert conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0] == 1
    finally:
        conn.close()

    root = __import__("pathlib").Path(__file__).resolve().parents[2] / "app"
    offenders = [
        path
        for path in root.rglob("*.py")
        if "DROP TRIGGER" in path.read_text(encoding="utf-8", errors="ignore").upper()
    ]
    assert offenders == []
