"""Unit tests for M-002 core storage: queue, connection PRAGMAs, schema, repository.

Runs directly under tests/ beside the acceptance suite; exercises the real
app.storage / app.repository / app.models seams.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from app.models.sop import SopArtifact
from app.repository.fts import optimize_fts, rebuild_fts
from app.repository.queue import SingleWriterQueue
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection

TABLES_41 = {
    "projects", "source_documents", "document_chunks", "document_chunks_fts",
    "test_stories", "test_scenarios", "test_cases",
    "execution_runs", "healing_patches",
}
NOW = "2026-11-30T00:00:00Z"


def _seed_project(conn, project_id="P"):
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, project_id, NOW, NOW),
    )
    conn.commit()


def _artifact(project_id, stories_spec):
    """Build a §4.2-shaped artifact dict: [(story_id, [(scenario_id, [case_id, ...]), ...]), ...]"""
    return {
        "sop_version": "1.0",
        "project_id": project_id,
        "stories": [
            {
                "story_id": story_id,
                "title": f"Story {story_id}",
                "scenarios": [
                    {
                        "scenario_id": scenario_id,
                        "title": f"Scenario {scenario_id}",
                        "test_cases": [
                            {
                                "case_id": case_id,
                                "title": f"Case {case_id}",
                                "objective": f"Objective {case_id}",
                                "test_type": "functional",
                                "priority": "High",
                                "preconditions": [],
                                "test_data": {},
                                "steps": [{"step_no": 1, "action": "Act",
                                           "input_data": "", "expected_result": "Ok"}],
                                "postconditions": [],
                            }
                            for case_id in case_ids
                        ],
                    }
                    for scenario_id, case_ids in scenarios
                ],
            }
            for story_id, scenarios in stories_spec
        ],
    }


def test_connection_pragmas_wal_sync_fk_busy(tmp_path):
    conn = open_connection(tmp_path / "t.db")
    try:
        initialize_schema(conn)
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert conn.execute("PRAGMA synchronous").fetchone()[0] == 1  # NORMAL
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
    finally:
        conn.close()


def test_schema_has_all_9_tables_and_fts_idempotent(tmp_path):
    conn = open_connection(tmp_path / "t.db")
    try:
        initialize_schema(conn)
        names = {
            r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
                " AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'document_chunks_fts_%'"
            )
        }
        assert names == TABLES_41
        initialize_schema(conn)  # idempotent re-init
        again = {
            r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
                " AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'document_chunks_fts_%'"
            )
        }
        assert again == TABLES_41
    finally:
        conn.close()


def test_single_writer_queue_serializes_concurrent_bumps_no_lost_update(tmp_path):
    db_path = str(tmp_path / "q.db")
    conn = open_connection(db_path)
    initialize_schema(conn)
    conn.execute("CREATE TABLE counters (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
    conn.execute("INSERT INTO counters (id, value) VALUES (1, 0)")
    conn.commit()
    conn.close()

    def bump(path):
        c = open_connection(path)
        try:
            value = c.execute("SELECT value FROM counters WHERE id=1").fetchone()[0]
            c.execute("UPDATE counters SET value=? WHERE id=1", (value + 1,))
            c.commit()
            return value + 1
        finally:
            c.close()

    queue = SingleWriterQueue()
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = [pool.submit(queue.submit, bump, db_path).result() for _ in range(8)]
    finally:
        queue.close()
    assert sorted(results) == list(range(1, 9))
    check = open_connection(db_path)
    try:
        assert check.execute("SELECT value FROM counters WHERE id=1").fetchone()[0] == 8
    finally:
        check.close()


def test_fts_maintenance_separated_from_write_path(tmp_path):
    db_path = tmp_path / "f.db"
    conn = open_connection(db_path)
    initialize_schema(conn)
    _seed_project(conn)
    write_statements = []
    conn.set_trace_callback(write_statements.append)
    Repository(conn).save_artifact(
        SopArtifact.model_validate(_artifact("P", [("ST-1", [("SC-1", ["TC-1"])])]))
    )
    conn.set_trace_callback(None)
    joined = " ".join(s.lower() for s in write_statements)
    assert "into test_cases" in joined  # non-vacuous: the write path was traced
    assert "document_chunks_fts(document_chunks_fts" not in joined  # no rebuild/optimize
    # maintenance runs on a dedicated connection, never inside a write op
    maint = open_connection(db_path)
    maint_statements = []
    maint.set_trace_callback(maint_statements.append)
    rebuild_fts(maint)
    optimize_fts(maint)
    maint.set_trace_callback(None)
    maint.close()
    maint_joined = " ".join(s.lower() for s in maint_statements)
    assert "rebuild" in maint_joined and "optimize" in maint_joined
    assert "rebuild" not in joined
    conn.close()
def test_concurrent_writers_no_database_locked_and_count_persists(tmp_path):
    db_path = tmp_path / "c.db"
    conn = open_connection(db_path)
    initialize_schema(conn)
    _seed_project(conn)
    conn.close()

    errors = []

    def write(i):
        c = open_connection(db_path)
        try:
            Repository(c).save_artifact(SopArtifact.model_validate(
                _artifact("P", [(f"ST-W{i}", [(f"SC-W{i}", [f"TC-W{i}-1", f"TC-W{i}-2"])])])
            ))
        except Exception as exc:  # any "database is locked" lands here
            errors.append(exc)
        finally:
            c.close()

    reads = []

    def read():
        c = open_connection(db_path)
        try:
            for _ in range(30):
                reads.append(c.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0])
        except Exception as exc:
            errors.append(exc)
        finally:
            c.close()

    with ThreadPoolExecutor(max_workers=7) as pool:
        futures = [pool.submit(write, i) for i in range(6)] + [pool.submit(read)]
        for future in futures:
            future.result()

    assert errors == []
    assert reads and all(count >= 0 for count in reads)
    check = open_connection(db_path)
    try:
        assert check.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 12
        assert check.execute(
            "SELECT MIN(binding_status), MAX(binding_status) FROM test_cases"
        ).fetchone() == ("UNBOUND", "UNBOUND")
    finally:
        check.close()


def test_repository_save_load_tree_and_unbound_default(tmp_path):
    conn = open_connection(tmp_path / "r.db")
    initialize_schema(conn)
    _seed_project(conn)
    repo = Repository(conn)
    try:
        spec = [("ST-A", [("SC-A1", ["TC-A11", "TC-A12"]), ("SC-A2", ["TC-A21"])]),
                ("ST-B", [("SC-B1", ["TC-B11"])])]
        payload = _artifact("P", spec)
        payload["stories"][0]["scenarios"][0]["test_cases"][0]["binding_status"] = "BOUND"
        summary = repo.save_artifact(SopArtifact.model_validate(payload))
        assert (summary.stories, summary.scenarios, summary.cases) == (2, 3, 4)
        # §11 GĐ1: persisted as UNBOUND even when the payload said BOUND
        assert conn.execute(
            "SELECT binding_status FROM test_cases WHERE id='TC-A11'"
        ).fetchone() == ("UNBOUND",)
        tree = repo.load_tree("P")
        stories = {story["id"]: story for story in tree["stories"]}
        assert set(stories) == {"ST-A", "ST-B"}
        scenarios_a = {scn["id"]: scn for scn in stories["ST-A"]["scenarios"]}
        assert set(scenarios_a) == {"SC-A1", "SC-A2"}
        assert all(scn["story_id"] == "ST-A" for scn in scenarios_a.values())
        assert {c["id"] for c in scenarios_a["SC-A1"]["cases"]} == {"TC-A11", "TC-A12"}
        assert all(c["scenario_id"] == "SC-A1" for c in scenarios_a["SC-A1"]["cases"])
        assert {c["id"] for c in scenarios_a["SC-A2"]["cases"]} == {"TC-A21"}
        assert {c["id"] for c in stories["ST-B"]["scenarios"][0]["cases"]} == {"TC-B11"}
    finally:
        repo.close()
        conn.close()


def test_repository_search_chunks_diacritic_insensitive(tmp_path):
    db_path = tmp_path / "s.db"
    conn = open_connection(db_path)
    initialize_schema(conn)
    _seed_project(conn)
    repo = Repository(conn)
    try:
        repo.add_document_chunks(
            {"id": "D1", "project_id": "P", "title": "Doc", "source_type": "markdown"},
            [{"id": "C1", "section_path": "/login",
              "content": "Tài khoản hợp lệ đang ở bước nhập mã OTP 6 chữ số"}],
        )
        maint = open_connection(db_path)  # dedicated maintenance connection
        rebuild_fts(maint)
        maint.close()
        hits = repo.search_chunks("P", "tai khoan", limit=10)  # diacritic-folded query
        assert any(hit["chunk_id"] == "C1" for hit in hits)
        assert all(hit["rank"] is not None for hit in hits)
        assert repo.search_chunks("P", "zzznoterm", limit=10) == []
    finally:
        repo.close()
        conn.close()
