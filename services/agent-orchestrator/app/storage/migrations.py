"""Ordered schema ladder over ``PRAGMA user_version`` (F-027, module M-009).

M-002 shipped the base schema (``app/storage/db.py``); this module evolves a
database that already exists on disk. Every step runs as its own **explicit**
transaction (DR-4): ``BEGIN IMMEDIATE`` … DDL … ``PRAGMA user_version`` …
``COMMIT``, so the DDL and the version bump commit together and a raise rolls
both back. CPython's legacy sqlite3 control autocommits DDL, which is why the
step opens the transaction itself instead of relying on the implicit BEGIN
around DML only (defect M-009-F027-01: a crash inside v1 used to strand a
partial ``task_steps`` at v0).

Ladder:

- v0 → v1: ``task_steps``, the orchestrator's durable step checkpoint table
  (F-028). Both DONE-skip and resume read this table, so it must exist before
  an orchestrator run starts. A wrong-shaped ``task_steps`` found at v0 is a
  strand from the pre-atomic ladder and is rebuilt, never blessed at v1.

``migrate`` is idempotent and additive: running it at v1 does nothing.
"""
from __future__ import annotations

import sqlite3
from typing import Callable

#: Highest version this build knows how to reach.
SCHEMA_VERSION = 1

# Brief DDL plus two integrity clauses the ladder needs: NOT NULL on the keys a
# step row is meaningless without, and ON DELETE CASCADE so dropping a project
# (which drops its execution_runs) cannot be blocked by leftover step rows.
_TASK_STEPS_V1 = (
    "CREATE TABLE IF NOT EXISTS task_steps ("
    " run_id TEXT NOT NULL,"
    " step_index INTEGER NOT NULL,"
    " step_name TEXT NOT NULL,"
    " state TEXT NOT NULL CHECK(state IN"
    " ('PENDING','RUNNING','DONE','FAILED','CANCELLED')),"
    " attempt INTEGER DEFAULT 0,"
    " checkpoint TEXT,"
    " updated_at TEXT,"
    " PRIMARY KEY(run_id, step_index),"
    " FOREIGN KEY(run_id) REFERENCES execution_runs(id) ON DELETE CASCADE)"
)

#: The exact columns v1 guarantees — resume/cancel read every one of them.
_TASK_STEPS_V1_COLUMNS: tuple[str, ...] = (
    "run_id",
    "step_index",
    "step_name",
    "state",
    "attempt",
    "checkpoint",
    "updated_at",
)


def _column_names(conn: sqlite3.Connection, table: str) -> tuple[str, ...]:
    return tuple(row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall())


def _v1_task_steps(conn: sqlite3.Connection) -> None:
    """Create ``task_steps``; repair a partial table stranded by a pre-atomic v0."""
    existing = _column_names(conn, "task_steps")
    if existing and set(existing) != set(_TASK_STEPS_V1_COLUMNS):
        # Reachable only at user_version 0: migrate() dispatches v0 -> v1, so a
        # wrong-shaped table here is the M-009-F027-01 strand, not a shipped
        # shape. Rebuild it — a partial table cannot answer a resume.
        conn.execute("DROP TABLE task_steps")
    conn.execute(_TASK_STEPS_V1)
    columns = _column_names(conn, "task_steps")
    if set(columns) != set(_TASK_STEPS_V1_COLUMNS):
        raise RuntimeError(
            f"task_steps has columns {columns!r}, expected {_TASK_STEPS_V1_COLUMNS!r}"
        )


#: version → the step that reaches it. Ordered ladder, one entry per version.
_LADDER: dict[int, Callable[[sqlite3.Connection], None]] = {1: _v1_task_steps}


def current_version(conn: sqlite3.Connection) -> int:
    """The database's ``user_version`` (0 for a pre-ladder database)."""
    row = conn.execute("PRAGMA user_version").fetchone()
    return int(row[0]) if row is not None else 0


def migrate(conn: sqlite3.Connection) -> int:
    """Run every pending step in order; returns the version reached.

    Each step is one explicit transaction (DR-4): a raise rolls the DDL and the
    version bump back together, so the retry starts from the last good version.
    The caller's connection must be idle — a step cannot own a transaction the
    caller already opened.
    """
    if conn.in_transaction:
        raise RuntimeError("migrate() requires an idle connection; commit or roll back first")
    version = current_version(conn)
    if version > SCHEMA_VERSION:
        raise RuntimeError(
            f"database schema v{version} is newer than this build (v{SCHEMA_VERSION})"
        )
    while version < SCHEMA_VERSION:
        target = version + 1
        step = _LADDER.get(target)
        if step is None:  # unreachable while the ladder is contiguous
            raise RuntimeError(f"no migration registered for v{target}")
        # BEGIN IMMEDIATE makes the DDL transactional: without it sqlite3's
        # legacy control autocommits each CREATE and a failed step strands it.
        conn.execute("BEGIN IMMEDIATE")
        try:
            step(conn)
            # PRAGMA cannot take a bound parameter; target is our own int.
            conn.execute(f"PRAGMA user_version = {target}")
        except Exception:
            conn.rollback()
            raise
        conn.commit()
        version = target
    return version
