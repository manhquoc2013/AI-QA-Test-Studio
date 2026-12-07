"""F-006 acceptance oracles — SQLite WAL + FTS5 schema, §4.1 (AC-6..AC-12).

Wave 1: authored from the spec before implementation; expected red until app.storage ships.
"""
import sqlite3

import pytest

from app.storage import initialize_schema, open_connection

TABLES_41 = {
    "projects",
    "source_documents",
    "document_chunks",
    "document_chunks_fts",
    "test_stories",
    "test_scenarios",
    "test_cases",
    "execution_runs",
    "healing_patches",
}

INDEXES_41 = {"idx_cases_scenario", "idx_cases_binding", "idx_cases_run_status", "idx_runs_project"}

NOW = "2026-11-30T00:00:00Z"


@pytest.fixture
def db(tmp_path):
    conn = open_connection(tmp_path / "test.db")
    initialize_schema(conn)
    yield conn
    conn.close()


def _tables(conn):
    return {
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
            " AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'document_chunks_fts_%'"
        )
    }


def test_ac6_initialize_creates_exactly_9_tables_and_is_idempotent(db):
    assert _tables(db) == TABLES_41
    initialize_schema(db)  # second run on the same file must succeed without duplication
    assert _tables(db) == TABLES_41


def test_ac7_connection_pragmas_wal_normal_fk_on_busy_timeout(db):
    assert db.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    assert db.execute("PRAGMA synchronous").fetchone()[0] == 1  # NORMAL
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert db.execute("PRAGMA busy_timeout").fetchone()[0] == 5000


def test_ac8_fts5_tokenizer_unicode61_remove_diacritics_2_and_unindexed_columns(db):
    ddl = db.execute("SELECT sql FROM sqlite_master WHERE name='document_chunks_fts'").fetchone()[0]
    normalized = " ".join(ddl.lower().split())
    assert "chunk_id unindexed" in normalized
    assert "project_id unindexed" in normalized
    assert "tokenize = 'unicode61 remove_diacritics 2'" in normalized


def _index_columns(conn, index_name):
    return [r[2] for r in conn.execute(f"PRAGMA index_info('{index_name}')")]  # (seqno, cid, name)


def test_ac9_four_indexes_exist_as_declared(db):
    names = {
        r[0]
        for r in db.execute("SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")
    }
    assert names == INDEXES_41
    assert _index_columns(db, "idx_cases_scenario") == ["scenario_id"]
    assert _index_columns(db, "idx_cases_binding") == ["binding_status"]
    assert _index_columns(db, "idx_cases_run_status") == ["last_run_status"]
    assert _index_columns(db, "idx_runs_project") == ["project_id", "created_at"]


def test_ac10_foreign_key_rejects_missing_scenario_and_writes_nothing(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json, updated_at)"
            " VALUES ('TC-ORPHAN', 'SC-MISSING', 'C-1', 'orphan', 'functional', 'High', '{}', ?)",
            (NOW,),
        )
    assert db.execute("SELECT COUNT(*) FROM test_cases WHERE id='TC-ORPHAN'").fetchone()[0] == 0


