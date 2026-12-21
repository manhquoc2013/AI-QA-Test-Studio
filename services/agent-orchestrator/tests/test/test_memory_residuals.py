"""M-023 / F-081 residual regression tests (M-023 L-1/R1, R2, R3).

Closure evidence for the non-blocking findings recorded in
``docs/modules/M-023-context-memory/issues/RESIDUAL-p7-debt.md``:

* L-1 / R1 — a deeply nested JSON body is refused 422 ``INVALID_ARGS`` with zero
  rows changed instead of surfacing an uncaught ``RecursionError`` (500).
* R2 — ``DELETE /memories/{id}`` and ``POST /memories/{id}/feedback`` gate on the
  owning project's ``memory.enabled``; an absent row resolves to the global layer.
* R3 — a direct ``MemoryStore(conn)`` write refuses an open caller transaction
  with ``RuntimeError`` and leaves the caller's transaction and rows intact.
"""
from __future__ import annotations

import json
import secrets
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pytest
from fastapi.testclient import TestClient

from app.memory import MemoryStore, read_enabled
from app.storage import initialize_schema, migrations, open_connection

TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
PROJECT_ID = "proj-f081"
OTHER_PROJECT = "proj-f081-other"
ENABLED_KEY = "memory.enabled"
PAST = "2020-01-01T00:00:00Z"


# -- helpers (mirroring tests/test/test_project_memory.py) -------------------


def _fresh_db(tmp_path: Path, name: str = "memory.db") -> tuple[sqlite3.Connection, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / name
    conn = open_connection(path)
    initialize_schema(conn)
    migrations.migrate(conn)
    for project_id in (PROJECT_ID, OTHER_PROJECT):
        conn.execute(
            "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
            " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
            (project_id, project_id),
        )
    conn.commit()
    return conn, path


@contextmanager
def _client(
    tmp_path: Path, name: str = "memory.db"
) -> Iterator[tuple[sqlite3.Connection, Path, Any, TestClient]]:
    from app.api.server import SHIPPED_SETTING_KEYS, create_app

    conn, path = _fresh_db(tmp_path, name)
    app = create_app(connection=conn, token=TOKEN, settings_keys=SHIPPED_SETTING_KEYS)
    client = TestClient(app)
    try:
        with client:
            yield conn, path, app, client
    finally:
        conn.close()


def _put_setting(
    client: TestClient,
    key: str,
    value: Any,
    *,
    rev: int = 0,
    scope: str = "global",
    scope_id: str = "",
) -> Any:
    return client.put(
        f"/settings/{key}",
        headers=HEADERS,
        json={"scope": scope, "scope_id": scope_id, "value": value, "if_revision": rev},
    )


def _set_setting(
    client: TestClient,
    key: str,
    value: Any,
    *,
    rev: int = 0,
    scope: str = "global",
    scope_id: str = "",
) -> None:
    response = _put_setting(client, key, value, rev=rev, scope=scope, scope_id=scope_id)
    assert response.status_code == 200, (
        f"PUT /settings/{key}={value!r} refused: {response.status_code} {response.text}"
    )


def _post(client: TestClient, project_id: str, body: Any) -> Any:
    return client.post(f"/projects/{project_id}/memories", headers=HEADERS, json=body)


def _code(response: Any) -> str | None:
    try:
        body = response.json()
    except Exception:
        return None
    if isinstance(body, dict):
        detail = body.get("detail")
        if isinstance(detail, dict) and isinstance(detail.get("code"), str):
            return detail["code"]
        if isinstance(body.get("code"), str):
            return body["code"]
    return None


def _memory_obj(body: Any) -> dict[str, Any]:
    if isinstance(body, dict):
        if "id" in body and "project_id" in body:
            return body
        for key in ("memory", "item", "row"):
            value = body.get(key)
            if isinstance(value, dict) and "id" in value:
                return value
    pytest.fail(f"response contains no memory row: {body!r}", pytrace=False)


def _as_dict(row: Any) -> dict[str, Any]:
    if isinstance(row, dict):
        return dict(row)
    if hasattr(row, "keys"):
        return {str(key): row[key] for key in row.keys()}
    return dict(row)


def _db_rows(
    conn: sqlite3.Connection, project_id: str | None = None
) -> list[dict[str, Any]]:
    if project_id is None:
        rows = conn.execute("SELECT * FROM project_memories").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM project_memories WHERE project_id = ?", (project_id,)
        ).fetchall()
    return [_as_dict(row) for row in rows]


def _fts_count(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) FROM project_memories_fts").fetchone()
    return int(row[0])


# --------------------------------------------------------------------------- L-1 / R1


def test_f081_l1_r1_deeply_nested_json_body_is_422_invalid_args_with_zero_rows_changed(
    tmp_path: Path,
) -> None:
    """M-023 L-1/R1: nested JSON is 422 INVALID_ARGS, not an uncaught RecursionError."""
    nested = "[" * 5000 + "]" * 5000
    with pytest.raises(RecursionError):
        json.loads(nested)

    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        baseline = _post(client, PROJECT_ID, {"kind": "fact", "content": "baseline memory row"})
        assert baseline.status_code == 201, baseline.text
        rows_before = _db_rows(conn)
        fts_before = _fts_count(conn)

        response = client.post(
            f"/projects/{PROJECT_ID}/memories",
            headers={**HEADERS, "Content-Type": "application/json"},
            content=nested.encode("utf-8"),
        )

        assert response.status_code == 422, response.text
        assert _code(response) == "INVALID_ARGS", response.text
        assert _db_rows(conn) == rows_before
        assert _fts_count(conn) == fts_before


