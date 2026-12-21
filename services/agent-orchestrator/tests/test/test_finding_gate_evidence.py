"""M-024 / F-084 acceptance oracles — Finding Gate & Evidence (AC-1..AC-7).

Wave 1; expected red until ``app.security_scan`` + the campaign gate ship.
Pinned to ``design/00-design-plan.md`` (D-2, D-9, D-10, F-084 seams):
- ``report.build_scan_report`` / ``record_scan_report`` / ``verify_scan_report``
  with kind ``scan_report`` at ``<root>/<project_id>/<scan_run_id>/scan/``.
- ``gate.evaluate_project_scan_gate(conn, project_id, *, settings=, evidence_root=)``
  and ``gate.is_gate_active(settings, project_id)``.
- ``CampaignService(repo, evidence_root=None, *, settings=...)`` applies the gate
  on the PASS branch only: gate finding >= ``fail_on`` -> FAIL; missing,
  tampered or divergent report -> UNKNOWN; gate inactive -> delta 0.
"""
from __future__ import annotations

import importlib
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.evidence.store import (
    MOBILE_TARGET_KINDS,
    PROCESS_EVIDENCE_KINDS,
    V2_KINDS,
    EvidenceStore,
    verify_bundle_dir,
)
from app.storage import initialize_schema, migrations, open_connection

PROJECT_ID = "proj-m024"
CASE_ID = "TC-01"
EXEC_RUN = "RUN-gate-01"
SCAN_RUN = "scanrun-a"
TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
ORIGIN = "https://app.example.test"


