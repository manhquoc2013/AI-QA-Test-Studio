"""F-106 acceptance oracles — TestSuite storage schema v9→v10 (M-002).

AC-20: one ladder step (``_LADDER[10]``, ``SCHEMA_VERSION = 10``) adds
``test_suites`` + ``suite_cases`` + ``idx_suite_cases_order``; fresh and v9
databases converge on the same schema; re-running ``migrate()`` is a no-op; a
failing step 10 rolls back to 9 and leaves no v10 object behind.

AC-25: v10 is additive only (every v1..v9 object's SQL and rows survive) and
``migrate()`` keeps refusing a newer-than-build schema with the exact message.

AC-24: no head-9 ``SCHEMA_VERSION`` pin remains in the test tree and the
migrations.py git-blob pin matches the v10 bytes (the 14-file pin gate itself
runs in wave 2).

Wave 1: authored from the F-106 brief + design-plan before step 10 lands.
Expected RED at wave 1: ``migrations.SCHEMA_VERSION`` is still 9.
"""
from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from app.storage import initialize_schema, migrations, open_connection

SERVICE_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_PATH = SERVICE_ROOT / "app" / "storage" / "migrations.py"
TESTS_ROOT = SERVICE_ROOT / "tests"
STORAGE_INDEXES_TEST = TESTS_ROOT / "test" / "test_storage_indexes.py"

TEST_SUITES_COLUMNS = (
    "id",
    "project_id",
    "name",
    "description",
    "criteria_json",
    "created_at",
    "updated_at",
)
SUITE_CASES_COLUMNS = ("suite_id", "case_id", "order_no")
V10_INDEX = "idx_suite_cases_order"
V10_OBJECTS = {
    ("table", "test_suites"),
    ("table", "suite_cases"),
    ("index", V10_INDEX),
}
STALE_HEAD_9_PINS = (
    re.compile(r"\bSCHEMA_VERSION\s*==\s*9\b"),
    re.compile(r"\bSCHEMA_VERSION\s*=\s*9\b"),
)


def _require_v10() -> None:
    assert migrations.SCHEMA_VERSION == 10, (
        f"F-106 AC-20 requires SCHEMA_VERSION == 10, got {migrations.SCHEMA_VERSION}"
    )
    assert 10 in migrations._LADDER, "F-106 AC-20 requires a _LADDER[10] step"


def _new_base_db(tmp_path: Path, name: str) -> sqlite3.Connection:
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    return conn


