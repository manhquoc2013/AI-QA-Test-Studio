"""M-021 / F-077 acceptance oracles — Mobile Evidence & Machine Checks (AC-20..AC-25).

Wave 1: authored from ``ba/00-lean-spec.md``, the F-077 feature brief and
``design/00-design-plan.md`` (D-5) before implementation; expected red until
``MOBILE_TARGET_KINDS``, ``record_masked_text``, the service hook and
``app.targets.mobile_evidence`` ship. Pure Python: no LLM, no network, no
external tool.
"""
from __future__ import annotations

import json
import sqlite3
import sys
import tomllib
from pathlib import Path

import pytest

from app.security.secrets import assert_clean_text
from app.storage import initialize_schema, migrations, open_connection

PROJECT_ID = "proj-m021"
RUN_ID = "run-mobile-1"
CASE_ID = "case-mobile-1"
SERVICE_DIR = Path(__file__).resolve().parents[2]


def _need(module_name: str):
    import importlib

    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        pytest.fail(
            f"{module_name} is not importable yet (expected-red pre-implementation): {exc}"
        )


def _fresh_db(tmp_path: Path) -> sqlite3.Connection:
    conn = open_connection(tmp_path / "m021-evidence.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    return conn


def _seed_case(
    conn: sqlite3.Connection,
    case_id: str = CASE_ID,
    *,
    payload: dict | None = None,
    mobile: bool = True,
) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, ?, ?)",
        (PROJECT_ID, "M-021 fixture", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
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
        " payload_json, updated_at) VALUES (?, 'SC1', ?, 'mobile case', 'e2e', 'P1', ?, ?)",
        (case_id, case_id, json.dumps(payload or {}), "2026-01-01T00:00:00Z"),
    )
    if mobile:
        assert migrations.current_version(conn) == 10, "target_bindings requires schema v9+"
        conn.execute(
            "INSERT INTO target_bindings (case_id, step_no, target_kind, role, name,"
            " locator_json, updated_at) VALUES (?, 1, 'android', 'button', 'Login',"
            " '{}', ?)",
            (case_id, "2026-01-01T00:00:00Z"),
        )
    conn.commit()


def _envelope(nodes: list[dict], app_ref: str | None = "com.example.app") -> dict:
    sid = "sid-env-1"
    out_nodes = []
    for index, node in enumerate(nodes):
        out_nodes.append(
            {
                "ref": f"@{sid}:e{index + 1}",
                "role": node.get("role", "button"),
                "name": node.get("name", ""),
                "value": node.get("value"),
                "depth": 0,
                "parent_ref": None,
            }
        )
    return {
        "nodes": out_nodes,
        "snapshot_id": sid,
        "target_kind": "android",
        "truncated": False,
        "complete": True,
        "app_ref": app_ref,
        "device_ref": "emulator-5554",
    }


def _write_bundle(store, root: Path, envelope: dict, *, with_ui_tree: bool = True):
    store.record(
        kind="screenshot",
        filename="screenshot.png",
        data=b"\x89PNG\r\n\x1a\n",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=CASE_ID,
    )
    store.record(
        kind="log",
        filename="log.txt",
        data=b"runner finished",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=CASE_ID,
    )
    if with_ui_tree:
        store.record(
            kind="ui_tree",
            filename="ui_tree.json",
            data=json.dumps(envelope).encode("utf-8"),
            project_id=PROJECT_ID,
            run_id=RUN_ID,
            case_id=CASE_ID,
        )
    return root / PROJECT_ID / RUN_ID / CASE_ID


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


# --------------------------------------------------------------------- AC-20
def test_ac20_mobile_target_kinds_constant_and_legacy_profiles_unchanged():
    store_mod = _need("app.evidence.store")
    assert store_mod.MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")
    assert store_mod.V2_KINDS == ("screenshot", "trace", "video", "log")
    assert store_mod.PROCESS_EVIDENCE_KINDS == ("log",)
    mobile = _need("app.targets.mobile_evidence")
    assert mobile.MACHINE_CHECK_KINDS == (
        "ui_contains",
        "ui_not_contains",
        "role_state",
        "app_running",
    )
    assert migrations.SCHEMA_VERSION == 10, "F-077 adds no new migration step"
    assert [k for k in migrations._LADDER if k >= 11] == []


