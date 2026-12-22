"""M-024 / F-085 acceptance oracles — Active Scan Adapter (AC-1..AC-6).

Wave 1; expected red until ``app.security_scan`` ships.
Pinned to ``design/00-design-plan.md`` (D-11, D-12, F-085 seams):
- ``active.ActiveScanAdapter`` / ``NullActiveScanAdapter`` /
  ``ActiveScanApproval(engine_name, engine_version, licence_verified, approved_by,
  approved_at, decision_ref)`` / ``check_active_gate`` / ``run_active_scan``.
- ``SecurityScanService(conn, *, settings=, evidence_store=, active_adapter=,
  active_approval=)``; ``begin_scan(..., mode="active")`` re-checks the gate.
- flags off by default: 403 ``SCAN_DISABLED`` / ``ACTIVE_SCAN_DISABLED``;
  approval/licence lock 403 ``ACTIVE_NOT_APPROVED``; adapter lock 503
  ``ENGINE_UNAVAILABLE`` — all before any row, spawn or outbound.
"""
from __future__ import annotations

import importlib
import secrets
import socket
import subprocess
import urllib.request
from pathlib import Path

import pytest

from app.evidence.store import EvidenceStore
from app.storage import initialize_schema, migrations, open_connection

PROJECT_ID = "proj-m024"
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


def _fresh_db(tmp_path: Path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / "m024.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (PROJECT_ID, PROJECT_ID),
    )
    conn.commit()
    return conn


def _app(conn, keys="shipped"):
    from fastapi.testclient import TestClient

    server = _need("app.api.server")
    selected = server.SHIPPED_SETTING_KEYS if keys == "shipped" else keys
    app = server.create_app(connection=conn, token=TOKEN, settings_keys=selected)
    return app, TestClient(app)


def _put(client, key, value):
    return client.put(
        f"/settings/{key}",
        headers=HEADERS,
        json={"scope": "project", "scope_id": PROJECT_ID, "value": value, "if_revision": 0},
    )


