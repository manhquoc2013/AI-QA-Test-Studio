"""M-032 / F-108 wave-1 acceptance oracles — TestSuite API (AC-1..AC-6).

Aligned with design DR-1 (rev 3): 409 empty_suite, bounded body 256 KiB → 413
payload_too_large, `case_ids` ≤ 1000, static `{code, message}` error detail
(+`field` on 422), run response 201 with `project_id`/`run_ids: []`, DELETE
returns `{deleted: suite_id}`. Every criterion has an independent persisted-row
oracle next to its HTTP assertion.
"""
from __future__ import annotations

import ast
import importlib.util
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
PROJECT_A = "proj-m032-a"
PROJECT_B = "proj-m032-b"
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
        (PROJECT_A, "ST-A", "SC-A", ("C1", "C2", "C3", "C4")),
        (PROJECT_B, "ST-B", "SC-B", ("C5",)),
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

    conn = open_connection(tmp_path / "m032-f108.db")
    _seed(conn)
    app = create_app(connection=conn, token=TOKEN)
    with TestClient(app) as http:
        yield conn, http
    conn.close()


def _assert_typed_in(resp: Any, statuses: tuple[int, ...] | int) -> dict[str, Any]:
    allowed = (statuses,) if isinstance(statuses, int) else statuses
    assert resp.status_code in allowed, resp.text
    assert "Traceback" not in resp.text
    detail = resp.json().get("detail")
    assert isinstance(detail, dict), resp.json()
    keys = set(detail)
    if resp.status_code == 422:
        assert keys in ({"code", "message"}, {"code", "message", "field"}), detail
    else:
        assert keys == {"code", "message"}, detail
    assert isinstance(detail.get("code"), str) and detail["code"], detail
    assert isinstance(detail.get("message"), str) and detail["message"], detail
    return detail


def _assert_typed(resp: Any, status: int, code: str | None = None) -> dict[str, Any]:
    detail = _assert_typed_in(resp, status)
    if code is not None:
        assert detail["code"] == code, detail
    return detail


def _create(http: Any, name: str, project_id: str = PROJECT_A, **extra: Any) -> dict[str, Any]:
    payload = {"name": name, **extra}
    resp = http.post(f"/projects/{project_id}/suites", headers=HEADERS, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _case_rows(conn: sqlite3.Connection, suite_id: str) -> list[tuple[str, int]]:
    rows = conn.execute(
        "SELECT case_id, order_no FROM suite_cases WHERE suite_id = ?"
        " ORDER BY order_no, case_id",
        (suite_id,),
    ).fetchall()
    return [(str(row[0]), int(row[1])) for row in rows]


def _response_case_rows(body: dict[str, Any]) -> list[tuple[str, int]]:
    entries = body.get("items") if isinstance(body.get("items"), list) else body.get("cases")
    assert isinstance(entries, list), body
    return sorted(
        ((str(entry["case_id"]), int(entry["order_no"])) for entry in entries),
        key=lambda pair: (pair[1], pair[0]),
    )


def _suite_name(conn: sqlite3.Connection, suite_id: str) -> Any:
    row = conn.execute("SELECT name FROM test_suites WHERE id = ?", (suite_id,)).fetchone()
    return None if row is None else row[0]


def _campaign_count(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0])


