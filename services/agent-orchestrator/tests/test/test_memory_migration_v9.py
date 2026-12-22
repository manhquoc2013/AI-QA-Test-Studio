"""Wave-1 acceptance oracle for M-023/F-081 AC-10 — project memory migration v8→v9.

F-081-AC-10: one v8→v9 ladder step adds ``status`` (default 'active', CHECK
active/superseded/expired), ``superseded_by`` (FK to project_memories), ``expires_at``,
``confidence`` (default 5, CHECK 1..10), ORM-aligned ``source_id``/``use_count``
(default 0)/``last_used_at``, the partial unique index ``ux_pm_active`` on
``(project_id, fingerprint) WHERE status = 'active'``, ``ix_pm_scope`` on
``(project_id, status, kind)`` and rebuilds ``project_memories_fts`` with
``unicode61 remove_diacritics 2``. Existing v7 rows stay intact with the new
defaults, the 9-column v7 INSERT keeps working, the step is idempotent, a
mid-step failure rolls the whole step back to v8, and deleting a project
cascades its memory rows.

Expected RED at wave 1: ``migrations.SCHEMA_VERSION`` is still 8 and the ladder
has no step 9, so every test fails on ``_require_v9`` with a clear message.

Map: docs/modules/M-023-context-memory/qa/acceptance-map.json
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pytest

from app.storage import initialize_schema, migrations, open_connection

V7_COLUMNS = [
    "id",
    "project_id",
    "kind",
    "content",
    "fingerprint",
    "source_kind",
    "provenance_json",
    "created_at",
    "updated_at",
]
V9_ADDED_COLUMNS = {
    "status",
    "superseded_by",
    "expires_at",
    "confidence",
    "source_id",
    "use_count",
    "last_used_at",
}
PROJECT_ID = "proj-f081-mig"
OTHER_PROJECT = "proj-f081-mig-other"
LEGACY_ID = "legacy-v7-memory"
LEGACY_CONTENT = "Quy ước đặt tên test theo mã AC"
LEGACY_FINGERPRINT = "a" * 64


# -- helpers -----------------------------------------------------------------


def _require_v9() -> None:
    assert migrations.SCHEMA_VERSION >= 9, (
        "F-081 AC-10 requires SCHEMA_VERSION >= 9, got "
        f"{migrations.SCHEMA_VERSION}"
    )
    assert 9 in getattr(migrations, "_LADDER", {}), "migration ladder has no step 9"


def _walk_to(conn: sqlite3.Connection, target: int) -> int:
    """Apply ladder steps one by one up to ``target`` (never past it)."""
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


def _new_base(tmp_path: Path, name: str) -> sqlite3.Connection:
    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    return conn


def _seed_project(conn: sqlite3.Connection, project_id: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (project_id, project_id),
    )
    conn.commit()


def _fresh_v9(tmp_path: Path, name: str = "fresh.db") -> sqlite3.Connection:
    _require_v9()
    conn = _new_base(tmp_path, name)
    assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
    _seed_project(conn, PROJECT_ID)
    _seed_project(conn, OTHER_PROJECT)
    return conn


def _v8_fixture(
    tmp_path: Path, name: str = "v8.db", *, with_legacy: bool = True
) -> sqlite3.Connection:
    """A real user_version=8 database: v7 project_memories + FTS unicode61 + row."""
    _require_v9()
    conn = _new_base(tmp_path, name)
    assert _walk_to(conn, 8) == 8
    assert migrations.current_version(conn) == 8
    assert _columns(conn, "project_memories") == V7_COLUMNS
    fts_sql = _norm(_object_sql(conn, "table", "project_memories_fts"))
    assert "unicode61" in fts_sql and "remove_diacritics" not in fts_sql, (
        "v8 fixture precondition: v7 FTS must be plain unicode61"
    )
    _seed_project(conn, PROJECT_ID)
    _seed_project(conn, OTHER_PROJECT)
    if with_legacy:
        conn.execute(
            "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
            " source_kind, provenance_json, created_at, updated_at)"
            " VALUES (?, ?, 'convention', ?, ?, 'manual', '{}',"
            " '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
            (LEGACY_ID, PROJECT_ID, LEGACY_CONTENT, LEGACY_FINGERPRINT),
        )
        conn.execute(
            "INSERT INTO project_memories_fts (memory_id, project_id, content)"
            " VALUES (?, ?, ?)",
            (LEGACY_ID, PROJECT_ID, LEGACY_CONTENT),
        )
        conn.commit()
    return conn


def _columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [str(row[1]) for row in conn.execute(f"PRAGMA table_info({table})")]


def _table_info(conn: sqlite3.Connection, table: str) -> dict[str, dict[str, Any]]:
    return {
        str(row[1]): {
            "type": str(row[2]),
            "notnull": int(row[3]),
            "default": row[4],
            "pk": int(row[5]),
        }
        for row in conn.execute(f"PRAGMA table_info({table})")
    }


def _object_sql(conn: sqlite3.Connection, kind: str, name: str) -> str:
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = ? AND name = ?", (kind, name)
    ).fetchone()
    assert row is not None and row[0] is not None, f"missing {kind} {name}"
    return str(row[0])


def _norm(sql: str) -> str:
    return " ".join(sql.lower().split())


def _schema_objects(conn: sqlite3.Connection) -> dict[str, tuple[str, str]]:
    rows = conn.execute(
        "SELECT type, name, sql FROM sqlite_master"
        " WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ).fetchall()
    return {
        str(row[1]): (
            str(row[0]),
            _norm(str(row[2])) if row[2] is not None else "",
        )
        for row in rows
    }


def _index_columns(conn: sqlite3.Connection, name: str) -> list[str]:
    return [str(row[2]) for row in conn.execute(f"PRAGMA index_info({name})")]


def _schema_signature(conn: sqlite3.Connection) -> dict[str, Any]:
    indexes: dict[str, Any] = {}
    for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index'"
        " AND tbl_name = 'project_memories'"
    ).fetchall():
        name = str(row[0])
        if name.startswith("sqlite_autoindex"):
            continue
        indexes[name] = (
            _index_columns(conn, name),
            _norm(_object_sql(conn, "index", name)),
        )
    fks = sorted(
        (str(row[2]), str(row[3]), str(row[4]), str(row[6]).upper())
        for row in conn.execute("PRAGMA foreign_key_list(project_memories)").fetchall()
    )
    return {
        "info": _table_info(conn, "project_memories"),
        "indexes": indexes,
        "fks": fks,
        "fts": _norm(_object_sql(conn, "table", "project_memories_fts")),
    }


# --------------------------------------------------------------------------- AC-10


def test_f081_ac10_fresh_db_reaches_v9_with_full_shape_constraints_and_indexes(
    tmp_path: Path,
) -> None:
    """F-081-AC-10: fresh DB at v9 has 16 columns, defaults, CHECKs, indexes, FTS option."""
    _require_v9()
    conn = _fresh_v9(tmp_path)
    assert migrations.current_version(conn) == migrations.SCHEMA_VERSION
    assert conn.execute("PRAGMA user_version").fetchone()[0] == migrations.SCHEMA_VERSION

    columns = _columns(conn, "project_memories")
    assert set(columns) == set(V7_COLUMNS) | V9_ADDED_COLUMNS, columns
    assert len(columns) == 16
    info = _table_info(conn, "project_memories")
    assert info["status"]["type"].upper() == "TEXT"
    assert info["status"]["notnull"] == 1
    assert str(info["status"]["default"]).strip("'\"") == "active"
    assert info["confidence"]["notnull"] == 1
    assert str(info["confidence"]["default"]).strip("'\"") == "5"
    assert info["use_count"]["notnull"] == 1
    assert str(info["use_count"]["default"]).strip("'\"") == "0"
    for nullable in ("expires_at", "source_id", "superseded_by", "last_used_at"):
        assert info[nullable]["notnull"] == 0, nullable

    # 9-column v7 INSERT still runs and takes the v9 defaults
    conn.execute(
        "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
        " source_kind, provenance_json, created_at, updated_at)"
        " VALUES ('m-v7-style', ?, 'fact', 'nine column insert', ?,"
        " 'manual', '{}', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (PROJECT_ID, "b" * 64),
    )
    row = conn.execute(
        "SELECT status, confidence, use_count, source_id, expires_at, superseded_by,"
        " last_used_at FROM project_memories WHERE id = 'm-v7-style'"
    ).fetchone()
    assert tuple(row) == ("active", 5, 0, None, None, None, None)
    conn.commit()

    # CHECK constraints: status closed set and confidence 1..10. Design R2 keeps the
    # v7->v9 step additive (ALTER TABLE ADD COLUMN), so kind is enforced at store/API
    # (AC-2, 422 INVALID_ARGS) rather than by a DB CHECK on the v7 table.
    bad_rows = [
        ("bad-status", "fact", "deleted", 5),
        ("low-conf", "fact", "active", 0),
        ("high-conf", "fact", "active", 11),
    ]
    for row_id, kind, status, confidence in bad_rows:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO project_memories (id, project_id, kind, content,"
                " fingerprint, source_kind, provenance_json, created_at, updated_at,"
                " status, confidence)"
                " VALUES (?, ?, ?, 'x', ?, 'manual', '{}', 't', 't', ?, ?)",
                (row_id, PROJECT_ID, kind, row_id.ljust(64, "x"), status, confidence),
            )
        conn.rollback()

    # ux_pm_active: partial unique index (project_id, fingerprint) WHERE active
    assert _index_columns(conn, "ux_pm_active") == ["project_id", "fingerprint"]
    ux_sql = _norm(_object_sql(conn, "index", "ux_pm_active"))
    assert "unique" in ux_sql and "where" in ux_sql and "active" in ux_sql, ux_sql
    assert _index_columns(conn, "ix_pm_scope") == ["project_id", "status", "kind"]

    # project_memories_fts rebuilt with unicode61 remove_diacritics 2
    fts_sql = _norm(_object_sql(conn, "table", "project_memories_fts"))
    assert "unicode61 remove_diacritics 2" in fts_sql, fts_sql
    conn.execute(
        "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
        " source_kind, provenance_json, created_at, updated_at)"
        " VALUES ('m-vi', ?, 'convention', ?, ?, 'manual', '{}', 't', 't')",
        (PROJECT_ID, "Quy ước đặt tên test", "c" * 64),
    )
    conn.execute(
        "INSERT INTO project_memories_fts (memory_id, project_id, content)"
        " VALUES ('m-vi', ?, ?)",
        (PROJECT_ID, "Quy ước đặt tên test"),
    )
    conn.commit()
    hits = conn.execute(
        "SELECT memory_id FROM project_memories_fts"
        " WHERE project_memories_fts MATCH '\"quy uoc\"'"
    ).fetchall()
    assert [str(row[0]) for row in hits] == ["m-vi"]


def test_f081_ac10_v8_fixture_converges_with_fresh_schema_and_keeps_legacy_row(
    tmp_path: Path,
) -> None:
    """F-081-AC-10: migrating a real v8 DB converges on the fresh v9 shape, row intact."""
    _require_v9()
    fresh = _fresh_v9(tmp_path, "fresh.db")
    fixture = _v8_fixture(tmp_path, "v8.db")
    before = _schema_objects(fixture)
    assert "ux_pm_active" not in before and "ix_pm_scope" not in before

    assert migrations.migrate(fixture) == migrations.SCHEMA_VERSION
    assert migrations.current_version(fixture) == migrations.SCHEMA_VERSION
    assert fixture.execute("PRAGMA user_version").fetchone()[0] == migrations.SCHEMA_VERSION

    assert _schema_signature(fixture) == _schema_signature(fresh), (
        "v8→v9 migrated shape must match the fresh v9 shape"
    )

    legacy = fixture.execute(
        "SELECT project_id, kind, content, fingerprint, source_kind, provenance_json,"
        " created_at, updated_at, status, confidence, use_count, source_id,"
        " superseded_by, expires_at, last_used_at"
        " FROM project_memories WHERE id = ?",
        (LEGACY_ID,),
    ).fetchone()
    assert legacy is not None
    assert legacy["project_id"] == PROJECT_ID
    assert legacy["kind"] == "convention"
    assert legacy["content"] == LEGACY_CONTENT
    assert legacy["fingerprint"] == LEGACY_FINGERPRINT
    assert legacy["source_kind"] == "manual"
    assert legacy["provenance_json"] == "{}"
    assert legacy["status"] == "active"
    assert legacy["confidence"] == 5
    assert legacy["use_count"] == 0
    assert legacy["source_id"] is None
    assert legacy["superseded_by"] is None
    assert legacy["expires_at"] is None
    assert legacy["last_used_at"] is None
    assert legacy["created_at"] == "2026-01-01T00:00:00Z"
    assert legacy["updated_at"] == "2026-01-01T00:00:00Z"

    # the legacy row is repopulated in the new FTS index and matches unaccented queries
    fts_rows = fixture.execute(
        "SELECT memory_id, content FROM project_memories_fts WHERE memory_id = ?",
        (LEGACY_ID,),
    ).fetchall()
    assert len(fts_rows) == 1
    assert fts_rows[0]["content"] == LEGACY_CONTENT
    unaccented = fixture.execute(
        "SELECT memory_id FROM project_memories_fts"
        " WHERE project_memories_fts MATCH '\"quy uoc\"'"
    ).fetchall()
    assert [str(row[0]) for row in unaccented] == [LEGACY_ID]
    accented = fixture.execute(
        "SELECT memory_id FROM project_memories_fts"
        " WHERE project_memories_fts MATCH '\"ước\"'"
    ).fetchall()
    assert [str(row[0]) for row in accented] == [LEGACY_ID]

    # the 9-column v7 INSERT still works on the migrated fixture
    fixture.execute(
        "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
        " source_kind, provenance_json, created_at, updated_at)"
        " VALUES ('m-after-v9', ?, 'fact', 'still nine columns', ?,"
        " 'manual', '{}', 't', 't')",
        (OTHER_PROJECT, "d" * 64),
    )
    fixture.commit()
    after_row = fixture.execute(
        "SELECT status, confidence, use_count FROM project_memories WHERE id = 'm-after-v9'"
    ).fetchone()
    assert tuple(after_row) == ("active", 5, 0)


def test_f081_ac10_migrate_is_idempotent_no_ddl_and_one_fts_doc_per_memory(
    tmp_path: Path,
) -> None:
    """F-081-AC-10: a second migrate() runs no DDL and duplicates no FTS doc."""
    _require_v9()
    fixture = _v8_fixture(tmp_path, "idem.db")
    assert migrations.migrate(fixture) == migrations.SCHEMA_VERSION
    objects_after_first = _schema_objects(fixture)
    assert fixture.execute(
        "SELECT COUNT(*) FROM project_memories_fts WHERE memory_id = ?", (LEGACY_ID,)
    ).fetchone()[0] == 1

    events: list[str] = []
    fixture.set_trace_callback(events.append)
    try:
        assert migrations.migrate(fixture) == migrations.SCHEMA_VERSION
    finally:
        fixture.set_trace_callback(None)
    joined = " ".join(str(event) for event in events).upper()
    assert "BEGIN IMMEDIATE" not in joined, events
    for keyword in ("CREATE", "ALTER", "DROP"):
        assert keyword not in joined, (keyword, events)
    assert _schema_objects(fixture) == objects_after_first
    assert fixture.execute(
        "SELECT COUNT(*) FROM project_memories_fts WHERE memory_id = ?", (LEGACY_ID,)
    ).fetchone()[0] == 1


def test_f081_ac10_step_nine_failure_rolls_back_to_v8_and_retry_succeeds(
    tmp_path: Path,
) -> None:
    """F-081-AC-10: a failure inside step 9 rolls the whole step back to v8."""
    _require_v9()
    broken = _v8_fixture(tmp_path, "broken.db")
    before_objects = _schema_objects(broken)
    events: list[str] = []
    broken.set_trace_callback(events.append)

    def _deny_index(action: int, *_: Any) -> int:
        if action == sqlite3.SQLITE_CREATE_INDEX:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    broken.set_authorizer(_deny_index)
    try:
        with pytest.raises(sqlite3.Error):
            migrations.migrate(broken)
    finally:
        broken.set_authorizer(None)
        broken.set_trace_callback(None)

    assert migrations.current_version(broken) == 8
    assert broken.execute("PRAGMA user_version").fetchone()[0] == 8
    assert broken.in_transaction is False
    assert "ROLLBACK" in " ".join(str(event) for event in events).upper(), events
    assert _schema_objects(broken) == before_objects, (
        "a failed step 9 must restore every v8 schema object"
    )
    assert _columns(broken, "project_memories") == V7_COLUMNS
    fts_sql = _norm(_object_sql(broken, "table", "project_memories_fts"))
    assert "unicode61" in fts_sql and "remove_diacritics" not in fts_sql
    legacy = broken.execute(
        "SELECT content FROM project_memories WHERE id = ?", (LEGACY_ID,)
    ).fetchone()
    assert legacy is not None and legacy["content"] == LEGACY_CONTENT
    assert broken.execute(
        "SELECT COUNT(*) FROM project_memories_fts WHERE memory_id = ?", (LEGACY_ID,)
    ).fetchone()[0] == 1

    # recovery: clearing the fault lets the same step finish cleanly
    assert migrations.migrate(broken) == migrations.SCHEMA_VERSION
    assert migrations.current_version(broken) == migrations.SCHEMA_VERSION
    assert broken.execute(
        "SELECT content, status, confidence FROM project_memories WHERE id = ?",
        (LEGACY_ID,),
    ).fetchone() == (LEGACY_CONTENT, "active", 5)


def test_f081_ac10_ux_pm_active_partial_unique_cascade_and_fks(tmp_path: Path) -> None:
    """F-081-AC-10: one active row per (project, fingerprint); project delete cascades."""
    _require_v9()
    conn = _fresh_v9(tmp_path, "unique.db")

    def insert(memory_id: str, project_id: str, fingerprint: str, status: str) -> None:
        conn.execute(
            "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
            " source_kind, provenance_json, created_at, updated_at, status)"
            " VALUES (?, ?, 'fact', ?, ?, 'manual', '{}', 't', 't', ?)",
            (memory_id, project_id, memory_id, fingerprint, status),
        )

    insert("active-1", PROJECT_ID, "f" * 64, "active")
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        insert("active-2", PROJECT_ID, "f" * 64, "active")
    conn.rollback()

    conn.execute("DELETE FROM project_memories WHERE id = 'active-1'")
    conn.commit()
    insert("superseded-1", PROJECT_ID, "f" * 64, "superseded")
    conn.commit()
    insert("active-3", PROJECT_ID, "f" * 64, "active")
    insert("expired-1", PROJECT_ID, "e" * 64, "expired")
    insert("active-4", PROJECT_ID, "e" * 64, "active")
    insert("other-active", OTHER_PROJECT, "f" * 64, "active")
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM project_memories").fetchone()[0] == 5

    fks = {
        (str(row[2]), str(row[3]), str(row[6]).upper())
        for row in conn.execute("PRAGMA foreign_key_list(project_memories)").fetchall()
    }
    assert ("projects", "project_id", "CASCADE") in fks, fks
    assert ("project_memories", "superseded_by") in {
        (table, column) for table, column, _ in fks
    }, fks

    conn.execute("DELETE FROM projects WHERE id = ?", (PROJECT_ID,))
    conn.commit()
    left = {
        (str(row["project_id"]), str(row["id"]))
        for row in conn.execute("SELECT project_id, id FROM project_memories").fetchall()
    }
    assert left == {(OTHER_PROJECT, "other-active")}, left
