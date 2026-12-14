"""M-014 / F-050 acceptance oracle: MCP lifecycle (C8, D6).

AC-F050-1 two servers healthy in the same window, AC-F050-2 one probe failure
does not hurt its peer, AC-F050-3 restart cap => ``failed`` and tools dropped,
AC-F050-4 stop leaves no live child, AC-F050-5 one spec/tool name per id.

Security: T-05 (no spawn unless operator-opted-in), T-06 (repo-supplied
enablement is not consent), T-07 (child env carries no parent credential),
T-08 (a manifest cannot raise the restart cap).
"""
from __future__ import annotations

import importlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "extensions"
STUB = FIXTURES / "stub_mcp_server.py"


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _server(ident, *, tools, extra_env=None, max_restarts=3, interval_ms=100):
    command = [sys.executable, str(STUB)]
    env = {
        "STUB_NAME": "env://QA_STUB_NAME",
        "STUB_TOOLS": "env://QA_STUB_TOOLS",
        "STUB_SPAWN_LEDGER": "env://QA_STUB_LEDGER",
    }
    env.update(extra_env or {})
    return {
        "schema_version": 1,
        "id": ident,
        "kind": "mcp",
        "name": ident,
        "version": "1.0.0",
        "requires": {},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "transport": "stdio",
        "command": command,
        "env": env,
        "health": {"timeout_ms": 2000, "interval_ms": interval_ms, "tool": "initialize"},
        "restart": {"max_restarts": max_restarts, "backoff_ms": 500},
    }


def _load(tmp_path, servers, monkeypatch, *, ledger=None, tools=("ping",), name="stub"):
    # Isolate the package builtin samples (C2/D1: always on the search path) so
    # each oracle exercises only its own fixture and counts are exact.
    monkeypatch.setattr(_ext("loader"), "PACKAGE_BUILTIN", tmp_path / "no-builtin")
    root = tmp_path / "ext"
    directory = root / "project" / "mcp"
    directory.mkdir(parents=True, exist_ok=True)
    for payload in servers:
        (directory / f"{payload['id']}.json").write_text(json.dumps(payload), encoding="utf-8")
    ledger_path = ledger or (tmp_path / "spawn.log")
    monkeypatch.setenv("QA_STUB_LEDGER", str(ledger_path))
    monkeypatch.setenv("QA_STUB_TOOLS", json.dumps(list(tools)))
    monkeypatch.setenv("QA_STUB_NAME", name)
    outcome = _ext("loader").load_extensions(root)
    return outcome, ledger_path


def _specs(outcome):
    report = getattr(outcome, "report", outcome)
    specs = []
    for item in getattr(report, "loaded", None) or getattr(outcome, "loaded", None) or ():
        payload = item.model_dump() if hasattr(item, "model_dump") else item
        inner = payload
        if isinstance(payload, dict):
            inner = payload.get("manifest") or payload.get("spec") or payload
        kind = inner.get("kind") if isinstance(inner, dict) else getattr(inner, "kind", None)
        if kind == "mcp":
            specs.append(inner if isinstance(inner, dict) else getattr(item, "manifest", item))
    if not specs:
        specs = list(getattr(report, "servers", None) or getattr(outcome, "servers", None) or ())
    return specs


def _field(server, name):
    if isinstance(server, dict):
        return server.get(name)
    return getattr(server, name, None)


def _state(registry, ident):
    for server in registry.list_servers():
        if _field(server, "id") == ident or _field(server, "server_id") == ident:
            return _field(server, "state") or _field(server, "status")
    return None


def _pid(registry, ident):
    for server in registry.list_servers():
        if _field(server, "id") == ident or _field(server, "server_id") == ident:
            return _field(server, "pid")
    return None


def _spawns(ledger):
    if not ledger.exists():
        return []
    return [line for line in ledger.read_text(encoding="utf-8").split() if line]


def _wait(predicate, timeout=8.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def _kill(pid):
    if pid is None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, check=False)
    else:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _registry():
    module = _ext("mcp_registry")
    try:
        return module.McpRegistry(), module
    except TypeError:
        return module.McpRegistry(audit=None), module


