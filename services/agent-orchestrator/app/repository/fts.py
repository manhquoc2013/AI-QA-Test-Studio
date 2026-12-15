"""FTS5 maintenance: explicit ops only, never inside a queued write op (§13:583).

The caller is responsible for running these on a dedicated maintenance
connection (design-plan:26); these functions only execute the rebuild/optimize
statement on the connection they are given.
"""
from __future__ import annotations

import sqlite3

_ALLOWED = frozenset({"rebuild", "optimize"})


def quote_match_query(query: str) -> str:
    """Turn user text into a safe FTS5 MATCH query (each token quoted)."""
    tokens = str(query or "").split()
    if not tokens:
        return ""
    return " ".join('"' + token.replace('"', '""') + '"' for token in tokens)


def _maintenance(conn: sqlite3.Connection, command: str) -> None:
    if command not in _ALLOWED:  # fixed vocabulary, never user input
        raise ValueError(f"unknown FTS5 maintenance command: {command!r}")
    conn.execute(
        f"INSERT INTO document_chunks_fts(document_chunks_fts) VALUES('{command}')"
    )
    conn.commit()


def rebuild_fts(conn: sqlite3.Connection) -> None:
    """Rebuild the FTS5 index from scratch on the given connection."""
    _maintenance(conn, "rebuild")


def optimize_fts(conn: sqlite3.Connection) -> None:
    """Merge the FTS5 index into a single segment on the given connection."""
    _maintenance(conn, "optimize")
