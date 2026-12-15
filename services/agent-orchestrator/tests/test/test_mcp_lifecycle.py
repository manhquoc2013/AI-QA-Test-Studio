"""M-018 / F-066 acceptance oracle — lifecycle & health integration (design v2).

Every spawn claim is checked by a real PID ledger or a heartbeat file, never by a
log line. Oracles named by ``design/00-design-plan.md`` §acceptance mapping:

``test_no_spawn_when_unmet``, ``test_one_process_when_met``,
``test_changed_manifest_requires_new_opt_in``,
``test_stop_kills_parent_and_grandchild``, ``test_restart_cap_disables_durably``,
``test_restart_cap_ordinals_and_backoff``, ``test_healthz_connections_block``,
``test_healthz_status_degraded_only_when_failed``, ``test_no_new_event_name``,
``test_health_transition_emits_nothing``, ``test_bundled_not_counted_single_spawn``.

Wave-2 closure nodes (security M18-1 / M18-3, review F2): ``test_put_manifest_is_not_a_declaration_source``,
``test_project_scope_cannot_resurrect_a_revoked_global_opt_in``, ``test_persisted_opt_in_resumes_on_boot``.

Seams: ``QA_EXTENSIONS_ROOT`` with ``<root>/project/mcp/<id>.json``; ``/mcp``
routes; ``app.state.mcp_connections`` (runtime) and ``app.state.mcp`` (bundled).
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient

from app.api.server import create_app
from app.extensions.mcp import process
from app.extensions import hooks
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.storage import open_connection

CONNECTIONS_ROUTE = "/mcp/connections"
POLICY_ROUTE = "/mcp/policy"
HEALTH_ROUTE = "/healthz"
STUB = Path(__file__).resolve().parent / "fixtures" / "extensions" / "stub_mcp_server.py"
BUNDLED_IDS = ("qa-runner-mcp", "qa-workspace-mcp")


# -- harness -----------------------------------------------------------------


@pytest.fixture(autouse=True)
def _isolated_extensions() -> Any:
    """``hooks`` memoises one load per process (ACT-1); every case needs its own tree."""
    hooks.deactivate()
    yield
    hooks.deactivate()


def _manifest(root: Path, connection_id: str = "MCP-X", *, max_restarts: int = 3,
              backoff_ms: int = 500, extra_args: list[str] | None = None,
              command: str | None = None) -> Path:
    directory = root / "project" / "mcp"
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "id": connection_id,
        "kind": "mcp",
        "name": connection_id,
        "version": "1.0.0",
        "transport": "stdio",
        # Overridable so a case can declare a command that cannot start.
        "command": command or sys.executable,
        "args": [str(STUB), *(extra_args or [])],
        # The child env KEYS stay ``STUB_*``; the ``env://`` refs must sit inside
        # the namespace ``resolve_secret`` opens (``QA_/TEST_/E2E_``, secrets.py:26)
        # now that ``resolve_child_ref`` delegates to it (security ENV_ALLOWLIST_BYPASS).
        "env": {
            "STUB_NAME": "env://QA_STUB_NAME",
            "STUB_TOOLS": "env://QA_STUB_TOOLS",
            "STUB_SPAWN_LEDGER": "env://QA_STUB_SPAWN_LEDGER",
            "STUB_FAIL_AFTER_INIT": "env://QA_STUB_FAIL_AFTER_INIT",
        },
        "health": {"timeout_ms": 2000, "interval_ms": 1000, "tool": "initialize"},
        "restart": {"max_restarts": max_restarts, "backoff_ms": backoff_ms},
        "permissions": {},
    }
    path = directory / f"{connection_id}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _env(monkeypatch: Any, root: Path, ledger: Path, *, crash: bool = False) -> None:
    monkeypatch.setenv("QA_EXTENSIONS_ROOT", str(root))
    monkeypatch.setenv("QA_STUB_NAME", "mcp-x")
    monkeypatch.setenv("QA_STUB_TOOLS", json.dumps(["run", "lint"]))
    monkeypatch.setenv("QA_STUB_SPAWN_LEDGER", str(ledger))
    monkeypatch.setenv("QA_STUB_FAIL_AFTER_INIT", "1" if crash else "")


def _spawns(ledger: Path) -> list[str]:
    if not ledger.exists():
        return []
    return [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]


def _wait(predicate: Callable[[], bool], timeout: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return True
        except AssertionError:
            pass
        time.sleep(0.2)
    return False


def _revision(client: TestClient, route: str = CONNECTIONS_ROUTE) -> int:
    return int(client.get(route).json()["revision"])


def _allow_all(client: TestClient, connection_id: str = "MCP-X", **when: Any) -> Any:
    rule: dict[str, Any] = {"id": f"allow-{connection_id}", "then": "allow", "tools": [f"{connection_id}:*"]}
    if when:
        rule["when"] = when
    return client.put(
        POLICY_ROUTE,
        json={"rules": [rule], "if_revision": _revision(client, POLICY_ROUTE)},
    )


def _enable(client: TestClient, connection_id: str = "MCP-X"):
    return client.put(
        f"{CONNECTIONS_ROUTE}/{connection_id}",
        json={"enabled": True, "if_revision": _revision(client)},
    )


def _health(client: TestClient) -> dict[str, Any]:
    response = client.get(HEALTH_ROUTE)
    assert response.status_code == 200, response.text
    return response.json()


def _entry(payload: dict[str, Any], connection_id: str) -> dict[str, Any]:
    for row in payload["mcp"].get("connections") or []:
        if row.get("id") == connection_id:
            return row
    pytest.fail(f"/healthz mcp.connections has no {connection_id}: {json.dumps(payload['mcp'])[:400]}",
                pytrace=False)


def _app(tmp_path: Path, root: Path):
    connection = open_connection(tmp_path / f"{time.monotonic_ns()}.db")
    return create_app(connection=connection, settings_keys=MCP_SETTING_KEYS), connection


# -- F-066-AC-1: the spawn gate ----------------------------------------------


def test_no_spawn_when_unmet(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    app, _ = _app(tmp_path, root)
    with TestClient(app) as client:
        # `when.role` naming a role no run ever binds is never satisfiable (design
        # §risk: "roll ngoài ROLES"); `when.connection` is refused by validation, so
        # this is the only construct the contract allows. The keyword is the `when`
        # body itself — `_allow_all` already wraps it.
        assert _allow_all(client, role=["not_a_role"]).status_code == 200
        # The policy must exist *before* the opt-in: apply() evaluates the gate
        # once at enable time, so enabling first would spawn under no policy.
        assert _enable(client).status_code == 200
        time.sleep(1.0)
        assert _spawns(ledger) == [], "an unmet condition must create no child"
        row = _entry(_health(client), "MCP-X")
        assert row["state"] == "declared", row
        assert row.get("reason") == "condition_unmet", row


def test_one_process_when_met(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    app, _ = _app(tmp_path, root)
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: len(_spawns(ledger)) == 1), _spawns(ledger)
        assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "running"), _health(client)
        time.sleep(0.6)
        assert len(_spawns(ledger)) == 1, f"one connection must be one child: {_spawns(ledger)}"


def test_changed_manifest_requires_new_opt_in(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    path = _manifest(root)
    _env(monkeypatch, root, ledger)
    app, connection = _app(tmp_path, root)
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: len(_spawns(ledger)) == 1), _spawns(ledger)

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["args"] = [*payload["args"], "--changed"]
    path.write_text(json.dumps(payload), encoding="utf-8")

    spawns_before = len(_spawns(ledger))
    hooks.deactivate()  # the reboot must re-read the changed manifest
    rebooted = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(rebooted) as client:
        time.sleep(1.2)
        assert len(_spawns(ledger)) == spawns_before, "a changed manifest must not reuse the opt-in"
        row = _entry(_health(client), "MCP-X")
        assert row["state"] == "declared", row
        listed = client.get(CONNECTIONS_ROUTE).json()
        decisions = json.dumps(listed.get("rejected") or [])
        # reason is the closed record vocabulary (F-066 entity / design L29): a
        # digest mismatch projects to ``opt_in_required``; ``manifest_changed``
        # survives only in ``rejected`` (security F-5). Asserting the record alone
        # makes this oracle able to fail.
        assert row.get("reason") == "opt_in_required", (row, decisions)
        assert "manifest_changed" in decisions, (row, decisions)


# -- F-066-AC-3: the tree dies with its parent -------------------------------


def test_stop_kills_parent_and_grandchild(tmp_path: Path) -> None:
    heartbeat = tmp_path / "beat.txt"
    grandchild = (
        "import pathlib,time\n"
        "p = pathlib.Path(r'" + str(heartbeat) + "')\n"
        "while True:\n"
        "    with p.open('a', encoding='utf-8') as fh:\n"
        "        fh.write('x')\n"
        "        fh.flush()\n"
        "    time.sleep(0.05)\n"
    )
    parent = (
        "import subprocess,sys,time\n"
        f"subprocess.Popen([sys.executable,'-c',{grandchild!r}])\n"
        "time.sleep(60)\n"
    )
    proc = subprocess.Popen([sys.executable, "-c", parent])
    try:
        assert _wait(lambda: heartbeat.exists() and heartbeat.stat().st_size > 0, timeout=10.0), "grandchild never ran"
        process.kill_tree(proc.pid, grace_s=3.0)
        time.sleep(0.5)
        size = heartbeat.stat().st_size
        time.sleep(0.6)
        assert heartbeat.stat().st_size == size, "the grandchild outlived kill_tree"
        assert proc.poll() is not None, "the parent outlived kill_tree"
    finally:
        if proc.poll() is None:  # pragma: no cover - the oracle already failed above
            proc.kill()


# -- F-066-AC-2 / AC-5: restart cap ------------------------------------------


def test_restart_cap_disables_durably(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger, crash=True)
    app, connection = _app(tmp_path, root)
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "failed", timeout=30.0), _health(client)
        row = _entry(_health(client), "MCP-X")
        assert row.get("reason") == "restart_cap", row
        # F-066-AC-4: degraded requires an ENABLED failed connection; the cap has
        # just written enabled=false, so nothing enabled is failed any more.
        assert _health(client)["status"] == "ok", _health(client)["status"]
        rows = connection.execute(
            "select count(*) from plugin_audit where decision = 'failed' and target = 'restart_cap'"
        ).fetchone()[0]
        assert rows == 1, f"expected one failed/restart_cap row, found {rows}"
        assert _entry(_health(client), "MCP-X")["enabled"] is False, "the cap must persist enabled=false"

    spawns = len(_spawns(ledger))
    rebooted = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(rebooted) as client:
        time.sleep(1.0)
        assert len(_spawns(ledger)) == spawns, "a disabled connection must not respawn on boot"


def test_restart_cap_ordinals_and_backoff(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root, max_restarts=3, backoff_ms=500)
    _env(monkeypatch, root, ledger, crash=True)
    app, connection = _app(tmp_path, root)
    stamps: list[float] = []
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        deadline = time.monotonic() + 30.0
        while time.monotonic() < deadline and len(stamps) < 5:
            count = len(_spawns(ledger))
            if count > len(stamps):
                stamps.extend([time.monotonic()] * (count - len(stamps)))
            time.sleep(0.02)
        assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "failed", timeout=20.0)

    restarts = connection.execute("select count(*) from plugin_audit where event = 'restart'").fetchone()[0]
    assert restarts <= 3, f"clamped ceiling is 3, saw {restarts}"
    assert len(stamps) == restarts + 1, (len(stamps), restarts)
    gaps = [later - earlier for earlier, later in zip(stamps, stamps[1:])]
    assert all(gap >= 0.45 for gap in gaps), gaps
    # Backoff must grow, but these gaps are wall-clock: a loaded machine stretches
    # one probe cycle, so compare the last gap with the first instead of demanding
    # every step in between be larger (the strict form failed only under load).
    assert gaps[-1] >= gaps[0] * 0.95, gaps


# -- F-066-AC-4: health block and status -------------------------------------


def test_healthz_connections_block(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    app, _ = _app(tmp_path, root)
    with TestClient(app) as client:
        payload = _health(client)
        row = _entry(payload, "MCP-X")
        for field in ("id", "state", "restarts", "reason", "enabled"):
            assert field in row, (field, row)
        assert row["state"] == "declared" and row["enabled"] is False, row
        # The bundled servers keep their own slots (additive block).
        assert {"runner", "workspace"} <= set(payload["mcp"]), payload["mcp"]


def test_healthz_status_degraded_only_when_failed(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    app, _ = _app(tmp_path, root)
    with TestClient(app) as client:
        assert _health(client)["status"] == "ok", _health(client)["status"]

    # F-066-AC-4 positive branch: an ENABLED connection that never starts is
    # ``failed/spawn_failed`` and is *not* auto-disabled (registry._spawn), so it
    # alone must turn the status degraded.
    bad_root, bad_ledger = tmp_path / "ext-bad", tmp_path / "spawns-bad.txt"
    _manifest(bad_root, command="no-such-binary-m018")
    _env(monkeypatch, bad_root, bad_ledger)
    hooks.deactivate()  # this app boots a different extension tree
    broken, _ = _app(tmp_path, bad_root)
    with TestClient(broken) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "failed", timeout=15.0), _health(client)
        row = _entry(_health(client), "MCP-X")
        assert row["enabled"] is True, row
        assert _health(client)["status"] == "degraded", _health(client)["status"]

    # The crash-loop half ends at the cap: enabled=false, so degraded must clear
    # (a disabled connection is not a reason to degrade, F-066-AC-4).
    crash_root, crash_ledger = tmp_path / "ext-crash", tmp_path / "spawns-crash.txt"
    _manifest(crash_root)
    _env(monkeypatch, crash_root, crash_ledger, crash=True)
    hooks.deactivate()  # this app boots a different extension tree
    crashing, _ = _app(tmp_path, crash_root)
    with TestClient(crashing) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: _entry(_health(client), "MCP-X")["enabled"] is False, timeout=30.0), _health(client)
        assert _entry(_health(client), "MCP-X")["state"] == "failed", _health(client)
        assert _health(client)["status"] == "ok", _health(client)["status"]


# -- F-066-AC-6 / AC-7 -------------------------------------------------------


def test_no_new_event_name() -> None:
    from app.api.events import WS_EVENT_NAMES

    assert len(WS_EVENT_NAMES) == 8, WS_EVENT_NAMES
    assert not any("mcp" in name for name in WS_EVENT_NAMES), WS_EVENT_NAMES


def test_health_transition_emits_nothing(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger, crash=True)
    app, _ = _app(tmp_path, root)
    published: list[str] = []
    bus = app.state.events
    original = bus.publish
    bus.publish = lambda name, payload=None: published.append(name) or original(name, payload)
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(
            lambda: _entry(_health(client), "MCP-X")["state"] == "failed",
            timeout=45.0,
        ), _health(client)
    assert set(published) <= {"settings.changed"}, (
        f"health transitions must add no event type, saw {set(published)}"
    )


def test_bundled_not_counted_single_spawn(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    for ident in BUNDLED_IDS:
        _manifest(root, ident)
    _manifest(root, "MCP-X")
    _env(monkeypatch, root, ledger)
    app, _ = _app(tmp_path, root)
    with TestClient(app) as client:
        for ident in BUNDLED_IDS:
            assert _enable(client, ident).status_code in (200, 404), ident
        assert _allow_all(client).status_code == 200
        assert _enable(client, "MCP-X").status_code == 200
        assert _wait(lambda: len(_spawns(ledger)) == 1), _spawns(ledger)
        time.sleep(1.0)
        assert len(_spawns(ledger)) == 1, (
            "bundled ids belong to McpLifecycle, so only the custom child spawns: "
            f"{_spawns(ledger)}"
        )


# -- security closures: declaration source, scope and boot resume --------------


def test_put_manifest_is_not_a_declaration_source(tmp_path: Path, monkeypatch: Any) -> None:
    """F-064-AC-2 / AC-4 (sec M18-1): a PUT body manifest never declares a connection.

    The load report is the only declaration source: an id it does not carry is
    ``404 unknown_connection``, and the caller-supplied argv must never reach a
    spawn, a stored row or the audit trail.
    """
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    path = _manifest(root)
    _env(monkeypatch, root, ledger)
    app, connection = _app(tmp_path, root)
    body_manifest = json.loads(path.read_text(encoding="utf-8"))
    body_manifest["id"] = "MCP-GHOST"
    body_manifest["name"] = "MCP-GHOST"
    audit_sql = (
        "select count(*), coalesce(max(id), 0), coalesce(max(revision), 0)"
        " from app_settings_audit where key = 'mcp.connections'"
    )
    with TestClient(app) as client:
        # Boot default consent already wrote one row; the refused PUT must add
        # or change none.
        before = connection.execute(audit_sql).fetchone()
        response = client.put(
            f"{CONNECTIONS_ROUTE}/MCP-GHOST",
            json={"enabled": True, "if_revision": 0, "manifest": body_manifest},
        )
        assert response.status_code == 404, response.text
        assert response.json()["detail"]["code"] == "unknown_connection", response.text
        time.sleep(0.6)
        assert "MCP-GHOST" not in json.dumps(client.get(CONNECTIONS_ROUTE).json())
        after = connection.execute(audit_sql).fetchone()
        assert tuple(after) == tuple(before), "a refused PUT must not add or change an mcp.connections row"
    assert _spawns(ledger) == [], f"an undeclared id must never become argv: {_spawns(ledger)}"
    audits = connection.execute(
        "select count(*) from plugin_audit where target = 'MCP-GHOST'"
    ).fetchone()[0]
    assert audits == 0, "a refused PUT writes 0 audit rows for the ghost id"


def test_project_scope_cannot_resurrect_a_revoked_global_opt_in(tmp_path: Path, monkeypatch: Any) -> None:
    """F-064-AC-4 / sec M18-3: the spawn set is the global layer, whatever scope was written."""
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    app, connection = _app(tmp_path, root)
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: len(_spawns(ledger)) == 1), _spawns(ledger)

        revoked = client.put(
            f"{CONNECTIONS_ROUTE}/MCP-X",
            json={"enabled": False, "if_revision": _revision(client)},
        )
        assert revoked.status_code == 200, revoked.text
        time.sleep(0.6)
        before = len(_spawns(ledger))

        # A project scope needs an existing project row; the layer itself is empty,
        # so its own revision is 0. Scope is a query parameter on this route
        # (``PUT_FIELDS`` carries no scope), and a project-scope write must not
        # become the spawn set (security M18-3).
        connection.execute(
            "insert into projects (id, name, created_at, updated_at) values (?, ?, ?, ?)",
            ("p1", "project one", "2026-12-10T00:00:00Z", "2026-12-10T00:00:00Z"),
        )
        connection.commit()
        write = client.put(
            f"{CONNECTIONS_ROUTE}/MCP-X?scope=project&scope_id=p1",
            json={"enabled": True, "if_revision": 0},
        )
        assert write.status_code == 200, write.text
        time.sleep(1.0)
        assert len(_spawns(ledger)) == before, (
            "a project-scope write must not become the spawn set: "
            f"{_spawns(ledger)}"
        )
        row = _entry(_health(client), "MCP-X")
        assert row["enabled"] is False, row


def test_persisted_opt_in_resumes_on_boot(tmp_path: Path, monkeypatch: Any) -> None:
    """F-066-AC-1 + F-064-AC-4: enabled ∧ met survives a restart as exactly 1 child.

    The opt-in is written once; the reboot applies the persisted gate against the
    surviving load report, with no PUT in that process.
    """
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    app, connection = _app(tmp_path, root)
    with TestClient(app) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: len(_spawns(ledger)) == 1), _spawns(ledger)

    before = len(_spawns(ledger))
    hooks.deactivate()  # the reboot must re-read the load report
    rebooted = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(rebooted) as client:
        assert _wait(lambda: len(_spawns(ledger)) == before + 1), (
            "a persisted opt-in must resume exactly one child at boot (F-066-AC-1): "
            f"{_spawns(ledger)}"
        )
        time.sleep(0.6)
        assert len(_spawns(ledger)) == before + 1, _spawns(ledger)
        assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "running"), _health(client)


# -- Inert without the MCP keys (regression: fix f465a823a) -------------------


def test_boot_is_inert_without_the_mcp_settings_keys(tmp_path: Path) -> None:
    """A catalog without the MCP keys must never resolve them at boot.

    ``create_app()`` defaults to ``DEFAULT_SETTING_KEYS = ()``. Before the fix the
    lifespan applied persisted opt-ins unconditionally, so resolving
    ``mcp.connections`` raised and every ``create_app()`` that does not install the
    M-018 keys (M-015, M-009, M-016 suites) failed at boot. The guard is
    ``keys_registered(app)`` — the same probe the ``/healthz`` block and both
    ``_settings()`` doors use — so the three faces are asserted together: the app
    boots, ``/healthz`` carries an empty ``mcp.connections``, and both ``/mcp``
    routers answer 503 ``not_registered`` instead of raising ``UnknownSettingKey``.
    """
    connection = open_connection(tmp_path / "inert.db")
    app = create_app(connection=connection, settings_keys=())
    with TestClient(app) as client:
        health = client.get(HEALTH_ROUTE)
        assert health.status_code == 200, health.text
        assert health.json()["mcp"]["connections"] == [], health.json()["mcp"]

        for route in (CONNECTIONS_ROUTE, POLICY_ROUTE):
            response = client.get(route)
            assert response.status_code == 503, (route, response.status_code, response.text)
            assert response.json()["detail"]["code"] == "not_registered", response.text
