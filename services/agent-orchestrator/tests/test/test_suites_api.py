"""M-032 / F-108 developer slice — TestSuite API seam (DR-1).

Covers the mutation card on every route: typed static refusals, bounded body
413 before parse, 401 before SQL behind the single settings gate, atomic batch
append + ownership in one write transaction, and 409 empty_suite on run.
"""
from __future__ import annotations

import json
import secrets
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from app.campaigns.service import CampaignService
from app.storage import initialize_schema, migrations, open_connection

TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
PROJECT_A = "proj-w1-suite-a"
PROJECT_B = "proj-w1-suite-b"
NOW = "2026-01-01T00:00:00Z"


def _seed(conn: sqlite3.Connection) -> None:
    initialize_schema(conn)
    assert migrations.migrate(conn) == migrations.SCHEMA_VERSION
    for project_id in (PROJECT_A, PROJECT_B):
        conn.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (project_id, project_id, NOW, NOW),
        )
    for project_id, story_id, scenario_id, case_ids in (
        (PROJECT_A, "ST-A", "SC-A", ("C1", "C2", "C3")),
        (PROJECT_B, "ST-B", "SC-B", ("D1",)),
    ):
        conn.execute(
            "INSERT INTO test_stories (id, project_id, code, title, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (story_id, project_id, story_id, "Story", NOW),
        )
        conn.execute(
            "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (scenario_id, story_id, scenario_id, "Scenario", NOW),
        )
        for case_id in case_ids:
            conn.execute(
                "INSERT INTO test_cases (id, scenario_id, code, title, objective,"
                " test_type, priority, payload_json, updated_at)"
                " VALUES (?, ?, ?, ?, ?, 'functional', 'High', ?, ?)",
                (case_id, scenario_id, case_id, f"Case {case_id}", "prove", "{}", NOW),
            )
    conn.commit()