def _guard_external(monkeypatch):
    calls: list = []
    real_connect = socket.socket.connect

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("locked/active path must not spawn or connect")

    def _connect(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host in ("127.0.0.1", "::1", "localhost"):
            return real_connect(sock, address)
        calls.append((address,))
        raise AssertionError("locked/active path must not spawn or connect")

    monkeypatch.setattr(socket, "create_connection", _boom)
    monkeypatch.setattr(socket.socket, "connect", _connect)
    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    return calls


def _service(conn, app, tmp_path, *, adapter=None, approval=None):
    service_mod = _module("service")
    cls = getattr(service_mod, "SecurityScanService", None)
    if cls is None:
        pytest.fail("app.security_scan.service must expose SecurityScanService")
    return cls(
        conn,
        settings=app.state.settings,
        evidence_store=EvidenceStore(tmp_path / "evidence"),
        active_adapter=adapter,
        active_approval=approval,
    )


def _approval(active_mod, **overrides):
    cls = getattr(active_mod, "ActiveScanApproval", None)
    if cls is None:
        pytest.fail("app.security_scan.active must expose ActiveScanApproval")
    fields = {
        "engine_name": "fake-engine",
        "engine_version": "1.2.3",
        "licence_verified": True,
        "approved_by": "qa-owner",
        "approved_at": "2026-01-01T00:00:00Z",
        "decision_ref": "P7.4-TEST-1",
    }
    fields.update(overrides)
    return cls(**fields)


class _FakeAdapter:
    name = "fake-engine"
    version = "1.2.3"

    def __init__(self, findings_factory=None, exc=None):
        self.calls: list = []
        self.received: list = []
        self._factory = findings_factory
        self._exc = exc

    def available(self):
        return True

    def run(self, scope, candidates, budget):
        snapshot = [
            {
                "method": getattr(c, "method", None),
                "url": getattr(c, "url", None),
                "headers": list(getattr(c, "headers", ()) or ()),
                "set_cookies": list(getattr(c, "set_cookies", ()) or ()),
            }
            for c in candidates
        ]
        self.calls.append(budget)
        self.received.append(snapshot)
        if self._exc is not None:
            raise self._exc
        if self._factory is not None:
            return self._factory(candidates)
        return []


def _finding_for(url, rule_id="ACT-GATE", severity="high", confidence="high"):
    engine_mod = _module("engine")
    matrix_mod = _module("matrix")
    dedupe_mod = _module("dedupe")
    cls = getattr(engine_mod, "Finding", None)
    if cls is None:
        pytest.fail("app.security_scan.engine must expose Finding")
    tier = matrix_mod.tier_for(severity, confidence)
    key = dedupe_mod.dedupe_key(rule_id, "GET", url)
    try:
        return cls(
            rule_id=rule_id,
            title="active finding",
            severity=severity,
            confidence=confidence,
            tier=tier,
            method="GET",
            target_url=url,
            dedupe_key=key,
        )
    except TypeError:
        return {
            "rule_id": rule_id,
            "title": "active finding",
            "severity": severity,
            "confidence": confidence,
            "tier": tier,
            "method": "GET",
            "target_url": url,
            "dedupe_key": key,
        }


def _error_code(fn):
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - typed error contract under test
        return getattr(exc, "code", None)
    return None


def _entry(url, method="GET"):
    return {
        "method": method,
        "url": url,
        "status": 200,
        "resource_type": "xhr",
        "started_at": "2026-01-01T00:00:00Z",
    }


def _active_runs(conn):
    return conn.execute(
        "SELECT COUNT(*) FROM scan_runs WHERE mode = 'active'"
    ).fetchone()[0]


# --------------------------------------------------------------------- AC-1
def test_f085_ac1_double_lock_defaults_403_zero_active_rows_and_no_spawn(
    tmp_path, monkeypatch
):
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    service = _service(conn, app, tmp_path)
    scope = service.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    calls = _guard_external(monkeypatch)

    resp = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": scope["id"], "mode": "active"},
    )
    assert resp.status_code == 403, resp.text
    assert resp.json()["detail"]["code"] == "SCAN_DISABLED"

    assert _put(client, "security.scan.enabled", True).status_code == 200
    resp = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": scope["id"], "mode": "active"},
    )
    assert resp.status_code == 403, resp.text
    assert resp.json()["detail"]["code"] == "ACTIVE_SCAN_DISABLED"

    # active_enabled alone (enabled still default false) -> SCAN_DISABLED
    conn2 = _fresh_db(tmp_path / "second")
    app2, client2 = _app(conn2)
    assert _put(client2, "security.scan.active_enabled", True).status_code == 200
    service2 = _service(conn2, app2, tmp_path / "second")
    scope2 = service2.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    resp2 = client2.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": scope2["id"], "mode": "active"},
    )
    assert resp2.status_code == 403 and resp2.json()["detail"]["code"] == "SCAN_DISABLED"

    # create_app() without module keys -> default locked
    conn3 = _fresh_db(tmp_path / "bare")
    _bare_app, bare_client = _app(conn3, keys=())
    scope3 = _service(conn3, _bare_app, tmp_path / "bare").create_scope(
        PROJECT_ID, ORIGIN, opt_in=1
    )
    resp3 = bare_client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": scope3["id"], "mode": "active"},
    )
    assert resp3.status_code == 403 and resp3.json()["detail"]["code"] == "SCAN_DISABLED"

    # service direct with an injected adapter is still refused by flags off
    adapter = _FakeAdapter()
    active_mod = _module("active")
    locked_svc = _service(
        conn,
        app,
        tmp_path,
        adapter=adapter,
        approval=_approval(active_mod),
    )
    assert _error_code(
        lambda: locked_svc.begin_scan(
            PROJECT_ID, scope["id"], mode="active", budget=5
        )
    ) in {"SCAN_DISABLED", "ACTIVE_SCAN_DISABLED"}

    assert _active_runs(conn) == 0
    assert _active_runs(conn2) == 0
    assert _active_runs(conn3) == 0
    assert conn.execute("SELECT COUNT(*) FROM security_findings").fetchone()[0] == 0
    assert adapter.calls == []
    assert calls == []


