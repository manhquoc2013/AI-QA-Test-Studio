"""F-103 AC-10 — ``idx_runs_case_created`` exists and serves case+time queries.

Verify-only oracle (the v8 index already ships in main; ``migrations.py`` is owned
by M-029/F-096 and must stay byte-identical during M-031). Wave 1, stdlib +
pytest only, temp SQLite files, no network.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
MIGRATIONS = ROOT / "services" / "agent-orchestrator" / "app" / "storage" / "migrations.py"

#: Git blob identity of app/storage/migrations.py at the v10 head (F-106 AC-24
#: re-pin; the index itself is unchanged since the v8 step). This is the
#: repository blob (LF-normalised), so the pin holds on LF and CRLF worktrees.
PINNED_MIGRATIONS_BLOB = "e92bc368e7e5c3731fda1af3f2ca1335b202e10a"

INDEX_NAME = "idx_runs_case_created"


def _blob_sha1(path: Path) -> str:
    # Normalise CRLF→LF so the hash is the git blob, independent of checkout eol.
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _index_names(conn: Any) -> list[str]:
    return [str(row[1]) for row in conn.execute("PRAGMA index_list('execution_runs')")]


def _index_columns(conn: Any) -> list[str]:
    return [str(row[2]) for row in conn.execute(f"PRAGMA index_info('{INDEX_NAME}')")]


def _assert_index_contract(conn: Any, label: str) -> None:
    names = _index_names(conn)
    assert INDEX_NAME in names, f"{label}: index {INDEX_NAME} missing; indexes={names}"
    columns = _index_columns(conn)
    assert columns == ["case_id", "created_at"], (
        f"{label}: {INDEX_NAME} must be on (case_id, created_at); got {columns}"
    )
    plan = [
        str(row[3])
        for row in conn.execute(
            "EXPLAIN QUERY PLAN SELECT * FROM execution_runs"
            " WHERE case_id = ? AND created_at >= ?",
            ("TC-1", "2026-01-01T00:00:00Z"),
        )
    ]
    assert any(INDEX_NAME in detail for detail in plan), (
        f"{label}: EXPLAIN QUERY PLAN for case_id + created_at must use {INDEX_NAME}; "
        f"plan={plan}"
    )


def test_f103_ac10_idx_runs_case_created_exists_and_serves_case_time_query(
    tmp_path: Path,
) -> None:
    # Migrations blob pin: re-pinned to the v10 head (F-106 AC-24).
    assert _blob_sha1(MIGRATIONS) == PINNED_MIGRATIONS_BLOB, (
        "app/storage/migrations.py no longer matches the pinned v10 blob ("
        f"baseline blob={PINNED_MIGRATIONS_BLOB}, current blob={_blob_sha1(MIGRATIONS)})"
    )

    from app.storage import initialize_schema, open_connection
    from app.storage import migrations as migrations_module
    from app.storage.migrations import SCHEMA_VERSION, migrate

    assert SCHEMA_VERSION == 10, (
        f"F-106 raises the schema head to 10; got {SCHEMA_VERSION}"
    )

    # (a) fresh file database: initialize + migrate to head.
    fresh = open_connection(tmp_path / "fresh.sqlite")
    initialize_schema(fresh)
    migrate(fresh)
    try:
        fresh.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?,?,?,?)",
            ("P-AC10", "P-AC10", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
        )
        for run_id in ("R-1", "R-2", "R-3"):
            fresh.execute(
                "INSERT INTO execution_runs (id, project_id, case_id, runner_type,"
                " status, created_at) VALUES (?,?,?,?,?,?)",
                (run_id, "P-AC10", None, "playwright", "PASS", "2026-01-02T00:00:00Z"),
            )
        fresh.commit()
        _assert_index_contract(fresh, "fresh")
    finally:
        fresh.close()

    # (b) a pre-v8 database (user_version = 7): step 8 adds the index, nothing else.
    legacy = open_connection(tmp_path / "legacy.sqlite")
    initialize_schema(legacy)
    try:
        legacy.execute(f"DROP INDEX IF EXISTS {INDEX_NAME}")
        legacy.execute("PRAGMA user_version = 7")
        legacy.commit()
        assert INDEX_NAME not in _index_names(legacy)
        assert migrate(legacy) == 10
        assert int(legacy.execute("PRAGMA user_version").fetchone()[0]) == 10
        _assert_index_contract(legacy, "v7->v8")
    finally:
        legacy.close()

    # migrations.py itself still declares the index once and stays at v8 (std-only).
    source = MIGRATIONS.read_text(encoding="utf-8")
    assert source.count(INDEX_NAME) >= 1, "migrations.py no longer declares the index"
    assert "SCHEMA_VERSION = 10" in source, "migrations.py SCHEMA_VERSION is no longer 10"
    assert sqlite3.sqlite_version  # SQLite available, no stub
    assert migrations_module.SCHEMA_VERSION == 10