# --------------------------------------------------------------------- AC-21
def test_ac21_bundle_verify_sha256_mobile_kinds_and_incomplete_no_pass(tmp_path):
    store_mod = _need("app.evidence.store")
    conn = _fresh_db(tmp_path)
    _seed_case(conn)
    root = tmp_path / "evidence"
    store = store_mod.EvidenceStore(root)
    envelope = _envelope([{"name": "Login"}])

    case_dir = _write_bundle(store, root, envelope)
    kinds = store_mod.MOBILE_TARGET_KINDS
    ok = store.verify_bundle(PROJECT_ID, RUN_ID, CASE_ID, required=kinds)
    assert ok["status"] == "complete" and ok["missing"] == []

    # missing ui_tree -> incomplete, and a mobile record never lands as PASS
    missing_dir = _write_bundle(store, tmp_path / "evidence_missing", envelope, with_ui_tree=False)
    missing = store_mod.verify_bundle_dir(missing_dir, required=kinds)
    assert missing["status"] == "incomplete"
    assert "ui_tree" in missing["missing"]
    run_missing = _record(
        conn, tmp_path / "evidence_missing", missing_dir, run_id=RUN_ID + "-missing"
    )
    assert run_missing["verdict"] != "PASS", "missing ui_tree must not record PASS"

    # hash mismatch -> incomplete, no PASS
    log_path = case_dir / "log.txt"
    log_path.write_bytes(b"tampered after manifest")
    tampered = store.verify_bundle(PROJECT_ID, RUN_ID, CASE_ID, required=kinds)
    assert tampered["status"] == "incomplete"
    run_tampered = _record(conn, root, case_dir)
    assert run_tampered["verdict"] != "PASS", "hash mismatch must not record PASS"


# --------------------------------------------------------------------- AC-22
def test_ac22_ui_contains_missing_verdict_fail_with_exit_zero(tmp_path):
    store_mod = _need("app.evidence.store")
    conn = _fresh_db(tmp_path)
    _seed_case(
        conn,
        payload={
            "machine_checks": [
                {"kind": "ui_contains", "text": "Register"},
                {"kind": "ui_not_contains", "text": "Login"},
            ]
        },
    )
    root = tmp_path / "evidence"
    store = store_mod.EvidenceStore(root)
    envelope = _envelope([{"name": "Login"}])
    case_dir = _write_bundle(store, root, envelope)

    run = _record(conn, root, case_dir)
    assert run["verdict"] == "FAIL", "failed machine check overrides exit_code=0"
    stored = conn.execute(
        "SELECT verdict, check_results_json FROM execution_runs"
        " WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
        (CASE_ID,),
    ).fetchone()
    assert stored["verdict"] == "FAIL"
    results = json.loads(stored["check_results_json"])
    assert all(r["passed"] is False for r in results)
    assert all(r["reason"] for r in results)
    assert {r["kind"] for r in results} == {"ui_contains", "ui_not_contains"}

    # passing specs still PASS with exit_code=0
    (tmp_path / "pass").mkdir()
    conn2 = _fresh_db(tmp_path / "pass")
    pass_case = "case-mobile-pass"
    _seed_case(
        conn2,
        case_id=pass_case,
        payload={
            "machine_checks": [
                {"kind": "ui_contains", "text": "Login"},
                {"kind": "ui_not_contains", "text": "Register"},
            ]
        },
    )
    root2 = tmp_path / "evidence2"
    store2 = store_mod.EvidenceStore(root2)
    dir2 = root2 / PROJECT_ID / RUN_ID / pass_case
    store2.record(
        kind="screenshot",
        filename="screenshot.png",
        data=b"\x89PNG\r\n\x1a\n",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=pass_case,
    )
    store2.record(
        kind="log",
        filename="log.txt",
        data=b"ok",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=pass_case,
    )
    store2.record(
        kind="ui_tree",
        filename="ui_tree.json",
        data=json.dumps(envelope).encode("utf-8"),
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=pass_case,
    )
    run_pass = _record(conn2, root2, dir2, case_id=pass_case)
    assert run_pass["verdict"] == "PASS"