# --------------------------------------------------------------------- AC-2
def test_f085_ac2_adapter_contract_null_default_no_embedded_engine_deps(
    tmp_path, monkeypatch
):
    active_mod = _module("active")
    adapter_cls = getattr(active_mod, "ActiveScanAdapter", None)
    null_cls = getattr(active_mod, "NullActiveScanAdapter", None)
    assert adapter_cls is not None, "ActiveScanAdapter protocol missing"
    assert null_cls is not None, "NullActiveScanAdapter missing"
    null = null_cls()
    assert getattr(null, "name", None) == "null"
    assert getattr(null, "version", None) == "0"
    assert null.available() is False
    calls = _guard_external(monkeypatch)
    code = _error_code(lambda: null.run(None, [], 0))
    assert code == "ENGINE_UNAVAILABLE", f"Null adapter must refuse, got {code}"
    assert calls == []

    package_dir = Path(__file__).resolve().parents[2] / "app" / "security_scan"
    if not package_dir.is_dir():
        pytest.fail("services/agent-orchestrator/app/security_scan package is missing")
    sources = list(package_dir.rglob("*.py"))
    assert sources, "security_scan package has no modules"
    forbidden = (
        "import subprocess",
        "from subprocess",
        "import socket",
        "from socket",
        "import requests",
        "from requests",
        "import httpx",
        "from httpx",
        "urllib.request",
        "mitmproxy",
        "zaproxy",
        "nuclei",
        "sqlmap",
        "nikto",
        "knowledges/",
    )
    for source in sources:
        text = source.read_text(encoding="utf-8").lower()
        for token in forbidden:
            assert token not in text, f"{source.name} embeds forbidden dependency: {token}"

    pyproject = (
        Path(__file__).resolve().parents[2] / "pyproject.toml"
    ).read_text(encoding="utf-8").lower()
    for engine in ("mitmproxy", "zaproxy", "nuclei", "sqlmap", "nikto", "wapiti"):
        assert engine not in pyproject, f"pyproject added scanner dependency: {engine}"


# --------------------------------------------------------------------- AC-3
def test_f085_ac3_approval_and_licence_lock_before_any_side_effect(
    tmp_path, monkeypatch
):
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    assert _put(client, "security.scan.enabled", True).status_code == 200
    assert _put(client, "security.scan.active_enabled", True).status_code == 200
    active_mod = _module("active")
    service = _service(conn, app, tmp_path)
    scope = service.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    calls = _guard_external(monkeypatch)

    # HTTP: no adapter/approval injected -> typed 403/503 before any row
    resp = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": scope["id"], "mode": "active"},
    )
    assert resp.status_code in (403, 503), resp.text
    assert resp.json()["detail"]["code"] in {
        "ACTIVE_NOT_APPROVED",
        "ENGINE_UNAVAILABLE",
    }
    assert _active_runs(conn) == 0

    adapter = _FakeAdapter()
    null_cls = getattr(active_mod, "NullActiveScanAdapter")
    refused = [
        (None, _FakeAdapter(), "ACTIVE_NOT_APPROVED"),  # no approval
        (_approval(active_mod, engine_name="other"), _FakeAdapter(), "ACTIVE_NOT_APPROVED"),
        (_approval(active_mod, engine_version="9.9"), _FakeAdapter(), "ACTIVE_NOT_APPROVED"),
        (_approval(active_mod, licence_verified=False), _FakeAdapter(), "ACTIVE_NOT_APPROVED"),
        (_approval(active_mod), null_cls(), "ENGINE_UNAVAILABLE"),
    ]
    for approval, chosen_adapter, expected in refused:
        svc = _service(
            conn, app, tmp_path, adapter=chosen_adapter, approval=approval
        )
        code = _error_code(
            lambda svc=svc: svc.begin_scan(
                PROJECT_ID, scope["id"], mode="active", budget=5
            )
        )
        assert code == expected, (expected, code)
        if isinstance(chosen_adapter, _FakeAdapter):
            assert chosen_adapter.calls == []
    assert _active_runs(conn) == 0
    assert conn.execute("SELECT COUNT(*) FROM security_findings").fetchone()[0] == 0
    assert calls == []

    # valid approval (licence verified) + available injected adapter unlocks
    assert _approval(active_mod).is_valid() is True
    assert _approval(active_mod, licence_verified=False).is_valid() is False
    unlocked = _service(conn, app, tmp_path, adapter=adapter, approval=_approval(active_mod))
    run = unlocked.begin_scan(PROJECT_ID, scope["id"], mode="active", budget=5)
    assert run.get("id")
    assert _active_runs(conn) == 1