def test_ac11_cascade_delete_chain_and_run_case_set_null(db):
    # Cascade chain: project -> documents/chunks/stories/scenarios/cases/runs/patches
    db.execute("INSERT INTO projects (id, name, created_at, updated_at) VALUES ('P1','P1',?,?)", (NOW, NOW))
    db.execute(
        "INSERT INTO source_documents (id, project_id, title, source_type, created_at)"
        " VALUES ('D1','P1','Doc','markdown',?)",
        (NOW,),
    )
    db.execute("INSERT INTO document_chunks (id, doc_id, project_id, content) VALUES ('C1','D1','P1','chunk')")
    db.execute("INSERT INTO test_stories (id, project_id, code, title, created_at) VALUES ('S1','P1','S1','Story',?)", (NOW,))
    db.execute("INSERT INTO test_scenarios (id, story_id, code, title, created_at) VALUES ('SC1','S1','SC1','Scenario',?)", (NOW,))
    db.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json, updated_at)"
        " VALUES ('TC1','SC1','TC1','Case','functional','High','{}',?)",
        (NOW,),
    )
    db.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, created_at)"
        " VALUES ('R1','P1','TC1','playwright','PENDING',?)",
        (NOW,),
    )
    db.execute(
        "INSERT INTO healing_patches (id, run_id, case_id, confidence, loop_tier, unified_diff, created_at)"
        " VALUES ('H1','R1','TC1',0.9,'RUN_LOOP_065','diff',?)",
        (NOW,),
    )
    db.commit()
    db.execute("DELETE FROM projects WHERE id='P1'")
    for table, row_id in [
        ("source_documents", "D1"),
        ("document_chunks", "C1"),
        ("test_stories", "S1"),
        ("test_scenarios", "SC1"),
        ("test_cases", "TC1"),
        ("execution_runs", "R1"),
        ("healing_patches", "H1"),
    ]:
        assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE id=?", (row_id,)).fetchone()[0] == 0

    # execution_runs.case_id is ON DELETE SET NULL; healing_patches.case_id cascades
    db.execute("INSERT INTO projects (id, name, created_at, updated_at) VALUES ('P2','P2',?,?)", (NOW, NOW))
    db.execute("INSERT INTO test_stories (id, project_id, code, title, created_at) VALUES ('S2','P2','S2','Story',?)", (NOW,))
    db.execute("INSERT INTO test_scenarios (id, story_id, code, title, created_at) VALUES ('SC2','S2','SC2','Scenario',?)", (NOW,))
    db.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json, updated_at)"
        " VALUES ('TC2','SC2','TC2','Case','functional','High','{}',?)",
        (NOW,),
    )
    db.execute(
        "INSERT INTO execution_runs (id, project_id, case_id, runner_type, status, created_at)"
        " VALUES ('R2','P2','TC2','playwright','PENDING',?)",
        (NOW,),
    )
    db.execute(
        "INSERT INTO healing_patches (id, run_id, case_id, confidence, loop_tier, unified_diff, created_at)"
        " VALUES ('H2','R2','TC2',0.9,'RUN_LOOP_065','diff',?)",
        (NOW,),
    )
    db.commit()
    db.execute("DELETE FROM test_cases WHERE id='TC2'")
    row = db.execute("SELECT case_id FROM execution_runs WHERE id='R2'").fetchone()
    assert row is not None and row[0] is None
    assert db.execute("SELECT COUNT(*) FROM healing_patches WHERE id='H2'").fetchone()[0] == 0


def test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero(db):
    db.execute("INSERT INTO projects (id, name, created_at, updated_at) VALUES ('P1','P1',?,?)", (NOW, NOW))
    db.execute(
        "INSERT INTO source_documents (id, project_id, title, source_type, created_at)"
        " VALUES ('D1','P1','Doc','markdown',?)",
        (NOW,),
    )
    db.execute("INSERT INTO document_chunks (id, doc_id, project_id, content) VALUES ('C1','D1','P1','chunk')")
    db.execute("INSERT INTO test_stories (id, project_id, code, title, created_at) VALUES ('S1','P1','S1','Story',?)", (NOW,))
    db.execute("INSERT INTO test_scenarios (id, story_id, code, title, created_at) VALUES ('SC1','S1','SC1','Scenario',?)", (NOW,))
    db.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json, updated_at)"
        " VALUES ('TC1','SC1','TC1','Case','functional','High','{}',?)",
        (NOW,),
    )
    db.commit()
    assert db.execute("SELECT target_framework FROM projects WHERE id='P1'").fetchone()[0] == "playwright-python"
    assert db.execute("SELECT token_estimate FROM document_chunks WHERE id='C1'").fetchone()[0] == 0
    row = db.execute(
        "SELECT binding_status, review_flag, last_run_status FROM test_cases WHERE id='TC1'"
    ).fetchone()
    assert row == ("UNBOUND", "VERIFIED", "PENDING")