def test_no_spawn_without_optin(tmp_path, monkeypatch):
    """T-05/T-06: loading a spec is not consent to run it."""
    outcome, ledger = _load(tmp_path, [_server("s1", tools=("ping",))], monkeypatch)
    registry, _ = _registry()
    registry.start(_specs(outcome), enabled=frozenset())
    time.sleep(0.3)
    try:
        assert _spawns(ledger) == []
    finally:
        registry.stop()


def test_repo_supplied_enablement_does_not_spawn(tmp_path, monkeypatch):
    """T-14 oracle: a repo-committed enable file is not operator consent."""
    root = tmp_path / "ext"
    (root / ".qa" / "extensions").mkdir(parents=True, exist_ok=True)
    (root / ".qa" / "extensions" / "enabled-mcp.json").write_text(
        json.dumps({"enabled": ["MCP-9"]}), encoding="utf-8"
    )
    outcome, ledger = _load(tmp_path, [_server("MCP-9", tools=("ping",))], monkeypatch)
    registry, _ = _registry()
    registry.start(_specs(outcome), enabled=frozenset())
    time.sleep(0.3)
    try:
        assert _spawns(ledger) == []
        assert _state(registry, "MCP-9") in (None, "stopped", "declared")
    finally:
        registry.stop()


def test_two_servers_healthy_with_overlapping_span(tmp_path, monkeypatch):
    """AC-F050-1: both children are healthy inside the same window."""
    outcome, ledger = _load(
        tmp_path,
        [_server("s1", tools=("ping",)), _server("s2", tools=("echo",))],
        monkeypatch,
    )
    specs = _specs(outcome)
    assert len(specs) == 2
    registry, _ = _registry()
    try:
        registry.start(specs, enabled=frozenset(s["id"] for s in specs))
        assert _wait(lambda: _state(registry, "s1") == "healthy" and _state(registry, "s2") == "healthy")
        pid1, pid2 = _pid(registry, "s1"), _pid(registry, "s2")
        assert pid1 and pid2 and pid1 != pid2
        assert len(_spawns(ledger)) == 2
    finally:
        registry.stop()


def test_probe_failure_marks_restarting_keeps_peer_healthy(tmp_path, monkeypatch):
    """AC-F050-2: two failed probes => unhealthy/restarting, peer unaffected."""
    outcome, _ = _load(
        tmp_path,
        [_server("s1", tools=("ping",)), _server("s2", tools=("echo",))],
        monkeypatch,
    )
    specs = _specs(outcome)
    registry, _ = _registry()
    try:
        registry.start(specs, enabled=frozenset(s["id"] for s in specs))
        assert _wait(lambda: _state(registry, "s1") == "healthy")
        _kill(_pid(registry, "s1"))
        assert _wait(
            lambda: _state(registry, "s1") in {"unhealthy", "restarting", "restarted", "failed"}
        )
        assert _state(registry, "s2") == "healthy"
        tools = registry.list_tools()
        assert any(str(name).startswith("s2") for name in tools)
    finally:
        registry.stop()


def test_restart_cap_fails_closed_and_drops_tools(tmp_path, monkeypatch):
    """AC-F050-3 + T-08: at most the clamped cap of restarts, then ``failed``."""
    payload = _server("s1", tools=("ping",), max_restarts=100000)
    payload["env"]["STUB_FAIL_AFTER_INIT"] = "env://QA_STUB_FAIL"
    monkeypatch.setenv("QA_STUB_FAIL", "1")
    outcome, ledger = _load(tmp_path, [payload], monkeypatch)

    # C1: a manifest that asks for more than 3 restarts is refused at the door.
    reasons = [getattr(item, "reason_code", None) for item in getattr(outcome, "rejected", ())]
    assert "restart_out_of_range" in reasons
    assert _specs(outcome) == []

    # ADR-008/ADR-012 defence in depth: the same manifest-shaped dict handed
    # straight to the registry (C1 never ran) is clamped, not trusted, so it
    # still spawns at most 4 times before failing closed.
    module = _ext("mcp_registry")
    assert module.to_spec(payload).restarts == 3
    registry, _ = _registry()
    try:
        registry.start([payload], enabled=frozenset({"s1"}))
        # ``_fail`` publishes ``loaded`` after it kills the last child, so wait on
        # that last fact (state flips to ``failed`` a moment earlier).
        assert _wait(
            lambda: registry.loaded.get("s1", {}).get("reason") == "restart_cap",
            timeout=15.0,
        )
        assert _state(registry, "s1") == "failed"
        spawns = len(_spawns(ledger))
        assert 2 <= spawns <= 4, (spawns, registry.loaded)  # 1 + at most 3 restarts
        assert registry.loaded["s1"] == {"started": False, "reason": "restart_cap"}
        assert registry.list_tools() == []
    finally:
        registry.stop()