def _table_names(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    return [str(row[0]) for row in rows]


# ---------------------------------------------------------------------------
# AC-1: create -> list -> get round trip, defaults, ordering, 404 / empty list
# ---------------------------------------------------------------------------
def test_ac1_create_list_get_round_trip_and_404_isolation(client):
    conn, http = client
    created = http.post(
        f"/projects/{PROJECT_A}/suites",
        headers=HEADERS,
        json={"name": "Smoke", "description": "happy path", "criteria_json": {"env": "staging"}},
    )
    assert created.status_code == 201, created.text
    suite = created.json()
    for field in (
        "id",
        "project_id",
        "name",
        "description",
        "criteria_json",
        "created_at",
        "updated_at",
    ):
        assert field in suite, (field, suite)
    assert str(suite["id"]).startswith("SUITE-"), suite["id"]
    assert suite["project_id"] == PROJECT_A
    assert suite["name"] == "Smoke"
    assert suite["description"] == "happy path"
    assert suite["criteria_json"] == {"env": "staging"}
    assert suite["case_count"] == 0 and suite["cases"] == []

    row = conn.execute(
        "SELECT project_id, name, description, criteria_json FROM test_suites WHERE id = ?",
        (suite["id"],),
    ).fetchone()
    assert row is not None, "POST must persist into test_suites"
    assert (row[0], row[1], row[2]) == (PROJECT_A, "Smoke", "happy path")
    assert json.loads(str(row[3])) == {"env": "staging"}

    minimal = http.post(
        f"/projects/{PROJECT_A}/suites", headers=HEADERS, json={"name": "Regression"}
    )
    assert minimal.status_code == 201, minimal.text
    assert minimal.json()["criteria_json"] == {}

    listed = http.get(f"/projects/{PROJECT_A}/suites", headers=HEADERS)
    assert listed.status_code == 200, listed.text
    items = listed.json()["items"]
    assert {item["id"] for item in items} == {suite["id"], minimal.json()["id"]}
    assert items == sorted(items, key=lambda item: (item["created_at"], item["id"]))
    for item in items:
        for field in (
            "id",
            "project_id",
            "name",
            "description",
            "criteria_json",
            "created_at",
            "updated_at",
            "case_count",
            "cases",
        ):
            assert field in item, (field, item)
        assert item["case_count"] == len(item["cases"]) == 0, item
        assert item["cases"] == [], item

    single = http.get(f"/suites/{suite['id']}", headers=HEADERS)
    assert single.status_code == 200, single.text
    body = single.json()
    assert body["id"] == suite["id"] and body["name"] == "Smoke"
    assert body["criteria_json"] == {"env": "staging"}
    assert body["case_count"] == 0 and body["cases"] == []

    _assert_typed(
        http.get("/projects/proj-nope/suites", headers=HEADERS), 404, "project_not_found"
    )
    _assert_typed(http.get("/suites/SUITE-nope", headers=HEADERS), 404, "suite_not_found")
    other = http.get(f"/projects/{PROJECT_B}/suites", headers=HEADERS)
    assert other.status_code == 200, other.text
    assert other.json()["items"] == []
    _assert_typed(
        http.get(f"/suites/{suite['id']}", params={"project_id": PROJECT_B}, headers=HEADERS),
        404,
        "suite_not_found",
    )


# ---------------------------------------------------------------------------
# AC-2: PATCH / DELETE guards, UNIQUE conflict, validation, cascade
# ---------------------------------------------------------------------------
def test_ac2_patch_delete_guards_cascade_and_validation(client):
    conn, http = client
    first = _create(http, "Alpha")
    second = _create(http, "Beta")
    suite_id = first["id"]
    conn.execute(
        "UPDATE test_suites SET created_at = ?, updated_at = ? WHERE id = ?",
        ("2020-01-01T00:00:00Z", "2020-01-01T00:00:00Z", suite_id),
    )
    conn.execute(
        "INSERT INTO suite_cases (suite_id, case_id, order_no) VALUES (?, 'C1', 0)",
        (suite_id,),
    )
    conn.commit()

    patched = http.patch(
        f"/suites/{suite_id}",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "name": "Alpha-v2", "description": "changed"},
    )
    assert patched.status_code == 200, patched.text
    body = patched.json()
    assert body["id"] == suite_id
    assert body["project_id"] == PROJECT_A
    assert body["name"] == "Alpha-v2"
    assert body["description"] == "changed"
    assert body["created_at"] == "2020-01-01T00:00:00Z"
    assert body["updated_at"] != "2020-01-01T00:00:00Z", "updated_at must bump"
    persisted = conn.execute(
        "SELECT name, description FROM test_suites WHERE id = ?", (suite_id,)
    ).fetchone()
    assert (persisted[0], persisted[1]) == ("Alpha-v2", "changed")

    bad_patch_bodies = (
        {"project_id": PROJECT_A},
        {"project_id": PROJECT_A, "bogus": 1},
        {"project_id": PROJECT_A, "name": "   "},
        {"project_id": PROJECT_A, "name": ""},
        {"project_id": PROJECT_A, "criteria_json": ["not", "an", "object"]},
    )
    for payload in bad_patch_bodies:
        _assert_typed(
            http.patch(f"/suites/{suite_id}", headers=HEADERS, json=payload),
            422,
            "invalid_request",
        )
    assert _suite_name(conn, suite_id) == "Alpha-v2", "rejected PATCH must write 0 rows"

    conflict = http.patch(
        f"/suites/{suite_id}",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "name": second["name"]},
    )
    _assert_typed(conflict, 409, "suite_name_conflict")
    assert _suite_name(conn, suite_id) == "Alpha-v2", "409 must change 0 rows"

    same_name_other_project = http.post(
        f"/projects/{PROJECT_B}/suites", headers=HEADERS, json={"name": "Beta"}
    )
    assert same_name_other_project.status_code == 201, same_name_other_project.text

    _assert_typed(
        http.patch(
            f"/suites/{suite_id}",
            headers=HEADERS,
            json={"project_id": PROJECT_B, "name": "Hijack"},
        ),
        404,
        "suite_not_found",
    )
    unknown_patch = http.patch(
        "/suites/SUITE-nope",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "name": "X"},
    )
    _assert_typed(unknown_patch, 404, "suite_not_found")
    assert "SUITE-nope" not in unknown_patch.text
    assert _suite_name(conn, suite_id) == "Alpha-v2", "404 must change 0 rows"

    _assert_typed(
        http.delete(f"/suites/{suite_id}", params={"project_id": PROJECT_B}, headers=HEADERS),
        404,
        "suite_not_found",
    )
    assert (
        conn.execute("SELECT COUNT(*) FROM test_suites WHERE id = ?", (suite_id,)).fetchone()[0]
        == 1
    )

    deleted = http.delete(
        f"/suites/{suite_id}", params={"project_id": PROJECT_A}, headers=HEADERS
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json() == {"deleted": suite_id}
    assert (
        conn.execute("SELECT COUNT(*) FROM test_suites WHERE id = ?", (suite_id,)).fetchone()[0]
        == 0
    )
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM suite_cases WHERE suite_id = ?", (suite_id,)
        ).fetchone()[0]
        == 0
    )
    assert conn.execute("SELECT COUNT(*) FROM test_cases WHERE id = 'C1'").fetchone()[0] == 1
    _assert_typed(http.get(f"/suites/{suite_id}", headers=HEADERS), 404, "suite_not_found")


