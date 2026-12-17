"""Regression tests for review findings H-07, H-13, H-06, M-14, M-15, M-23, M-37."""
from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.api.server import create_app
from app.api.settings_router import MAX_SETTINGS_BODY_BYTES
from app.campaigns.service import CampaignService
from app.evidence.store import V2_KINDS, EvidenceStore
from app.repository.repository import Repository
from app.settings.registry import SettingKey
from app.storage import initialize_schema, open_connection

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ID = "proj-review-fixes"
AUTH = {"Authorization": "Bearer s3cret"}


def _wait_for(predicate: Any, timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("condition not reached before the deadline")


def _new_db(tmp_path: Path, name: str) -> sqlite3.Connection:
    conn = open_connection(tmp_path / name)
    initialize_schema(conn)
    return conn


# --------------------------------------------------------------------------
# H-07 — concurrent readers never see uncommitted write-tx state
# --------------------------------------------------------------------------


def test_h07_reader_blocks_on_open_write_tx_and_never_sees_uncommitted_row(tmp_path):
    conn = _new_db(tmp_path, "h07.db")
    repo = Repository(conn)
    started = threading.Event()
    release = threading.Event()
    done = threading.Event()
    seen: list[list[Any]] = []

    def failing_tx(c: sqlite3.Connection) -> None:
        c.execute(
            "INSERT INTO projects (id, name, created_at, updated_at)"
            " VALUES ('P-H07', 'pending', 't', 't')"
        )
        started.set()
        release.wait(5)
        raise RuntimeError("rollback this write")

    def write() -> None:
        try:
            repo.write_tx(failing_tx)
        except RuntimeError:
            pass

    def read() -> None:
        rows = conn.execute("SELECT id FROM projects WHERE id = 'P-H07'").fetchall()
        seen.append([row[0] for row in rows])
        done.set()

    writer = threading.Thread(target=write)
    reader = threading.Thread(target=read)
    try:
        writer.start()
        assert started.wait(5), "write transaction did not start"
        reader.start()
        assert not done.wait(0.2), (
            "reader ran inside the writer's open transaction and could observe uncommitted rows"
        )
        release.set()
        writer.join(5)
        reader.join(5)
        assert done.is_set(), "reader never completed after rollback"
        assert seen == [[]], "reader saw a row that was rolled back"
        assert conn.execute("SELECT COUNT(*) FROM projects WHERE id = 'P-H07'").fetchone()[0] == 0
    finally:
        release.set()
        writer.join(5)
        reader.join(5)
        repo.close()
        conn.close()


def test_h07_reader_sees_committed_write_after_tx_finishes(tmp_path):
    conn = _new_db(tmp_path, "h07-commit.db")
    repo = Repository(conn)
    try:
        repo.write_tx(
            lambda c: c.execute(
                "INSERT INTO projects (id, name, created_at, updated_at)"
                " VALUES ('P-H07-OK', 'committed', 't', 't')"
            )
        )
        rows = conn.execute("SELECT id FROM projects WHERE id = 'P-H07-OK'").fetchall()
        assert [row[0] for row in rows] == ["P-H07-OK"]
    finally:
        repo.close()
        conn.close()


# --------------------------------------------------------------------------
# H-13 — catalog manifest drift (S-CYBERSECURITY -> anthropic-cybersecurity.json)
# --------------------------------------------------------------------------


def test_h13_cybersecurity_skill_maps_to_shipped_manifest(tmp_path):
    conn = open_connection(tmp_path / "catalog.db")
    app = create_app(connection=conn, token="s3cret")
    try:
        with TestClient(app) as client:
            response = client.get("/catalog/defaults", headers=AUTH)
        assert response.status_code == 200
        skills = {entry["id"]: entry for entry in response.json()["skills"]}
        entry = skills["anthropic-cybersecurity-skills"]
        assert entry["builtin"] is True
        assert entry["active"] is True
        assert entry["source"] == "app/extensions/builtin/skills/anthropic-cybersecurity.json"
        assert entry["manifest_id"] == "S-CYBERSECURITY"
        scientific = skills["scientific-agent-skills"]
        assert scientific["builtin"] is True
        assert scientific["active"] is True
        assert scientific["source"] == "app/extensions/builtin/skills/scientific-agent-skills.json"
    finally:
        conn.close()


# --------------------------------------------------------------------------
# H-06 — unsupported inbound WS frames fail loudly with session.error
# --------------------------------------------------------------------------


def test_h06_unsupported_inbound_ws_frame_answers_with_session_error(tmp_path):
    conn = open_connection(tmp_path / "ws.db")
    app = create_app(connection=conn)
    try:
        with TestClient(app) as client:
            with client.websocket_connect("/ws") as ws:
                _wait_for(lambda: app.state.events.subscriber_count == 1)
                ws.send_json({"event": "chat.message", "text": "hello"})
                frame = ws.receive_json()
                assert frame["event"] == "session.error"
                assert frame["payload"]["code"] == "unsupported_event"
                assert "chat.message" in frame["payload"]["message"]
                # Protocol stays usable for server-to-client events afterwards.
                app.state.events.publish("session.started", {"run_id": "R-1"})
                assert ws.receive_json() == {
                    "event": "session.started",
                    "payload": {"run_id": "R-1"},
                }
    finally:
        conn.close()


# --------------------------------------------------------------------------
# M-14 — CORS allows If-Match (UI DELETE /settings/{key})
# --------------------------------------------------------------------------


def test_m14_cors_preflight_allows_if_match(tmp_path):
    conn = open_connection(tmp_path / "cors.db")
    app = create_app(connection=conn)
    try:
        with TestClient(app) as client:
            response = client.options(
                "/settings/svc.grad",
                headers={
                    "Origin": "tauri://localhost",
                    "Access-Control-Request-Method": "DELETE",
                    "Access-Control-Request-Headers": "If-Match, Authorization",
                },
            )
        assert response.status_code == 200
        allowed = response.headers.get("access-control-allow-headers", "").lower()
        assert "if-match" in allowed, allowed
    finally:
        conn.close()


# --------------------------------------------------------------------------
# M-15 — PUT /settings/{key} returns the full SettingsRecord shape
# --------------------------------------------------------------------------


def test_m15_put_setting_returns_full_settings_record(tmp_path):
    conn = _new_db(tmp_path, "settings-m15.db")
    keys = [
        SettingKey(key="svc.grad", type="string", default="g-default"),
        SettingKey(key="svc.secret", type="secret", secret=True, default=None),
    ]
    app = create_app(connection=conn, settings_keys=keys)
    try:
        with TestClient(app) as client:
            response = client.put(
                "/settings/svc.grad",
                json={"scope": "global", "scope_id": "", "value": "v1", "if_revision": 0},
            )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["key"] == "svc.grad"
        assert body["scope"] == "global"
        assert body["scope_id"] == ""
        assert body["revision"] == 1
        assert body["etag"] == '"1"'
        assert body["value"] == "v1"
        assert body["source"] == {"scope": "global", "scope_id": ""}
        assert body["type"] == "string"
        assert body["secret"] is False
        assert body["restart"] is False
        assert body["is_set"] is True
    finally:
        conn.close()


# --------------------------------------------------------------------------
# M-23 — resume never reuses a PASS from the campaign being resumed
# --------------------------------------------------------------------------


def _seed_campaign_project(conn: sqlite3.Connection, case_ids: list[str]) -> None:
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "Review fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')",
        (PROJECT_ID,),
    )
    conn.execute(
        "INSERT INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    for case_id in case_ids:
        conn.execute(
            "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority,"
            " payload_json, updated_at) VALUES (?, 'SC1', ?, 'case', 'e2e', 'P1', '{}',"
            " '2026-01-01T00:00:00Z')",
            (case_id, case_id),
        )
    conn.commit()


def _evidence_bundle(store: EvidenceStore, case_id: str, run_id: str) -> str:
    for kind in V2_KINDS:
        store.record_text(
            project_id=PROJECT_ID,
            run_id=run_id,
            case_id=case_id,
            kind=kind,
            filename=f"{kind}.txt",
            text=f"{kind} for {case_id}",
        )
    return str(store.case_dir(PROJECT_ID, run_id, case_id))


def test_m23_resume_never_reuses_own_campaign_pass_but_reuses_other_campaign(tmp_path):
    conn = _new_db(tmp_path, "m23.db")
    _seed_campaign_project(conn, ["TC-01"])
    repo = Repository(conn)
    service = CampaignService(repo)
    evidence = EvidenceStore(tmp_path / "evidence")
    try:
        campaign_id = service.design(PROJECT_ID, ["TC-01"], build_path=WORKSPACE_ROOT)
        service.start(campaign_id)
        bundle = _evidence_bundle(evidence, "TC-01", "RUN-own")
        service.record_case_result(
            campaign_id,
            "TC-01",
            passed=2,
            failed=0,
            skipped=0,
            exit_code=0,
            duration_ms=10,
            evidence_dir=bundle,
            run_id="RUN-own",
        )

        own_plan = service.resume(campaign_id)
        assert own_plan["reused"] == [], "own campaign PASS must never be reused"
        assert own_plan["missing"] == ["TC-01"], "own PASS must be classified not-reused"

        fresh = service.design(PROJECT_ID, ["TC-01"], build_path=WORKSPACE_ROOT)
        other_plan = service.resume(fresh)
        assert other_plan["reused"] == ["TC-01"], "other-campaign reuse (AC-33) must stay green"
    finally:
        repo.close()
        conn.close()


# --------------------------------------------------------------------------
# M-37 — bounded settings request body -> 413
# --------------------------------------------------------------------------


def test_m37_oversized_settings_body_is_rejected_with_413(tmp_path):
    conn = _new_db(tmp_path, "settings-m37.db")
    keys = [SettingKey(key="svc.grad", type="string", default="g-default")]
    app = create_app(connection=conn, settings_keys=keys)
    try:
        with TestClient(app) as client:
            response = client.put(
                "/settings/svc.grad",
                json={
                    "scope": "global",
                    "scope_id": "",
                    "value": "x" * (MAX_SETTINGS_BODY_BYTES + 1),
                    "if_revision": 0,
                },
            )
            validate = client.post(
                "/settings/validate",
                json={
                    "key": "svc.grad",
                    "scope": "global",
                    "scope_id": "",
                    "value": "x" * (MAX_SETTINGS_BODY_BYTES + 1),
                },
            )
        assert response.status_code == 413, response.text
        assert response.json()["detail"]["code"] == "payload_too_large"
        assert validate.status_code == 413, validate.text
        count = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
        assert count == 0
    finally:
        conn.close()
