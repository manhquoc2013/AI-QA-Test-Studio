"""M-018 / F-066 acceptance oracle — lifecycle & health integration (design v2).

Every spawn claim is checked by a real PID ledger or a heartbeat file, never by a
log line. Oracles named by ``design/00-design-plan.md`` §acceptance mapping:

``test_no_spawn_when_unmet``, ``test_one_process_when_met``,
``test_changed_manifest_requires_new_opt_in``,
``test_stop_kills_parent_and_grandchild``, ``test_restart_cap_disables_durably``,
``test_restart_cap_ordinals_and_backoff``, ``test_healthz_connections_block``,
``test_healthz_status_degraded_only_when_failed``, ``test_no_new_event_name``,
``test_health_transition_emits_nothing``, ``test_bundled_not_counted_single_spawn``.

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
              backoff_ms: int = 500, extra_args: list[str] | None = None) -> Path:
    directory = root / "project" / "mcp"
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "id": connection_id,
        "kind": "mcp",
        "name": connection_id,
        "version": "1.0.0",
        "transport": "stdio",
        "command": sys.executable,
        "args": [str(STUB), *(extra_args or [])],
        "env": {
            "STUB_NAME": "env://STUB_NAME",
            "STUB_TOOLS": "env://STUB_TOOLS",
            "STUB_SPAWN_LEDGER": "env://STUB_SPAWN_LEDGER",
            "STUB_FAIL_AFTER_INIT": "env://STUB_FAIL_AFTER_INIT",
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
    monkeypatch.setenv("STUB_NAME", "mcp-x")
    monkeypatch.setenv("STUB_TOOLS", json.dumps(["run", "lint"]))
    monkeypatch.setenv("STUB_SPAWN_LEDGER", str(ledger))
    monkeypatch.setenv("STUB_FAIL_AFTER_INIT", "1" if crash else "")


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
        assert row.get("reason") == "opt_in_required" or "manifest_changed" in decisions, (row, decisions)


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
        assert _health(client)["status"] == "degraded", _health(client)["status"]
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
    assert all(later >= earlier * 0.95 for earlier, later in zip(gaps, gaps[1:]) or [0.0]), gaps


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

    crash_root, crash_ledger = tmp_path / "ext-crash", tmp_path / "spawns-crash.txt"
    _manifest(crash_root)
    _env(monkeypatch, crash_root, crash_ledger, crash=True)
    hooks.deactivate()  # this app boots a different extension tree
    crashing, _ = _app(tmp_path, crash_root)
    with TestClient(crashing) as client:
        assert _allow_all(client).status_code == 200
        assert _enable(client).status_code == 200
        assert _wait(lambda: _health(client)["status"] == "degraded", timeout=30.0), _health(client)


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
        assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "failed", timeout=30.0)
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