# ---------------------------------------------------------------------------
# AC-3: membership add / remove / reorder (all-or-nothing, in-tx ownership)
# ---------------------------------------------------------------------------
def test_ac3_membership_add_remove_reorder(client):
    conn, http = client
    suite_id = _create(http, "Members")["id"]

    added = http.post(
        f"/suites/{suite_id}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C1", "C2"]},
    )
    assert added.status_code in (200, 201), added.text
    assert _case_rows(conn, suite_id) == [("C1", 0), ("C2", 1)]
    assert _response_case_rows(added.json()) == [("C1", 0), ("C2", 1)]

    appended = http.post(
        f"/suites/{suite_id}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C3"]},
    )
    assert appended.status_code in (200, 201), appended.text
    assert _case_rows(conn, suite_id) == [("C1", 0), ("C2", 1), ("C3", 2)]
    assert _response_case_rows(appended.json()) == [("C1", 0), ("C2", 1), ("C3", 2)]

    before = _case_rows(conn, suite_id)
    _assert_typed(
        http.post(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C1"]},
        ),
        409,
        "case_already_in_suite",
    )
    rejected_adds = (
        ({"project_id": PROJECT_A, "case_ids": []}, 422, "invalid_request"),
        ({"project_id": PROJECT_A, "case_ids": "C1"}, 422, "invalid_request"),
        ({"project_id": PROJECT_A, "case_ids": ["C4", "C4"]}, 422, "invalid_request"),
        ({"project_id": PROJECT_A, "case_ids": ["NOPE"]}, 422, "case_not_in_project"),
        ({"project_id": PROJECT_A, "case_ids": ["C5"]}, 422, "case_not_in_project"),
        # QA-1 / SEC-M032-03: valid id first, foreign id last -> nothing commits
        ({"project_id": PROJECT_A, "case_ids": ["C4", "C5"]}, 422, "case_not_in_project"),
    )
    for payload, status, code in rejected_adds:
        resp = http.post(f"/suites/{suite_id}/cases", headers=HEADERS, json=payload)
        detail = _assert_typed(resp, status, code)
        if "C5" in payload["case_ids"]:
            assert "C5" not in resp.text
            assert detail["code"] == "case_not_in_project"
    assert _case_rows(conn, suite_id) == before, "rejected add must write 0 membership"

    removed = http.delete(
        f"/suites/{suite_id}/cases/C2", params={"project_id": PROJECT_A}, headers=HEADERS
    )
    assert removed.status_code == 200, removed.text
    assert [case_id for case_id, _order in _case_rows(conn, suite_id)] == ["C1", "C3"]
    assert [case_id for case_id, _order in _response_case_rows(removed.json())] == [
        "C1",
        "C3",
    ]
    _assert_typed(
        http.delete(
            f"/suites/{suite_id}/cases/C2", params={"project_id": PROJECT_A}, headers=HEADERS
        ),
        404,
        "membership_not_found",
    )
    _assert_typed(
        http.delete(
            f"/suites/{suite_id}/cases/C1", params={"project_id": PROJECT_B}, headers=HEADERS
        ),
        404,
        "suite_not_found",
    )
    _assert_typed(
        http.delete(
            "/suites/SUITE-nope/cases/C1", params={"project_id": PROJECT_A}, headers=HEADERS
        ),
        404,
        "suite_not_found",
    )
    assert [case_id for case_id, _order in _case_rows(conn, suite_id)] == ["C1", "C3"]

    reordered = http.put(
        f"/suites/{suite_id}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C3", "C1"]},
    )
    assert reordered.status_code == 200, reordered.text
    assert _case_rows(conn, suite_id) == [("C3", 0), ("C1", 1)]
    assert _response_case_rows(reordered.json()) == [("C3", 0), ("C1", 1)]

    _assert_typed(
        http.put(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C3"]},
        ),
        422,
        "membership_mismatch",
    )
    dup = _assert_typed(
        http.put(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C3", "C3", "C1"]},
        ),
        422,
    )
    assert dup["code"] in {"invalid_request", "membership_mismatch"}
    _assert_typed(
        http.put(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C3", "C1", "C2"]},
        ),
        422,
        "membership_mismatch",
    )
    unknown = _assert_typed(
        http.put(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C3", "NOPE"]},
        ),
        422,
    )
    assert unknown["code"] in {"case_not_in_project", "membership_mismatch"}
    assert _case_rows(conn, suite_id) == [("C3", 0), ("C1", 1)], "bad reorder must 0 row"

    _assert_typed(
        http.put(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_B, "case_ids": ["C1", "C3"]},
        ),
        404,
        "suite_not_found",
    )
    _assert_typed(
        http.post(
            "/suites/SUITE-nope/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C1"]},
        ),
        404,
        "suite_not_found",
    )
    assert _case_rows(conn, suite_id) == [("C3", 0), ("C1", 1)]