# --------------------------------------------------------------------- AC-23
def test_ac23_secrets_in_log_masked_before_write(tmp_path):
    from app.security.secret_masker import API_KEY, JWT, PASSWORD

    store_mod = _need("app.evidence.store")
    root = tmp_path / "evidence"
    store = store_mod.EvidenceStore(root)
    raw_jwt = "eyJ" + "hbGciOiJIUzI1NiJ9." + "eyJzdWIiOiIxMjM0In0." + "sig" + "ABC123"
    raw_api = "sk-" + "proj-" + "AbCdEf1234567890"
    raw_pw = "Hunter2" + "Pass!"
    pwd_key = "pass" + "word="
    api_key_name = "api" + "_key="
    text = (
        f"{pwd_key}{raw_pw}\n"
        f"{raw_jwt}\n"
        f"Authorization: Bearer {raw_jwt}\n"
        f"{api_key_name}{raw_api}\n"
    )
    store.record_masked_text(
        "log",
        "stdout.log",
        text,
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=CASE_ID,
    )
    written = (root / PROJECT_ID / RUN_ID / CASE_ID / "stdout.log").read_text(
        encoding="utf-8"
    )
    assert PASSWORD in written and JWT in written and API_KEY in written
    for raw in (raw_pw, raw_jwt, raw_api):
        assert raw not in written
    assert_clean_text(written, "stdout.log")
    manifest = json.loads(
        (root / PROJECT_ID / RUN_ID / CASE_ID / "manifest.json").read_text(
            encoding="utf-8"
        )
    )
    assert isinstance(manifest, list), "canonical manifest is the array shape"
    assert any(entry["kind"] == "log" for entry in manifest)


