"""F-027 error-flow oracle — a failing ladder step, and the atomicity promise.

``test_f027_project_lifecycle.py`` pins the happy upgrade, the newer-than-build
refusal and the no-op re-run. Here we pin what a *failing* step leaves behind.

Findings on this revision (d7b8c433):

* GREEN — the version bump never commits: ``user_version`` stays at the last
  fully-applied value, which is what the lean spec's error flow requires.
* CLOSED — M-009-F027-01 was fixed by QA's relocation wave. Each ladder step
  now runs inside ``BEGIN IMMEDIATE`` … ``PRAGMA user_version`` … ``COMMIT``
  (``migrations.py:108-118``), so a raising step rolls its DDL back together
  with the version bump, and the retry rebuilds the real ``task_steps``
  (``_v1_task_steps``:62-75) instead of accepting the partial one. The two
  former xfail markers are plain tests now: a regression re-FAILS them instead
  of turning them back into XFAIL, so the closure keeps a standing guard.
  Reproduce: ``pytest tests/test/acceptance/test_f027_migration_rollback.py -q``
  (3 passed).
* Ladder head — M-010 added the v2 site-model step, so the retry below walks
  v1 *and* v2; every version assertion reads ``migrations.SCHEMA_VERSION``
  instead of a literal, and no step of the ladder is skipped.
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


def test_a_step_that_raises_rolls_back_its_ddl_too(tmp_path, monkeypatch):
    conn = open_connection(tmp_path / "atomic.db")
    initialize_schema(conn)
    monkeypatch.setitem(migrations._LADDER, 1, _crash_inside_v1)
    with pytest.raises(RuntimeError, match="simulated crash"):
        migrations.migrate(conn)
    assert conn.in_transaction is False, "the DDL already committed on its own"
    assert "task_steps" not in _tables(conn), "partial DDL must not survive the rollback"
    conn.close()


def test_a_retry_after_a_crash_rebuilds_the_real_task_steps_schema(tmp_path, monkeypatch):
    conn = open_connection(tmp_path / "retry.db")
    initialize_schema(conn)
    original = migrations._LADDER[1]
    monkeypatch.setitem(migrations._LADDER, 1, _crash_inside_v1)
    with pytest.raises(RuntimeError, match="simulated crash"):
        migrations.migrate(conn)

    monkeypatch.setitem(migrations._LADDER, 1, original)
    # The retry walks the whole ladder, so it must reach the CURRENT head (the
    # v2 site-model step ships in the same ladder), never a retired literal.
    assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
    assert migrations.current_version(conn) == migrations.SCHEMA_VERSION
    columns = {row[1] for row in conn.execute("PRAGMA table_info(task_steps)").fetchall()}
    assert columns == {
        "run_id", "step_index", "step_name", "state", "attempt", "checkpoint", "updated_at",
    }, "the retry must reach the real schema, not leave the partial one"
    conn.close()