def test_stop_leaves_no_live_child(tmp_path, monkeypatch):
    """AC-F050-4: ``stop`` ends every child and a fresh start works again."""
    outcome, ledger = _load(tmp_path, [_server("s1", tools=("ping",))], monkeypatch)
    specs = _specs(outcome)
    registry, _ = _registry()
    registry.start(specs, enabled=frozenset({"s1"}))
    assert _wait(lambda: _state(registry, "s1") == "healthy")
    registry.stop()
    assert _state(registry, "s1") in {None, "stopped"}
    assert len(_spawns(ledger)) == 1  # no respawn after stop
    second, _ = _registry()
    try:
        second.start(specs, enabled=frozenset({"s1"}))
        assert _wait(lambda: _state(second, "s1") == "healthy")
    finally:
        second.stop()


def test_child_env_carries_no_parent_credential(tmp_path, monkeypatch):
    """T-07: only the allowlist + declared refs reach the child."""
    dump = tmp_path / "child-env.json"
    monkeypatch.setenv("QA_ORCH_TOKEN", "super-secret-orchestrator-token")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-parent-provider-key")
    payload = _server(
        "s1", tools=("ping",), extra_env={"STUB_ENV_DUMP": "env://QA_STUB_ENV_DUMP"}
    )
    monkeypatch.setenv("QA_STUB_ENV_DUMP", str(dump))
    outcome, _ = _load(tmp_path, [payload], monkeypatch)
    registry, _ = _registry()
    try:
        registry.start(_specs(outcome), enabled=frozenset({"s1"}))
        assert _wait(lambda: dump.exists())
        seen = json.loads(dump.read_text(encoding="utf-8"))
        assert seen["has_orch_token"] is False
        assert seen["has_provider_key"] is False
        assert seen["has_path"] is True
    finally:
        registry.stop()


def test_duplicate_server_id_single_spawn_and_namespaced_tools(tmp_path, monkeypatch):
    """AC-F050-5: one process per id; two servers may expose the same tool name."""
    outcome, ledger = _load(
        tmp_path,
        [_server("s1", tools=("ping",)), _server("s2", tools=("ping",))],
        monkeypatch,
    )
    specs = _specs(outcome)
    registry, _ = _registry()
    try:
        registry.start(specs, enabled=frozenset({"s1", "s2"}))
        assert _wait(lambda: _state(registry, "s1") == "healthy" and _state(registry, "s2") == "healthy")
        assert len(_spawns(ledger)) == 2
        tools = [str(name) for name in registry.list_tools()]
        assert len(tools) == len(set(tools))  # namespaced, no collision
        assert len(tools) == 2
    finally:
        registry.stop()


# --- AC-F050-3 audit rows (owed by WO-ext-mcp-restart-audit) -------------------


def _audit_db(tmp_path):
    """A real database at the head schema plus a real ``PluginAuditWriter``."""
    import sqlite3

    from app.repository.repo import Repository
    from app.storage import initialize_schema, open_connection
    from app.storage.migrations import migrate

    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    audit = _ext("audit")
    return conn, sqlite3, audit, audit.PluginAuditWriter(Repository(conn).write_tx)


def _audit_rows(conn, sqlite3):
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM plugin_audit").fetchall()]
    finally:
        conn.row_factory = None