# ---------------------------------------------------------------------------
# AC-4: run-suite designs one campaign with the suite's ordered case list
# ---------------------------------------------------------------------------
def test_ac4_run_designs_campaign_in_suite_order(client, monkeypatch):
    conn, http = client
    suite_id = _create(http, "RunSuite")["id"]
    for case_id in ("C3", "C1", "C2"):
        resp = http.post(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": [case_id]},
        )
        assert resp.status_code in (200, 201), resp.text

    calls: list[tuple[str, list[str]]] = []
    real_design = CampaignService.design

    def spy(self, project_id, case_ids, **kwargs):
        calls.append((project_id, list(case_ids)))
        return real_design(self, project_id, case_ids, **kwargs)

    monkeypatch.setattr(CampaignService, "design", spy)

    first = http.post(
        f"/suites/{suite_id}/run", headers=HEADERS, json={"project_id": PROJECT_A}
    )
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["project_id"] == PROJECT_A
    assert body["status"] == "designed"
    assert body["case_count"] == 3
    assert body["case_ids"] == ["C3", "C1", "C2"]
    assert body["run_ids"] == []
    campaign_id = body["campaign_id"]
    assert campaign_id
    assert calls == [(PROJECT_A, ["C3", "C1", "C2"])], calls

    stored = http.app.state.repository.get_campaign(PROJECT_A, campaign_id)
    assert stored is not None and stored["status"] == "designed"

    second = http.post(
        f"/suites/{suite_id}/run", headers=HEADERS, json={"project_id": PROJECT_A}
    )
    assert second.status_code == 201, second.text
    assert second.json()["campaign_id"] != campaign_id

    empty_id = _create(http, "EmptySuite")["id"]
    campaigns_before = _campaign_count(conn)
    detail = _assert_typed(
        http.post(f"/suites/{empty_id}/run", headers=HEADERS, json={"project_id": PROJECT_A}),
        409,
        "empty_suite",
    )
    assert detail["code"] == "empty_suite"
    assert _campaign_count(conn) == campaigns_before, "empty suite must create 0 campaign"

    _assert_typed(
        http.post(f"/suites/{suite_id}/run", headers=HEADERS, json={"project_id": PROJECT_B}),
        404,
        "suite_not_found",
    )
    _assert_typed(
        http.post("/suites/SUITE-nope/run", headers=HEADERS, json={"project_id": PROJECT_A}),
        404,
        "suite_not_found",
    )
    assert _campaign_count(conn) == campaigns_before

    defaulted = http.post(f"/suites/{suite_id}/run", headers=HEADERS)
    assert defaulted.status_code == 201, defaulted.text
    assert defaulted.json()["status"] == "designed"
    assert defaulted.json()["project_id"] == PROJECT_A


