"""M-024 / F-083 acceptance oracles — Passive Finding Engine (AC-1..AC-7).

Wave 1; expected red until ``app.security_scan`` ships.
Pinned to ``design/00-design-plan.md`` (D-5..D-8, F-083 seams):
- ``PassiveFindingEngine().evaluate(obs, scope_origin) -> list[Finding]``;
  ``coerce_candidate(item, scope_origin) -> CandidateObservation``.
- ``matrix.tier_for(severity, confidence)`` / ``TIER_MATRIX``,
  ``dedupe.dedupe_key(rule_id, method, url)``.
- ``passive.run_passive_scan(conn, scan_run_id, *, settings=None,
  candidates=None, network_entries=None)``.
- ``SecurityScanService(conn, *, settings=..., evidence_store=...)`` with
  ``create_scope`` and ``begin_scan(project_id, scope_id, *, mode, budget)``.
- candidate mapping: ``{url, method, status, headers, set_cookies}``.
"""
from __future__ import annotations

import importlib
import secrets
import socket
import subprocess
import urllib.request
from pathlib import Path

import pytest

from app.storage import initialize_schema, migrations, open_connection

PROJECT_ID = "proj-m024"
TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
ORIGIN = "https://app.example.test"
MATRIX = {
    ("critical", "high"): "gate",
    ("critical", "medium"): "gate",
    ("high", "high"): "gate",
    ("critical", "low"): "warn",
    ("high", "medium"): "warn",
    ("medium", "high"): "warn",
    ("high", "low"): "note",
    ("medium", "medium"): "note",
    ("low", "high"): "note",
    ("medium", "low"): "info",
    ("low", "low"): "info",
    ("low", "medium"): "info",
}
SEVERITIES = {"low", "medium", "high", "critical"}
CONFIDENCES = {"low", "medium", "high"}
CLEAN_HEADERS = [
    ("Strict-Transport-Security", "max-age=31536000; includeSubDomains"),
    ("Content-Security-Policy", "default-src 'self'"),
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
    ("Permissions-Policy", "geolocation=()"),
    ("Server", "static"),
]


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


