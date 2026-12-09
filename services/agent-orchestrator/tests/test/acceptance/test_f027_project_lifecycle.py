"""F-027 acceptance — project lifecycle + user_version ladder (module M-008).

Pins the two promises that outlive the process:

1. ``Repository.{create,get,list,update,delete}_project`` write through the
   single-writer queue with ISO-8601 UTC timestamps, and a deleted project
   takes its runs and step rows with it (FK ON DELETE CASCADE).
2. Storage survives: a file database reopened by a second process image still
   holds the project, and a v0 database (``user_version`` 0, base DDL only)
   walks the ladder from v0 to ``SCHEMA_VERSION`` and exposes ``task_steps``.
"""
from __future__ import annotations

import re
import sqlite3

import pytest

from app.repository.repository import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import SCHEMA_VERSION, current_version, migrate

ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


@pytest.fixture
def db(tmp_path):
    """A v1 file database with one Repository; closed after each test."""
    path = tmp_path / "studio.db"
    conn = open_connection(path)
    initialize_schema(conn)
    migrate(conn)
    repository = Repository(conn)
    try:
        yield repository, conn, path
    finally:
        repository.close()
        conn.close()


def test_create_read_list_update_delete(db):
    repository, conn, _ = db
    created = repository.create_project(
        name="  Dự án đăng nhập  ",
        target_url="https://example.test",
        target_framework="playwright-python",
    )
    assert re.fullmatch(r"P-[0-9a-f]{32}", created["project_id"])
    assert created["name"] == "Dự án đăng nhập", "name is trimmed before it is stored"
    assert ISO_UTC.match(created["created_at"])
    assert ISO_UTC.match(created["updated_at"])
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    fetched = repository.get_project(created["project_id"])
    assert fetched == created
    assert repository.get_project("P-absent") == {}

    second = repository.create_project(name="Dự án thứ hai", project_id="P-FIXED")
    listed = repository.list_projects()
    assert {row["project_id"] for row in listed} == {
        created["project_id"],
        second["project_id"],
    }, "list_projects returns every project"

    # BR-3 stamps are second-granular (``repository._utcnow``), so a same-second
    # update is invisible: pin the row into the past, then assert the bump moves it.
    conn.execute(
        "UPDATE projects SET created_at = '2020-01-01T00:00:00Z',"
        " updated_at = '2020-01-01T00:00:00Z' WHERE id = ?",
        (created["project_id"],),
    )
    conn.commit()
    before_update = repository.get_project(created["project_id"])
    assert before_update["updated_at"] == "2020-01-01T00:00:00Z"

    updated = repository.update_project(
        created["project_id"], name="Dự án đổi tên", workspace_path="/tmp/ws"
    )
    assert updated["name"] == "Dự án đổi tên"
    assert updated["workspace_path"] == "/tmp/ws"
    assert updated["target_url"] == "https://example.test", "untouched columns survive"
    assert updated["created_at"] == before_update["created_at"], "created_at is never rewritten"
    assert ISO_UTC.match(updated["updated_at"])
    assert (
        updated["updated_at"] != before_update["updated_at"]
    ), "update must bump updated_at"

    assert repository.delete_project(created["project_id"]) is True
    assert repository.get_project(created["project_id"]) == {}
    assert {row["project_id"] for row in repository.list_projects()} == {"P-FIXED"}


def test_validation_refuses_empty_name_and_unknown_fields(db):
    repository, _, _ = db
    with pytest.raises(ValueError):
        repository.create_project(name="   ")
    with pytest.raises(ValueError):
        repository.create_project(name="ok", project_id=" P-bad ")
    project = repository.create_project(name="Dự án")
    with pytest.raises(ValueError):
        repository.update_project(project["project_id"], owner="me")
    with pytest.raises(ValueError):
        repository.update_project(project["project_id"])
    with pytest.raises(ValueError):
        repository.update_project(project["project_id"], name="  ")
    with pytest.raises(KeyError):
        repository.update_project("P-absent", name="x")
    with pytest.raises(KeyError):
        repository.delete_project("P-absent")


def test_delete_cascades_runs_and_task_steps(db):
    repository, conn, _ = db
    project = repository.create_project(name="Dự án cascade")
    repository.record_execution_run(
        run_id="R-CASCADE", project_id=project["project_id"], runner_type="orchestrator",
        status="RUNNING",
    )
    repository.upsert_task_step(
        run_id="R-CASCADE", step_index=0, step_name="plan", state="DONE"
    )
    assert repository.get_task_steps("R-CASCADE")

    repository.delete_project(project["project_id"])

    assert repository.get_execution_run("R-CASCADE") == {}
    assert repository.get_task_steps("R-CASCADE") == []
    assert conn.execute("SELECT COUNT(*) FROM task_steps").fetchone()[0] == 0


def test_project_survives_reopening_the_file_database(tmp_path):
    path = tmp_path / "persist.db"
    first = open_connection(path)
    initialize_schema(first)
    migrate(first)
    repository = Repository(first)
    created = repository.create_project(name="Dự án bền vững")
    repository.close()
    first.close()

    second = open_connection(path)  # a new connection = a new process image
    initialize_schema(second)
    assert current_version(second) == SCHEMA_VERSION
    assert migrate(second) == SCHEMA_VERSION  # idempotent on an upgraded database
    reopened = Repository(second)
    try:
        assert reopened.get_project(created["project_id"])["name"] == "Dự án bền vững"
    finally:
        reopened.close()
        second.close()


def test_v0_database_upgrades_to_v1_and_exposes_task_steps(tmp_path):
    path = tmp_path / "v0.db"
    conn = open_connection(path)
    initialize_schema(conn)  # M-002 base DDL only: the ladder has not run
    assert current_version(conn) == 0
    assert (
        conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='task_steps'"
        ).fetchone()
        is None
    )

    # M-010 added the v2 site-model step, so the ladder head is no longer 1:
    # compare against the imported constant instead of a stale literal.
    assert migrate(conn) == SCHEMA_VERSION, "v0 must reach the current ladder head"
    assert current_version(conn) == SCHEMA_VERSION
    columns = {
        row[1]: row for row in conn.execute("PRAGMA table_info(task_steps)").fetchall()
    }
    assert set(columns) == {
        "run_id", "step_index", "step_name", "state", "attempt", "checkpoint",
        "updated_at",
    }

    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at)"
        " VALUES ('P-V0', 'Dự án v0', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO execution_runs (id, project_id, runner_type, status, created_at)"
        " VALUES ('R-V0', 'P-V0', 'orchestrator', 'RUNNING', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO task_steps (run_id, step_index, step_name, state, attempt,"
        " updated_at) VALUES ('R-V0', 0, 'plan', 'PENDING', 0, '2026-01-01T00:00:00Z')"
    )
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO task_steps (run_id, step_index, step_name, state)"
            " VALUES ('R-V0', 1, 'bad', 'SKIPPED')"
        )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO task_steps (run_id, step_index, step_name, state)"
            " VALUES ('R-MISSING', 0, 'orphan', 'PENDING')"
        )
    # AC-6's primary-key clause: a second row for the same (run_id, step_index)
    # must be refused by the key itself. state='DONE' is legal, so the CHECK and
    # the FK (exercised by the two cases above) cannot be what rejects it.
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO task_steps (run_id, step_index, step_name, state)"
            " VALUES ('R-V0', 0, 'duplicate', 'DONE')"
        )
    conn.rollback()
    assert migrate(conn) == SCHEMA_VERSION, "a second migrate() is a no-op"
    conn.close()
