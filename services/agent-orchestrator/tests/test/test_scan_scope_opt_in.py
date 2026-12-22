"""M-024 / F-082 acceptance oracles — Scan Scope & Opt-in (AC-1..AC-6).

Wave 1, authored from ``ba/00-lean-spec.md`` and the F-082 feature brief before
implementation; expected red until ``app.security_scan`` and the ``/security/*``
routes ship.

Oracle contract pinned here (see ``qa/07-qa-report-w1.md``):
- module settings tuple ``SECURITY_SETTING_KEYS`` on ``app.security_scan``,
  merged into ``SHIPPED_SETTING_KEYS``; ``DEFAULT_SETTING_KEYS == ()``.
- routes ``/security/scopes`` (POST/GET) and ``/security/scans`` (POST/GET)
  behind the TM-1 bearer gate.
- typed error body ``{"detail": {"code", "message", "details"}}`` with codes
  ``SCAN_DISABLED`` (403), ``SCOPE_NOT_OPTED_IN`` (403), ``INVALID_ARGS`` (422),
  ``NOT_FOUND`` (404).
- ``app.security_scan.SecurityScanService(connection, settings=..., evidence_root=...)``
  with ``run_passive_scan(project_id, scope_id, *, candidates=None, budget=0)``.
- pure helpers on ``app.security_scan``: ``normalize_origin`` and a scope filter
  (``ScopeFilter(origin=..., include=..., exclude=...).allows(url)`` or
  ``candidate_in_scope(url, origin=..., include=..., exclude=...)``).
"""
from __future__ import annotations

import importlib
import secrets
import socket
import subprocess
import urllib.request
from pathlib import Path

import pytest

from app.storage import initialize_schema, open_connection, migrations

PROJECT_ID = "proj-m024"
OTHER_PROJECT = "proj-m024-other"
TOKEN = secrets.token_urlsafe(24)
HEADERS = {"Authorization": "Bearer " + TOKEN}
STATUS_SET = {"running", "completed", "completed_truncated", "failed", "blocked"}
SECURITY_KEYS = {
    "security.scan.enabled",
    "security.scan.active_enabled",
    "security.scan.fail_on",
    "security.scan.include",
    "security.scan.exclude",
}


def _need(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        pytest.fail(
            f"{name} is not importable yet (expected-red pre-implementation): {exc}",
            pytrace=False,
        )


def _sec():
    return _need("app.security_scan")


def _module(suffix: str):
    sec = _need("app.security_scan")
    try:
        return importlib.import_module(f"app.security_scan.{suffix}")
    except ImportError:
        return sec


def _seed_project(conn, project_id: str = PROJECT_ID) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at, updated_at)"
        " VALUES (?, ?, '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (project_id, project_id),
    )
    conn.commit()


def _fresh_db(tmp_path: Path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    conn = open_connection(tmp_path / "m024.db")
    initialize_schema(conn)
    migrations.migrate(conn)
    _seed_project(conn)
    return conn


def _app(conn, keys):
    from fastapi.testclient import TestClient

    server = _need("app.api.server")
    selected = server.SHIPPED_SETTING_KEYS if keys == "shipped" else keys
    app = server.create_app(connection=conn, token=TOKEN, settings_keys=selected)
    return app, TestClient(app)


def _code(resp) -> str | None:
    body = resp.json()
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, dict):
        return detail.get("code")
    if isinstance(body, dict):
        return body.get("code")
    return None


def _put(client, key: str, value, *, scope="project", scope_id=PROJECT_ID, rev=0):
    return client.put(
        f"/settings/{key}",
        headers=HEADERS,
        json={"scope": scope, "scope_id": scope_id, "value": value, "if_revision": rev},
    )


def _list_scopes(client, project_id: str = PROJECT_ID):
    resp = client.get(f"/security/scopes?project_id={project_id}", headers=HEADERS)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    if isinstance(body, list):
        return body
    return body.get("scopes") or body.get("items") or []