def _app(conn):
    from fastapi.testclient import TestClient

    server = _need("app.api.server")
    app = server.create_app(
        connection=conn, token=TOKEN, settings_keys=server.SHIPPED_SETTING_KEYS
    )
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
        raise AssertionError("passive engine must not touch network/subprocess")

    def _connect(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host in ("127.0.0.1", "::1", "localhost"):
            return real_connect(sock, address)
        calls.append((address,))
        raise AssertionError("passive engine must not touch network/subprocess")

    monkeypatch.setattr(socket, "create_connection", _boom)
    monkeypatch.setattr(socket.socket, "connect", _connect)
    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    return calls


def _get(obj, key):
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


def _bad(url, method="GET"):
    return {
        "url": url,
        "method": method,
        "status": 200,
        "headers": [("Server", "nginx/1.2.3"), ("X-Powered-By", "PHP/7.1")],
        "set_cookies": ["session=abc; Path=/"],
    }


def _engine():
    engine_mod = _module("engine")
    cls = getattr(engine_mod, "PassiveFindingEngine", None)
    coerce_fn = getattr(engine_mod, "coerce_candidate", None)
    if cls is None or coerce_fn is None:
        pytest.fail("app.security_scan.engine must expose PassiveFindingEngine and coerce_candidate")
    return cls(), coerce_fn


def _evaluate(candidates, origin=ORIGIN):
    engine, coerce_fn = _engine()
    findings = []
    for candidate in candidates:
        findings.extend(engine.evaluate(coerce_fn(candidate, origin), origin))
    return findings


def _tier_for(severity, confidence):
    matrix_mod = _module("matrix")
    fn = getattr(matrix_mod, "tier_for", None)
    if fn is None:
        pytest.fail("app.security_scan.matrix must expose tier_for(severity, confidence)")
    return fn(severity, confidence)


def _dedupe(rule_id, method, url):
    dedupe_mod = _module("dedupe")
    fn = getattr(dedupe_mod, "dedupe_key", None)
    if fn is None:
        pytest.fail("app.security_scan.dedupe must expose dedupe_key(rule_id, method, url)")
    return fn(rule_id, method, url)


def _service(conn, app, evidence_root: Path):
    from app.evidence.store import EvidenceStore

    service_mod = _module("service")
    cls = getattr(service_mod, "SecurityScanService", None)
    if cls is None:
        pytest.fail("app.security_scan.service must expose SecurityScanService")
    return cls(
        conn,
        settings=app.state.settings,
        evidence_store=EvidenceStore(evidence_root),
    )


def _setup(tmp_path, *, opt_in=1):
    _need("app.security_scan")
    conn = _fresh_db(tmp_path)
    app, client = _app(conn)
    assert _put(client, "security.scan.enabled", True).status_code == 200
    service = _service(conn, app, tmp_path / "evidence")
    scope = service.create_scope(PROJECT_ID, ORIGIN, opt_in=opt_in)
    return conn, app, client, service, scope


def _begin(service, scope_id, budget=0):
    run = service.begin_scan(PROJECT_ID, scope_id, mode="passive", budget=budget)
    run_id = run.get("id") if isinstance(run, dict) else getattr(run, "id", None)
    assert run_id, f"begin_scan must return a row with id, got {run!r}"
    return run_id


def _run_passive(conn, app, run_id, candidates):
    passive_mod = _module("passive")
    fn = getattr(passive_mod, "run_passive_scan", None)
    if fn is None:
        pytest.fail("app.security_scan.passive must expose run_passive_scan")
    return fn(conn, run_id, settings=app.state.settings, candidates=candidates)


def _run_row(conn, run_id):
    return conn.execute("SELECT * FROM scan_runs WHERE id = ?", (run_id,)).fetchone()


# --------------------------------------------------------------------- AC-1
def test_f083_ac1_passive_engine_zero_external_effects_and_deterministic(monkeypatch):
    candidates = [
        _bad(f"{ORIGIN}/api/orders?x=1"),
        _bad(f"{ORIGIN}/api/orders?x=1", method="POST"),
        _bad("http://app.example.test/plain"),
    ]
    calls = _guard_external(monkeypatch)
    first = [
        (_get(f, "rule_id"), _get(f, "method"), _get(f, "target_url"), _get(f, "dedupe_key"),
         _get(f, "severity"), _get(f, "confidence"), _get(f, "tier"))
        for f in _evaluate(candidates)
    ]
    second = [
        (_get(f, "rule_id"), _get(f, "method"), _get(f, "target_url"), _get(f, "dedupe_key"),
         _get(f, "severity"), _get(f, "confidence"), _get(f, "tier"))
        for f in _evaluate(list(reversed(candidates)))
    ]
    assert first, "violating candidates must yield findings"
    assert sorted(map(repr, first)) == sorted(map(repr, second)), "engine must be deterministic"
    assert _evaluate([]) == []
    assert calls == [], "passive engine must make zero outbound/subprocess/LLM calls"


# --------------------------------------------------------------------- AC-2
def test_f083_ac2_finding_shape_and_severity_confidence_matrix():
    matrix_mod = _module("matrix")
    assert len(getattr(matrix_mod, "TIER_MATRIX", MATRIX)) == 12
    for (severity, confidence), tier in MATRIX.items():
        assert _tier_for(severity, confidence) == tier, (severity, confidence)
    for severity, confidence in (
        ("bogus", "high"),
        ("info", "low"),
        ("high", "bogus"),
        ("high", "critical"),
    ):
        with pytest.raises(Exception) as exc_info:
            _tier_for(severity, confidence)
        assert getattr(exc_info.value, "code", None) == "INVALID_ARGS"

    findings = _evaluate([_bad(f"{ORIGIN}/api/orders")])
    assert findings
    for finding in findings:
        rule_id = _get(finding, "rule_id")
        title = _get(finding, "title")
        severity = _get(finding, "severity")
        confidence = _get(finding, "confidence")
        assert isinstance(rule_id, str) and rule_id
        assert isinstance(title, str) and title
        assert severity in SEVERITIES, severity
        assert confidence in CONFIDENCES, confidence
        assert isinstance(_get(finding, "target_url"), str) and _get(finding, "target_url")
        assert isinstance(_get(finding, "dedupe_key"), str) and _get(finding, "dedupe_key")
        assert _get(finding, "tier") == MATRIX[(severity, confidence)]
    again = _evaluate([_bad(f"{ORIGIN}/api/orders")])
    assert {_get(f, "rule_id") for f in findings} == {_get(f, "rule_id") for f in again}


# --------------------------------------------------------------------- AC-3
def test_f083_ac3_scope_filter_include_exclude_origin_opt_in(tmp_path):
    scope_mod = _module("scope")
    scope_cls = getattr(scope_mod, "ScopeFilter", None)
    if scope_cls is None:
        pytest.fail("app.security_scan.scope must expose ScopeFilter")
    include = ["/api/*", "/admin/*"]
    exclude = ["/admin/*"]
    scope_filter = scope_cls(ORIGIN, include, exclude)
    assert scope_filter.matches_url(f"{ORIGIN}/api/orders")
    assert not scope_filter.matches_url(f"{ORIGIN}/admin/users"), "exclude wins over include"
    assert not scope_filter.matches_url(f"{ORIGIN}/public/x"), "outside include"
    assert not scope_filter.matches_url("https://other.example.test/api/y"), "foreign origin"
    assert scope_cls(ORIGIN, [], []).matches_url(f"{ORIGIN}/anything")
    assert not scope_cls(ORIGIN, [], ["/admin/*"]).matches_url(f"{ORIGIN}/admin/users")

    # only in-scope candidates can reach the engine when filtered by the scope
    candidates = [
        _bad(f"{ORIGIN}/api/orders"),
        _bad(f"{ORIGIN}/admin/users"),
        _bad(f"{ORIGIN}/public/x"),
        _bad("https://other.example.test/api/y"),
    ]
    allowed = [
        {"url": url}
        for url in (
            f"{ORIGIN}/api/orders",
            f"{ORIGIN}/admin/users",
            f"{ORIGIN}/public/x",
            "https://other.example.test/api/y",
        )
        if scope_filter.matches_url(url)
    ]
    assert allowed == [{"url": f"{ORIGIN}/api/orders"}]
    findings = _evaluate([_bad(f"{ORIGIN}/api/orders")])
    urls = " ".join(str(_get(f, "target_url") or "") for f in findings)
    assert "/api/orders" in urls

    # canonical exclusion (MF-4 / F-R1): traversal, percent-encoded and
    # duplicate-slash variants resolve to /admin/users and must stay excluded
    canonical_excluded = [
        f"{ORIGIN}/api/%2e%2e/admin/users",
        f"{ORIGIN}/api/../admin/users",
        f"{ORIGIN}//admin/users",
        f"{ORIGIN}/api/%2e%2e%2fadmin/users",
    ]
    exclude_only = scope_cls(ORIGIN, [], exclude)
    for url in canonical_excluded:
        assert not exclude_only.matches_url(url), f"canonical exclude bypass: {url}"
    conn_c, app_c, client_c, service_c, scope_c = _setup(tmp_path / "canonical")
    assert _put(client_c, "security.scan.exclude", exclude).status_code == 200
    run_c = _begin(service_c, scope_c["id"], budget=10)
    _run_passive(conn_c, app_c, run_c, [_bad(url) for url in canonical_excluded])
    assert (
        conn_c.execute(
            "SELECT COUNT(*) FROM security_findings WHERE scan_run_id = ?", (run_c,)
        ).fetchone()[0]
        == 0
    ), "canonically excluded URLs must yield zero findings"

    # opt_in=0 scope is refused before any finding is written
    conn, app, _client, service, scope = _setup(tmp_path, opt_in=0)
    with pytest.raises(Exception) as exc_info:
        _begin(service, scope["id"])
    assert getattr(exc_info.value, "code", None) == "SCOPE_NOT_OPTED_IN"
    assert conn.execute("SELECT COUNT(*) FROM security_findings").fetchone()[0] == 0
    assert len(candidates) == 4


# --------------------------------------------------------------------- AC-4
def test_f083_ac4_dedupe_key_deterministic_one_row_per_run(tmp_path):
    base = f"{ORIGIN}/api/orders"
    key1 = _dedupe("R1", "GET", base + "?x=1")
    key2 = _dedupe("R1", "GET", base + "?y=2")
    assert key1 == key2, "query must not change dedupe_key"
    assert len(key1) == 64 and all(c in "0123456789abcdef" for c in key1)
    assert key1 != _dedupe("R2", "GET", base)
    assert key1 != _dedupe("R1", "POST", base)
    assert key1 != _dedupe("R1", "GET", f"{ORIGIN}/api/other")

    conn, app, _client, service, scope = _setup(tmp_path)
    candidates = [_bad(base), _bad(base)]
    run_a = _begin(service, scope["id"], budget=10)
    _run_passive(conn, app, run_a, candidates)
    rows = conn.execute(
        "SELECT dedupe_key, rule_id FROM security_findings WHERE scan_run_id = ?",
        (run_a,),
    ).fetchall()
    assert rows, "violating candidates must be persisted as findings"
    keys = [row["dedupe_key"] for row in rows]
    assert len(keys) == len(set(keys)), "one row per dedupe_key in a run"

    run_b = _begin(service, scope["id"], budget=10)
    _run_passive(conn, app, run_b, list(reversed(candidates)))
    newest = [
        row["dedupe_key"]
        for row in conn.execute(
            "SELECT dedupe_key FROM security_findings WHERE scan_run_id = ?", (run_b,)
        ).fetchall()
    ]
    assert sorted(newest) == sorted(set(keys)), "same input yields identical dedupe keys"
    status = _run_row(conn, run_b)["status"]
    assert status in {"completed", "completed_truncated"}


# --------------------------------------------------------------------- AC-5
def test_f083_ac5_scan_runs_budget_truncation_and_failed_status(tmp_path, monkeypatch):
    conn, app, _client, service, scope = _setup(tmp_path)
    candidates = [_bad(f"{ORIGIN}/api/p{i}") for i in range(6)]
    run_id = _begin(service, scope["id"], budget=2)
    _run_passive(conn, app, run_id, candidates)
    run = _run_row(conn, run_id)
    assert run["mode"] == "passive"
    assert run["status"] == "completed_truncated", run["status"]
    assert run["budget"] == 2
    assert run["finished_at"] is not None
    paths = {
        str(row["target_url"]).split("?")[0]
        for row in conn.execute(
            "SELECT target_url FROM security_findings WHERE scan_run_id = ?", (run_id,)
        ).fetchall()
    }
    assert len(paths) <= 2, f"budget caps processed candidates, got {paths}"

    # budget=0 stores 0 and applies the module default cap (200)
    small = _begin(service, scope["id"], budget=0)
    _run_passive(conn, app, small, candidates[:2])
    default_run = _run_row(conn, small)
    assert default_run["status"] == "completed", default_run["status"]
    assert default_run["budget"] == 0
    assert default_run["finished_at"] is not None

    # unexpected engine error -> rollback, status failed
    engine_mod = _module("engine")
    engine_cls = getattr(engine_mod, "PassiveFindingEngine", None)
    if engine_cls is not None:
        monkeypatch.setattr(
            engine_cls, "evaluate", lambda self, obs, origin: (_ for _ in ()).throw(RuntimeError("boom"))
        )
    failed = _begin(service, scope["id"], budget=5)
    try:
        _run_passive(conn, app, failed, candidates[:1])
    except Exception:
        pass
    failed_run = _run_row(conn, failed)
    assert failed_run["status"] == "failed", failed_run["status"]
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM security_findings WHERE scan_run_id = ?", (failed,)
        ).fetchone()[0]
        == 0
    )
    fks = {
        (row["table"], row["from"])
        for row in conn.execute("PRAGMA foreign_key_list(security_findings)")
        if str(row["on_delete"]).upper() == "CASCADE"
    }
    assert ("scan_runs", "scan_run_id") in fks and ("projects", "project_id") in fks