def _need(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        pytest.fail(
            f"{name} is not importable yet (expected-red pre-implementation): {exc}",
            pytrace=False,
        )


def _module(suffix: str):
    sec = _need("app.security_scan")
    try:
        return importlib.import_module(f"app.security_scan.{suffix}")
    except ImportError:
        return sec


def _utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _seed_case(conn, project_id=PROJECT_ID, suffix="1", case_id=CASE_ID):
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (project_id, project_id),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES (?, ?, ?, 'story', '2026-01-01T00:00:00Z')",
        (f"S{suffix}", project_id, f"S{suffix}"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES (?, ?, ?, 'scenario', '2026-01-01T00:00:00Z')",
        (f"SC{suffix}", f"S{suffix}", f"SC{suffix}"),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type, priority,"
        " payload_json, updated_at) VALUES (?, ?, ?, 'case', 'e2e', 'P1', '{}',"
        " '2026-01-01T00:00:00Z')",
        (case_id, f"SC{suffix}", case_id),
    )
    conn.commit()


def _fresh_db(tmp_path: Path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / "m024.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    _seed_case(conn)
    return conn


def _app(conn, keys="shipped"):
    from fastapi.testclient import TestClient

    server = _need("app.api.server")
    selected = server.SHIPPED_SETTING_KEYS if keys == "shipped" else keys
    app = server.create_app(connection=conn, token=TOKEN, settings_keys=selected)
    return app, TestClient(app)


def _put(client, key, value, rev=0):
    return client.put(
        f"/settings/{key}",
        headers=HEADERS,
        json={"scope": "project", "scope_id": PROJECT_ID, "value": value, "if_revision": rev},
    )


def _campaign_service(conn, evidence_root: Path, settings=None):
    from app.campaigns.service import CampaignService
    from app.repository.repository import Repository

    return CampaignService(Repository(conn), evidence_root=evidence_root, settings=settings)


def _seed_scan(
    conn,
    *,
    project_id=PROJECT_ID,
    run_id=SCAN_RUN,
    status="completed",
    finished_at="2026-01-02T00:00:00Z",
    findings=(),
    origin=ORIGIN,
):
    scope_id = f"scope-{project_id}"
    conn.execute(
        "INSERT OR IGNORE INTO scan_scopes (id, project_id, origin, opt_in, created_at, updated_at)"
        " VALUES (?, ?, ?, 1, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (scope_id, project_id, origin),
    )
    conn.execute(
        "INSERT INTO scan_runs (id, project_id, scope_id, mode, status, budget, created_at,"
        " finished_at) VALUES (?, ?, ?, 'passive', ?, 200, '2026-01-01T00:00:00Z', ?)",
        (run_id, project_id, scope_id, status, finished_at),
    )
    for index, finding in enumerate(findings):
        conn.execute(
            "INSERT INTO security_findings (id, scan_run_id, project_id, rule_id, title,"
            " severity, confidence, target_url, dedupe_key, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-01-01T00:00:00Z')",
            (
                f"fnd-{run_id}-{index}",
                run_id,
                project_id,
                finding["rule_id"],
                finding.get("title", "finding"),
                finding["severity"],
                finding["confidence"],
                finding.get("target_url", f"{ORIGIN}/api/orders"),
                finding["dedupe_key"],
            ),
        )
    conn.commit()
    return run_id


def _record_report(conn, app, store, run_id):
    report_mod = _module("report")
    fn = getattr(report_mod, "record_scan_report", None)
    if fn is None:
        pytest.fail("app.security_scan.report must expose record_scan_report")
    return fn(conn, run_id, evidence_store=store, settings=app.state.settings)


def _case_bundle(store, evidence_root: Path, case_id=CASE_ID):
    for kind in V2_KINDS:
        store.record_text(
            project_id=PROJECT_ID,
            run_id=EXEC_RUN,
            case_id=case_id,
            kind=kind,
            filename=f"{kind}.txt",
            text=f"{kind} evidence",
        )
    return store.case_dir(PROJECT_ID, EXEC_RUN, case_id)


def _result_row(conn, campaign_id):
    return conn.execute(
        "SELECT * FROM execution_runs WHERE campaign_id = ? ORDER BY rowid DESC LIMIT 1",
        (campaign_id,),
    ).fetchone()


def _row_text(row):
    return " ".join(str(value) for value in tuple(row))


def _scenario(
    tmp_path,
    *,
    enabled=True,
    fail_on="high",
    findings=(),
    status="completed",
    scan=True,
    keys="shipped",
):
    conn = _fresh_db(tmp_path)
    app, client = _app(conn, keys=keys)
    if enabled is True:
        assert _put(client, "security.scan.enabled", True).status_code == 200
    if fail_on is not None:
        assert _put(client, "security.scan.fail_on", fail_on).status_code == 200
    evidence_root = tmp_path / "evidence"
    store = EvidenceStore(evidence_root)
    bundle = _case_bundle(store, evidence_root)
    service = _campaign_service(conn, evidence_root, settings=app.state.settings)
    campaign_id = service.design(PROJECT_ID, [CASE_ID])
    service.start(campaign_id)
    scan_dir = None
    if scan:
        _seed_scan(
            conn, run_id=SCAN_RUN, status=status, findings=findings
        )
        if status in {"completed", "completed_truncated"}:
            _record_report(conn, app, store, SCAN_RUN)
        scan_dir = evidence_root / PROJECT_ID / SCAN_RUN / "scan"
    return {
        "conn": conn,
        "app": app,
        "client": client,
        "store": store,
        "evidence_root": evidence_root,
        "bundle": bundle,
        "service": service,
        "campaign_id": campaign_id,
        "scan_dir": scan_dir,
    }


def _record_pass(ctx, **counts):
    service = ctx["service"]
    service.record_case_result(
        ctx["campaign_id"],
        CASE_ID,
        passed=counts.get("passed", 1),
        failed=counts.get("failed", 0),
        skipped=counts.get("skipped", 0),
        exit_code=counts.get("exit_code", 0),
        duration_ms=1,
        run_id=EXEC_RUN,
        evidence_dir=str(ctx["bundle"]),
        summary_text="ok",
        **({k: counts[k] for k in ("policy_blocked",)} if "policy_blocked" in counts else {}),
    )
    return _result_row(ctx["conn"], ctx["campaign_id"])


def _finding(rule_id="R-GATE", severity="high", confidence="high", dedupe="dk-gate-1"):
    return {
        "rule_id": rule_id,
        "severity": severity,
        "confidence": confidence,
        "dedupe_key": dedupe,
        "method": "GET",
        "target_url": f"{ORIGIN}/api/orders",
    }


# --------------------------------------------------------------------- AC-1
def test_f084_ac1_scan_report_evidence_kind_hash_and_v2_kinds_unchanged(tmp_path):
    from app.security.secrets import assert_clean_text

    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    assert _put(client, "security.scan.enabled", True).status_code == 200
    assert _put(client, "security.scan.fail_on", "high").status_code == 200
    evidence_root = tmp_path / "evidence"
    store = EvidenceStore(evidence_root)
    service_mod = _module("service")
    svc = service_mod.SecurityScanService(
        conn, settings=app.state.settings, evidence_store=store
    )
    scope = svc.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    run = svc.begin_scan(PROJECT_ID, scope["id"], mode="passive", budget=10)
    run_id = run["id"]
    passive_mod = _module("passive")
    passive_mod.run_passive_scan(
        conn,
        run_id,
        settings=app.state.settings,
        candidates=[
            {
                "url": f"{ORIGIN}/api/orders",
                "method": "GET",
                "headers": [("Server", "nginx/1.2.3")],
                "set_cookies": ["session=abc; Path=/"],
            }
        ],
    )
    record = _record_report(conn, app, store, run_id)
    assert record is not None
    scan_dir = evidence_root / PROJECT_ID / run_id / "scan"
    report_path = scan_dir / "scan_report.json"
    manifest_path = scan_dir / "manifest.json"
    assert report_path.is_file() and manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = [entry for entry in manifest.get("entries", []) if entry.get("kind") == "scan_report"]
    assert len(entries) == 1
    entry = entries[0]
    raw = report_path.read_bytes()
    assert entry["filename"] == "scan_report.json"
    assert entry["size"] == len(raw)
    import hashlib

    assert entry["sha256"] == hashlib.sha256(raw).hexdigest()
    bundle = verify_bundle_dir(scan_dir, required=("scan_report",))
    assert bundle["status"] == "complete", bundle

    text = raw.decode("utf-8")
    assert_clean_text(text, "scan_report.json")
    report = json.loads(text)
    required = {
        "schema_version",
        "scan_run_id",
        "project_id",
        "scope_origin",
        "mode",
        "status",
        "budget",
        "fail_on",
        "generated_at",
        "counts",
        "findings",
    }
    assert required <= set(report.keys())
    assert report["scan_run_id"] == run_id
    assert report["project_id"] == PROJECT_ID
    assert report["scope_origin"] == ORIGIN
    assert report["status"] == "completed"
    assert report["findings"], "report must carry the run's findings"
    for finding in report["findings"]:
        assert {
            "rule_id",
            "title",
            "severity",
            "confidence",
            "tier",
            "target_url",
            "dedupe_key",
            "method",
        } <= set(finding.keys())
    assert {"severity", "confidence", "tier"} <= set(report["counts"].keys())
    assert V2_KINDS == ("screenshot", "trace", "video", "log")
    assert PROCESS_EVIDENCE_KINDS == ("log",)
    assert MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")
    assert "scan_report" not in V2_KINDS


# --------------------------------------------------------------------- AC-2
def test_f084_ac2_tampered_or_missing_report_fails_closed_unknown(tmp_path):
    ctx = _scenario(tmp_path, findings=(), fail_on="high")
    row = _record_pass(ctx)
    assert row["verdict"] == "PASS", "clean verified scan must not disturb PASS"
    report_path = ctx["scan_dir"] / "scan_report.json"
    manifest_path = ctx["scan_dir"] / "manifest.json"
    original = report_path.read_bytes()
    original_manifest = manifest_path.read_text(encoding="utf-8")

    report_mod = _module("report")
    verify = getattr(report_mod, "verify_scan_report", None)
    assert callable(verify), "report module must expose verify_scan_report"

    # 1) deleted report -> UNKNOWN, never PASS
    report_path.unlink()
    assert verify(ctx["evidence_root"], PROJECT_ID, SCAN_RUN)[0] is None
    row = _record_pass(ctx)
    assert row["verdict"] == "UNKNOWN"
    assert "scan" in _row_text(row).lower() or "report" in _row_text(row).lower()

    # 2) tampered bytes (hash/size mismatch) -> UNKNOWN
    report_path.write_bytes(original + b" ")
    assert verify(ctx["evidence_root"], PROJECT_ID, SCAN_RUN)[0] is None
    row = _record_pass(ctx)
    assert row["verdict"] == "UNKNOWN"

    # 3) manifest missing the scan_report entry -> UNKNOWN
    report_path.write_bytes(original)
    manifest = json.loads(original_manifest)
    manifest["entries"] = [
        item for item in manifest.get("entries", []) if item.get("kind") != "scan_report"
    ]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    row = _record_pass(ctx)
    assert row["verdict"] == "UNKNOWN"

    # 4) invalid JSON with a self-consistent manifest -> UNKNOWN
    bad = b"{not-json"
    report_path.write_bytes(bad)
    manifest = json.loads(original_manifest)
    for item in manifest["entries"]:
        if item.get("kind") == "scan_report":
            item["size"] = len(bad)
            import hashlib

            item["sha256"] = hashlib.sha256(bad).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    row = _record_pass(ctx)
    assert row["verdict"] == "UNKNOWN"


# --------------------------------------------------------------------- AC-3
def test_f084_ac3_fail_on_gate_overrides_pass_and_non_gate_stays(tmp_path):
    cases = [
        ("high", _finding(severity="high", confidence="high"), "FAIL"),
        ("critical", _finding(severity="critical", confidence="medium"), "FAIL"),
        ("high", _finding(severity="critical", confidence="high"), "FAIL"),
        ("high", _finding(severity="medium", confidence="high"), "PASS"),
        ("high", _finding(severity="high", confidence="low"), "PASS"),
        ("critical", _finding(severity="high", confidence="high"), "PASS"),
    ]
    for index, (fail_on, finding, expected) in enumerate(cases):
        ctx = _scenario(tmp_path / f"case{index}", fail_on=fail_on, findings=[finding])
        row = _record_pass(ctx)
        assert row["verdict"] == expected, (fail_on, finding["severity"], finding["confidence"])
        if expected == "FAIL":
            text = _row_text(row)
            assert finding["rule_id"] in text, "blocking rule_id must be recorded"
            assert finding["dedupe_key"] in text, "blocking dedupe_key must be recorded"


# --------------------------------------------------------------------- AC-4
def test_f084_ac4_gate_off_is_zero_delta(tmp_path):
    def _manifest_entries(ctx):
        return json.loads((ctx["bundle"] / "manifest.json").read_text(encoding="utf-8"))

    # default off: no setting rows at all
    ctx_off = _scenario(
        tmp_path / "default-off", enabled=False, fail_on=None, scan=False, keys="shipped"
    )
    before = json.dumps(_manifest_entries(ctx_off), sort_keys=True)
    row = _record_pass(ctx_off)
    assert row["verdict"] == "PASS"
    assert json.dumps(_manifest_entries(ctx_off), sort_keys=True) == before
    assert ctx_off["conn"].execute("SELECT COUNT(*) FROM scan_runs").fetchone()[0] == 0

    # fail_on=off with enabled true
    ctx_fail_off = _scenario(
        tmp_path / "fail-off", enabled=True, fail_on="off", scan=False, keys="shipped"
    )
    before = json.dumps(_manifest_entries(ctx_fail_off), sort_keys=True)
    row = _record_pass(ctx_fail_off)
    assert row["verdict"] == "PASS"
    assert json.dumps(_manifest_entries(ctx_fail_off), sort_keys=True) == before

    # app created without module keys -> inert
    ctx_bare = _scenario(
        tmp_path / "bare", enabled=False, fail_on=None, scan=False, keys=()
    )
    row = _record_pass(ctx_bare)
    assert row["verdict"] == "PASS"


# --------------------------------------------------------------------- AC-5
def test_f084_ac5_missing_scan_or_report_unknown_preserves_fail_blocked(tmp_path):
    ctx = _scenario(tmp_path / "missing", enabled=True, fail_on="high", scan=False)
    row = _record_pass(ctx)
    assert row["verdict"] == "UNKNOWN", "no completed scan run -> UNKNOWN, never PASS"
    text = _row_text(row).lower()
    assert "scan" in text or "report" in text

    # failed product test stays FAIL
    fail_row = _record_pass(ctx, passed=0, failed=1, exit_code=1)
    assert fail_row["verdict"] == "FAIL"

    # policy block stays BLOCKED
    policy_row = _record_pass(ctx, passed=0, failed=0, policy_blocked=True)
    assert policy_row["verdict"] == "BLOCKED"

    # completed scan run whose report is missing -> UNKNOWN
    ctx2 = _scenario(tmp_path / "noreport", enabled=True, fail_on="high", findings=[])
    (ctx2["scan_dir"] / "scan_report.json").unlink()
    row = _record_pass(ctx2)
    assert row["verdict"] == "UNKNOWN"


# --------------------------------------------------------------------- AC-6
def test_f084_ac6_latest_project_scan_verified_findings_closed_vocab(tmp_path, monkeypatch):
    from app.campaigns import verdict as verdict_mod

    vocab = getattr(verdict_mod, "VERDICTS", None)
    if vocab is None:
        vocab = {
            name
            for name in ("PASS", "FAIL", "BLOCKED", "INDETERMINATE", "UNKNOWN")
            if hasattr(verdict_mod, name)
        }
    assert set(vocab) == {"PASS", "FAIL", "BLOCKED", "INDETERMINATE", "UNKNOWN"}

    ctx = _scenario(
        tmp_path / "latest",
        enabled=True,
        fail_on="high",
        findings=[_finding(rule_id="R-OLD", severity="high", confidence="high", dedupe="dk-old")],
    )
    assert _record_pass(ctx)["verdict"] == "FAIL"

    conn = ctx["conn"]
    app = ctx["app"]
    store = ctx["store"]
    # newer completed clean run supersedes the older gate finding
    _seed_scan(
        conn,
        run_id="scanrun-clean",
        status="completed",
        finished_at="2026-01-03T00:00:00Z",
        findings=[],
    )
    _record_report(conn, app, store, "scanrun-clean")
    assert _record_pass(ctx)["verdict"] == "PASS"

    # a newer failed run does not count; latest completed stays clean
    _seed_scan(
        conn,
        run_id="scanrun-failed",
        status="failed",
        finished_at="2026-01-04T00:00:00Z",
        findings=[_finding(rule_id="R-FAILED", dedupe="dk-failed")],
    )
    assert _record_pass(ctx)["verdict"] == "PASS"

    # newer completed run with gate finding -> FAIL again
    _seed_scan(
        conn,
        run_id="scanrun-new",
        status="completed",
        finished_at="2026-01-05T00:00:00Z",
        findings=[_finding(rule_id="R-NEW", dedupe="dk-new")],
    )
    _record_report(conn, app, store, "scanrun-new")
    assert _record_pass(ctx)["verdict"] == "FAIL"

    # another project never borrows this project's findings
    _seed_case(conn, project_id="proj-other", suffix="2", case_id="TC-B")
    for key, value in (
        ("security.scan.enabled", True),
        ("security.scan.fail_on", "high"),
    ):
        setting = ctx["client"].put(
            f"/settings/{key}",
            headers=HEADERS,
            json={
                "scope": "project",
                "scope_id": "proj-other",
                "value": value,
                "if_revision": 0,
            },
        )
        assert setting.status_code == 200, setting.text
    other_run = EXEC_RUN + "-other"
    other_bundle = store.case_dir("proj-other", other_run, "TC-B")
    for kind in V2_KINDS:
        store.record_text(
            project_id="proj-other",
            run_id=other_run,
            case_id="TC-B",
            kind=kind,
            filename=f"{kind}.txt",
            text=f"{kind} evidence",
        )
    other_service = _campaign_service(conn, ctx["evidence_root"], settings=app.state.settings)
    other_campaign = other_service.design("proj-other", ["TC-B"])
    other_service.start(other_campaign)
    other_service.record_case_result(
        other_campaign,
        "TC-B",
        passed=1,
        failed=0,
        skipped=0,
        exit_code=0,
        duration_ms=1,
        run_id=other_run,
        evidence_dir=str(other_bundle),
        summary_text="ok",
    )
    other_row = conn.execute(
        "SELECT * FROM execution_runs WHERE campaign_id = ? ORDER BY rowid DESC LIMIT 1",
        (other_campaign,),
    ).fetchone()
    assert other_row["verdict"] == "UNKNOWN", "foreign project has no scan run"

    # DB finding changed after report -> report/DB divergence is UNKNOWN, never PASS
    conn.execute(
        "UPDATE security_findings SET severity = 'low', confidence = 'low'"
        " WHERE scan_run_id = 'scanrun-new'"
    )
    conn.commit()
    assert _record_pass(ctx)["verdict"] == "UNKNOWN"

    # determinism of the pure/DB decision
    gate_mod = _module("gate")
    evaluate = getattr(gate_mod, "evaluate_project_scan_gate", None)
    assert callable(evaluate), "gate must expose evaluate_project_scan_gate"
    first = evaluate(
        conn, PROJECT_ID, settings=app.state.settings, evidence_root=ctx["evidence_root"]
    )
    second = evaluate(
        conn, PROJECT_ID, settings=app.state.settings, evidence_root=ctx["evidence_root"]
    )
    assert getattr(first, "verdict_override", None) == getattr(second, "verdict_override", "x")
    assert getattr(first, "verdict_override", None) == "UNKNOWN"

    # gate exception fail-closed (MF-6): active gate + raising evaluator ->
    # recorded verdict UNKNOWN, and status() fences an already stored PASS
    ctx_exc = _scenario(
        tmp_path / "gate-exc", enabled=True, fail_on="high", findings=[]
    )
    assert _record_pass(ctx_exc)["verdict"] == "PASS"
    gate_mod_exc = _module("gate")

    def _raising_gate(*args, **kwargs):
        raise RuntimeError("gate evaluation exploded")

    monkeypatch.setattr(gate_mod_exc, "evaluate_project_scan_gate", _raising_gate)
    fenced = ctx_exc["service"].status(ctx_exc["campaign_id"])
    assert fenced["counts"]["unknown"] == 1 and fenced["counts"]["pass"] == 0, fenced
    assert fenced["verdict"] == "UNKNOWN"
    exc_row = _record_pass(ctx_exc)
    assert exc_row["verdict"] == "UNKNOWN", "gate exception must never record PASS"

    # HTTP oracle: POST /security/scans (enabled=true, scope opt_in=1) -> the
    # completed run writes a verifiable scan_report and a clean gate override
    # is None (B1: report recorded from the HTTP scan path)
    http_dir = tmp_path / "http-scan"
    http_conn = _fresh_db(http_dir)
    http_app, http_client = _app(http_conn)
    assert _put(http_client, "security.scan.enabled", True).status_code == 200
    assert _put(http_client, "security.scan.fail_on", "high").status_code == 200
    http_root = http_dir / "evidence"
    http_app.state.evidence_store = EvidenceStore(http_root)
    scope_resp = http_client.post(
        "/security/scopes",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "origin": ORIGIN, "opt_in": 1},
    )
    assert scope_resp.status_code == 201, scope_resp.text
    scope_body = scope_resp.json()
    http_scope = scope_body.get("scope", scope_body)
    scan_resp = http_client.post(
        "/security/scans",
        headers=HEADERS,
        json={
            "project_id": PROJECT_ID,
            "scope_id": http_scope["id"],
            "mode": "passive",
            "budget": 10,
        },
    )
    assert scan_resp.status_code == 201, scan_resp.text
    http_run = scan_resp.json().get("run", scan_resp.json())
    http_run_id = http_run["id"]
    report_mod = _module("report")
    report, reason = report_mod.verify_scan_report(http_root, PROJECT_ID, http_run_id)
    assert report is not None and reason is None, (
        "HTTP scan run must leave a verifiable scan_report",
        reason,
    )
    decision = evaluate(
        http_conn,
        PROJECT_ID,
        settings=http_app.state.settings,
        evidence_root=http_root,
    )
    assert getattr(decision, "verdict_override", None) is None


# --------------------------------------------------------------------- AC-7
def test_f084_ac7_secrets_masked_in_report_manifest_and_verdict(tmp_path):
    from app.security.secrets import assert_clean_text

    raw_key = secrets.token_urlsafe(18)
    raw_pw = secrets.token_urlsafe(12)
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    assert _put(client, "security.scan.enabled", True).status_code == 200
    assert _put(client, "security.scan.fail_on", "high").status_code == 200
    evidence_root = tmp_path / "evidence"
    store = EvidenceStore(evidence_root)
    service_mod = _module("service")
    svc = service_mod.SecurityScanService(
        conn, settings=app.state.settings, evidence_store=store
    )
    scope = svc.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    run = svc.begin_scan(PROJECT_ID, scope["id"], mode="passive", budget=10)
    run_id = run["id"]
    passive_mod = _module("passive")
    passive_mod.run_passive_scan(
        conn,
        run_id,
        settings=app.state.settings,
        candidates=[
            {
                "url": f"{ORIGIN}/api/orders?" + "api" + "_key=" + raw_key,
                "method": "GET",
                "headers": [("Server", "nginx/1.2.3")],
                "set_cookies": ["session=abc; Path=/"],
            },
            {
                "url": f"{ORIGIN}/api/login?" + "pass" + "word=" + raw_pw,
                "method": "POST",
            },
        ],
    )
    _record_report(conn, app, store, run_id)
    scan_dir = evidence_root / PROJECT_ID / run_id / "scan"
    report_text = (scan_dir / "scan_report.json").read_text(encoding="utf-8")
    manifest_text = (scan_dir / "manifest.json").read_text(encoding="utf-8")
    for raw in (raw_key, raw_pw):
        assert raw not in report_text, "raw secret in scan_report.json"
        assert raw not in manifest_text, "raw secret in manifest.json"
    assert "REDACTED" in report_text
    assert_clean_text(report_text, "scan_report.json")
    assert "<script" not in report_text.lower()
    assert "src=" not in report_text.lower() and "href=" not in report_text.lower()

    bundle = _case_bundle(store, evidence_root)
    service = _campaign_service(conn, evidence_root, settings=app.state.settings)
    campaign_id = service.design(PROJECT_ID, [CASE_ID])
    service.start(campaign_id)
    service.record_case_result(
        campaign_id,
        CASE_ID,
        passed=1,
        failed=0,
        skipped=0,
        exit_code=0,
        duration_ms=1,
        run_id=EXEC_RUN,
        evidence_dir=str(bundle),
        summary_text="ok",
    )
    row = _result_row(conn, campaign_id)
    for raw in (raw_key, raw_pw):
        assert raw not in _row_text(row), "raw secret in execution_runs verdict row"
    for path in (
        f"/security/scans?project_id={PROJECT_ID}",
        f"/security/findings?project_id={PROJECT_ID}",
    ):
        resp = client.get(path, headers=HEADERS)
        assert resp.status_code == 200, (path, resp.text)
        for raw in (raw_key, raw_pw):
            assert raw not in resp.text, (path, "raw secret in API response")