def _guard_external(monkeypatch):
    calls: list = []
    real_connect = socket.socket.connect

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("external side effect must not happen")

    def _connect(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host in ("127.0.0.1", "::1", "localhost"):
            return real_connect(sock, address)
        calls.append((address,))
        raise AssertionError("external side effect must not happen")

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(subprocess, "check_output", _boom)
    monkeypatch.setattr(socket, "create_connection", _boom)
    monkeypatch.setattr(socket.socket, "connect", _connect)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    return calls


def _in_scope(sec, url, origin, include=(), exclude=()):
    if hasattr(sec, "ScopeFilter"):
        shape = sec.ScopeFilter(origin=origin, include=list(include), exclude=list(exclude))
        for method in ("matches_url", "allows", "matches", "in_scope"):
            fn = getattr(shape, method, None)
            if callable(fn):
                return bool(fn(url))
    for name in ("candidate_in_scope", "in_scope", "url_in_scope"):
        fn = getattr(sec, name, None)
        if callable(fn):
            try:
                return bool(
                    fn(url, origin=origin, include=list(include), exclude=list(exclude))
                )
            except TypeError:
                return bool(fn(url, origin, list(include), list(exclude)))
    pytest.fail(
        "app.security_scan must expose ScopeFilter or candidate_in_scope("
        "url, origin=..., include=..., exclude=...)"
    )


def _bad_candidate(url: str, method: str = "GET", source: str = "network") -> dict:
    return {
        "source": source,
        "method": method,
        "url": url,
        "status": 200,
        "resource_type": "xhr",
        "headers": {"Server": "nginx/1.2.3"},
        "response_headers": {"Server": "nginx/1.2.3", "X-Powered-By": "PHP/7.1"},
        "set_cookie": "session=abc; Path=/",
    }


def _create_scope(client, origin: str, opt_in=1, project_id: str = PROJECT_ID) -> dict:
    payload: dict = {"project_id": project_id, "origin": origin}
    if opt_in is not None:
        payload["opt_in"] = opt_in
    resp = client.post("/security/scopes", headers=HEADERS, json=payload)
    assert resp.status_code in (200, 201), resp.text
    body = resp.json()
    return body.get("scope", body) if isinstance(body, dict) else body


def _service(conn, app, evidence_root: Path):
    from app.evidence.store import EvidenceStore

    service_mod = _module("service")
    service_cls = getattr(service_mod, "SecurityScanService", None)
    if service_cls is None:
        pytest.fail("app.security_scan must expose SecurityScanService")
    return service_cls(
        conn,
        settings=app.state.settings,
        evidence_store=EvidenceStore(evidence_root),
    )


def _run_passive(conn, app, service, scope_id: str, candidates, budget: int = 0):
    run = service.begin_scan(PROJECT_ID, scope_id, mode="passive", budget=budget)
    run_id = run.get("id") if isinstance(run, dict) else getattr(run, "id", None)
    assert run_id, f"begin_scan must return a row with id, got {run!r}"
    passive_mod = _module("passive")
    fn = getattr(passive_mod, "run_passive_scan", None)
    if fn is None:
        pytest.fail("app.security_scan.passive must expose run_passive_scan")
    return fn(conn, run_id, settings=app.state.settings, candidates=candidates)


# --------------------------------------------------------------------- AC-1
def test_f082_ac1_settings_keys_defaults_and_validation(tmp_path):
    sec = _sec()
    server = _need("app.api.server")
    from app.settings.registry import DEFAULT_SETTING_KEYS

    settings_mod = _module("settings")
    module_keys = getattr(settings_mod, "SECURITY_SETTING_KEYS", None) or getattr(
        sec, "SECURITY_SETTING_KEYS", None
    )
    assert isinstance(module_keys, tuple) and module_keys, (
        "app.security_scan.SECURITY_SETTING_KEYS must be a non-empty tuple"
    )
    assert {spec.key for spec in module_keys} == SECURITY_KEYS
    shipped = {spec.key for spec in server.SHIPPED_SETTING_KEYS}
    assert SECURITY_KEYS <= shipped, "module keys must be merged into SHIPPED_SETTING_KEYS"
    # existing module keys are preserved in the shipped catalog
    for existing in ("targets.enabled", "ui.theme", "mcp.connections", "models.providers"):
        assert existing in shipped, f"SHIPPED_SETTING_KEYS lost existing key {existing}"
    assert DEFAULT_SETTING_KEYS == ()

    conn = _fresh_db(tmp_path)
    app, client = _app(conn, "shipped")
    schema_resp = client.get("/settings/schema", headers=HEADERS)
    assert schema_resp.status_code == 200, schema_resp.text
    raw = schema_resp.json()
    items = raw.get("keys") if isinstance(raw, dict) else raw
    if items is None and isinstance(raw, dict):
        items = raw.get("items") or raw.get("schema") or []
    by_key = {item["key"]: item for item in items if isinstance(item, dict)}
    expected = {
        "security.scan.enabled": ("bool", False),
        "security.scan.active_enabled": ("bool", False),
        "security.scan.fail_on": ("enum", "off"),
        "security.scan.include": ("list", []),
        "security.scan.exclude": ("list", []),
    }
    for key, (kind, default) in expected.items():
        assert key in by_key, f"{key} missing from /settings/schema"
        spec = by_key[key]
        assert spec["type"] == kind, f"{key} type"
        assert spec["default"] == default, f"{key} default"
        assert spec["secret"] is False, f"{key} must not be a secret key"
    assert set(by_key["security.scan.fail_on"]["enum"]) == {
        "off",
        "low",
        "medium",
        "high",
        "critical",
    }

    bad_writes = [
        ("security.scan.enabled", "yes", "invalid_type"),
        ("security.scan.active_enabled", 1, "invalid_type"),
        ("security.scan.fail_on", "severe", "enum_violation"),
        ("security.scan.include", "/api/*", "invalid_type"),
        ("security.scan.exclude", {"path": "/admin/*"}, "invalid_type"),
    ]
    for key, value, code in bad_writes:
        resp = _put(client, key, value)
        assert resp.status_code == 422, (key, resp.text)
        assert _code(resp) == code, (key, resp.text)
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM app_settings WHERE key LIKE 'security.scan.%'"
        ).fetchone()[0]
        == 0
    ), "refused settings writes must persist zero rows"

    # bare create_app() (no settings keys) still boots and keeps scan off
    bare_conn = _fresh_db(tmp_path / "bare")
    _bare_app, bare_client = _app(bare_conn, ())
    health = bare_client.get("/healthz")
    assert health.status_code == 200
    blocked = bare_client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": "any", "mode": "passive"},
    )
    assert blocked.status_code == 403, blocked.text
    assert _code(blocked) == "SCAN_DISABLED"