# --------------------------------------------------------------------- AC-24
def test_ac24_role_state_and_app_running_checks(tmp_path):
    mobile = _need("app.targets.mobile_evidence")
    store_mod = _need("app.evidence.store")
    assert set(mobile.MACHINE_CHECK_KINDS) == {
        "ui_contains",
        "ui_not_contains",
        "role_state",
        "app_running",
    }

    conn = _fresh_db(tmp_path)
    _seed_case(
        conn,
        payload={
            "machine_checks": [
                {"kind": "role_state", "role": "button", "name": "Login", "state": "present"},
                {"kind": "app_running", "app_ref": "com.example.app"},
            ]
        },
    )
    root = tmp_path / "evidence"
    store = store_mod.EvidenceStore(root)
    envelope = _envelope([{"role": "button", "name": "Login"}], app_ref="com.example.app")
    case_dir = _write_bundle(store, root, envelope)
    run = _record(conn, root, case_dir)
    assert run["verdict"] == "PASS"

    # wrong state / missing app_ref -> FAIL
    (tmp_path / "fail").mkdir()
    conn2 = _fresh_db(tmp_path / "fail")
    case_fail = "case-mobile-fail"
    _seed_case(
        conn2,
        case_id=case_fail,
        payload={
            "machine_checks": [
                {"kind": "role_state", "role": "button", "name": "Login", "state": "enabled"},
                {"kind": "role_state", "role": "button", "name": "Login", "state": "absent"},
                {"kind": "app_running", "app_ref": "org.other.app"},
            ]
        },
    )
    root2 = tmp_path / "evidence2"
    store2 = store_mod.EvidenceStore(root2)
    dir2 = root2 / PROJECT_ID / RUN_ID / case_fail
    envelope2 = _envelope(
        [
            {
                "role": "button",
                "name": "Login",
                "value": None,
            }
        ],
        app_ref="com.example.app",
    )
    store2.record(
        kind="screenshot",
        filename="screenshot.png",
        data=b"\x89PNG\r\n\x1a\n",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=case_fail,
    )
    store2.record(
        kind="log",
        filename="log.txt",
        data=b"ok",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=case_fail,
    )
    store2.record(
        kind="ui_tree",
        filename="ui_tree.json",
        data=json.dumps(envelope2).encode("utf-8"),
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=case_fail,
    )
    run_fail = _record(conn2, root2, dir2, case_id=case_fail)
    assert run_fail["verdict"] == "FAIL"

    # negative control: no machine_checks configured -> check_results None, no fake FAIL
    (tmp_path / "none").mkdir()
    conn3 = _fresh_db(tmp_path / "none")
    case_none = "case-mobile-none"
    _seed_case(conn3, case_id=case_none, payload={}, mobile=True)
    root3 = tmp_path / "evidence3"
    store3 = store_mod.EvidenceStore(root3)
    dir3 = root3 / PROJECT_ID / RUN_ID / case_none
    store3.record(
        kind="screenshot",
        filename="screenshot.png",
        data=b"\x89PNG\r\n\x1a\n",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=case_none,
    )
    store3.record(
        kind="log",
        filename="log.txt",
        data=b"ok",
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=case_none,
    )
    store3.record(
        kind="ui_tree",
        filename="ui_tree.json",
        data=json.dumps(envelope).encode("utf-8"),
        project_id=PROJECT_ID,
        run_id=RUN_ID,
        case_id=case_none,
    )
    run_none = _record(conn3, root3, dir3, case_id=case_none)
    assert run_none["verdict"] == "PASS"
    stored_none = conn3.execute(
        "SELECT check_results_json FROM execution_runs"
        " WHERE case_id = ? ORDER BY created_at DESC LIMIT 1",
        (case_none,),
    ).fetchone()
    assert stored_none["check_results_json"] is None


# --------------------------------------------------------------------- AC-25
def test_ac25_evidence_profile_mobile_vs_web_vs_process_and_non_goals(tmp_path):
    store_mod = _need("app.evidence.store")
    service_mod = _need("app.campaigns.service")
    repository_mod = _need("app.repository.repository")
    conn = _fresh_db(tmp_path)
    assert migrations.current_version(conn) == 10

    _seed_case(conn, "case-mobile", payload={"machine_checks": []}, mobile=True)
    _seed_case(
        conn,
        "case-process",
        payload={"command": "pytest -q"},
        mobile=False,
    )
    _seed_case(conn, "case-web", payload={}, mobile=False)

    service = service_mod.CampaignService(repository_mod.Repository(conn))
    assert service._evidence_profile(conn, "case-mobile") == store_mod.MOBILE_TARGET_KINDS
    assert (
        service._evidence_profile(conn, "case-process")
        == store_mod.PROCESS_EVIDENCE_KINDS
    )
    assert service._evidence_profile(conn, "case-web") == store_mod.V2_KINDS

    # pre-v7 DB without target_bindings: treated as "no row", never a crash
    old = open_connection(tmp_path / "old.db")
    try:
        initialize_schema(old)
        assert service._evidence_profile(old, "case-unknown") == store_mod.V2_KINDS
    finally:
        old.close()

    # non-goals: no new runtime dependency, no vision/Appium hooks
    pyproject = tomllib.loads((SERVICE_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    deps = " ".join(pyproject["project"]["dependencies"]).lower()
    for forbidden in ("appium", "uiautomator2", "opencv", "pillow", "tesseract", "unidecode"):
        assert forbidden not in deps
    mobile = _need("app.targets.mobile_evidence")
    mobile_file = getattr(mobile, "__file__", None)
    assert mobile_file, "app.targets.mobile_evidence must be a real module"
    source = Path(mobile_file).read_text(encoding="utf-8").lower()
    assert "openai" not in source and "anthropic" not in source
    assert "app.vision" not in source
    assert "appium" not in sys.modules