@pytest.fixture()
def client(tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.api.server import create_app

    conn = open_connection(tmp_path / "m032-f108-w1.db")
    _seed(conn)
    app = create_app(connection=conn, token=TOKEN)
    with TestClient(app) as http:
        yield conn, http
    conn.close()


def _typed(resp: Any, status: int, code: str | None = None) -> dict[str, Any]:
    assert resp.status_code == status, resp.text
    assert "Traceback" not in resp.text
    detail = resp.json().get("detail")
    assert isinstance(detail, dict), resp.json()
    if status == 422:
        # DR-1 line 28: every 422 adds a static ``field``, never a submitted value.
        assert set(detail) == {"code", "message", "field"}, detail
        assert isinstance(detail["field"], str) and detail["field"].strip(), detail
    else:
        assert set(detail) == {"code", "message"}, detail
    if code is not None:
        assert detail["code"] == code, detail
    return detail


def _create(http: Any, name: str, **extra: Any) -> dict[str, Any]:
    resp = http.post(
        f"/projects/{PROJECT_A}/suites", headers=HEADERS, json={"name": name, **extra}
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _case_rows(conn: sqlite3.Connection, suite_id: str) -> list[tuple[str, int]]:
    rows = conn.execute(
        "SELECT case_id, order_no FROM suite_cases WHERE suite_id = ?"
        " ORDER BY order_no, case_id",
        (suite_id,),
    ).fetchall()
    return [(str(row[0]), int(row[1])) for row in rows]


def test_round_trip_defaults_and_project_isolation(client):
    conn, http = client
    second = _create(http, "Second")
    first = _create(http, "First", description="desc", criteria_json={"env": "qa"})
    assert first["criteria_json"] == {"env": "qa"}
    assert first["cases"] == [] and first["case_count"] == 0

    listed = http.get(f"/projects/{PROJECT_A}/suites", headers=HEADERS)
    assert listed.status_code == 200, listed.text
    listed_ids = {item["id"] for item in listed.json()["items"]}
    assert listed_ids == {second["id"], first["id"]}

    isolated = _typed(
        http.get(f"/suites/{first['id']}?project_id={PROJECT_B}", headers=HEADERS),
        404,
        "suite_not_found",
    )
    assert first["id"] not in json.dumps(isolated)

    conflicts = _typed(
        http.post(f"/projects/{PROJECT_A}/suites", headers=HEADERS, json={"name": "First"}),
        409,
        "suite_name_conflict",
    )
    assert "First" not in json.dumps(conflicts)

    removed = http.delete(
        f"/suites/{second['id']}", headers=HEADERS, params={"project_id": PROJECT_A}
    )
    assert removed.status_code == 200 and removed.json() == {"deleted": second["id"]}
    _typed(
        http.get(f"/suites/{second['id']}", headers=HEADERS), 404, "suite_not_found"
    )
    assert conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == 1


def test_create_and_patch_validation_is_static_and_writes_nothing(client):
    conn, http = client
    suite = _create(http, "Alpha")
    bad_create = (
        {"name": ""},
        {"name": "   "},
        {"name": 123},
        {"name": "n" * 201},
        {"name": "ok", "description": "d" * 2001},
        {"name": "ok", "criteria_json": {"k": "x" * 16377}},
        {"name": "ok", "criteria_json": ["not", "an", "object"]},
        {"name": "ok", "unknown_field": 1},
    )
    for payload in bad_create:
        _typed(
            http.post(f"/projects/{PROJECT_A}/suites", headers=HEADERS, json=payload),
            422,
            "invalid_request",
        )
    _typed(
        http.post("/projects/proj-nope/suites", headers=HEADERS, json={"name": "x"}),
        404,
        "project_not_found",
    )
    bad_patch = (
        {"project_id": PROJECT_A},
        {"project_id": PROJECT_A, "name": "   "},
        {"project_id": PROJECT_A, "name": "n" * 201},
        {"project_id": PROJECT_A, "criteria_json": ["x"]},
        {"project_id": PROJECT_A, "bogus": True},
        {"name": "NoProject"},
    )
    for payload in bad_patch:
        _typed(
            http.patch(f"/suites/{suite['id']}", headers=HEADERS, json=payload),
            422,
            "invalid_request",
        )
    row = conn.execute("SELECT name FROM test_suites WHERE id = ?", (suite["id"],)).fetchone()
    assert row[0] == "Alpha"


def test_batch_membership_is_atomic_and_ordered(client):
    conn, http = client
    suite = _create(http, "Members")
    added = http.post(
        f"/suites/{suite['id']}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C2", "C1"]},
    )
    assert added.status_code == 201, added.text
    assert [(c["case_id"], c["order_no"]) for c in added.json()["cases"]] == [
        ("C2", 0),
        ("C1", 1),
    ]

    duplicate = _typed(
        http.post(
            f"/suites/{suite['id']}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C3", "C1"]},
        ),
        409,
        "case_already_in_suite",
    )
    assert "C1" not in json.dumps(duplicate)
    assert _case_rows(conn, suite["id"]) == [("C2", 0), ("C1", 1)]

    foreign = _typed(
        http.post(
            f"/suites/{suite['id']}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C3", "D1"]},
        ),
        422,
        "case_not_in_project",
    )
    assert foreign["field"] == "case_ids"
    assert "D1" not in json.dumps(foreign)
    assert _case_rows(conn, suite["id"]) == [("C2", 0), ("C1", 1)]

    for bad in (
        {"project_id": PROJECT_A, "case_ids": []},
        {"project_id": PROJECT_A, "case_ids": ["C3", "C3"]},
        {"project_id": PROJECT_A, "case_ids": "C3"},
        {"project_id": PROJECT_A, "case_ids": [f"C{i}" for i in range(1001)]},
    ):
        _typed(
            http.post(f"/suites/{suite['id']}/cases", headers=HEADERS, json=bad),
            422,
            "invalid_request",
        )
    assert _case_rows(conn, suite["id"]) == [("C2", 0), ("C1", 1)]

    reordered = http.put(
        f"/suites/{suite['id']}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C1", "C2"]},
    )
    assert reordered.status_code == 200, reordered.text
    assert _case_rows(conn, suite["id"]) == [("C1", 0), ("C2", 1)]
    mismatch = _typed(
        http.put(
            f"/suites/{suite['id']}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C1"]},
        ),
        422,
        "membership_mismatch",
    )
    assert mismatch["field"] == "case_ids"
    assert _case_rows(conn, suite["id"]) == [("C1", 0), ("C2", 1)]

    after_remove = http.delete(
        f"/suites/{suite['id']}/cases/C1", headers=HEADERS, params={"project_id": PROJECT_A}
    )
    assert after_remove.status_code == 200
    assert [c["case_id"] for c in after_remove.json()["cases"]] == ["C2"]
    _typed(
        http.delete(
            f"/suites/{suite['id']}/cases/C1",
            headers=HEADERS,
            params={"project_id": PROJECT_A},
        ),
        404,
        "membership_not_found",
    )
    _typed(
        http.delete(
            f"/suites/{suite['id']}/cases/C2",
            headers=HEADERS,
            params={"project_id": PROJECT_B},
        ),
        404,
        "suite_not_found",
    )