# --------------------------------------------------------------------- AC-2
def test_f082_ac2_default_off_blocks_scans_with_zero_side_effects(tmp_path, monkeypatch):
    sec = _sec()  # noqa: F841 - import seam must exist
    conn = _fresh_db(tmp_path)
    conn.execute(
        "INSERT INTO scan_scopes (id, project_id, origin, opt_in, created_at, updated_at)"
        " VALUES ('sc-opt', ?, 'https://app.example.test', 1, 't', 't')",
        (PROJECT_ID,),
    )
    conn.commit()
    _app_obj, client = _app(conn, "shipped")
    calls = _guard_external(monkeypatch)

    for mode in ("passive", "active"):
        resp = client.post(
            "/security/scans",
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "scope_id": "sc-opt", "mode": mode},
        )
        assert resp.status_code == 403, (mode, resp.text)
        assert _code(resp) == "SCAN_DISABLED", (mode, resp.text)
        detail = resp.json()["detail"]
        assert {"code", "message", "details"} <= set(detail.keys())

    # explicitly disabled key behaves the same
    disable = _put(client, "security.scan.enabled", False)
    assert disable.status_code == 200, disable.text
    resp = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": "sc-opt", "mode": "passive"},
    )
    assert resp.status_code == 403 and _code(resp) == "SCAN_DISABLED"

    # app built without module keys is also default-off
    bare_conn = _fresh_db(tmp_path / "bare")
    bare_conn.execute(
        "INSERT INTO scan_scopes (id, project_id, origin, opt_in, created_at, updated_at)"
        " VALUES ('sc-opt', ?, 'https://app.example.test', 1, 't', 't')",
        (PROJECT_ID,),
    )
    bare_conn.commit()
    _bare_app, bare_client = _app(bare_conn, ())
    bare = bare_client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": "sc-opt", "mode": "passive"},
    )
    assert bare.status_code == 403 and _code(bare) == "SCAN_DISABLED"

    assert conn.execute("SELECT COUNT(*) FROM scan_runs").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM security_findings").fetchone()[0] == 0
    assert bare_conn.execute("SELECT COUNT(*) FROM scan_runs").fetchone()[0] == 0
    assert calls == [], "disabled scan must emit zero outbound/subprocess effects"