# --------------------------------------------------------------------------- R2


def test_f081_r2_project_scope_enabled_gates_delete_feedback_by_owner_project(
    tmp_path: Path,
) -> None:
    """M-023 R2: project-scope enable opens create/DELETE/feedback; unknown id is global."""
    with _client(tmp_path) as (conn, _path, app, client):
        _set_setting(client, ENABLED_KEY, True, scope="project", scope_id=PROJECT_ID)
        assert read_enabled(app.state.settings) is False, "global layer must stay off"

        created = _post(
            client, PROJECT_ID, {"kind": "fact", "content": "project scoped memory to delete"}
        )
        assert created.status_code == 201, created.text
        delete_id = _memory_obj(created.json())["id"]

        deleted = client.delete(f"/memories/{delete_id}", headers=HEADERS)
        assert deleted.status_code == 200, deleted.text
        assert _db_rows(conn, PROJECT_ID) == []

        second = _post(
            client, PROJECT_ID, {"kind": "fact", "content": "project scoped feedback memory"}
        )
        assert second.status_code == 201, second.text
        feedback_id = _memory_obj(second.json())["id"]

        feedback = client.post(
            f"/memories/{feedback_id}/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert feedback.status_code == 200, feedback.text
        row = _memory_obj(feedback.json())
        assert row["confidence"] == 6 and row["use_count"] == 1

        # An absent row names no project, so gating resolves the global layer (off).
        unknown_delete = client.delete("/memories/no-such-memory", headers=HEADERS)
        assert unknown_delete.status_code == 403, unknown_delete.text
        assert _code(unknown_delete) == "MEMORY_DISABLED"

        unknown_feedback = client.post(
            "/memories/no-such-memory/feedback", headers=HEADERS, json={"helpful": True}
        )
        assert unknown_feedback.status_code == 403, unknown_feedback.text
        assert _code(unknown_feedback) == "MEMORY_DISABLED"

        # A different project has no project-scope enable and inherits global (off).
        other = _post(client, OTHER_PROJECT, {"kind": "fact", "content": "other project memory"})
        assert other.status_code == 403, other.text
        assert _code(other) == "MEMORY_DISABLED"


# --------------------------------------------------------------------------- R3


def test_f081_r3_direct_store_write_refuses_open_caller_transaction_and_leaves_it_intact(
    tmp_path: Path,
) -> None:
    """M-023 R3: direct MemoryStore write raises RuntimeError inside a caller transaction."""
    with _client(tmp_path) as (conn, _path, _app, client):
        _set_setting(client, ENABLED_KEY, True)
        store = MemoryStore(conn)
        due_row, due_created = store.create(
            PROJECT_ID, "fact", "due memory for open transaction test", expires_at=PAST
        )
        keep_row, keep_created = store.create(
            PROJECT_ID, "fact", "kept memory for open transaction test"
        )
        assert due_created and keep_created
        assert conn.in_transaction is False

        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES ('proj-open-tx', 'open tx marker',"
            " '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
        )
        assert conn.in_transaction is True

        with pytest.raises(RuntimeError) as sweep_exc:
            store.sweep(PROJECT_ID)
        assert "idle caller connection" in str(sweep_exc.value)
        assert conn.in_transaction is True
        assert (
            conn.execute("SELECT id FROM projects WHERE id = 'proj-open-tx'").fetchone()
            is not None
        ), "caller's uncommitted row must survive the refused sweep"
        due_status = conn.execute(
            "SELECT status FROM project_memories WHERE id = ?", (due_row["id"],)
        ).fetchone()
        assert due_status["status"] == "active"

        with pytest.raises(RuntimeError) as delete_exc:
            store.delete(keep_row["id"])
        assert "idle caller connection" in str(delete_exc.value)
        assert conn.in_transaction is True
        assert (
            conn.execute(
                "SELECT id FROM project_memories WHERE id = ?", (keep_row["id"],)
            ).fetchone()
            is not None
        ), "the refused delete must not remove the row"
        assert (
            conn.execute("SELECT id FROM projects WHERE id = 'proj-open-tx'").fetchone()
            is not None
        )

        conn.rollback()
        assert conn.in_transaction is False
        assert (
            conn.execute("SELECT id FROM projects WHERE id = 'proj-open-tx'").fetchone()
            is None
        )
        assert {row["id"] for row in _db_rows(conn, PROJECT_ID)} == {
            due_row["id"],
            keep_row["id"],
        }

        # Once the caller settles its transaction the store works again.
        assert store.sweep(PROJECT_ID) == 1
        assert store.delete(keep_row["id"])["deleted"] is True
        remaining = {row["id"]: row["status"] for row in _db_rows(conn, PROJECT_ID)}
        assert remaining == {due_row["id"]: "expired"}
