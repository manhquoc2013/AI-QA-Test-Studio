"""Gap tests (full-system-review-20261217): single-writer transaction edge cases.

Exercises ``Repository.write_tx`` failure paths that the existing storage/queue
oracles do not: re-entrant ``write_tx`` from inside a writer callback, a
``BaseException`` escaping a write callback, and a commit failure.
"""
from __future__ import annotations

import sqlite3
import threading

import pytest

from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection


class _Fatal(BaseException):
    """A non-Exception BaseException (like SystemExit) raised inside a callback."""


def _schema(tmp_path, name: str, table: str) -> sqlite3.Connection:
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    conn.execute(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, note TEXT)")
    conn.commit()
    return conn


def test_write_tx_rolls_back_on_exception_and_queue_accepts_next_write(tmp_path):
    conn = _schema(tmp_path, "tx-rollback.db", "gap_rollback")
    repo = Repository(conn)
    try:
        def boom(txn):
            txn.execute("INSERT INTO gap_rollback(note) VALUES ('rolled-back')")
            raise RuntimeError("boom")

        with pytest.raises(RuntimeError):
            repo.write_tx(boom)
        assert conn.execute("SELECT COUNT(*) FROM gap_rollback").fetchone()[0] == 0
        repo.write_tx(
            lambda txn: txn.execute("INSERT INTO gap_rollback(note) VALUES ('kept')")
        )
        assert conn.execute("SELECT note FROM gap_rollback").fetchall() == [("kept",)]
    finally:
        repo.close()
        conn.close()


def test_write_tx_commit_failure_rolls_back_and_leaves_clean_state(tmp_path, monkeypatch):
    conn = _schema(tmp_path, "tx-commit.db", "gap_commit")
    repo = Repository(conn)
    original_commit = type(conn).commit
    state = {"calls": 0}

    def flaky_commit(self):
        state["calls"] += 1
        if state["calls"] == 1:
            raise sqlite3.OperationalError("disk full")
        return original_commit(self)

    monkeypatch.setattr(type(conn), "commit", flaky_commit)
    try:
        with pytest.raises(sqlite3.OperationalError):
            repo.write_tx(
                lambda txn: txn.execute("INSERT INTO gap_commit(note) VALUES ('partial')")
            )
        # Attribute read only: while the transaction is still open the connection
        # lock is held by the writer thread, so any execute/rollback here would block.
        assert not conn.in_transaction, "commit failure left the write transaction open"
        assert conn.execute("SELECT note FROM gap_commit").fetchall() == []
    finally:
        monkeypatch.undo()
        try:
            # Drain any open transaction on the writer thread itself.
            repo.write_tx(lambda txn: None)
        finally:
            repo.close()
            conn.close()


def test_nested_write_tx_from_writer_callback_does_not_deadlock(tmp_path):
    conn = _schema(tmp_path, "tx-nested.db", "gap_nested")
    repo = Repository(conn)
    outcome: dict[str, object] = {}

    def outer(txn):
        return repo.write_tx(lambda inner: 1)

    def run():
        try:
            outcome["value"] = repo.write_tx(outer)
        except BaseException as exc:  # noqa: BLE001 - record any refusal
            outcome["error"] = exc

    worker = threading.Thread(target=run, name="gap-nested-write", daemon=True)
    worker.start()
    worker.join(timeout=3.0)
    assert not worker.is_alive(), "nested write_tx deadlocked the single-writer queue"
    assert outcome.get("value") == 1 or isinstance(outcome.get("error"), Exception)
    # The queue must still serve writes afterwards (skipped when the thread hung).
    if not worker.is_alive():
        assert repo.write_tx(lambda txn: 2) == 2
        repo.close()
        conn.close()


def test_base_exception_in_write_callback_does_not_wedge_the_queue(tmp_path):
    conn = _schema(tmp_path, "tx-base-exc.db", "gap_base")
    repo = Repository(conn)
    outcome: dict[str, object] = {}

    def run():
        try:
            repo.write_tx(lambda txn: (_ for _ in ()).throw(_Fatal("fatal")))
        except BaseException as exc:  # noqa: BLE001 - record any refusal
            outcome["error"] = exc

    worker = threading.Thread(target=run, name="gap-base-exc", daemon=True)
    worker.start()
    worker.join(timeout=3.0)
    assert not worker.is_alive(), "BaseException in a write callback wedged the queue"

    done: dict[str, object] = {}

    def follow_up():
        try:
            done["value"] = repo.write_tx(lambda txn: 7)
        except BaseException as exc:  # noqa: BLE001 - record any refusal
            done["error"] = exc

    second = threading.Thread(target=follow_up, name="gap-base-followup", daemon=True)
    second.start()
    second.join(timeout=3.0)
    assert not second.is_alive(), "the single-writer queue stopped serving after the callback"
    assert done.get("value") == 7
    if not second.is_alive():
        repo.close()
        conn.close()