def _walk_to(conn: sqlite3.Connection, target: int) -> int:
    """Walk the v1..target ladder one transaction per step (never past target)."""
    version = migrations.current_version(conn)
    while version < target:
        nxt = version + 1
        step = migrations._LADDER.get(nxt)
        assert step is not None, f"migration ladder has no step {nxt}"
        conn.execute("BEGIN IMMEDIATE")
        try:
            step(conn)
            conn.execute(f"PRAGMA user_version = {nxt}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        version = nxt
    return version


def _fresh_v10(tmp_path: Path, name: str = "fresh-v10.db") -> sqlite3.Connection:
    _require_v10()
    conn = _new_base_db(tmp_path, name)
    assert migrations.migrate(conn) == 10
    assert migrations.current_version(conn) == 10
    return conn


def _legacy_v9(tmp_path: Path, name: str = "legacy-v9.db") -> sqlite3.Connection:
    _require_v10()
    conn = _new_base_db(tmp_path, name)
    assert _walk_to(conn, 9) == 9
    assert migrations.current_version(conn) == 9
    return conn


def _norm(sql: Any) -> str:
    return " ".join(str(sql or "").split())


def _objects(conn: sqlite3.Connection) -> dict[tuple[str, str], str]:
    rows = conn.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return {(str(r[0]), str(r[1])): _norm(r[2]) for r in rows}


def _table_info(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return [
        {
            "name": str(r[1]),
            "type": str(r[2]),
            "notnull": int(r[3]),
            "default": r[4],
            "pk": int(r[5]),
        }
        for r in rows
    ]


def _index_columns(conn: sqlite3.Connection, index: str) -> list[str]:
    return [str(r[2]) for r in conn.execute(f"PRAGMA index_info({index})")]


def _unique_indexes(conn: sqlite3.Connection, table: str) -> list[list[str]]:
    found: list[list[str]] = []
    for row in conn.execute(f"PRAGMA index_list({table})"):
        if int(row[2]) == 1:
            found.append(_index_columns(conn, str(row[1])))
    return found


def _assert_v10_columns(conn: sqlite3.Connection, label: str) -> None:
    suites = _table_info(conn, "test_suites")
    assert [c["name"] for c in suites] == list(TEST_SUITES_COLUMNS), (
        f"{label}: test_suites columns drifted: {[c['name'] for c in suites]}"
    )
    by_name = {c["name"]: c for c in suites}
    assert by_name["id"]["pk"] == 1, f"{label}: test_suites.id must be the PRIMARY KEY"
    for column in ("project_id", "name", "criteria_json", "created_at", "updated_at"):
        assert by_name[column]["notnull"] == 1, f"{label}: test_suites.{column} NOT NULL"
    assert by_name["description"]["notnull"] == 0
    assert by_name["criteria_json"]["default"] == "'{}'", (
        f"{label}: criteria_json DEFAULT must be '{{}}', got {by_name['criteria_json']['default']!r}"
    )

    members = _table_info(conn, "suite_cases")
    assert [c["name"] for c in members] == list(SUITE_CASES_COLUMNS), (
        f"{label}: suite_cases columns drifted: {[c['name'] for c in members]}"
    )
    m_by_name = {c["name"]: c for c in members}
    assert m_by_name["suite_id"]["pk"] == 1 and m_by_name["case_id"]["pk"] == 2, (
        f"{label}: suite_cases PK must be (suite_id, case_id)"
    )
    assert m_by_name["order_no"]["pk"] == 0
    assert m_by_name["order_no"]["notnull"] == 1
    assert m_by_name["order_no"]["default"] == "0"

    index_rows = {
        str(r[1]): str(r[2]) for r in conn.execute("PRAGMA index_list(suite_cases)")
    }
    assert V10_INDEX in index_rows, f"{label}: missing index {V10_INDEX}"
    assert _index_columns(conn, V10_INDEX) == ["suite_id", "order_no"]
    owner = conn.execute(
        "SELECT tbl_name FROM sqlite_master WHERE type='index' AND name=?", (V10_INDEX,)
    ).fetchone()
    assert owner is not None and str(owner[0]) == "suite_cases"
    assert ["project_id", "name"] in _unique_indexes(conn, "test_suites"), (
        f"{label}: test_suites must UNIQUE(project_id, name)"
    )


def test_ac20_head_is_v10_and_a_rerun_is_a_noop(tmp_path: Path) -> None:
    _require_v10()
    assert migrations.SCHEMA_VERSION == 10
    assert sorted(migrations._LADDER) == list(range(1, 11)), (
        f"expected a contiguous ladder 1..10, got {sorted(migrations._LADDER)}"
    )
    conn = _fresh_v10(tmp_path, "head.db")
    try:
        assert int(conn.execute("PRAGMA user_version").fetchone()[0]) == 10
        before = _objects(conn)
        assert migrations.migrate(conn) == 10
        assert migrations.current_version(conn) == 10
        assert _objects(conn) == before, "a second migrate() must not change the schema"
    finally:
        conn.close()


def test_ac20_fresh_and_v9_databases_converge_on_the_v10_schema(tmp_path: Path) -> None:
    _require_v10()
    fresh = _fresh_v10(tmp_path, "fresh.db")
    legacy = _legacy_v9(tmp_path, "legacy.db")
    try:
        legacy_before = _objects(legacy)
        assert not (set(legacy_before) & V10_OBJECTS), (
            "precondition: a v9 fixture must not contain any v10 object"
        )
        assert migrations.migrate(legacy) == 10
        assert migrations.current_version(legacy) == 10
        assert int(legacy.execute("PRAGMA user_version").fetchone()[0]) == 10

        fresh_objects = _objects(fresh)
        legacy_objects = _objects(legacy)
        for key in sorted(V10_OBJECTS):
            assert key in fresh_objects and key in legacy_objects, f"missing {key}"
            assert fresh_objects[key] == legacy_objects[key], (
                f"fresh vs v9->v10 SQL for {key} differs:\n"
                f"fresh: {fresh_objects[key]}\nlegacy: {legacy_objects[key]}"
            )
        added = set(legacy_objects) - set(legacy_before)
        assert added == V10_OBJECTS, (
            f"step 10 must add exactly {sorted(V10_OBJECTS)}, added {sorted(added)}"
        )
        assert not (set(legacy_before) - set(legacy_objects)), "step 10 removed an object"

        for label, conn in (("fresh", fresh), ("v9->v10", legacy)):
            _assert_v10_columns(conn, label)
            conn.execute(
                "INSERT INTO projects (id, name, created_at, updated_at)"
                " VALUES ('P1', 'P1', 't0', 't0')"
            )
            conn.execute(
                "INSERT INTO test_suites (id, project_id, name, criteria_json, created_at,"
                " updated_at) VALUES ('S1', 'P1', 'Regression', '{}', 't0', 't0')"
            )
            conn.commit()
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO test_suites (id, project_id, name, criteria_json,"
                    " created_at, updated_at) VALUES ('S2', 'P1', 'Regression', '{}', 't0', 't0')"
                )
            conn.rollback()
    finally:
        fresh.close()
        legacy.close()


def test_ac20_failed_step10_rolls_back_to_v9_with_no_v10_object_left(
    tmp_path: Path,
) -> None:
    _require_v10()
    conn = _legacy_v9(tmp_path, "broken-v10.db")
    try:
        conn.execute("CREATE TABLE test_suites (wrong_col TEXT)")
        conn.execute("INSERT INTO test_suites (wrong_col) VALUES ('keep-me')")
        conn.commit()
        before = _objects(conn)
        with pytest.raises(sqlite3.Error):
            migrations.migrate(conn)
        assert migrations.current_version(conn) == 9
        assert int(conn.execute("PRAGMA user_version").fetchone()[0]) == 9
        after = _objects(conn)
        assert after == before, "a failed step 10 must roll back every object it created"
        assert ("table", "suite_cases") not in after
        assert ("index", V10_INDEX) not in after
        assert [c["name"] for c in _table_info(conn, "test_suites")] == ["wrong_col"]
        kept = conn.execute("SELECT wrong_col FROM test_suites").fetchall()
        assert [str(r[0]) for r in kept] == ["keep-me"]

        conn.execute("DROP TABLE test_suites")
        conn.commit()
        assert migrations.migrate(conn) == 10, "retry from the last good version must succeed"
        _assert_v10_columns(conn, "retry-after-failure")
    finally:
        conn.close()


def _row_counts(conn: sqlite3.Connection) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in (
        "projects",
        "test_stories",
        "test_scenarios",
        "test_cases",
        "project_memories",
    ):
        counts[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    return counts


def test_ac25_v10_is_additive_only_and_keeps_v1_to_v9_rows(tmp_path: Path) -> None:
    _require_v10()
    db_path = tmp_path / "upgrade.db"
    conn = _legacy_v9(tmp_path, "upgrade.db")
    try:
        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES ('P-OLD', 'P-OLD', 't0', 't0')"
        )
        conn.execute(
            "INSERT INTO test_stories (id, project_id, code, title, created_at)"
            " VALUES ('ST-1', 'P-OLD', 'ST-1', 'story', 't0')"
        )
        conn.execute(
            "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
            " VALUES ('SC-1', 'ST-1', 'SC-1', 'scenario', 't0')"
        )
        conn.execute(
            "INSERT INTO test_cases (id, scenario_id, code, title, objective, test_type,"
            " priority, binding_status, review_flag, payload_json, updated_at)"
            " VALUES ('TC-1', 'SC-1', 'TC-1', 'case', 'obj', 'functional', 'High',"
            " 'UNBOUND', 'VERIFIED', '{}', 't0')"
        )
        conn.execute(
            "INSERT INTO project_memories (id, project_id, kind, content, fingerprint,"
            " source_kind, provenance_json, created_at, updated_at)"
            " VALUES ('PM-1', 'P-OLD', 'fact', 'remember me', 'fp-1', 'manual', '{}',"
            " 't0', 't0')"
        )
        conn.commit()
        before_objects = _objects(conn)
        before_counts = _row_counts(conn)

        assert migrations.migrate(conn) == 10
        after_objects = _objects(conn)
        added = set(after_objects) - set(before_objects)
        removed = set(before_objects) - set(after_objects)
        assert added == V10_OBJECTS, f"v10 added unexpected objects: {sorted(added)}"
        assert removed == set(), f"v10 removed pre-existing objects: {sorted(removed)}"
        for key in before_objects:
            assert after_objects[key] == before_objects[key], (
                f"v10 altered pre-existing object {key}"
            )
        assert _row_counts(conn) == before_counts, "v1..v9 rows must survive unchanged"
        case = conn.execute(
            "SELECT title, payload_json FROM test_cases WHERE id = 'TC-1'"
        ).fetchone()
        assert case is not None and (str(case[0]), str(case[1])) == ("case", "{}")
        mem = conn.execute(
            "SELECT content FROM project_memories WHERE id = 'PM-1'"
        ).fetchone()
        assert mem is not None and str(mem[0]) == "remember me"

        reopened = open_connection(db_path)
        try:
            row = reopened.execute(
                "SELECT title FROM test_cases WHERE id = 'TC-1'"
            ).fetchone()
            assert row is not None and str(row[0]) == "case"
        finally:
            reopened.close()
    finally:
        conn.close()


def test_ac25_migrate_refuses_v11_with_exact_message(tmp_path: Path) -> None:
    _require_v10()
    conn = _fresh_v10(tmp_path, "future.db")
    try:
        conn.execute("PRAGMA user_version = 11")
        conn.commit()
        with pytest.raises(RuntimeError) as excinfo:
            migrations.migrate(conn)
        assert str(excinfo.value) == "database schema v11 is newer than this build (v10)", (
            f"newer-schema refusal text changed: {str(excinfo.value)!r}"
        )
        assert migrations.current_version(conn) == 11
    finally:
        conn.close()


def _git_blob_sha1(path: Path) -> str:
    # Normalise CRLF→LF so the hash is the git blob, independent of checkout eol.
    data = path.read_bytes().replace(b"\r\n", b"\n")
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def test_ac24_head_pins_updated_and_migrations_blob_repinned() -> None:
    _require_v10()
    source = MIGRATIONS_PATH.read_text(encoding="utf-8")
    assert "SCHEMA_VERSION = 10" in source, "migrations.py source must declare head 10"

    index_source = STORAGE_INDEXES_TEST.read_text(encoding="utf-8")
    match = re.search(r'PINNED_MIGRATIONS_BLOB\s*=\s*"([0-9a-f]{40})"', index_source)
    assert match is not None, "test_storage_indexes.py lost PINNED_MIGRATIONS_BLOB"
    assert match.group(1) == _git_blob_sha1(MIGRATIONS_PATH), (
        "PINNED_MIGRATIONS_BLOB is stale; re-pin the migrations.py git-blob sha1"
    )

    offenders: list[str] = []
    for path in sorted(TESTS_ROOT.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), 1):
            code = line.split("#", 1)[0]
            if any(pattern.search(code) for pattern in STALE_HEAD_9_PINS):
                rel = path.relative_to(SERVICE_ROOT).as_posix()
                offenders.append(f"{rel}:{lineno}: {line.strip()}")
    assert offenders == [], "stale head-9 SCHEMA_VERSION pins remain:\n" + "\n".join(offenders)


def test_ac24_ruff_and_check_layers_exit_zero() -> None:
    """AC-24: `python -m ruff check app tests` and `python scripts/check_layers.py` exit 0."""
    repo_root = SERVICE_ROOT.parents[1]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    ruff = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "app", "tests"],
        cwd=SERVICE_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=180,
    )
    assert ruff.returncode == 0, (
        f"ruff failed ({ruff.returncode}):\nstdout: {ruff.stdout}\nstderr: {ruff.stderr}"
    )
    layers = subprocess.run(
        [sys.executable, "scripts/check_layers.py"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=60,
    )
    assert layers.returncode == 0, (
        f"check_layers failed ({layers.returncode}):\nstdout: {layers.stdout}\nstderr: {layers.stderr}"
    )
    assert "OK" in layers.stdout