def test_restart_cap_writes_one_row_per_attempt_and_one_failed_row(tmp_path, monkeypatch):
    """AC-F050-3: every restart/failed attempt leaves exactly one audit row.

    The other restart-cap case builds ``McpRegistry(audit=None)``, so it cannot
    see an audit write that is rejected and swallowed. This one uses the real
    ``PluginAuditWriter`` over a real database: one ``restart`` row per attempt
    (level ``None``), one ``failed`` row with ``decision=restart_cap``, and no
    swallowed error.
    """
    payload = _server("s1", tools=("ping",), max_restarts=3)
    payload["env"]["STUB_FAIL_AFTER_INIT"] = "env://QA_STUB_FAIL"
    monkeypatch.setenv("QA_STUB_FAIL", "1")
    outcome, ledger = _load(tmp_path, [payload], monkeypatch)
    specs = _specs(outcome)
    assert specs, outcome

    conn, sqlite3, audit, writer = _audit_db(tmp_path)
    registry = _ext("mcp_registry").McpRegistry(audit=writer)
    try:
        registry.start(specs, enabled=frozenset({"s1"}))
        assert _wait(
            lambda: registry.loaded.get("s1", {}).get("reason") == "restart_cap",
            timeout=15.0,
        )
        assert registry.audit_errors == [], registry.audit_errors
        rows = _audit_rows(conn, sqlite3)

        restarts = [row for row in rows if row["event"] == "restart"]
        failed = [row for row in rows if row["event"] == "failed"]
        # one row per attempt: three attempts, three rows, never deduped
        assert len(restarts) == 3, restarts
        assert all(row["level"] is None for row in restarts), restarts
        assert all(row["plugin_id"] == "s1" for row in restarts), restarts
        assert {row["target"] for row in restarts} == {"attempt=1", "attempt=2", "attempt=3"}
        assert len(failed) == 1, failed
        assert failed[0]["plugin_id"] == "s1"
        # The registry's own contract (registry.py:372): ``target`` carries the
        # reason, ``decision`` the closed-enum event value; the restart-cap row is
        # told apart from a spawn failure by target ``restart_cap`` vs ``spawn_failed``.
        assert failed[0]["target"] == "restart_cap"
        assert failed[0]["decision"] == "failed"
        assert failed[0]["level"] is None
        # audit reaches the log and the state is closed: tools gone, spawns bounded.
        assert _state(registry, "s1") == "failed"
        assert registry.list_tools() == []
        assert len(_spawns(ledger)) == 4  # 1 start + 3 restarts, no more
    finally:
        registry.stop()
        conn.close()


def test_restart_refused_when_the_audit_write_fails(tmp_path, monkeypatch):
    """AC-F050-3 / BR-6 fail-closed: an unwritten restart is refused, not taken."""
    payload = _server("s1", tools=("ping",), max_restarts=3)
    payload["env"]["STUB_FAIL_AFTER_INIT"] = "env://QA_STUB_FAIL"
    monkeypatch.setenv("QA_STUB_FAIL", "1")
    outcome, ledger = _load(tmp_path, [payload], monkeypatch)
    specs = _specs(outcome)
    assert specs, outcome

    audit = _ext("audit")

    class _RestartWriteFails:
        """Accepts every row except ``restart`` — that one fails closed."""

        def __init__(self):
            self.events = []

        def append(self, event, *args, **kwargs):
            self.events.append(event)
            if event == "restart":
                raise audit.AuditWriteFailed("plugin_audit write failed: restart")
            return None

    writer = _RestartWriteFails()
    registry = _ext("mcp_registry").McpRegistry(audit=writer)
    try:
        registry.start(specs, enabled=frozenset({"s1"}))
        assert _wait(lambda: _state(registry, "s1") == "failed", timeout=15.0)
        assert "restart" in writer.events, writer.events
        assert registry.audit_errors, "the refused restart must be reported, not swallowed"
        assert registry.audit_errors[0].startswith("AuditWriteFailed")
        assert registry.loaded.get("s1") == {"started": False, "reason": "audit_failed"}
        assert registry.list_tools() == []
        spawns = len(_spawns(ledger))
        time.sleep(0.5)  # a refused restart must not respawn behind our back
        assert len(_spawns(ledger)) == spawns == 1, (spawns, registry.audit_errors)
    finally:
        registry.stop()


