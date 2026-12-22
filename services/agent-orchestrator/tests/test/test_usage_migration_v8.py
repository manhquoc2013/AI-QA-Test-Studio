"""M-029 / F-096 acceptance oracles — schema v8 single migration (AC-1).

Wave 1, test-first: written from supplement P8 §E and the frozen F-096 brief.
Expected red until ``app.storage.migrations`` lands the v7 -> v8 step.
"""
from __future__ import annotations

import sqlite3
from typing import Any

import pytest

from app.storage import migrations
from usage_oracle_support import (
    CAMPAIGN_SCORECARD_COLUMNS,
    EVAL_SCORECARD_COLUMNS,
    LLM_USAGE_COLUMNS,
    column_names,
    index_columns,
    open_db,
    schema_objects,
    table_info,
)

_V8_OBJECTS = {
    "llm_usage",
    "eval_scorecards",
    "campaign_scorecards",
    "idx_llm_usage_run",
    "idx_llm_usage_role_created",
    "idx_eval_suite_created",
    "idx_runs_case_created",
}


def _require_head() -> None:
    assert migrations.SCHEMA_VERSION == 10, (
        "F-096 AC-1 needs SCHEMA_VERSION >= 8; F-106 pins the head at 10, got "
        f"{migrations.SCHEMA_VERSION}"
    )


def _downgrade_to_v7(conn: sqlite3.Connection) -> None:
    """Turn a fresh migrated DB into the exact v7 surface (drop v8..v10 objects)."""
    for index in (
        "idx_llm_usage_run",
        "idx_llm_usage_role_created",
        "idx_eval_suite_created",
        "idx_runs_case_created",
    ):
        conn.execute(f"DROP INDEX IF EXISTS {index}")
    for table in ("llm_usage", "eval_scorecards", "campaign_scorecards"):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    # v10 objects are plain CREATE (no IF NOT EXISTS), so an exact v7 fixture
    # must drop them too; v9 (project_memories) is IF NOT EXISTS and idempotent.
    conn.execute("DROP TABLE IF EXISTS suite_cases")
    conn.execute("DROP TABLE IF EXISTS test_suites")
    conn.execute("PRAGMA user_version = 7")
    conn.commit()


def _v7_db(tmp_path: Any) -> sqlite3.Connection:
    conn = open_db(tmp_path)
    _downgrade_to_v7(conn)
    assert migrations.current_version(conn) == 7
    return conn


def test_ac1_schema_version_is_ten_and_fresh_db_lands_on_ten(tmp_path: Any) -> None:
    _require_head()
    conn = open_db(tmp_path)
    assert migrations.current_version(conn) == 10
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 10
    assert migrations.migrate(conn) == 10


def test_ac1_v8_llm_usage_shape_constraints_and_indexes_match_supplement_e(
    tmp_path: Any,
) -> None:
    _require_head()
    conn = open_db(tmp_path)

    info = table_info(conn, "llm_usage")
    assert [column["name"] for column in info] == LLM_USAGE_COLUMNS
    by_name = {column["name"]: column for column in info}
    for name in (
        "id",
        "run_id",
        "step_key",
        "role",
        "provider_id",
        "model",
        "prompt_id",
        "prompt_version",
        "created_at",
    ):
        assert by_name[name]["type"] == "TEXT", name
    for name in ("tokens_in", "tokens_out", "tokens_estimated", "latency_ms", "fallback_used"):
        assert by_name[name]["type"] == "INTEGER", name
    assert by_name["id"]["pk"] == 1
    assert by_name["run_id"]["notnull"] == 0
    for name in ("step_key", "role", "provider_id", "model", "created_at", "status"):
        assert by_name[name]["notnull"] == 1, name
    for name in ("prompt_id", "prompt_version", "latency_ms"):
        assert by_name[name]["notnull"] == 0, name
    for name in ("tokens_in", "tokens_out", "tokens_estimated", "fallback_used"):
        assert by_name[name]["notnull"] == 1, name
        assert str(by_name[name]["default"]).strip("'") == "0", name

    # defaults and nullable run_id with NO foreign key (out-of-run rows are legal)
    conn.execute(
        "INSERT INTO llm_usage (id, run_id, step_key, role, provider_id, model, status, created_at)"
        " VALUES ('m1', 'no-such-run', 's', 'test_architect', 'p', 'm', 'OK',"
        " '2026-12-21T00:00:00Z')"
    )
    row = conn.execute(
        "SELECT tokens_in, tokens_out, tokens_estimated, latency_ms, fallback_used"
        " FROM llm_usage WHERE id = 'm1'"
    ).fetchone()
    assert tuple(row) == (0, 0, 0, None, 0)
    assert conn.execute("PRAGMA foreign_key_list(llm_usage)").fetchall() == []
    conn.commit()

    invalid_rows = [
        ("bad-status", "BOGUS", 0, 0),
        ("bad-estimated", "OK", 2, 0),
        ("bad-fallback", "OK", 0, 2),
    ]
    for row_id, status, estimated, fallback in invalid_rows:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO llm_usage (id, step_key, role, provider_id, model,"
                " tokens_estimated, status, fallback_used, created_at)"
                " VALUES (?, 's', 'r', 'p', 'm', ?, ?, ?, '2026-12-21T00:00:00Z')",
                (row_id, estimated, status, fallback),
            )
        conn.rollback()

    indexes = {
        str(r[0]): str(r[1])
        for r in conn.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='index' AND tbl_name='llm_usage'"
        ).fetchall()
        if not str(r[0]).startswith("sqlite_autoindex")
    }
    assert index_columns(conn, "idx_llm_usage_run") == ["run_id"]
    assert index_columns(conn, "idx_llm_usage_role_created") == ["role", "created_at"]
    assert "idx_llm_usage_run" in indexes
    assert "idx_llm_usage_role_created" in indexes