# --------------------------------------------------------------------- AC-3
def test_f082_ac3_scope_origin_normalisation_upsert_and_typed_errors(tmp_path):
    sec = _sec()
    conn = _fresh_db(tmp_path)
    _seed_project(conn, OTHER_PROJECT)
    _app_obj, client = _app(conn, "shipped")

    # missing/invalid token is 401 before the body is read
    anon = client.post(
        "/security/scopes",
        content=b"{not-json",
        headers={"Content-Type": "application/json"},
    )
    assert anon.status_code == 401

    scope_mod = _module("scope")
    normalize = getattr(scope_mod, "normalize_origin", None) or getattr(
        sec, "normalize_origin", None
    )
    assert callable(normalize), "app.security_scan.scope must expose normalize_origin"
    assert normalize("HTTPS://App.Example.TEST:443") == "https://app.example.test"
    assert normalize("http://App.Example.TEST:80") == "http://app.example.test"
    assert normalize("https://app.example.test:8443") == "https://app.example.test:8443"

    first = _create_scope(client, "HTTPS://App.Example.TEST:443", opt_in=None)
    assert first["origin"] == "https://app.example.test"
    assert int(first["opt_in"]) == 0, "opt_in defaults to 0"
    row = conn.execute(
        "SELECT id, project_id, origin, opt_in, created_at, updated_at"
        " FROM scan_scopes WHERE project_id = ?",
        (PROJECT_ID,),
    ).fetchall()
    assert len(row) == 1
    assert row[0]["origin"] == "https://app.example.test"
    assert int(row[0]["opt_in"]) == 0
    assert row[0]["created_at"] and row[0]["updated_at"]

    # same (project_id, origin) updates the existing row, never duplicates
    updated = _create_scope(client, "https://app.example.test", opt_in=1)
    assert updated["origin"] == "https://app.example.test"
    rows = conn.execute(
        "SELECT id, opt_in FROM scan_scopes WHERE project_id = ? AND origin = ?",
        (PROJECT_ID, "https://app.example.test"),
    ).fetchall()
    assert len(rows) == 1
    assert int(rows[0]["opt_in"]) == 1
    assert rows[0]["id"] == row[0]["id"]

    listed = _list_scopes(client, PROJECT_ID)
    assert any(item.get("origin") == "https://app.example.test" for item in listed)
    assert all(item.get("project_id") in (None, PROJECT_ID) for item in listed)

    # project isolation: another project never sees A's scope
    _create_scope(client, "https://other.example.test", opt_in=1, project_id=OTHER_PROJECT)
    other_items = _list_scopes(client, OTHER_PROJECT)
    assert any(item.get("origin") == "https://other.example.test" for item in other_items)
    assert all(item.get("origin") != "https://app.example.test" for item in other_items)

    before = conn.execute("SELECT COUNT(*) FROM scan_scopes").fetchone()[0]
    bad_origins = [
        "ftp://app.example.test",
        "https://app.example.test/path",
        "https://app.example.test?q=1",
        "https://app.example.test#frag",
        "https://user" + ":" + "x" + "@app.example.test",
        "not-a-url",
    ]
    for origin in bad_origins:
        resp = client.post(
            "/security/scopes",
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "origin": origin},
        )
        assert resp.status_code == 422, (origin, resp.text)
        assert _code(resp) == "INVALID_ARGS", (origin, resp.text)
    assert conn.execute("SELECT COUNT(*) FROM scan_scopes").fetchone()[0] == before

    unknown = client.post(
        "/security/scopes",
        headers=HEADERS,
        json={"project_id": "no-such-project", "origin": "https://app.example.test"},
    )
    assert unknown.status_code == 404
    assert _code(unknown) == "NOT_FOUND"


