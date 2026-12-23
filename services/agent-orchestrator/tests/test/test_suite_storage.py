"""F-106 acceptance oracles — TestSuite storage repository + models (M-002).

AC-21: ``test_suites`` table + ``create_suite``/``list_suites`` round trip,
UNIQUE(project_id, name), FK cascade, criteria_json default '{}'.
AC-22: ``suite_cases`` membership table PK/FK/index and ordering.
AC-23: Repository suite methods on the single-writer queue, typed errors change
zero rows, Pydantic ``TestSuite``/``SuiteCase`` models validate and round-trip.
AC-26: ``reorder_suite_cases`` normalises 0..n-1, criteria_json defaults,
project isolation.

Wave 1: authored from the F-106 brief + design-plan before step 10 lands.
Expected RED at wave 1: schema head is 9 and the suite methods/models do not exist.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.models import sop as sop_seam
from app.repository import repository as repository_module
from app.repository.queue import SingleWriterQueue
from app.storage import initialize_schema, migrations, open_connection

PROJECT_A = "proj-f106-a"
PROJECT_B = "proj-f106-b"
NOW = "2026-01-01T00:00:00Z"
SUITE_KEYS = (
    "id",
    "project_id",
    "name",
    "description",
    "criteria_json",
    "created_at",
    "updated_at",
)
SUITE_CASE_KEYS = ("suite_id", "case_id", "order_no")
REQUIRED_METHODS = (
    "create_suite",
    "get_suite",
    "list_suites",
    "list_suite_cases",
    "update_suite",
    "delete_suite",
    "add_suite_case",
    "remove_suite_case",
    "reorder_suite_cases",
)
ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _require_v10() -> None:
    assert migrations.SCHEMA_VERSION == 10, (
        f"F-106 requires SCHEMA_VERSION == 10, got {migrations.SCHEMA_VERSION}"
    )
    assert 10 in migrations._LADDER, "F-106 requires a _LADDER[10] step"


def _repo_class() -> Any:
    cls = repository_module.Repository
    missing = [name for name in REQUIRED_METHODS if not callable(getattr(cls, name, None))]
    assert not missing, f"F-106 AC-23: Repository lacks suite methods {missing}"
    return cls


def _suite_models() -> tuple[Any, Any]:
    missing = [name for name in ("TestSuite", "SuiteCase") if not hasattr(sop_seam, name)]
    assert not missing, f"F-106 AC-26: app.models.sop must re-export {missing}"
    return sop_seam.TestSuite, sop_seam.SuiteCase


def _seed_project(conn: sqlite3.Connection, project_id: str) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, project_id, NOW, NOW),
    )
    conn.commit()


def _case_payload(case_id: str) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "title": f"Case {case_id}",
        "objective": "objective",
        "test_type": "functional",
        "priority": "High",
        "steps": [
            {
                "step_no": 1,
                "action": "open",
                "input_data": "",
                "expected_result": "page loads",
            }
        ],
    }


def _save_cases(conn: sqlite3.Connection, project_id: str, case_ids: list[str]) -> None:
    artifact = {
        "sop_version": "1.0",
        "project_id": project_id,
        "stories": [
            {
                "story_id": f"ST-{project_id}",
                "title": "Story",
                "scenarios": [
                    {
                        "scenario_id": f"SC-{project_id}",
                        "title": "Scenario",
                        "test_cases": [_case_payload(case_id) for case_id in case_ids],
                    }
                ],
            }
        ],
    }
    repository_module.Repository(conn).save_artifact(
        sop_seam.SopArtifact.model_validate(artifact)
    )


def _schema_v10_conn(tmp_path: Path, name: str) -> sqlite3.Connection:
    _require_v10()
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    assert migrations.migrate(conn) == 10
    assert migrations.current_version(conn) == 10
    return conn


def _seed_store(conn: sqlite3.Connection) -> None:
    _seed_project(conn, PROJECT_A)
    _seed_project(conn, PROJECT_B)
    _save_cases(conn, PROJECT_A, ["C1", "C2", "C3"])
    _save_cases(conn, PROJECT_B, ["D1"])


def _open_store(tmp_path: Path, name: str) -> tuple[sqlite3.Connection, Any, Path]:
    conn = _schema_v10_conn(tmp_path, name)
    _seed_store(conn)
    repo_cls = _repo_class()
    return conn, repo_cls(conn), tmp_path / name


def _count(conn: sqlite3.Connection, table: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _table_info(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return [
        {
            "name": str(r[1]),
            "type": str(r[2]),
            "notnull": int(r[3]),
            "default": r[4],
            "pk": int(r[5]),
        }
        for r in rows
    ]


def _index_columns(conn: sqlite3.Connection, index: str) -> list[str]:
    return [str(r[2]) for r in conn.execute(f"PRAGMA index_info({index})")]


def _unique_indexes(conn: sqlite3.Connection, table: str) -> list[list[str]]:
    found: list[list[str]] = []
    for row in conn.execute(f"PRAGMA index_list({table})"):
        if int(row[2]) == 1:
            found.append(_index_columns(conn, str(row[1])))
    return found


class _RecordingQueue:
    """SingleWriterQueue proxy that counts every submitted write op."""

    def __init__(self) -> None:
        self.inner = SingleWriterQueue()
        self.calls = 0

    def submit(self, fn: Any, *args: Any) -> Any:
        self.calls += 1
        return self.inner.submit(fn, *args)

    def close(self, timeout: float | None = None) -> None:
        self.inner.close(timeout)


# ---------------------------------------------------------------------------
# AC-21 — test_suites table shape + create/list round trip
# ---------------------------------------------------------------------------


def test_ac21_test_suites_table_shape_constraints_and_cascade(tmp_path: Path) -> None:
    _require_v10()
    conn = open_connection(tmp_path / "ddl21.db")
    initialize_schema(conn)
    assert migrations.migrate(conn) == 10
    try:
        info = _table_info(conn, "test_suites")
        assert [c["name"] for c in info] == list(SUITE_KEYS), [c["name"] for c in info]
        by_name = {c["name"]: c for c in info}
        assert by_name["id"]["pk"] == 1
        for column in ("project_id", "name", "criteria_json", "created_at", "updated_at"):
            assert by_name[column]["notnull"] == 1, f"{column} must be NOT NULL"
        assert by_name["description"]["notnull"] == 0
        assert by_name["criteria_json"]["default"] == "'{}'"

        fks = conn.execute("PRAGMA foreign_key_list(test_suites)").fetchall()
        assert any(
            str(r[2]) == "projects"
            and str(r[3]) == "project_id"
            and str(r[4]) == "id"
            and str(r[6]).upper() == "CASCADE"
            for r in fks
        ), f"project_id must FK projects(id) ON DELETE CASCADE; got {[tuple(r) for r in fks]}"
        assert ["project_id", "name"] in _unique_indexes(conn, "test_suites")

        _seed_project(conn, PROJECT_A)
        conn.execute(
            "INSERT INTO test_suites (id, project_id, name, created_at, updated_at)"
            " VALUES ('S-1', ?, 'Regression', ?, ?)",
            (PROJECT_A, NOW, NOW),
        )
        conn.commit()
        raw = conn.execute("SELECT criteria_json FROM test_suites WHERE id='S-1'").fetchone()
        assert raw is not None and str(raw[0]) == "{}"

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO test_suites (id, project_id, name, created_at, updated_at)"
                " VALUES ('S-2', ?, 'Regression', ?, ?)",
                (PROJECT_A, NOW, NOW),
            )
        conn.rollback()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO test_suites (id, project_id, name, created_at, updated_at)"
                " VALUES ('S-3', 'missing-project', 'Other', ?, ?)",
                (NOW, NOW),
            )
        conn.rollback()

        conn.execute("DELETE FROM projects WHERE id = ?", (PROJECT_A,))
        conn.commit()
        assert _count(conn, "test_suites") == 0, "deleting a project must cascade its suites"
    finally:
        conn.close()


def test_ac21_create_and_list_suites_round_trip_and_errors(tmp_path: Path) -> None:
    conn, repo, _ = _open_store(tmp_path, "ac21.db")
    try:
        criteria = {"must": ["login"], "nested": {"weights": [1, 2], "note": "ưu tiên"}}
        default = repo.create_suite(project_id=PROJECT_A, name=" Smoke ")
        assert default["name"] == "Smoke", "name must be trimmed"
        assert default["description"] is None
        assert default["criteria_json"] == {}
        assert str(default["id"]).startswith("SUITE-")
        assert set(default) >= set(SUITE_KEYS)
        assert default["created_at"] and default["updated_at"]

        rich = repo.create_suite(
            project_id=PROJECT_A,
            name="Regression",
            description="full pass",
            criteria_json=criteria,
            suite_id="SUITE-fixed",
        )
        assert rich["id"] == "SUITE-fixed"
        raw = conn.execute(
            "SELECT criteria_json FROM test_suites WHERE id = ?", ("SUITE-fixed",)
        ).fetchone()
        assert raw is not None and str(raw[0]) == json.dumps(
            criteria, sort_keys=True, ensure_ascii=False
        )

        got = repo.get_suite("SUITE-fixed")
        assert got["criteria_json"] == criteria
        assert got["description"] == "full pass"
        assert got["cases"] == []

        listed = repo.list_suites(PROJECT_A)
        assert {row["id"] for row in listed} == {default["id"], "SUITE-fixed"}
        order_keys = [(row["created_at"], row["id"]) for row in listed]
        assert order_keys == sorted(order_keys), "list_suites must ORDER BY created_at, id"
        assert all(row["cases"] == [] for row in listed)
        assert repo.list_suites(PROJECT_B) == []

        before = _count(conn, "test_suites")
        with pytest.raises(sqlite3.IntegrityError):
            repo.create_suite(project_id=PROJECT_A, name="Regression")
        assert _count(conn, "test_suites") == before
        with pytest.raises(sqlite3.IntegrityError):
            repo.create_suite(project_id="no-such-project", name="Ghost")
        assert _count(conn, "test_suites") == before
        with pytest.raises(ValueError):
            repo.create_suite(project_id=PROJECT_A, name="   ")
        with pytest.raises(ValueError):
            repo.create_suite(project_id=PROJECT_A, name="BadCriteria", criteria_json=[1, 2])
        assert _count(conn, "test_suites") == before

        other = repo.create_suite(project_id=PROJECT_B, name="Regression")
        assert other["project_id"] == PROJECT_B
    finally:
        conn.close()


def test_ac21_explicit_suite_id_is_trimmed(tmp_path: Path) -> None:
    conn, repo, _ = _open_store(tmp_path, "ac21-trim.db")
    try:
        created = repo.create_suite(
            project_id=PROJECT_A, name="Trimmed id", suite_id="  SUITE-trimmed  "
        )
        assert created["id"] == "SUITE-trimmed", (
            f"explicit suite_id must be trimmed, got {created['id']!r}"
        )
        stored = conn.execute(
            "SELECT id FROM test_suites WHERE id = ?", ("SUITE-trimmed",)
        ).fetchone()
        assert stored is not None and str(stored[0]) == "SUITE-trimmed"
        with pytest.raises(ValueError):
            repo.create_suite(project_id=PROJECT_A, name="Blank id", suite_id="   ")
        assert _count(conn, "test_suites") == 1
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# AC-22 — suite_cases membership table + ordering index
# ---------------------------------------------------------------------------


def test_ac22_suite_cases_table_shape_pk_fks_and_index(tmp_path: Path) -> None:
    _require_v10()
    conn = open_connection(tmp_path / "ddl22.db")
    initialize_schema(conn)
    assert migrations.migrate(conn) == 10
    try:
        info = _table_info(conn, "suite_cases")
        assert [c["name"] for c in info] == list(SUITE_CASE_KEYS), [c["name"] for c in info]
        by_name = {c["name"]: c for c in info}
        assert by_name["suite_id"]["pk"] == 1
        assert by_name["case_id"]["pk"] == 2
        assert by_name["order_no"]["pk"] == 0
        assert by_name["order_no"]["notnull"] == 1
        assert by_name["order_no"]["default"] == "0"

        fks = {
            str(r[3]): (str(r[2]), str(r[4]), str(r[6]).upper())
            for r in conn.execute("PRAGMA foreign_key_list(suite_cases)")
        }
        assert fks.get("suite_id") == ("test_suites", "id", "CASCADE"), fks
        assert fks.get("case_id") == ("test_cases", "id", "CASCADE"), fks

        index_names = [str(r[1]) for r in conn.execute("PRAGMA index_list(suite_cases)")]
        assert "idx_suite_cases_order" in index_names, index_names
        assert _index_columns(conn, "idx_suite_cases_order") == ["suite_id", "order_no"]
        owner = conn.execute(
            "SELECT tbl_name FROM sqlite_master WHERE type='index'"
            " AND name='idx_suite_cases_order'"
        ).fetchone()
        assert owner is not None and str(owner[0]) == "suite_cases"

        _seed_project(conn, PROJECT_A)
        _save_cases(conn, PROJECT_A, ["C1", "C2"])
        conn.execute(
            "INSERT INTO test_suites (id, project_id, name, criteria_json, created_at,"
            " updated_at) VALUES ('S-1', ?, 'Suite', '{}', ?, ?)",
            (PROJECT_A, NOW, NOW),
        )
        conn.execute("INSERT INTO suite_cases (suite_id, case_id) VALUES ('S-1', 'C1')")
        conn.commit()
        row = conn.execute(
            "SELECT order_no FROM suite_cases WHERE suite_id='S-1' AND case_id='C1'"
        ).fetchone()
        assert row is not None and int(row[0]) == 0

        plan = [
            str(r[3])
            for r in conn.execute(
                "EXPLAIN QUERY PLAN SELECT case_id FROM suite_cases"
                " WHERE suite_id = ? ORDER BY order_no",
                ("S-1",),
            )
        ]
        assert any("idx_suite_cases_order" in detail for detail in plan), plan

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO suite_cases (suite_id, case_id) VALUES ('S-1', 'C1')")
        conn.rollback()

        conn.execute("DELETE FROM test_cases WHERE id = 'C1'")
        conn.commit()
        assert _count(conn, "suite_cases") == 0, "deleting a case must cascade membership"

        conn.execute(
            "INSERT INTO suite_cases (suite_id, case_id, order_no) VALUES ('S-1', 'C2', 4)"
        )
        conn.commit()
        conn.execute("DELETE FROM test_suites WHERE id = 'S-1'")
        conn.commit()
        assert _count(conn, "suite_cases") == 0, "deleting a suite must cascade membership"
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# AC-23 — Repository suite methods, single-writer queue, models
# ---------------------------------------------------------------------------


def test_ac23_suite_lifecycle_create_get_update_delete_with_errors(tmp_path: Path) -> None:
    conn, repo, _ = _open_store(tmp_path, "ac23-life.db")
    try:
        created = repo.create_suite(
            project_id=PROJECT_A, name="Nightly", criteria_json={"k": "v"}
        )
        sid = created["id"]
        conn.execute(
            "UPDATE test_suites SET updated_at = ? WHERE id = ?",
            ("2000-01-01T00:00:00Z", sid),
        )
        conn.commit()

        updated = repo.update_suite(
            sid, name="Nightly v2", description="desc", criteria_json={"b": 2}
        )
        assert updated["id"] == sid
        assert updated["name"] == "Nightly v2"
        assert updated["description"] == "desc"
        assert updated["criteria_json"] == {"b": 2}
        assert updated["created_at"] == created["created_at"]
        assert updated["updated_at"] != "2000-01-01T00:00:00Z", "updated_at must bump"
        assert ISO_UTC.match(updated["updated_at"]), updated["updated_at"]

        again = repo.get_suite(sid, project_id=PROJECT_A)
        assert again["name"] == "Nightly v2"
        assert again["criteria_json"] == {"b": 2}
        assert set(again) >= set(SUITE_KEYS) | {"cases"}

        before = _count(conn, "test_suites")
        with pytest.raises(KeyError):
            repo.get_suite("missing-suite")
        with pytest.raises(KeyError):
            repo.update_suite("missing-suite", name="X")
        with pytest.raises(KeyError):
            repo.delete_suite("missing-suite")
        with pytest.raises(KeyError):
            repo.get_suite(sid, project_id=PROJECT_B)
        with pytest.raises(KeyError):
            repo.update_suite(sid, project_id=PROJECT_B, name="Cross")
        with pytest.raises(KeyError):
            repo.delete_suite(sid, project_id=PROJECT_B)
        with pytest.raises(ValueError):
            repo.update_suite(sid)
        with pytest.raises(ValueError):
            repo.update_suite(sid, name="   ")
        with pytest.raises(ValueError):
            repo.update_suite(sid, criteria_json="not-a-mapping")
        with pytest.raises(ValueError):
            repo.update_suite(sid, unknown_field="x")
        assert _count(conn, "test_suites") == before
        assert repo.get_suite(sid)["name"] == "Nightly v2"

        repo.add_suite_case(sid, "C1")
        assert repo.delete_suite(sid) is True
        assert _count(conn, "suite_cases") == 0, "deleting a suite must cascade memberships"
        with pytest.raises(KeyError):
            repo.get_suite(sid)
        assert _count(conn, "test_suites") == before - 1
    finally:
        conn.close()


def test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row(
    tmp_path: Path,
) -> None:
    conn, repo, _ = _open_store(tmp_path, "ac23-corrupt.db")
    try:
        sid = repo.create_suite(project_id=PROJECT_A, name="Original")["id"]
        conn.execute(
            "UPDATE test_suites SET updated_at = ? WHERE id = ?",
            ("2000-01-01T00:00:00Z", sid),
        )
        conn.commit()
        for corrupt in ("{not-json", "[1, 2]"):
            conn.execute(
                "UPDATE test_suites SET criteria_json = ? WHERE id = ?", (corrupt, sid)
            )
            conn.commit()
            with pytest.raises(ValueError):
                repo.update_suite(sid, name="ShouldNotPersist")
            raw = conn.execute(
                "SELECT name, criteria_json, updated_at FROM test_suites WHERE id = ?",
                (sid,),
            ).fetchone()
            assert raw is not None
            assert str(raw[0]) == "Original", (
                "a corrupt stored criteria_json must roll the UPDATE back (0 row change)"
            )
            assert str(raw[1]) == corrupt
            assert str(raw[2]) == "2000-01-01T00:00:00Z", (
                "updated_at must not be bumped when the stored row cannot be decoded"
            )
            assert _count(conn, "test_suites") == 1
    finally:
        conn.close()


def test_ac23_membership_add_list_remove_and_typed_errors(tmp_path: Path) -> None:
    conn, repo, db_path = _open_store(tmp_path, "ac23-members.db")
    try:
        suite = repo.create_suite(project_id=PROJECT_A, name="Membership")
        sid = suite["id"]
        first = repo.add_suite_case(sid, "C1")
        assert set(first) == set(SUITE_CASE_KEYS)
        assert (first["suite_id"], first["case_id"], first["order_no"]) == (sid, "C1", 0)
        second = repo.add_suite_case(sid, "C2")
        third = repo.add_suite_case(sid, "C3")
        assert [second["order_no"], third["order_no"]] == [1, 2]
        rows = repo.list_suite_cases(sid)
        assert [(r["case_id"], r["order_no"]) for r in rows] == [
            ("C1", 0),
            ("C2", 1),
            ("C3", 2),
        ]
        assert repo.get_suite(sid)["cases"] == rows

        explicit = repo.create_suite(project_id=PROJECT_A, name="Explicit order")
        eid = explicit["id"]
        assert repo.add_suite_case(eid, "C1", order_no=5)["order_no"] == 5
        assert repo.add_suite_case(eid, "C2")["order_no"] == 6

        before_rows = _count(conn, "suite_cases")
        with pytest.raises(sqlite3.IntegrityError):
            repo.add_suite_case(sid, "C1")
        with pytest.raises(KeyError):
            repo.add_suite_case("missing-suite", "C1")
        with pytest.raises(KeyError):
            repo.add_suite_case(sid, "missing-case")
        with pytest.raises(KeyError):
            repo.add_suite_case(sid, "D1")
        with pytest.raises(ValueError):
            repo.add_suite_case(eid, "C3", order_no=-1)
        with pytest.raises(ValueError):
            repo.add_suite_case(eid, "C3", order_no="two")
        assert _count(conn, "suite_cases") == before_rows

        assert repo.remove_suite_case(sid, "C2") is True
        assert [r["case_id"] for r in repo.list_suite_cases(sid)] == ["C1", "C3"]
        after_remove = _count(conn, "suite_cases")
        with pytest.raises(KeyError):
            repo.remove_suite_case(sid, "C2")
        with pytest.raises(KeyError):
            repo.remove_suite_case("missing-suite", "C1")
        with pytest.raises(KeyError):
            repo.list_suite_cases("missing-suite")
        assert _count(conn, "suite_cases") == after_remove

        reopened = open_connection(db_path)
        try:
            persisted = repository_module.Repository(reopened).list_suite_cases(sid)
            assert [r["case_id"] for r in persisted] == ["C1", "C3"]
        finally:
            reopened.close()
    finally:
        conn.close()


def test_ac23_writes_go_through_single_writer_queue(tmp_path: Path) -> None:
    conn = _schema_v10_conn(tmp_path, "ac23-queue.db")
    _seed_store(conn)
    repo_cls = _repo_class()
    queue = _RecordingQueue()
    repo = repo_cls(conn, queue=queue)
    try:
        suite = repo.create_suite(project_id=PROJECT_A, name="Queued")
        sid = suite["id"]
        repo.update_suite(sid, description="x")
        repo.add_suite_case(sid, "C1")
        repo.reorder_suite_cases(sid, ["C1"])
        repo.remove_suite_case(sid, "C1")
        repo.delete_suite(sid)
        assert queue.calls == 6, (
            "every suite write must be submitted through the single-writer queue; "
            f"submitted {queue.calls} of 6"
        )
    finally:
        queue.close()
        conn.close()


def test_ac23_pydantic_models_validate_and_round_trip() -> None:
    TestSuite, SuiteCase = _suite_models()
    assert TestSuite.__test__ is False, "TestSuite must not be collected by pytest"

    suite = TestSuite(
        id="SUITE-1",
        project_id=PROJECT_A,
        name="Smoke",
        description=None,
        criteria_json={"must": ["login"]},
        created_at=NOW,
        updated_at=NOW,
    )
    assert suite.criteria_json == {"must": ["login"]}
    assert TestSuite.model_validate(suite.model_dump()) == suite

    minimal = TestSuite(id="S", project_id=PROJECT_A, name="n", created_at=NOW, updated_at=NOW)
    assert minimal.description is None
    assert minimal.criteria_json == {}
    for bad in (
        {"id": "S", "name": "n", "created_at": NOW, "updated_at": NOW},
        {"id": "S", "project_id": PROJECT_A, "created_at": NOW, "updated_at": NOW},
    ):
        with pytest.raises(ValidationError):
            TestSuite(**bad)

    member = SuiteCase(suite_id="SUITE-1", case_id="C1")
    assert member.order_no == 0
    assert SuiteCase.model_validate(member.model_dump()) == member
    with pytest.raises(ValidationError):
        SuiteCase(suite_id="SUITE-1")
    with pytest.raises(ValidationError):
        SuiteCase(case_id="C1")

    payload = {
        "sop_version": "1.0",
        "project_id": PROJECT_A,
        "stories": [
            {
                "story_id": "ST-1",
                "title": "Story",
                "scenarios": [
                    {
                        "scenario_id": "SC-1",
                        "title": "Scenario",
                        "test_cases": [_case_payload("C1")],
                    }
                ],
            }
        ],
    }
    artifact = sop_seam.SopArtifact.model_validate(payload)
    assert set(sop_seam.SopArtifact.model_fields) == {"sop_version", "project_id", "stories"}
    assert sop_seam.SopArtifact.model_validate(artifact.model_dump(mode="json")) == artifact


# ---------------------------------------------------------------------------
# AC-26 — reorder, criteria_json defaults/round trip, project isolation
# ---------------------------------------------------------------------------


def test_ac26_reorder_normalises_order_and_rejects_bad_membership(tmp_path: Path) -> None:
    conn, repo, _ = _open_store(tmp_path, "ac26-reorder.db")
    try:
        sid = repo.create_suite(project_id=PROJECT_A, name="Reorder")["id"]
        for case_id in ("C1", "C2", "C3"):
            repo.add_suite_case(sid, case_id)

        reordered = repo.reorder_suite_cases(sid, ["C3", "C1", "C2"])
        assert [(r["case_id"], r["order_no"]) for r in reordered] == [
            ("C3", 0),
            ("C1", 1),
            ("C2", 2),
        ]
        expected = [("C3", 0), ("C1", 1), ("C2", 2)]
        assert [r["case_id"] for r in repo.list_suite_cases(sid)] == ["C3", "C1", "C2"]
        stored = conn.execute(
            "SELECT case_id, order_no FROM suite_cases WHERE suite_id = ? ORDER BY order_no",
            (sid,),
        ).fetchall()
        assert [(str(r[0]), int(r[1])) for r in stored] == expected

        bad_inputs = (
            ["C1", "C1", "C2"],
            ["C1", "C2"],
            ["C1", "C2", "C3", "C1"],
            ["C1", "C2", "D1"],
            ["C1", "C2", "C3", "C4"],
        )
        for bad in bad_inputs:
            with pytest.raises(ValueError):
                repo.reorder_suite_cases(sid, bad)
            rows = repo.list_suite_cases(sid)
            assert [(r["case_id"], r["order_no"]) for r in rows] == expected, (
                f"rejected reorder {bad} must leave membership order unchanged"
            )

        with pytest.raises(KeyError):
            repo.reorder_suite_cases("missing-suite", [])
    finally:
        conn.close()


def test_ac26_criteria_json_defaults_and_nested_round_trip_after_reopen(
    tmp_path: Path,
) -> None:
    conn, repo, db_path = _open_store(tmp_path, "ac26-criteria.db")
    try:
        sid = repo.create_suite(project_id=PROJECT_A, name="Criteria")["id"]
        assert repo.get_suite(sid)["criteria_json"] == {}
        nested = {
            "include_tags": ["smoke", "regression"],
            "thresholds": {"pass_rate": 0.95, "max_flaky": 2},
            "labels": {"vi": "kiểm thử", "en": "test"},
            "nested": [[1, 2], {"deep": True}],
        }
        repo.update_suite(sid, criteria_json=nested)

        reopened = open_connection(db_path)
        try:
            reloaded = repository_module.Repository(reopened).get_suite(sid)
            assert reloaded["criteria_json"] == nested
        finally:
            reopened.close()
    finally:
        conn.close()


def test_ac26_project_isolation_for_suites_and_membership(tmp_path: Path) -> None:
    conn, repo, _ = _open_store(tmp_path, "ac26-isolation.db")
    try:
        sa = repo.create_suite(project_id=PROJECT_A, name="Suite A")
        sb = repo.create_suite(project_id=PROJECT_B, name="Suite B")
        repo.add_suite_case(sa["id"], "C1")
        repo.add_suite_case(sb["id"], "D1")

        assert [s["id"] for s in repo.list_suites(PROJECT_A)] == [sa["id"]]
        assert [s["id"] for s in repo.list_suites(PROJECT_B)] == [sb["id"]]
        assert repo.list_suites("unknown-project") == []
        assert [c["case_id"] for c in repo.list_suites(PROJECT_A)[0]["cases"]] == ["C1"]
        assert [c["case_id"] for c in repo.list_suites(PROJECT_B)[0]["cases"]] == ["D1"]
        assert [c["case_id"] for c in repo.get_suite(sb["id"])["cases"]] == ["D1"]

        with pytest.raises(KeyError):
            repo.get_suite(sb["id"], project_id=PROJECT_A)
        with pytest.raises(KeyError):
            repo.add_suite_case(sa["id"], "D1")
        assert [c["case_id"] for c in repo.list_suite_cases(sa["id"])] == ["C1"]
    finally:
        conn.close()