# --------------------------------------------------------------------- AC-4
def test_f085_ac4_active_flow_reuses_scope_budget_dedupe_gate_report(tmp_path):
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    assert _put(client, "security.scan.enabled", True).status_code == 200
    assert _put(client, "security.scan.active_enabled", True).status_code == 200
    assert _put(client, "security.scan.fail_on", "high").status_code == 200
    assert _put(client, "security.scan.include", ["/api/*", "/admin/*"]).status_code == 200
    assert _put(client, "security.scan.exclude", ["/admin/*"]).status_code == 200
    active_mod = _module("active")
    dedupe_mod = _module("dedupe")
    report_mod = _module("report")

    target = f"{ORIGIN}/api/orders"
    scope_holder = {}

    def _factory(candidates):
        urls = [getattr(c, "url", None) for c in candidates]
        chosen = urls[0] if urls else target
        finding = _finding_for(chosen)
        scope_holder["findings"] = [finding, finding]  # duplicate must dedupe
        return [finding, finding]

    adapter = _FakeAdapter(findings_factory=_factory)
    approval = _approval(active_mod)
    service = _service(conn, app, tmp_path, adapter=adapter, approval=approval)
    scope = service.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    entries = [
        _entry(target),
        _entry(f"{ORIGIN}/admin/users"),
        _entry("https://other.example.test/api/y"),
    ]
    run = service.begin_scan(PROJECT_ID, scope["id"], mode="active", budget=2)
    run_id = run["id"]
    active_mod.run_active_scan(
        conn,
        run_id,
        settings=app.state.settings,
        adapter=adapter,
        approval=approval,
        network_entries=entries,
    )
    # adapter called exactly once, budget respected, excluded/foreign never reach it
    assert len(adapter.calls) == 1, "active engine runs once, no retry"
    assert adapter.calls[0] == 2
    assert adapter.received
    got_urls = [item["url"] for item in adapter.received[0]]
    assert any("/api/orders" in str(url) for url in got_urls)
    assert all("/admin/users" not in str(url) for url in got_urls)
    assert all("other.example.test" not in str(url) for url in got_urls)
    assert len(got_urls) <= 2

    row = conn.execute("SELECT * FROM scan_runs WHERE id = ?", (run_id,)).fetchone()
    assert row["mode"] == "active"
    assert row["status"] in {"completed", "completed_truncated"}
    assert row["budget"] == 2
    assert row["finished_at"] is not None
    findings = conn.execute(
        "SELECT * FROM security_findings WHERE scan_run_id = ?", (run_id,)
    ).fetchall()
    assert len(findings) == 1, "factory returned the same finding twice -> one row"
    finding_row = findings[0]
    assert finding_row["rule_id"] == "ACT-GATE"
    assert finding_row["severity"] == "high"
    assert finding_row["confidence"] == "high"
    assert finding_row["dedupe_key"] == dedupe_mod.dedupe_key(
        "ACT-GATE", "GET", finding_row["target_url"]
    )

    # report + fail_on gate: gate finding overrides PASS to FAIL
    report_mod.record_scan_report(
        conn, run_id, evidence_store=EvidenceStore(tmp_path / "evidence"),
        settings=app.state.settings,
    )
    from app.campaigns.service import CampaignService
    from app.repository.repository import Repository

    service_campaign = CampaignService(
        Repository(conn), evidence_root=tmp_path / "evidence", settings=app.state.settings
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, created_at)"
        " VALUES ('S1', ?, 'S1', 'story', '2026-01-01T00:00:00Z')",
        (PROJECT_ID,),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, created_at)"
        " VALUES ('SC1', 'S1', 'SC1', 'scenario', '2026-01-01T00:00:00Z')"
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_cases (id, scenario_id, code, title, test_type, priority,"
        " payload_json, updated_at) VALUES ('TC-01', 'SC1', 'TC-01', 'case', 'e2e', 'P1',"
        " '{}', '2026-01-01T00:00:00Z')"
    )
    conn.commit()
    store = EvidenceStore(tmp_path / "evidence")
    for kind in ("screenshot", "trace", "video", "log"):
        store.record_text(
            project_id=PROJECT_ID,
            run_id="RUN-active-01",
            case_id="TC-01",
            kind=kind,
            filename=f"{kind}.txt",
            text=kind,
        )
    bundle = store.case_dir(PROJECT_ID, "RUN-active-01", "TC-01")
    campaign_id = service_campaign.design(PROJECT_ID, ["TC-01"])
    service_campaign.start(campaign_id)
    service_campaign.record_case_result(
        campaign_id,
        "TC-01",
        passed=1,
        failed=0,
        skipped=0,
        exit_code=0,
        duration_ms=1,
        run_id="RUN-active-01",
        evidence_dir=str(bundle),
        summary_text="ok",
    )
    verdict_row = conn.execute(
        "SELECT * FROM execution_runs WHERE campaign_id = ? ORDER BY rowid DESC LIMIT 1",
        (campaign_id,),
    ).fetchone()
    assert verdict_row["verdict"] == "FAIL"
    assert "ACT-GATE" in " ".join(str(v) for v in tuple(verdict_row))

    # canonical exclusion (MF-4 / F-R1) in the active path: traversal,
    # percent-encoded and duplicate-slash variants never reach the adapter,
    # and /api/%2e%2e/orders reaches it canonicalised as /orders
    conn_c = _fresh_db(tmp_path / "canonical-active")
    app_c, client_c = _app(conn_c)
    assert _put(client_c, "security.scan.enabled", True).status_code == 200
    assert _put(client_c, "security.scan.active_enabled", True).status_code == 200
    assert (
        _put(client_c, "security.scan.include", ["/api/*", "/admin/*", "/orders"]).status_code
        == 200
    )
    assert _put(client_c, "security.scan.exclude", ["/admin/*"]).status_code == 200
    canonical_excluded = [
        f"{ORIGIN}/api/%2e%2e/admin/users",
        f"{ORIGIN}/api/../admin/users",
        f"{ORIGIN}//admin/users",
        f"{ORIGIN}/api/%2e%2e%2fadmin/users",
    ]
    canonical_adapter = _FakeAdapter(
        findings_factory=lambda cands: [_finding_for(getattr(c, "url", "")) for c in cands]
    )
    canonical_service = _service(
        conn_c, app_c, tmp_path / "canonical-active", adapter=canonical_adapter, approval=approval
    )
    canonical_scope = canonical_service.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    canonical_run = canonical_service.begin_scan(
        PROJECT_ID, canonical_scope["id"], mode="active", budget=10
    )
    active_mod.run_active_scan(
        conn_c,
        canonical_run["id"],
        settings=app_c.state.settings,
        adapter=canonical_adapter,
        approval=approval,
        network_entries=[_entry(url) for url in canonical_excluded]
        + [_entry(f"{ORIGIN}/api/%2e%2e/orders")],
    )
    got_canonical = [item["url"] for batch in canonical_adapter.received for item in batch]
    assert got_canonical == [f"{ORIGIN}/orders"], got_canonical
    assert all("/admin" not in str(url) for url in got_canonical)
    canonical_rows = conn_c.execute(
        "SELECT target_url FROM security_findings WHERE scan_run_id = ?",
        (canonical_run["id"],),
    ).fetchall()
    assert len(canonical_rows) == 1, "excluded paths must yield zero findings"
    assert str(canonical_rows[0]["target_url"]).endswith("/orders")
    assert all("/admin" not in str(row["target_url"]) for row in canonical_rows)

    # engine exception / timeout -> run failed, no retry, no PASS
    boom_adapter = _FakeAdapter(exc=RuntimeError("engine blew up"))
    timeout_adapter = _FakeAdapter(exc=TimeoutError("engine timed out"))
    for bad_adapter in (boom_adapter, timeout_adapter):
        svc_fail = _service(
            conn, app, tmp_path, adapter=bad_adapter, approval=approval
        )
        failed_run = svc_fail.begin_scan(PROJECT_ID, scope["id"], mode="active", budget=2)
        active_mod.run_active_scan(
            conn,
            failed_run["id"],
            settings=app.state.settings,
            adapter=bad_adapter,
            approval=approval,
            network_entries=entries,
        )
        failed_row = conn.execute(
            "SELECT * FROM scan_runs WHERE id = ?", (failed_run["id"],)
        ).fetchone()
        assert failed_row["status"] == "failed", failed_row["status"]
        assert len(bad_adapter.calls) == 1, "engine error/timeout is not retried"
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM security_findings WHERE scan_run_id = ?",
                (failed_run["id"],),
            ).fetchone()[0]
            == 0
        )