def test_ac1_v8_summary_tables_indexes_and_cascade_match_supplement_e(tmp_path: Any) -> None:
    _require_head()
    conn = open_db(tmp_path)

    assert column_names(conn, "eval_scorecards") == EVAL_SCORECARD_COLUMNS
    eval_info = {c["name"]: c for c in table_info(conn, "eval_scorecards")}
    assert eval_info["id"]["pk"] == 1
    for name in ("suite", "variant", "score", "passed", "total", "details_json", "created_at"):
        assert eval_info[name]["notnull"] == 1, name
    for name in ("prompt_version", "model_key", "policy_version"):
        assert eval_info[name]["notnull"] == 0, name
    assert eval_info["score"]["type"] == "REAL"
    assert eval_info["passed"]["type"] == "INTEGER"
    assert eval_info["total"]["type"] == "INTEGER"
    assert eval_info["details_json"]["type"] == "TEXT"
    assert index_columns(conn, "idx_eval_suite_created") == ["suite", "created_at"]

    assert column_names(conn, "campaign_scorecards") == CAMPAIGN_SCORECARD_COLUMNS
    score_info = {c["name"]: c for c in table_info(conn, "campaign_scorecards")}
    assert score_info["campaign_id"]["pk"] == 1
    assert score_info["summary_json"]["notnull"] == 1
    assert score_info["computed_at"]["notnull"] == 1
    fks = conn.execute("PRAGMA foreign_key_list(campaign_scorecards)").fetchall()
    assert len(fks) == 1
    # (id, seq, table, from, to, on_update, on_delete, match)
    assert fks[0][2] == "campaigns"
    assert fks[0][3] == "campaign_id"
    assert fks[0][4] == "id"
    assert str(fks[0][6]).upper() == "CASCADE"

    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at)"
        " VALUES ('P', 'p', '2026-12-21T00:00:00Z', '2026-12-21T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO campaigns (id, project_id, build_identity, case_set_hash, status, created_at)"
        " VALUES ('C1', 'P', 'caller_supplied', 'hash', 'designed', '2026-12-21T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO campaign_scorecards (campaign_id, summary_json, computed_at)"
        " VALUES ('C1', '{}', '2026-12-21T00:00:00Z')"
    )
    conn.commit()
    conn.execute("DELETE FROM campaigns WHERE id = 'C1'")
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM campaign_scorecards").fetchone()[0] == 0

    assert index_columns(conn, "idx_runs_case_created") == ["case_id", "created_at"]


def test_ac1_v7_to_v8_is_one_immediate_step_preserving_v7_data_and_objects(
    tmp_path: Any, monkeypatch: Any,
) -> None:
    _require_head()
    conn = _v7_db(tmp_path)
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at)"
        " VALUES ('P7', 'kept', '2026-12-21T00:00:00Z', '2026-12-21T00:00:00Z')"
    )
    conn.commit()
    before = schema_objects(conn)
    assert not (_V8_OBJECTS & set(before))

    events: list[str] = []
    conn.set_trace_callback(events.append)
    try:
        # Drive step 8 alone: v9/v10 are later additive steps with their own oracles.
        monkeypatch.setattr(migrations, "SCHEMA_VERSION", 8)
        version = migrations.migrate(conn)
    finally:
        conn.set_trace_callback(None)
    assert version == 8
    assert migrations.current_version(conn) == 8
    immediate = [e for e in events if "BEGIN IMMEDIATE" in e.upper()]
    # v7 -> v8 runs exactly one explicit transaction (the single v8 step).
    assert len(immediate) == 1, events
    assert "COMMIT" in " ".join(events).upper()

    after = schema_objects(conn)
    for name, (kind, sql) in before.items():
        assert name in after, f"v8 dropped pre-existing {kind} {name}"
        assert after[name] == (kind, sql), f"v8 rewrote v7 object {name}"
    assert set(after) - set(before) == _V8_OBJECTS
    kept = conn.execute("SELECT name FROM projects WHERE id = 'P7'").fetchone()
    assert kept is not None and kept[0] == "kept"


def test_ac1_v8_migration_is_idempotent_and_rolls_back_on_broken_v7_fixture(
    tmp_path: Any,
) -> None:
    _require_head()
    conn = _v7_db(tmp_path)
    assert migrations.migrate(conn) == 10

    events: list[str] = []
    conn.set_trace_callback(events.append)
    try:
        assert migrations.migrate(conn) == 10
    finally:
        conn.set_trace_callback(None)
    assert not [e for e in events if "BEGIN IMMEDIATE" in e.upper()], events
    assert not [e for e in events if e.lstrip().upper().startswith("CREATE")], events

    broken_dir = tmp_path / "broken"
    broken_dir.mkdir()
    broken = _v7_db(broken_dir)
    broken.execute("CREATE TABLE llm_usage (id TEXT)")
    broken.commit()
    events.clear()
    broken.set_trace_callback(events.append)
    try:
        with pytest.raises(sqlite3.Error):
            migrations.migrate(broken)
    finally:
        broken.set_trace_callback(None)
    assert migrations.current_version(broken) == 7
    assert broken.in_transaction is False
    names = set(schema_objects(broken))
    assert "eval_scorecards" not in names
    assert "campaign_scorecards" not in names
    assert "idx_runs_case_created" not in names
    assert "llm_usage" in names  # the pre-existing broken object stayed untouched
    assert "ROLLBACK" in " ".join(events).upper(), events
