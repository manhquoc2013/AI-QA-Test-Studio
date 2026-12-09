"""M-014 / F-051 acceptance oracle: the ``plugin_audit`` writer (C4, D4).

AC-F051-4: one row per blocked action / level override, columns
``plugin_id,event,target,decision,at``, a closed event enum, and fail-closed —
an audit write that fails refuses the action instead of running unwritten.

Security: T-01 (masked, bounded ``detail``), T-10 (100 denies write 100 rows;
re-entering from the single writer thread raises instead of deadlocking),
T-11 (``verify_triggers``).
"""
from __future__ import annotations

import importlib
import sqlite3
import threading

import pytest

from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate

EVENTS = {"loaded", "rejected", "override", "deny", "restart", "failed"}


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _db(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    return conn


def _writer(conn):
    audit = _ext("audit")
    repo = Repository(conn)
    return audit, audit.PluginAuditWriter(repo.write_tx), repo


def _rows(conn):
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM plugin_audit").fetchall()]
    finally:
        conn.row_factory = None


def _detail_column(conn):
    names = [row[1] for row in conn.execute("PRAGMA table_info(plugin_audit)")]
    matches = [name for name in names if name.startswith("detail")]
    assert matches, f"plugin_audit has no detail column: {names}"
    return matches[0]


def test_row_shape_and_append_failure_aborts_action(tmp_path):
    """AC-F051-4: pinned columns, closed enum, masked and bounded detail."""
    conn = _db(tmp_path)
    audit, writer, repo = _writer(conn)
    writer.append(
        "loaded",
        level="project",
        kind="rule",
        plugin_id="R-1",
        target="rules/r1.json",
        decision="allow",
        plugin_version="1.0.0",
    )
    writer.append(
        "deny",
        level="project",
        kind="rule",
        plugin_id="R-1",
        target="src/x.py",
        decision="deny",
        detail={"field": "password=hunter2", "reason_code": "scope"},
    )
    rows = _rows(conn)
    assert len(rows) == 2
    first, second = rows
    assert first["plugin_id"] == "R-1"
    assert first["event"] == "loaded" and first["event"] in EVENTS
    assert first["target"] == "rules/r1.json"
    assert second["decision"] == "deny"
    assert second["at"]
    detail = str(second[_detail_column(conn)])
    assert "hunter2" not in detail  # T-01: the value never lands in the audit
    assert len(detail) <= 512
    assert second["event"] in EVENTS
    if "event" in rows[0] and "decision" in rows[0]:
        assert first["decision"] in {"allow", "deny", "block", "loaded", "rejected", "override"}

    repo.close()  # fail-closed: a broken writer raises, it never drops the row
    with pytest.raises(Exception):
        writer.append(
            "deny",
            level="project",
            kind="rule",
            plugin_id="R-1",
            target="src/x.py",
            decision="deny",
        )
    assert len(_rows(conn)) == 2


def test_hundred_denies_write_hundred_rows(tmp_path):
    """T-10: deny is never deduped (100 denies => 100 rows)."""
    conn = _db(tmp_path)
    _, writer, _ = _writer(conn)
    for index in range(100):
        writer.append(
            "deny",
            level="project",
            kind="rule",
            plugin_id="R-1",
            target=f"tests/e{index}.py",
            decision="deny",
        )
    rows = _rows(conn)
    assert len(rows) == 100
    assert {row["event"] for row in rows} == {"deny"}


def test_append_once_dedupes_loaded_override_and_rejected_only(tmp_path):
    """C4: ``append_once`` covers loaded/override/rejected; deny always writes."""
    conn = _db(tmp_path)
    _, writer, _ = _writer(conn)
    for _ in range(3):
        writer.append_once(
            "loaded",
            level="project",
            kind="rule",
            plugin_id="R-1",
            target="rules/r1.json",
            decision="allow",
        )
    assert len(_rows(conn)) == 1
    for _ in range(2):
        writer.append(
            "deny",
            level="project",
            kind="rule",
            plugin_id="R-1",
            target="src/x.py",
            decision="deny",
        )
    assert len(_rows(conn)) == 3


def test_writer_thread_reentry_raises_not_deadlock(tmp_path):
    """T-10: appending from the single writer thread raises, never hangs."""
    conn = _db(tmp_path)
    audit, writer, repo = _writer(conn)
    outcome = {}

    def _inside_writer():
        try:
            repo.write_tx(
                lambda _conn: writer.append(
                    "loaded",
                    level="project",
                    kind="rule",
                    plugin_id="R-9",
                    target="rules/r9.json",
                    decision="allow",
                )
            )
        except BaseException as exc:  # noqa: BLE001 - the oracle records the type
            outcome["error"] = exc

    worker = threading.Thread(target=_inside_writer, daemon=True)
    worker.start()
    worker.join(10)
    assert not worker.is_alive(), "appending on the writer thread deadlocked"
    assert isinstance(outcome.get("error"), audit.AuditWriterReentered)


def test_verify_triggers_detects_missing_append_only_trigger(tmp_path):
    """T-11/R9: the load-time trigger check fails closed when one is gone."""
    conn = _db(tmp_path)
    _, writer, _ = _writer(conn)
    assert writer.verify_triggers() is True
    names = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'trigger' AND tbl_name = 'plugin_audit'"
        ).fetchall()
    ]
    assert len(names) == 2
    conn.execute(f'DROP TRIGGER "{names[0]}"')
    conn.commit()
    assert writer.verify_triggers() is False
