"""M-032 / F-108 wave-1 acceptance oracles — TestSuite API (AC-1..AC-6).

The HTTP seams are driven through the real ``app.api.server.create_app`` with an
auth'd ``TestClient`` over a temp SQLite workspace migrated to v10. Every
criterion has an independent persisted-state oracle (direct row reads on the
same database) next to its response assertion.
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
        (PROJECT_A, "ST-A", "SC-A", ("C1", "C2", "C3")),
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
    assert isinstance(detail.get("code"), str) and detail["code"], detail
    return detail


def _assert_typed(resp: Any, status: int) -> dict[str, Any]:
    return _assert_typed_in(resp, status)


def _create(http: Any, name: str, **extra: Any) -> dict[str, Any]:
    payload = {"name": name, **extra}
    resp = http.post(f"/projects/{PROJECT_A}/suites", headers=HEADERS, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _case_rows(conn: sqlite3.Connection, suite_id: str) -> list[tuple[str, int]]:
    rows = conn.execute(
        "SELECT case_id, order_no FROM suite_cases WHERE suite_id = ?"
        " ORDER BY order_no, case_id",
        (suite_id,),
    ).fetchall()
    return [(str(row[0]), int(row[1])) for row in rows]


def _case_ids(conn: sqlite3.Connection, suite_id: str) -> list[str]:
    return [case_id for case_id, _order in _case_rows(conn, suite_id)]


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
        assert item["case_count"] == 0, item
        assert item["cases"] == [], item

    single = http.get(f"/suites/{suite['id']}", headers=HEADERS)
    assert single.status_code == 200, single.text
    body = single.json()
    assert body["id"] == suite["id"] and body["name"] == "Smoke"
    assert body["criteria_json"] == {"env": "staging"}
    if "cases" in body:
        assert body["cases"] == []
    if "case_count" in body:
        assert body["case_count"] == 0

    _assert_typed(http.get("/projects/proj-nope/suites", headers=HEADERS), 404)
    _assert_typed(http.get("/suites/SUITE-nope", headers=HEADERS), 404)
    other = http.get(f"/projects/{PROJECT_B}/suites", headers=HEADERS)
    assert other.status_code == 200, other.text
    assert other.json()["items"] == []
    _assert_typed(
        http.get(
            f"/suites/{suite['id']}", params={"project_id": PROJECT_B}, headers=HEADERS
        ),
        404,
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
        _assert_typed(http.patch(f"/suites/{suite_id}", headers=HEADERS, json=payload), 422)
    assert _suite_name(conn, suite_id) == "Alpha-v2", "rejected PATCH must write 0 rows"

    conflict = http.patch(
        f"/suites/{suite_id}",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "name": second["name"]},
    )
    _assert_typed(conflict, 409)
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
    )
    _assert_typed(
        http.patch(
            "/suites/SUITE-nope",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "name": "X"},
        ),
        404,
    )
    assert _suite_name(conn, suite_id) == "Alpha-v2", "404 must change 0 rows"

    _assert_typed(
        http.delete(
            f"/suites/{suite_id}", params={"project_id": PROJECT_B}, headers=HEADERS
        ),
        404,
    )
    assert conn.execute(
        "SELECT COUNT(*) FROM test_suites WHERE id = ?", (suite_id,)
    ).fetchone()[0] == 1

    deleted = http.delete(
        f"/suites/{suite_id}", params={"project_id": PROJECT_A}, headers=HEADERS
    )
    assert deleted.status_code == 204, deleted.text
    assert conn.execute(
        "SELECT COUNT(*) FROM test_suites WHERE id = ?", (suite_id,)
    ).fetchone()[0] == 0
    assert conn.execute(
        "SELECT COUNT(*) FROM suite_cases WHERE suite_id = ?", (suite_id,)
    ).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM test_cases WHERE id = 'C1'").fetchone()[0] == 1
    _assert_typed(http.get(f"/suites/{suite_id}", headers=HEADERS), 404)


# ---------------------------------------------------------------------------
# AC-3: membership add / remove / reorder (all-or-nothing)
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

    appended = http.post(
        f"/suites/{suite_id}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C3"]},
    )
    assert appended.status_code in (200, 201), appended.text
    assert _case_rows(conn, suite_id) == [("C1", 0), ("C2", 1), ("C3", 2)]

    before = _case_rows(conn, suite_id)
    _assert_typed(
        http.post(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C1"]},
        ),
        409,
    )
    rejected_adds = (
        {"project_id": PROJECT_A, "case_ids": ["C3", "C3"]},
        {"project_id": PROJECT_A, "case_ids": []},
        {"project_id": PROJECT_A, "case_ids": "C1"},
        {"project_id": PROJECT_A, "case_ids": ["NOPE"]},
        {"project_id": PROJECT_A, "case_ids": ["C5"]},
    )
    for payload in rejected_adds:
        _assert_typed_in(
            http.post(f"/suites/{suite_id}/cases", headers=HEADERS, json=payload),
            (404, 409, 422),
        )
    assert _case_rows(conn, suite_id) == before, "rejected add must write 0 membership"

    removed = http.delete(
        f"/suites/{suite_id}/cases/C2", params={"project_id": PROJECT_A}, headers=HEADERS
    )
    assert removed.status_code in (200, 204), removed.text
    assert _case_ids(conn, suite_id) == ["C1", "C3"]
    _assert_typed(
        http.delete(
            f"/suites/{suite_id}/cases/C2",
            params={"project_id": PROJECT_A},
            headers=HEADERS,
        ),
        404,
    )
    _assert_typed(
        http.delete(
            f"/suites/{suite_id}/cases/C1",
            params={"project_id": PROJECT_B},
            headers=HEADERS,
        ),
        404,
    )
    assert _case_ids(conn, suite_id) == ["C1", "C3"]

    reordered = http.put(
        f"/suites/{suite_id}/cases",
        headers=HEADERS,
        json={"project_id": PROJECT_A, "case_ids": ["C3", "C1"]},
    )
    assert reordered.status_code in (200, 201, 204), reordered.text
    assert _case_rows(conn, suite_id) == [("C3", 0), ("C1", 1)]

    for bad_ids in (["C3"], ["C3", "C3", "C1"], ["C3", "C1", "C2"], ["C3", "NOPE"]):
        _assert_typed_in(
            http.put(
                f"/suites/{suite_id}/cases",
                headers=HEADERS,
                json={"project_id": PROJECT_A, "case_ids": bad_ids},
            ),
            (404, 422),
        )
    assert _case_rows(conn, suite_id) == [("C3", 0), ("C1", 1)], "bad reorder must 0 row"

    _assert_typed(
        http.put(
            f"/suites/{suite_id}/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_B, "case_ids": ["C1", "C3"]},
        ),
        404,
    )
    _assert_typed(
        http.post(
            "/suites/SUITE-nope/cases",
            headers=HEADERS,
            json={"project_id": PROJECT_A, "case_ids": ["C1"]},
        ),
        404,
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
    assert first.status_code in (200, 201), first.text
    body = first.json()
    assert body["status"] == "designed"
    assert body["case_count"] == 3
    assert body["case_ids"] == ["C3", "C1", "C2"]
    campaign_id = body["campaign_id"]
    assert campaign_id
    assert calls == [(PROJECT_A, ["C3", "C1", "C2"])], calls

    stored = app_state_campaigns(http).get_campaign(PROJECT_A, campaign_id)
    assert stored is not None and stored["status"] == "designed"

    second = http.post(
        f"/suites/{suite_id}/run", headers=HEADERS, json={"project_id": PROJECT_A}
    )
    assert second.status_code in (200, 201), second.text
    assert second.json()["campaign_id"] != campaign_id

    empty_id = _create(http, "EmptySuite")["id"]
    campaigns_before = _campaign_count(conn)
    detail = _assert_typed(
        http.post(
            f"/suites/{empty_id}/run", headers=HEADERS, json={"project_id": PROJECT_A}
        ),
        422,
    )
    assert detail["code"] == "empty_suite", detail
    assert _campaign_count(conn) == campaigns_before, "empty suite must create 0 campaign"

    _assert_typed(
        http.post(
            f"/suites/{suite_id}/run", headers=HEADERS, json={"project_id": PROJECT_B}
        ),
        404,
    )
    _assert_typed(
        http.post(
            "/suites/SUITE-nope/run", headers=HEADERS, json={"project_id": PROJECT_A}
        ),
        404,
    )
    assert _campaign_count(conn) == campaigns_before

    defaulted = http.post(f"/suites/{suite_id}/run", headers=HEADERS)
    assert defaulted.status_code in (200, 201), defaulted.text
    assert defaulted.json()["status"] == "designed"


def app_state_campaigns(http: Any) -> Any:
    # TestClient exposes the ASGI app; the campaign service reaches the same repo.
    from app.campaigns.service import CampaignService as service_cls

    return service_cls(http.app.state.repository)


# ---------------------------------------------------------------------------
# AC-5: token gate (401 before SQL), bounds, typed error vocabulary
# ---------------------------------------------------------------------------
def test_ac5_token_gate_and_payload_bounds(client):
    conn, http = client
    suite_id = _create(http, "Guarded")["id"]
    before = conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0]

    routes = (
        ("post", f"/projects/{PROJECT_A}/suites", {"json": {"name": "Anon"}}),
        ("get", f"/projects/{PROJECT_A}/suites", {}),
        ("patch", f"/suites/{suite_id}", {"json": {"project_id": PROJECT_A, "name": "X"}}),
        ("delete", f"/suites/{suite_id}", {"params": {"project_id": PROJECT_A}}),
        ("post", f"/suites/{suite_id}/run", {"json": {"project_id": PROJECT_A}}),
    )
    for method, path, kwargs in routes:
        missing = getattr(http, method)(path, **kwargs)
        assert missing.status_code == 401, (path, missing.text)
        assert missing.headers.get("www-authenticate") == "Bearer"
        wrong = getattr(http, method)(
            path, headers={"Authorization": "Bearer wrong-token"}, **kwargs
        )
        assert wrong.status_code == 401, (path, wrong.text)
        assert wrong.headers.get("www-authenticate") == "Bearer"
    assert conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == before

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
        {"name": "desc-over", "description": "d" * 2001},
        {"name": "criteria-over", "criteria_json": {"k": "x" * 16377}},
        {"name": ""},
        {"name": "   "},
        {"name": 123},
    )
    for payload in over_cap_bodies:
        resp = http.post(f"/projects/{PROJECT_A}/suites", headers=HEADERS, json=payload)
        _assert_typed(resp, 422)
        assert "Traceback" not in resp.text
    assert (
        conn.execute("SELECT COUNT(*) FROM test_suites").fetchone()[0] == rows
    ), "over-cap / blank / wrong-type body must write 0 rows"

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
    assert conn.execute(
        "SELECT COUNT(*) FROM suite_cases WHERE suite_id = ?", (suite["id"],)
    ).fetchone()[0] == 1

    spec = importlib.util.find_spec("app.suites")
    assert spec is not None and spec.submodule_search_locations, (
        "app/suites package is missing (F-108 In Scope)"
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