# ---------------------------------------------------------------------------
# AC-5: token gate (401 before SQL), bounded body 413, caps, static errors
# ---------------------------------------------------------------------------
def test_ac5_token_gate_and_payload_bounds(client):
    conn, http = client
    suite_id = _create(http, "Guarded")["id"]
    before = conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0]

    traced: list[str] = []
    conn.set_trace_callback(traced.append) if hasattr(conn, "set_trace_callback") else None
    routes = (
        ("post", f"/projects/{PROJECT_A}/suites", {"json": {"name": "Anon"}}),
        ("get", f"/projects/{PROJECT_A}/suites", {}),
        ("patch", f"/suites/{suite_id}", {"json": {"project_id": PROJECT_A, "name": "X"}}),
        ("delete", f"/suites/{suite_id}", {"params": {"project_id": PROJECT_A}}),
        ("post", f"/suites/{suite_id}/run", {"json": {"project_id": PROJECT_A}}),
    )
    for method, path, kwargs in routes:
        for auth in (None, "Bearer wrong-token", "Bearer invalid-token"):
            headers = {} if auth is None else {"Authorization": auth}
            resp = getattr(http, method)(path, headers=headers, **kwargs)
            assert resp.status_code == 401, (path, resp.text)
            assert resp.headers.get("www-authenticate") == "Bearer"
    assert traced == [], f"401 must happen before any SQL: {traced[:3]}"
    assert conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == before
    if hasattr(conn, "set_trace_callback"):
        conn.set_trace_callback(None)

    server_src = (
        Path(__file__).resolve().parents[2] / "app" / "api" / "server.py"
    ).read_text(encoding="utf-8")
    mount_lines = [
        line for line in server_src.splitlines() if "suites_router" in line and "include_router" in line
    ]
    assert len(mount_lines) == 1, mount_lines
    assert "_require_settings_token" in mount_lines[0]

    ok = http.post(
        f"/projects/{PROJECT_A}/suites",
        headers=HEADERS,
        json={"name": "n" * 200, "description": "d" * 2000},
    )
    assert ok.status_code == 201, ok.text
    criteria_at_cap = {"k": "x" * 16375}
    assert len(json.dumps(criteria_at_cap)) == 16384
    at_cap = http.post(
        f"/projects/{PROJECT_A}/suites",
        headers=HEADERS,
        json={"name": "criteria-at-cap", "criteria_json": criteria_at_cap},
    )
    assert at_cap.status_code == 201, at_cap.text
    rows = conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0]

    over_cap_bodies = (
        {"name": "n" * 201},
        {"name": "Sensitive-Name-Value", "unknown_field": True},
        {"name": "desc-over", "description": "d" * 2001},
        {"name": "criteria-over", "criteria_json": {"k": "x" * 16377}},
        {"name": ""},
        {"name": "   "},
        {"name": 123},
    )
    for payload in over_cap_bodies:
        resp = http.post(f"/projects/{PROJECT_A}/suites", headers=HEADERS, json=payload)
        _assert_typed(resp, 422, "invalid_request")
        assert "Traceback" not in resp.text
        if "Sensitive-Name-Value" in payload.values():
            assert "Sensitive-Name-Value" not in resp.text
    assert (
        conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == rows
    ), "over-cap / blank / wrong-type body must write 0 rows"

    too_big = b"{" + b"a" * (256 * 1024)
    declared = http.post(
        f"/projects/{PROJECT_A}/suites",
        headers={**HEADERS, "Content-Type": "application/json"},
        content=too_big,
    )
    _assert_typed(declared, 413, "payload_too_large")
    streamed = http.post(
        f"/projects/{PROJECT_A}/suites",
        headers={**HEADERS, "Content-Type": "application/json"},
        content=iter([b"a" * 131072, b"a" * 131073]),
    )
    _assert_typed(streamed, 413, "payload_too_large")
    assert conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == rows

    too_many_ids = [f"C-{index}" for index in range(1001)]
    add_over = http.post(
        f"/suites/{suite_id}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": too_many_ids},
    )
    _assert_typed(add_over, 422, "invalid_request")
    assert _case_rows(conn, suite_id) == []

    raw = http.post(
        f"/projects/{PROJECT_A}/suites",
        headers={**HEADERS, "Content-Type": "application/json"},
        content=b"{not json",
    )
    assert raw.status_code == 422, raw.text
    assert "Traceback" not in raw.text
    assert conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == rows