# --------------------------------------------------------------------- AC-4
def test_f082_ac4_include_exclude_filter_and_invalid_pattern(tmp_path):
    sec = _sec()
    origin = "https://app.example.test"
    assert _in_scope(sec, f"{origin}/api/orders", origin, ["/api/*", "/admin/*"], ["/admin/*"])
    assert not _in_scope(
        sec, f"{origin}/admin/users", origin, ["/api/*", "/admin/*"], ["/admin/*"]
    ), "exclude wins over include"
    assert not _in_scope(sec, f"{origin}/public/x", origin, ["/api/*", "/admin/*"], ["/admin/*"])
    assert not _in_scope(
        sec, "https://other.example.test/api/y", origin, ["/api/*", "/admin/*"], ["/admin/*"]
    )
    # empty include = every path; exclude still applies
    assert _in_scope(sec, f"{origin}/anything", origin, [], [])
    assert not _in_scope(sec, f"{origin}/admin/users", origin, [], ["/admin/*"])

    conn = _fresh_db(tmp_path)
    app, client = _app(conn, "shipped")
    assert _put(client, "security.scan.enabled", True).status_code == 200
    inc = _put(client, "security.scan.include", ["/api/*", "/admin/*"])
    exc = _put(client, "security.scan.exclude", ["/admin/*"])
    assert inc.status_code == 200 and exc.status_code == 200

    # non-string patterns are accepted by the generic M-015 list type but
    # refused 422 INVALID_ARGS at scan start (design D-3 / R-3)
    for key in ("security.scan.include", "security.scan.exclude"):
        bad = _put(client, key, [123], rev=1)
        assert bad.status_code == 200, (key, bad.text)
    settings_mod = _module("settings")
    read_patterns = getattr(settings_mod, "read_patterns", None)
    assert callable(read_patterns), "app.security_scan.settings must expose read_patterns"
    with pytest.raises(Exception) as exc_info:
        read_patterns(app.state.settings, PROJECT_ID, "security.scan.include")
    assert getattr(exc_info.value, "code", None) == "INVALID_ARGS"
    assert getattr(exc_info.value, "http_status", 422) == 422
    assert _put(client, "security.scan.include", ["/api/*", "/admin/*"], rev=2).status_code == 200
    assert _put(client, "security.scan.exclude", ["/admin/*"], rev=2).status_code == 200

    scope = _create_scope(client, origin, opt_in=1)
    scope_id = scope["id"]
    service = _service(conn, app, tmp_path / "evidence")
    candidates = [
        _bad_candidate(f"{origin}/api/orders"),
        _bad_candidate(f"{origin}/admin/users"),
        _bad_candidate(f"{origin}/public/x"),
        _bad_candidate("https://other.example.test/api/y"),
    ]
    _run_passive(conn, app, service, scope_id, candidates, budget=10)
    rows = conn.execute(
        "SELECT target_url, dedupe_key FROM security_findings WHERE project_id = ?",
        (PROJECT_ID,),
    ).fetchall()
    assert rows, "the in-scope violating candidate should produce findings"
    joined = " ".join(str(r["target_url"] or "") for r in rows)
    assert "/api/orders" in joined
    assert "/admin/users" not in joined, "excluded path must yield zero findings"
    assert "/public/x" not in joined, "path outside include must yield zero findings"
    assert "other.example.test" not in joined, "foreign origin must yield zero findings"