# --------------------------------------------------------------------- AC-5
def test_f085_ac5_active_engine_receives_masked_data_no_raw_secret(tmp_path):
    raw_key = secrets.token_urlsafe(18)
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    assert _put(client, "security.scan.enabled", True).status_code == 200
    assert _put(client, "security.scan.active_enabled", True).status_code == 200
    active_mod = _module("active")
    report_mod = _module("report")
    target = f"{ORIGIN}/api/orders?api" + "_key=" + raw_key
    seen = {}

    def _factory(candidates):
        urls = [str(getattr(c, "url", "") or "") for c in candidates]
        seen["urls"] = urls
        finding = _finding_for(urls[0] if urls else target)
        return [finding]

    adapter = _FakeAdapter(findings_factory=_factory)
    approval = _approval(active_mod)
    service = _service(conn, app, tmp_path, adapter=adapter, approval=approval)
    scope = service.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    run = service.begin_scan(PROJECT_ID, scope["id"], mode="active", budget=5)
    run_id = run["id"]
    active_mod.run_active_scan(
        conn,
        run_id,
        settings=app.state.settings,
        adapter=adapter,
        approval=approval,
        network_entries=[_entry(target)],
    )
    assert adapter.received
    received_blob = " ".join(
        str(item) for batch in adapter.received for item in batch
    )
    assert raw_key not in received_blob, "raw secret reached the active engine"
    assert "REDACTED" in received_blob
    assert seen.get("urls") and all(raw_key not in url for url in seen["urls"])

    report_mod.record_scan_report(
        conn, run_id, evidence_store=EvidenceStore(tmp_path / "evidence"),
        settings=app.state.settings,
    )
    rows = conn.execute(
        "SELECT * FROM security_findings WHERE scan_run_id = ?", (run_id,)
    ).fetchall()
    assert rows
    blob = " ".join(str(v) for r in rows for v in tuple(r))
    assert raw_key not in blob
    assert "REDACTED" in blob
    scan_dir = tmp_path / "evidence" / PROJECT_ID / run_id / "scan"
    for name in ("scan_report.json", "manifest.json"):
        text = (scan_dir / name).read_text(encoding="utf-8")
        assert raw_key not in text, f"raw secret in {name}"
    resp = client.get(f"/security/findings?project_id={PROJECT_ID}", headers=HEADERS)
    assert resp.status_code == 200
    assert raw_key not in resp.text


