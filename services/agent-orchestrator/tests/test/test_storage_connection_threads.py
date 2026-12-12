"""One connection, many threads: overlapping statements must not raise.

The API shares a single connection between FastAPI's worker threads.
``check_same_thread=False`` allows that, but SQLite still refuses two threads
*inside* one connection at the same time — it surfaced in the running service as
``sqlite3.InterfaceError: bad parameter or other API misuse`` on ``GET /settings``
(a 500 in the log, app/settings/resolve.py reading the layer rows).

This pins the fix at the layer where the defect lives: the connection returned by
``open_connection`` serialises its statements.
"""
from __future__ import annotations

import threading

from app.storage import open_connection
from app.storage.db import initialize_schema

WORKERS = 8
ROUNDS = 40


def test_overlapping_statements_on_one_connection_never_raise(tmp_path):
    conn = open_connection(tmp_path / "threads.db")
    initialize_schema(conn)
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            for _ in range(ROUNDS):
                conn.execute("SELECT COUNT(*) FROM projects").fetchall()
                conn.execute("SELECT name FROM sqlite_master").fetchall()
        except BaseException as exc:  # noqa: BLE001 - recorded, then asserted
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(WORKERS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    conn.close()

    assert errors == [], f"concurrent statements raised: {errors!r}"


def test_a_write_and_a_read_do_not_interleave(tmp_path):
    """The writer queue and a reader share the connection too."""
    conn = open_connection(tmp_path / "mixed.db")
    initialize_schema(conn)
    errors: list[BaseException] = []

    def reader() -> None:
        try:
            for _ in range(ROUNDS):
                conn.execute("SELECT id, name FROM projects").fetchall()
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    def writer() -> None:
        try:
            for index in range(ROUNDS):
                conn.execute(
                    "INSERT OR REPLACE INTO projects"
                    " (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (
                        f"P{index}",
                        f"project {index}",
                        "2026-12-12T00:00:00Z",
                        "2026-12-12T00:00:00Z",
                    ),
                )
                conn.commit()
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=reader) for _ in range(WORKERS - 1)]
    threads.append(threading.Thread(target=writer))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    conn.close()

    assert errors == [], f"mixed read/write raised: {errors!r}"
