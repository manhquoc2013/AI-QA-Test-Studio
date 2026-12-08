"""Ordered schema ladder over ``PRAGMA user_version`` (F-027, module M-008).

M-002 shipped the base schema (``app/storage/db.py``); this module evolves a
database that already exists on disk. Every step runs as its own transaction:
the DDL and the version bump commit together, so a crash mid-ladder leaves the
database at the last version that fully applied — never at a half-created one.

Ladder:

- v0 → v1: ``task_steps``, the orchestrator's durable step checkpoint table
  (F-028). Both DONE-skip and resume read this table, so it must exist before
  an orchestrator run starts.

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


def _v1_task_steps(conn: sqlite3.Connection) -> None:
    conn.execute(_TASK_STEPS_V1)


#: version → the step that reaches it. Ordered ladder, one entry per version.
_LADDER: dict[int, Callable[[sqlite3.Connection], None]] = {1: _v1_task_steps}


def current_version(conn: sqlite3.Connection) -> int:
    """The database's ``user_version`` (0 for a pre-ladder database)."""
    row = conn.execute("PRAGMA user_version").fetchone()
    return int(row[0]) if row is not None else 0


def migrate(conn: sqlite3.Connection) -> int:
    """Run every pending step in order; returns the version reached."""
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
