"""M-022 / F-079 acceptance oracles — Desktop Evidence & Checks (AC-8..AC-12).

Pure Python: no LLM, no vision, no network, no external tool. Exercises the
real ``EvidenceStore`` / ``CampaignService`` / ``evaluate_machine_checks``
seams against a migrated v9 SQLite connection and real evidence directories.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path

import pytest

from app.evidence.store import (
    DESKTOP_TARGET_KINDS,
    MOBILE_TARGET_KINDS,
    PROCESS_EVIDENCE_KINDS,
    V2_KINDS,
    EvidenceError,
    EvidenceStore,
    verify_bundle_dir,
)
from app.security.secret_masker import API_KEY, JWT, PASSWORD, mask
from app.security.secrets import assert_clean_text
from app.storage import initialize_schema, migrations, open_connection

PROJECT_ID = "proj-m022"
RUN_ID = "run-desktop-1"
CASE_ID = "case-desktop-1"


def _fresh_db(tmp_path: Path) -> sqlite3.Connection:
    conn = open_connection(tmp_path / "m022-desktop-evidence.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def _seed_case(
    conn: sqlite3.Connection,
    case_id: str = CASE_ID,
    *,
    payload: dict | None = None,
    target_kind: str | None = "desktop",
) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "M-022 fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('ST1', ?, 'ST1', 'story', '2026-01-01T00:00:00Z')",
        (PROJECT_ID,),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'ST1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO test_cases (id, scenario_id, code, title, test_type, priority,"
        " payload_json, updated_at) VALUES (?, 'SC1', ?, 'desktop case', 'e2e', 'P1', ?, ?)",
        (case_id, case_id, json.dumps(payload or {}), "2026-01-01T00:00:00Z"),
    )
    if target_kind is not None:
        assert migrations.current_version(conn) == 10, "target_bindings requires schema v9+"
        conn.execute(
            "INSERT INTO target_bindings (case_id, step_no, target_kind, role, name,"
            " locator_json, updated_at) VALUES (?, 1, ?, 'button', 'Login', '{}', ?)",
            (case_id, target_kind, "2026-01-01T00:00:00Z"),
        )
    conn.commit()


def _envelope(nodes: list[dict], app_ref: str | None = "com.example.App") -> dict:
    sid = "sid-desktop-env-1"
    out_nodes = []
    for index, node in enumerate(nodes):
        out_nodes.append(
            {
                "ref": f"@{sid}:e{index + 1}",
                "role": node.get("role", "button"),
                "name": node.get("name", ""),
                "value": node.get("value"),
                "enabled": node.get("enabled", False),
                "depth": 0,
                "parent_ref": None,
            }
        )
    return {
        "nodes": out_nodes,
        "snapshot_id": sid,
        "target_kind": "desktop",
        "truncated": False,
        "complete": True,
        "app_ref": app_ref,
        "device_ref": "workstation-1",
    }


def _write_bundle(
    store: EvidenceStore,
    root: Path,
    envelope: dict,
    *,
    case_id: str = CASE_ID,
    run_id: str = RUN_ID,
    with_ui_tree: bool = True,
) -> Path:
    store.record(
        kind="screenshot",
        filename="screenshot.png",
        data=b"\x89PNG\r\n\x1a\n",
        project_id=PROJECT_ID,
        run_id=run_id,
        case_id=case_id,
    )
    store.record(
        kind="log",
        filename="log.txt",
        data=b"desktop runner finished",
        project_id=PROJECT_ID,
        run_id=run_id,
        case_id=case_id,
    )
    if with_ui_tree:
        store.record(
            kind="ui_tree",
            filename="ui_tree.json",
            data=json.dumps(envelope).encode("utf-8"),
            project_id=PROJECT_ID,
            run_id=run_id,
            case_id=case_id,
        )
    return root / PROJECT_ID / run_id / case_id


def _record(
    conn: sqlite3.Connection,
    root: Path,
    case_dir: Path,
    case_id: str = CASE_ID,
    *,
    run_id: str = RUN_ID,
):
    from app.campaigns.service import CampaignService
    from app.repository.repository import Repository

    service = CampaignService(Repository(conn), evidence_root=root)
    campaign_id = service.design(PROJECT_ID, [case_id])
    service.start(campaign_id)
    return service.record_case_result(
        campaign_id,
        case_id,
        passed=1,
        failed=0,
        skipped=0,
        exit_code=0,
        duration_ms=5,
        evidence_dir=str(case_dir),
        run_id=run_id,
    )


# --------------------------------------------------------------------- AC-8
def test_ac8_desktop_target_kinds_constant_and_legacy_profiles_unchanged():
    from app.targets.mobile_evidence import MACHINE_CHECK_KINDS

    assert DESKTOP_TARGET_KINDS == ("screenshot", "log", "ui_tree")
    assert MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")
    assert V2_KINDS == ("screenshot", "trace", "video", "log")
    assert PROCESS_EVIDENCE_KINDS == ("log",)
    assert MACHINE_CHECK_KINDS == (
        "ui_contains",
        "ui_not_contains",
        "role_state",
        "app_running",
    )
    # The brief literal says SCHEMA_VERSION == 7 / no _LADDER entry >= 8, written
    # before M-021 raised the schema head to v9. The operative invariant of F-079
    # is "adds no migration", so assert today's head and no step above it.
    assert migrations.SCHEMA_VERSION == 10, "F-079 adds no new migration step"
    assert [key for key in migrations._LADDER if key >= 11] == []


# --------------------------------------------------------------------- AC-9
def test_ac9_evidence_profile_target_kind_mapping_and_pre_migration_db(tmp_path):
    from app.campaigns.service import CampaignService
    from app.repository.repository import Repository

    conn = _fresh_db(tmp_path)
    assert migrations.current_version(conn) == 10
    _seed_case(conn, "case-desktop", payload={}, target_kind="desktop")
    _seed_case(conn, "case-android", payload={}, target_kind="android")
    _seed_case(conn, "case-ios", payload={}, target_kind="ios")
    _seed_case(conn, "case-web-bound", payload={}, target_kind="web")
    _seed_case(conn, "case-process", payload={"command": "pytest -q"}, target_kind=None)
    _seed_case(conn, "case-web", payload={}, target_kind=None)

    service = CampaignService(Repository(conn))
    assert service._evidence_profile(conn, "case-desktop") == DESKTOP_TARGET_KINDS
    assert service._evidence_profile(conn, "case-android") == MOBILE_TARGET_KINDS
    assert service._evidence_profile(conn, "case-ios") == MOBILE_TARGET_KINDS
    assert service._evidence_profile(conn, "case-web-bound") == V2_KINDS
    assert service._evidence_profile(conn, "case-process") == PROCESS_EVIDENCE_KINDS
    assert service._evidence_profile(conn, "case-web") == V2_KINDS

    # pre-migration DB: initialize_schema only, no target_bindings table
    old = open_connection(tmp_path / "pre-migration.db")
    try:
        initialize_schema(old)
        table = old.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'target_bindings'"
        ).fetchone()
        assert table is None, "fixture must lack target_bindings"
        assert service._evidence_profile(old, "case-unknown") == V2_KINDS
    finally:
        old.close()


# --------------------------------------------------------------------- AC-10
def test_ac10_desktop_machine_checks_pass_fail_and_negative_control(tmp_path):
    conn = _fresh_db(tmp_path)
    root = tmp_path / "evidence"
    store = EvidenceStore(root)
    envelope = _envelope(
        [
            {"role": "button", "name": "Login", "enabled": True},
            {"role": "button", "name": "Continue", "enabled": False},
        ],
        app_ref="com.example.App",
    )

    # all checks pass -> PASS at exit_code=0
    _seed_case(
        conn,
        "case-desktop-pass",
        payload={
            "machine_checks": [
                {"kind": "role_state", "role": "button", "name": "Login", "state": "present"},
                {"kind": "role_state", "role": "button", "name": "Login", "state": "enabled"},
                {"kind": "role_state", "role": "button", "name": "Danger", "state": "absent"},
                {"kind": "ui_contains", "text": "Login"},
                {"kind": "ui_not_contains", "text": "Signup"},
                {"kind": "app_running", "app_ref": "com.example.App"},
            ]
        },
    )
    pass_run = RUN_ID + "-pass"
    pass_dir = _write_bundle(
        store, root, envelope, case_id="case-desktop-pass", run_id=pass_run
    )
    run_pass = _record(
        conn, root, pass_dir, case_id="case-desktop-pass", run_id=pass_run
    )
    assert run_pass["verdict"] == "PASS"
    stored_pass = conn.execute(
        "SELECT verdict, check_results_json FROM execution_runs"
        " WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
        ("case-desktop-pass",),
    ).fetchone()
    assert stored_pass["verdict"] == "PASS"
    pass_results = json.loads(stored_pass["check_results_json"])
    assert len(pass_results) == 6
    assert all(set(item) == {"kind", "passed", "reason"} for item in pass_results)
    assert all(item["passed"] is True for item in pass_results)

    # any failing check -> FAIL even with exit_code=0
    _seed_case(
        conn,
        "case-desktop-fail",
        payload={
            "machine_checks": [
                {"kind": "role_state", "role": "button", "name": "Login", "state": "absent"},
                {"kind": "role_state", "role": "button", "name": "Missing", "state": "present"},
                {"kind": "ui_contains", "text": "Nowhere"},
                {"kind": "app_running", "app_ref": "org.other.app"},
            ]
        },
    )
    fail_run = RUN_ID + "-fail"
    fail_dir = _write_bundle(
        store, root, envelope, case_id="case-desktop-fail", run_id=fail_run
    )
    run_fail = _record(
        conn, root, fail_dir, case_id="case-desktop-fail", run_id=fail_run
    )
    assert run_fail["verdict"] == "FAIL", "failed machine check overrides exit_code=0"
    stored_fail = conn.execute(
        "SELECT verdict, check_results_json FROM execution_runs"
        " WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
        ("case-desktop-fail",),
    ).fetchone()
    assert stored_fail["verdict"] == "FAIL"
    fail_results = json.loads(stored_fail["check_results_json"])
    assert len(fail_results) == 4
    assert all(set(item) == {"kind", "passed", "reason"} for item in fail_results)
    assert all(item["passed"] is False for item in fail_results)
    assert all(item["reason"] for item in fail_results)
    assert {item["kind"] for item in fail_results} == {
        "role_state",
        "ui_contains",
        "app_running",
    }

    # negative control: desktop case without machine_checks -> check_results None
    _seed_case(conn, "case-desktop-none", payload={})
    none_run = RUN_ID + "-none"
    none_dir = _write_bundle(
        store, root, envelope, case_id="case-desktop-none", run_id=none_run
    )
    run_none = _record(
        conn, root, none_dir, case_id="case-desktop-none", run_id=none_run
    )
    assert run_none["verdict"] == "PASS", "existing verdict path unchanged"
    stored_none = conn.execute(
        "SELECT check_results_json FROM execution_runs"
        " WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
        ("case-desktop-none",),
    ).fetchone()
    assert stored_none["check_results_json"] is None


# --------------------------------------------------------------------- AC-11
def test_ac11_desktop_log_and_evidence_stay_clean_and_inside_root(tmp_path, caplog):
    from app.targets.desktop import DesktopTargetAdapter

    raw_api = "sk-" + "proj-" + "AbCdEf1234567890"
    marker = "UltraPrivateDesktopNodeMarker"
    fixture = {
        "snapshot_id": "sid-desktop-log",
        "truncated": False,
        "complete": True,
        "app_ref": "com.example.App",
        "nodes": [
            {
                "role": "window",
                "name": marker,
                "children": [
                    {"role": "textbox", "name": "token", "value": "api_key=" + raw_api}
                ],
            }
        ],
    }
    profile = {
        "id": "prof-desktop",
        "project_id": PROJECT_ID,
        "kind": "desktop",
        "name": "desk",
        "config": {},
    }
    caplog.clear()
    with caplog.at_level(logging.DEBUG, logger="app.targets.desktop"):
        logged_env = DesktopTargetAdapter().snapshot(
            profile, fixture_json=fixture, enabled=True
        )
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert marker not in logged
    assert raw_api not in logged
    assert '"nodes"' not in logged
    assert logged_env["snapshot_id"] in logged

    # campaign record path for a desktop case also logs no raw snapshot
    conn = _fresh_db(tmp_path)
    _seed_case(
        conn,
        CASE_ID,
        payload={
            "machine_checks": [
                {
                    "kind": "role_state",
                    "role": "window",
                    "name": marker,
                    "state": "present",
                }
            ]
        },
    )
    root = tmp_path / "evidence"
    store = EvidenceStore(root)
    envelope = _envelope([{"role": "window", "name": marker}])
    case_dir = _write_bundle(store, root, envelope)
    caplog.clear()
    with caplog.at_level(logging.DEBUG, logger="app.campaigns.service"):
        run = _record(conn, root, case_dir)
    assert run["verdict"] == "PASS"
    campaign_log = "\n".join(record.getMessage() for record in caplog.records)
    assert marker not in campaign_log
    assert raw_api not in campaign_log
    assert "nodes" not in campaign_log

    # masked log text carries [REDACTED_*] placeholders and no raw secret
    raw_jwt = "eyJ" + "hbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0In0." + "sig" + "ABC123"
    raw_pw = "Hunter2" + "Pass!"
    raw_log = (
        f"password={raw_pw}\n"
        f"{raw_jwt}\n"
        f"Authorization: Bearer {raw_jwt}\n"
        f"api_key={raw_api}\n"
    )
    masked = mask(raw_log)
    assert PASSWORD in masked and JWT in masked and API_KEY in masked
    for raw in (raw_pw, raw_jwt, raw_api):
        assert raw not in masked
    store.record_masked_text(
        "log",
        "masked.log",
        raw_log,
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id="case-masked-log",
    )
    written = (
        root / PROJECT_ID / RUN_ID / "case-masked-log" / "masked.log"
    ).read_text(encoding="utf-8")
    assert PASSWORD in written and JWT in written and API_KEY in written
    for raw in (raw_pw, raw_jwt, raw_api):
        assert raw not in written
    assert_clean_text(written, "masked.log")

    # ui_tree.json is written only under the evidence root; escaping names fail
    ui_tree_files = list(tmp_path.rglob("ui_tree.json"))
    assert ui_tree_files == [case_dir / "ui_tree.json"]
    assert (case_dir / "ui_tree.json").resolve().is_relative_to(root.resolve())
    with pytest.raises(EvidenceError):
        store.record_text(
            kind="ui_tree",
            filename="../ui_tree.json",
            text=json.dumps(envelope),
            project_id=PROJECT_ID,
            run_id=RUN_ID,
            case_id="case-escape",
        )


# --------------------------------------------------------------------- AC-12
def test_ac12_desktop_bundle_verify_sha256_and_incomplete_never_pass(tmp_path):
    conn = _fresh_db(tmp_path)
    _seed_case(conn)
    root = tmp_path / "evidence"
    store = EvidenceStore(root)
    envelope = _envelope([{"role": "button", "name": "Login", "enabled": True}])

    case_dir = _write_bundle(store, root, envelope)
    ok = store.verify_bundle(PROJECT_ID, RUN_ID, CASE_ID, required=DESKTOP_TARGET_KINDS)
    assert ok["status"] == "complete" and ok["missing"] == []
    assert verify_bundle_dir(case_dir, required=DESKTOP_TARGET_KINDS)["status"] == "complete"
    run_ok = _record(conn, root, case_dir, run_id=RUN_ID)
    assert run_ok["verdict"] == "PASS"

    # missing ui_tree -> incomplete and a desktop case never lands as PASS
    missing_root = tmp_path / "evidence_missing"
    missing_store = EvidenceStore(missing_root)
    missing_case = "case-desktop-missing"
    _seed_case(conn, missing_case)
    missing_run = RUN_ID + "-missing"
    missing_dir = _write_bundle(
        missing_store,
        missing_root,
        envelope,
        case_id=missing_case,
        run_id=missing_run,
        with_ui_tree=False,
    )
    missing = verify_bundle_dir(missing_dir, required=DESKTOP_TARGET_KINDS)
    assert missing["status"] == "incomplete"
    assert missing["missing"] == ["ui_tree"]
    run_missing = _record(
        conn, missing_root, missing_dir, case_id=missing_case, run_id=missing_run
    )
    assert run_missing["verdict"] != "PASS", "missing ui_tree must not record PASS"

    # hash mismatch after manifest -> incomplete and no PASS
    tampered_run = RUN_ID + "-tampered"
    tampered_dir = _write_bundle(
        store, root, envelope, case_id=CASE_ID, run_id=tampered_run
    )
    (tampered_dir / "ui_tree.json").write_text(
        '{"nodes": [], "snapshot_id": "tampered"}', encoding="utf-8"
    )
    tampered = store.verify_bundle(
        PROJECT_ID, tampered_run, CASE_ID, required=DESKTOP_TARGET_KINDS
    )
    assert tampered["status"] == "incomplete"
    assert "ui_tree" in tampered["missing"]
    run_tampered = _record(
        conn, root, tampered_dir, case_id=CASE_ID, run_id=tampered_run
    )
    assert run_tampered["verdict"] != "PASS", "hash mismatch must not record PASS"
