"""F-005 acceptance oracles — single-writer queue & FTS5 rebuild separation (§13, §3, §11, §12).

Wave 1: authored from the spec before implementation; expected red until app.repository ships.
"""
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.models.sop import SopArtifact
from app.repository.fts import optimize_fts, rebuild_fts
from app.repository.queue import SingleWriterQueue
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from spec_data import make_artifact, seed_project


def _bump_counter(db_path):
    """Read-modify-write on its own connection: loses updates unless calls are serialized."""
    conn = open_connection(db_path)
    try:
        (value,) = conn.execute("SELECT value FROM counters WHERE id=1").fetchone()
        conn.execute("UPDATE counters SET value=? WHERE id=1", (value + 1,))
        conn.commit()
        return value + 1
    finally:
        conn.close()


def test_ac1_queue_serializes_concurrent_writes_no_lost_update(tmp_path):
    db_path = str(tmp_path / "ac1.db")
    conn = open_connection(db_path)
    initialize_schema(conn)
    conn.execute("CREATE TABLE counters (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
    conn.execute("INSERT INTO counters (id, value) VALUES (1, 0)")
    conn.commit()
    conn.close()

    queue = SingleWriterQueue()
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(queue.submit, _bump_counter, db_path) for _ in range(8)]
        results = [future.result() for future in futures]

    conn = open_connection(db_path)
    try:
        assert conn.execute("SELECT value FROM counters WHERE id=1").fetchone()[0] == 8
    finally:
        conn.close()
    assert sorted(results) == list(range(1, 9))  # every op saw the previous value: no interleaving


def test_ac2_write_path_never_rebuilds_or_optimizes_fts5(tmp_path):
    conn = open_connection(tmp_path / "ac2.db")
    initialize_schema(conn)
    seed_project(conn, "P")
    repo = Repository(conn)

    statements = []
    conn.set_trace_callback(statements.append)
    repo.save_artifact(SopArtifact.model_validate(make_artifact("P", [("ST-1", [("SC-1", ["TC-01", "TC-02"])])])))
    conn.set_trace_callback(None)
    write_sql = " ".join(s.lower() for s in statements)
    assert "into test_cases" in write_sql  # instrument saw the write path (non-vacuous)
    assert "document_chunks_fts(document_chunks_fts" not in write_sql  # no rebuild, no optimize

    statements.clear()
    conn.set_trace_callback(statements.append)
    rebuild_fts(conn)
    optimize_fts(conn)
    conn.set_trace_callback(None)
    maintenance_sql = " ".join(s.lower() for s in statements)
    assert "rebuild" in maintenance_sql and "optimize" in maintenance_sql  # control: separate ops DO issue them


def test_ac3_consecutive_batches_15_cases_each_all_persist(tmp_path):
    conn = open_connection(tmp_path / "ac3.db")
    initialize_schema(conn)
    seed_project(conn, "P")
    repo = Repository(conn)
    batch1 = make_artifact("P", [("ST-B1", [("SC-B1", [f"TC-{i:03d}" for i in range(1, 16)])])])
    batch2 = make_artifact("P", [("ST-B2", [("SC-B2", [f"TC-{i:03d}" for i in range(101, 116)])])])
    repo.save_artifact(SopArtifact.model_validate(batch1))
    repo.save_artifact(SopArtifact.model_validate(batch2))  # second batch must not fail because of the first
    row = conn.execute(
        "SELECT COUNT(*), MIN(binding_status), MAX(binding_status) FROM test_cases"
    ).fetchone()
    assert row == (30, "UNBOUND", "UNBOUND")


def test_ac4_concurrent_batch_write_and_read_on_500_cases(tmp_path):
    db_path = tmp_path / "ac4.db"
    conn = open_connection(db_path)
    initialize_schema(conn)
    seed_project(conn, "P")
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at) VALUES ('ST-SEED','P','S','Seed',?)",
        (NOW := "2026-11-30T00:00:00Z",),
    )
    conn.execute(
        "INSERT INTO test_scenarios (id, story_id, code, title, created_at) VALUES ('SC-SEED','ST-SEED','S','Seed',?)",
        (NOW,),
    )
    for i in range(1, 501):
        conn.execute(
            "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority, payload_json, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (f"TC-SEED-{i:04d}", "SC-SEED", f"C{i}", f"Case {i}", "functional", "Medium", "{}", NOW),
        )
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 500
    assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000

    errors = []
    reads = []

    def write():
        try:
            writer_conn = open_connection(db_path)
            Repository(writer_conn).save_artifact(
                SopArtifact.model_validate(
                    make_artifact("P", [("ST-W", [("SC-W", [f"TC-W-{i:02d}" for i in range(1, 26)])])])
                )
            )
        except Exception as exc:  # any error turns the criterion red
            errors.append(exc)

    def read():
        try:
            reader_conn = open_connection(db_path)
            for _ in range(20):
                reads.append(reader_conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0])
        except Exception as exc:  # any error turns the criterion red
            errors.append(exc)

    writer = threading.Thread(target=write)
    reader = threading.Thread(target=read)
    writer.start()
    reader.start()
    writer.join(timeout=60)
    reader.join(timeout=60)
    assert not writer.is_alive() and not reader.is_alive()
    assert errors == []
    assert reads and all(count >= 500 for count in reads)
    assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 525


def test_ac5_fts_rebuild_failure_does_not_block_batch_write(tmp_path):
    conn = open_connection(tmp_path / "ac5.db")
    initialize_schema(conn)
    seed_project(conn, "P")
    repo = Repository(conn)
    repo.save_artifact(SopArtifact.model_validate(make_artifact("P", [("ST-1", [("SC-1", ["TC-A1", "TC-A2"])])])))

    conn.execute("DROP TABLE document_chunks_fts")
    conn.commit()
    with pytest.raises(sqlite3.Error):
        rebuild_fts(conn)

    repo.save_artifact(
        SopArtifact.model_validate(make_artifact("P", [("ST-2", [("SC-2", ["TC-B1", "TC-B2"])])]))
    )  # batch write must still succeed
    assert conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()[0] == 4
