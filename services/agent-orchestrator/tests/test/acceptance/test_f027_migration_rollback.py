"""F-027 error-flow oracle — a failing ladder step, and the atomicity promise.

``test_f027_project_lifecycle.py`` pins the happy upgrade, the newer-than-build
refusal and the no-op re-run. Here we pin what a *failing* step leaves behind.

Findings on this revision (7d69abd83):

* GREEN — the version bump never commits: ``user_version`` stays at the last
  fully-applied value, which is what the lean spec's error flow requires.
* DEFECT M-009-F027-01 (xfailed below) — ``migrations.py:4-6`` and ``:56-77``
  promise "the DDL and the version bump commit together", but CPython's sqlite3
  legacy transaction control only opens a transaction for DML, so ``CREATE
  TABLE`` autocommits before the ``PRAGMA user_version`` bump. Worse, the retry
  runs ``CREATE TABLE IF NOT EXISTS``, which silently accepts the partial table
  and bumps to v1: the database is then permanently at v1 with an unusable
  ``task_steps`` (only ``run_id``), with no error and no path back.
  Fix direction: wrap each step in an explicit ``BEGIN IMMEDIATE``/``SAVEPOINT``
  and/or verify the schema after the bump. Both xfail tests turn green then.
  Reproduce: ``pytest tests/acceptance/test_f027_migration_rollback.py -q``
  (2 xfailed, 1 passed).
"""
from __future__ import annotations

import pytest

from app.storage import initialize_schema, open_connection
from app.storage import migrations


def _tables(conn) -> set[str]:
    return {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }


def _crash_inside_v1(conn) -> None:
    # Same shape as the real v1 step, then a crash before the bump can commit.
    conn.execute("CREATE TABLE task_steps (run_id TEXT)")
    raise RuntimeError("simulated crash inside v0 -> v1")


def test_a_failing_step_keeps_the_last_applied_version(tmp_path, monkeypatch):
    conn = open_connection(tmp_path / "version.db")
    initialize_schema(conn)
    monkeypatch.setitem(migrations._LADDER, 1, _crash_inside_v1)
    with pytest.raises(RuntimeError, match="simulated crash"):
        migrations.migrate(conn)
    assert migrations.current_version(conn) == 0, "the version bump must not commit"
    conn.close()


@pytest.mark.xfail(
    reason=(
        "M-009-F027-01: sqlite3 legacy transaction control autocommits DDL, so a "
        "step's partial DDL survives the rollback although migrations.py:4-6 and "
        ":56-77 promise DDL + version bump commit together"
    ),
    strict=False,
)
def test_a_step_that_raises_rolls_back_its_ddl_too(tmp_path, monkeypatch):
    conn = open_connection(tmp_path / "atomic.db")
    initialize_schema(conn)
    monkeypatch.setitem(migrations._LADDER, 1, _crash_inside_v1)
    with pytest.raises(RuntimeError, match="simulated crash"):
        migrations.migrate(conn)
    assert conn.in_transaction is False, "the DDL already committed on its own"
    assert "task_steps" not in _tables(conn), "partial DDL must not survive the rollback"
    conn.close()


@pytest.mark.xfail(
    reason=(
        "M-009-F027-01: CREATE TABLE IF NOT EXISTS accepts the partial task_steps "
        "left by the crash, so the retry reaches v1 with a wrong schema"
    ),
    strict=False,
)
def test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema(tmp_path, monkeypatch):
    conn = open_connection(tmp_path / "retry.db")
    initialize_schema(conn)
    original = migrations._LADDER[1]
    monkeypatch.setitem(migrations._LADDER, 1, _crash_inside_v1)
    with pytest.raises(RuntimeError, match="simulated crash"):
        migrations.migrate(conn)

    monkeypatch.setitem(migrations._LADDER, 1, original)
    assert migrations.migrate(conn) == migrations.SCHEMA_VERSION == 1
    columns = {row[1] for row in conn.execute("PRAGMA table_info(task_steps)").fetchall()}
    assert columns == {
        "run_id", "step_index", "step_name", "state", "attempt", "checkpoint", "updated_at",
    }, "the retry must reach the real schema, not leave the partial one"
    conn.close()