def test_run_designs_in_suite_order_and_empty_suite_is_409(client, monkeypatch):
    conn, http = client
    suite = _create(http, "Runnable")
    http.post(
        f"/suites/{suite['id']}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C3", "C1", "C2"]},
    )
    calls: list[tuple[str, list[str]]] = []
    real_design = CampaignService.design

    def spy(self, project_id, case_ids, **kwargs):
        calls.append((project_id, list(case_ids)))
        return real_design(self, project_id, case_ids, **kwargs)

    monkeypatch.setattr(CampaignService, "design", spy)
    designed = http.post(f"/suites/{suite['id']}/run", headers=HEADERS)
    assert designed.status_code == 201, designed.text
    body = designed.json()
    assert body["project_id"] == PROJECT_A and body["status"] == "designed"
    assert body["case_ids"] == ["C3", "C1", "C2"] and body["run_ids"] == []
    assert calls == [(PROJECT_A, ["C3", "C1", "C2"])]
    stored = http.app.state.repository.get_campaign(PROJECT_A, body["campaign_id"])
    assert stored is not None and stored["status"] == "designed"

    campaigns_before = int(conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0])
    empty = _create(http, "Empty")
    _typed(
        http.post(
            f"/suites/{empty['id']}/run", headers=HEADERS, json={"project_id": PROJECT_A}
        ),
        409,
        "empty_suite",
    )
    assert int(conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]) == campaigns_before
    _typed(
        http.post(
            f"/suites/{suite['id']}/run", headers=HEADERS, json={"project_id": PROJECT_B}
        ),
        404,
        "suite_not_found",
    )


def test_token_gate_runs_before_sql_and_body_is_bounded(client):
    conn, http = client
    suite = _create(http, "Guarded")
    before = int(conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0])
    traced: list[str] = []
    conn.set_trace_callback(traced.append)
    try:
        calls = (
            ("post", f"/projects/{PROJECT_A}/suites", {"json": {"name": "Anon"}}),
            ("get", f"/projects/{PROJECT_A}/suites", {}),
            ("patch", f"/suites/{suite['id']}", {"json": {"project_id": PROJECT_A, "name": "X"}}),
            ("delete", f"/suites/{suite['id']}", {"params": {"project_id": PROJECT_A}}),
            (
                "post",
                f"/suites/{suite['id']}/cases",
                {"json": {"project_id": PROJECT_A, "case_ids": ["C1"]}},
            ),
            (
                "put",
                f"/suites/{suite['id']}/cases",
                {"json": {"project_id": PROJECT_A, "case_ids": ["C1"]}},
            ),
            (
                "delete",
                f"/suites/{suite['id']}/cases/C1",
                {"params": {"project_id": PROJECT_A}},
            ),
            ("post", f"/suites/{suite['id']}/run", {"json": {"project_id": PROJECT_A}}),
        )
        for method, path, kwargs in calls:
            for headers in ({}, {"Authorization": "Bearer wrong-token"}):
                resp = getattr(http, method)(path, headers=headers, **kwargs)
                assert resp.status_code == 401, resp.text
        assert traced == [], traced
    finally:
        conn.set_trace_callback(None)
    assert int(conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0]) == before

    oversized = {
        "name": "big",
        "description": "p" * (300 * 1024),
    }
    too_large = _typed(
        http.post(f"/projects/{PROJECT_A}/suites", headers=HEADERS, json=oversized),
        413,
        "payload_too_large",
    )
    assert "p" * 32 not in json.dumps(too_large)
    _typed(
        http.post(
            f"/projects/{PROJECT_A}/suites",
            headers={**HEADERS, "Content-Type": "application/json"},
            content=b"{not json",
        ),
        422,
        "invalid_request",
    )