# --------------------------------------------------------------------- AC-6
def test_f083_ac6_secrets_masked_never_raw_in_findings(tmp_path):
    raw_key = secrets.token_urlsafe(18)
    raw_jwt = ".".join(secrets.token_urlsafe(8) for _ in range(3))
    raw_pw = secrets.token_urlsafe(12)
    url = f"{ORIGIN}/api/orders?" + "api" + "_key=" + raw_key + "&x=1"
    candidates = [
        _bad(url),
        _bad(f"{ORIGIN}/api/login?jwt=" + raw_jwt),
        _bad(f"{ORIGIN}/api/login?" + "pass" + "word=" + raw_pw, method="POST"),
    ]
    findings = _evaluate(candidates)
    rendered = " ".join(
        str(_get(f, k))
        for f in findings
        for k in ("rule_id", "title", "target_url", "dedupe_key")
    )
    for raw in (raw_key, raw_jwt, raw_pw):
        assert raw not in rendered, "raw secret leaked into engine output"
    assert "REDACTED" in rendered

    conn, app, _client, service, scope = _setup(tmp_path)
    run_id = _begin(service, scope["id"], budget=10)
    _run_passive(conn, app, run_id, candidates)
    rows = conn.execute(
        "SELECT * FROM security_findings WHERE scan_run_id = ?", (run_id,)
    ).fetchall()
    assert rows
    blob = " ".join(str(value) for row in rows for value in tuple(row))
    for raw in (raw_key, raw_jwt, raw_pw):
        assert raw not in blob, "raw secret stored in security_findings"
    assert "REDACTED" in blob
    runs_blob = " ".join(
        str(v) for row in conn.execute("SELECT * FROM scan_runs").fetchall() for v in tuple(row)
    )
    for raw in (raw_key, raw_jwt, raw_pw):
        assert raw not in runs_blob


# --------------------------------------------------------------------- AC-7
def test_f083_ac7_clean_fixture_zero_findings_and_violation_detected(tmp_path):
    clean = {
        "url": f"{ORIGIN}/api/orders",
        "method": "GET",
        "status": 200,
        "headers": list(CLEAN_HEADERS),
        "set_cookies": ["session=abc; Secure; HttpOnly; SameSite=Strict"],
    }
    assert _evaluate([clean]) == []
    assert _evaluate([]) == []

    conn, app, _client, service, scope = _setup(tmp_path)
    run_id = _begin(service, scope["id"], budget=10)
    _run_passive(conn, app, run_id, [clean])
    run = _run_row(conn, run_id)
    assert run["status"] == "completed"
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM security_findings WHERE scan_run_id = ?", (run_id,)
        ).fetchone()[0]
        == 0
    )

    violating = _bad("http://app.example.test/plain")
    first = _evaluate([violating], origin="http://app.example.test")
    second = _evaluate([violating], origin="http://app.example.test")
    assert first, "an http:// target must produce at least one passive finding"
    assert {_get(f, "rule_id") for f in first} == {_get(f, "rule_id") for f in second}
    assert all(_get(f, "rule_id") for f in first)