# ---------------------------------------------------------------------------
# AC-6: schema stays v10, no new tables, no raw SQL inside app/suites
# ---------------------------------------------------------------------------
def test_ac6_no_new_schema_and_repository_only_writes(client):
    conn, http = client
    assert migrations.SCHEMA_VERSION == 10
    assert migrations.current_version(conn) == 10
    tables_before = _table_names(conn)

    suite = _create(http, "SchemaSafe")
    http.post(
        f"/suites/{suite['id']}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C1"]},
    )
    assert _table_names(conn) == tables_before, "suite CRUD must not add tables"
    assert migrations.current_version(conn) == 10
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM suite_cases WHERE suite_id = ?", (suite["id"],)
        ).fetchone()[0]
        == 1
    )

    spec = importlib.util.find_spec("app.suites")
    assert spec is not None and spec.submodule_search_locations, (
        "app/suites package is missing (design DR-1)"
    )
    root = Path(next(iter(spec.submodule_search_locations)))
    scanned = sorted(root.rglob("*.py"))
    assert scanned, "app/suites package holds no modules"
    for path in scanned:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
                assert "sqlite3" not in names, path
            elif isinstance(node, ast.ImportFrom):
                assert node.module != "sqlite3", path
            elif isinstance(node, ast.Attribute):
                assert node.attr not in {"execute", "executemany", "executescript"}, (
                    path,
                    node.lineno,
                )