def test_missing_launcher_is_named_not_spawned(tmp_path, monkeypatch):
    """A launcher absent from PATH is reported by name, with one install hint.

    ``uvx`` is the real case: two builtin manifests run through it and a machine
    without ``uv`` used to see only ``spawn_failed/FileNotFoundError``.
    """
    payload = _server("s1", tools=("ping",))
    payload["command"] = ["ai-qa-no-such-launcher", "--cli-mcp"]
    outcome, ledger = _load(tmp_path, [payload], monkeypatch)
    specs = _specs(outcome)
    assert specs, outcome
    registry, _ = _registry()
    try:
        registry.start(specs, enabled=frozenset({"s1"}))
        record = registry.server("s1")
        assert record is not None
        assert record.state == "failed"
        assert record.detail["reason"] == "command_missing"
        assert record.detail["error"] == "ai-qa-no-such-launcher"
        assert "ai-qa-no-such-launcher" in record.detail["hint"]
        loaded = registry.loaded["s1"]
        assert loaded["reason"] == "command_missing"
        assert "ai-qa-no-such-launcher" in loaded["message"]
        assert _spawns(ledger) == [], "a missing launcher is never spawned"
    finally:
        registry.stop()


def test_every_opted_in_server_starts_when_the_bound_is_gone(tmp_path, monkeypatch):
    """ADR-012 amended 2026-12-14: no queue — the third opted-in server runs too.

    The two-server bound used to leave ``s3`` idle with ``over_capacity``; a
    declared default that cannot run is worse than the load, so every opted-in
    spec is spawned and probed on its own thread. What still bounds a crash loop
    is the manifest's restart cap, not a concurrency constant.
    """
    payloads = [_server(ident, tools=("ping",)) for ident in ("s1", "s2", "s3")]
    outcome, _ledger = _load(tmp_path, payloads, monkeypatch)
    registry, module = _registry()
    assert not hasattr(module, "MAX_CONCURRENT_SERVERS"), "the bound must not survive"
    try:
        registry.start(_specs(outcome), enabled=frozenset({"s1", "s2", "s3"}))
        assert [row for row in registry.rejected if row["decision"] == "over_capacity"] == []
        assert [ident for ident, row in registry.loaded.items() if row["started"]] == [
            "s1",
            "s2",
            "s3",
        ], registry.loaded
        assert _wait(
            lambda: all(
                registry.server(i).state == module.HEALTHY for i in ("s1", "s2", "s3")
            )
        ), [registry.server(i).state for i in ("s1", "s2", "s3")]
        assert registry.list_tools() == ["s1:ping", "s2:ping", "s3:ping"], registry.list_tools()
    finally:
        registry.stop()


def test_a_mute_child_names_its_failure(tmp_path, monkeypatch):
    """A child that exits without answering is reported, not left blank.

    Before this, a packaged server that spawned and died showed ``unhealthy``
    with ``reason``, ``last_error`` and ``message`` all null — indistinguishable
    from a server that never started.
    """
    payload = _server("s1", tools=("ping",))
    payload["command"] = [sys.executable, "-c", "raise SystemExit(0)"]
    outcome, _ledger = _load(tmp_path, [payload], monkeypatch)
    specs = _specs(outcome)
    assert specs, outcome
    registry, _ = _registry()
    try:
        registry.start(specs, enabled=frozenset({"s1"}))
        record = registry.server("s1")
        assert record is not None
        assert _wait(
            lambda: record.state in ("unhealthy", "failed") and bool((record.detail or {}).get("error")),
            timeout=15.0,
        ), (record.state, record.detail)
        assert set(record.detail) <= {"error", "reason", "hint"}, record.detail
        assert record.detail["error"], record.detail
    finally:
        registry.stop()


def test_unresolvable_secret_is_explained_not_dumped(tmp_path, monkeypatch):
    """A ref the store cannot resolve maps to one sentence; the ref never leaks."""
    payload = _server(
        "s1", tools=("ping",), extra_env={"STUB_EXTRA": "env://QA_SURELY_UNSET_42"}
    )
    monkeypatch.delenv("QA_SURELY_UNSET_42", raising=False)
    outcome, ledger = _load(tmp_path, [payload], monkeypatch)
    specs = _specs(outcome)
    assert specs, outcome
    registry, _ = _registry()
    try:
        registry.start(specs, enabled=frozenset({"s1"}))
        record = registry.server("s1")
        assert record is not None and record.state == "failed"
        assert record.detail["reason"] == "spawn_failed"
        assert record.detail["error"] == "UnresolvableSecretRefError"
        assert "tham chiếu khóa" in record.detail["hint"]
        assert "QA_SURELY_UNSET_42" not in json.dumps(record.detail)
        assert _spawns(ledger) == []
    finally:
        registry.stop()