# --------------------------------------------------------------------- AC-5
def test_f082_ac5_opt_in_gate_creates_scan_run_and_cascades(tmp_path):
    from app.evidence.store import EvidenceStore

    _sec()
    conn = _fresh_db(tmp_path)
    _seed_project(conn, OTHER_PROJECT)
    app, client = _app(conn, "shipped")
    # pin the evidence root to tmp_path so the HTTP scan's scan_report does not
    # land under the home evidence directory
    app.state.evidence_store = EvidenceStore(tmp_path / "evidence")
    assert _put(client, "security.scan.enabled", True).status_code == 200

    pending = _create_scope(client, "https://pending.example.test", opt_in=0)
    granted = _create_scope(client, "https://app.example.test", opt_in=1)
    foreign = _create_scope(
        client, "https://foreign.example.test", opt_in=1, project_id=OTHER_PROJECT
    )

    # unknown / cross-project scope -> 404 NOT_FOUND
    for scope_id in ("no-such-scope", foreign["id"]):
        resp = client.post(
            "/security/scans",
            headers=HEADERS,
            json={"project_id": PROJECT_ID, "scope_id": scope_id, "mode": "passive"},
        )
        assert resp.status_code == 404, (scope_id, resp.text)
        assert _code(resp) == "NOT_FOUND"

    # opt_in=0 -> 403 SCOPE_NOT_OPTED_IN and zero rows
    denied = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": pending["id"], "mode": "passive"},
    )
    assert denied.status_code == 403, denied.text
    assert _code(denied) == "SCOPE_NOT_OPTED_IN"
    assert conn.execute("SELECT COUNT(*) FROM scan_runs").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM security_findings").fetchone()[0] == 0

    # opt_in=1 -> exactly one passive scan_runs row in the closed status set
    started = client.post(
        "/security/scans",
        headers=HEADERS,
        json={"project_id": PROJECT_ID, "scope_id": granted["id"], "mode": "passive"},
    )
    assert started.status_code in (200, 201), started.text
    runs = conn.execute(
        "SELECT id, project_id, scope_id, mode, status, budget, created_at, finished_at"
        " FROM scan_runs WHERE project_id = ?",
        (PROJECT_ID,),
    ).fetchall()
    assert len(runs) == 1
    run = runs[0]
    assert run["project_id"] == PROJECT_ID
    assert run["scope_id"] == granted["id"]
    assert run["mode"] == "passive"
    assert run["status"] in STATUS_SET, f"status outside closed set: {run['status']}"
    assert isinstance(run["budget"], int) and run["budget"] >= 0
    assert run["created_at"] is not None
    if run["status"] != "running":
        assert run["finished_at"] is not None

    # CASCADE: deleting the project removes scope -> run -> finding
    conn.execute(
        "INSERT INTO security_findings (id, scan_run_id, project_id, rule_id, title,"
        " severity, confidence, target_url, dedupe_key, created_at)"
        " VALUES ('f1', ?, ?, 'R1', 'title', 'low', 'low',"
        " 'https://app.example.test/api/x', 'dk1', 't')",
        (run["id"], PROJECT_ID),
    )
    conn.commit()
    conn.execute("DELETE FROM projects WHERE id = ?", (PROJECT_ID,))
    conn.commit()
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM scan_scopes WHERE project_id = ?", (PROJECT_ID,)
        ).fetchone()[0]
        == 0
    )
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM scan_runs WHERE project_id = ?", (PROJECT_ID,)
        ).fetchone()[0]
        == 0
    )
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM security_findings WHERE project_id = ?", (PROJECT_ID,)
        ).fetchone()[0]
        == 0
    )
    # the other project's scope survived the cascade
    assert (
        conn.execute(
            "SELECT COUNT(*) FROM scan_scopes WHERE project_id = ?", (OTHER_PROJECT,)
        ).fetchone()[0]
        == 1
    )


# --------------------------------------------------------------------- AC-6
def test_f082_ac6_schema_ipc_and_evidence_kinds_unchanged(tmp_path):
    from app.evidence.store import MOBILE_TARGET_KINDS, PROCESS_EVIDENCE_KINDS, V2_KINDS

    assert migrations.SCHEMA_VERSION == 10, "M-024 must not add a migration"
    ladder_keys = sorted(migrations._LADDER.keys())
    assert ladder_keys == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], f"unexpected ladder entries: {ladder_keys}"
    assert [k for k in migrations._LADDER if k >= 11] == []

    assert V2_KINDS == ("screenshot", "trace", "video", "log")
    assert PROCESS_EVIDENCE_KINDS == ("log",)
    assert MOBILE_TARGET_KINDS == ("screenshot", "log", "ui_tree")

    conn = _fresh_db(tmp_path)
    expected_columns = {
        "scan_scopes": ["id", "project_id", "origin", "opt_in", "created_at", "updated_at"],
        "scan_runs": [
            "id",
            "project_id",
            "scope_id",
            "mode",
            "status",
            "budget",
            "created_at",
            "finished_at",
        ],
        "security_findings": [
            "id",
            "scan_run_id",
            "project_id",
            "rule_id",
            "title",
            "severity",
            "confidence",
            "target_url",
            "dedupe_key",
            "created_at",
        ],
    }
    for table, columns in expected_columns.items():
        actual = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]
        assert actual == columns, f"{table} DDL columns changed"
    scope_sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='scan_scopes'"
    ).fetchone()["sql"]
    run_sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='scan_runs'"
    ).fetchone()["sql"]
    assert "opt_inIN(0,1)" in scope_sql.replace(" ", "")
    assert "mode IN ('passive','active')" in run_sql
    fk_expectations = {
        "scan_scopes": {("projects", "project_id")},
        "scan_runs": {("projects", "project_id"), ("scan_scopes", "scope_id")},
        "security_findings": {("scan_runs", "scan_run_id"), ("projects", "project_id")},
    }
    for table, expected in fk_expectations.items():
        fks = {
            (row["table"], row["from"])
            for row in conn.execute(f"PRAGMA foreign_key_list({table})")
            if str(row["on_delete"]).upper() == "CASCADE"
        }
        assert expected <= fks, f"{table} cascade FKs changed: {fks}"