# --------------------------------------------------------------------- AC-6
def test_f085_ac6_p7_locked_defaults_schema_and_v2_kinds_unchanged(tmp_path):
    from app.evidence.store import MOBILE_TARGET_KINDS, PROCESS_EVIDENCE_KINDS, V2_KINDS

    settings_mod = _module("settings")
    keys = getattr(settings_mod, "SECURITY_SETTING_KEYS", None)
    assert keys, "SECURITY_SETTING_KEYS missing"
    by_key = {spec.key: spec for spec in keys}
    assert by_key["security.scan.enabled"].default is False
    assert by_key["security.scan.active_enabled"].default is False
    assert all(spec.secret is False for spec in keys)

    assert migrations.SCHEMA_VERSION == 10
    assert sorted(migrations._LADDER.keys()) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert V2_KINDS == ("screenshot", "trace", "video", "log")
    assert PROCESS_EVIDENCE_KINDS == ("log",)
    assert MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")

    # defaults stay locked end to end: active request is refused with zero rows
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    service = _service(conn, app, tmp_path)
    scope = service.create_scope(PROJECT_ID, ORIGIN, opt_in=1)
    resp = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": scope["id"], "mode": "active"},
    )
    assert resp.status_code == 403 and resp.json()["detail"]["code"] == "SCAN_DISABLED"
    assert _active_runs(conn) == 0
