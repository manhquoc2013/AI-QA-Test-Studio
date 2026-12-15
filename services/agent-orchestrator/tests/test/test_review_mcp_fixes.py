"""Regression tests for the MCP backend review findings (TRI-1797320296012-cabc).

One test per finding: H-01 (Python legacy ``input_schema`` alias), H-08
(threadpool call), H-11 (default consent re-enables disabled builtins), M-07
(restart-cap retry catches only ``StaleRevision``), M-08 (zip member validation),
M-11 (malformed stored record refusal), M-12 (PUT manifest mismatch refusal),
M-13 (budget refund on upstream failure) and the empty-name refusal.
"""
from __future__ import annotations

import json
import stat
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api import mcp_policy_router as policy_router
from app.api.server import create_app
from app.extensions import hooks
from app.mcp import gateway
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.mcp.defaults import grant_default_consent
from app.mcp.provision import ProvisionError, _unzip
from app.mcp.runtime import McpConnectionsRuntime
from app.mcp.tool_calling import tool_definitions
from app.settings.store import StaleRevision
from app.storage import open_connection

ROUTE = "/mcp/connections"
STUB = Path(__file__).resolve().parent / "fixtures" / "extensions" / "stub_mcp_server.py"

GOOD_MANIFEST: dict[str, Any] = {
    "schema_version": 1,
    "id": "MCP-X",
    "kind": "mcp",
    "name": "MCP-X",
    "version": "1.0.0",
    "transport": "stdio",
    "command": sys.executable,
    "args": [str(STUB)],
    "env": {"STUB_NAME": "env://QA_STUB_NAME", "STUB_SPAWN_LEDGER": "env://QA_STUB_SPAWN_LEDGER"},
    "health": {"timeout_ms": 2000, "interval_ms": 1000, "tool": "initialize"},
    "restart": {"max_restarts": 3, "backoff_ms": 500},
    "permissions": {},
}


@pytest.fixture(autouse=True)
def _isolated_extensions() -> Any:
    hooks.deactivate()
    yield
    hooks.deactivate()


class _Store:
    def __init__(self, records: list[dict[str, Any]] | None = None) -> None:
        self.records = [dict(item) for item in (records or [])]
        self.revision = 2

    def resolve(self, *, key: str, scope: str, scope_id: str) -> Any:
        if key == "mcp.auto_enable_declared":
            return SimpleNamespace(is_set=False, value=None)
        return SimpleNamespace(is_set=True, value=[dict(r) for r in self.records], revision=self.revision)

    def put(self, *, key: str, scope: str, scope_id: str, value: Any, if_revision: int) -> Any:
        self.records = [dict(item) for item in value]
        self.revision += 1
        return SimpleNamespace(revision=self.revision)


class _ScriptedStore(_Store):
    def __init__(self, effects: list[Any]) -> None:
        super().__init__(
            [{"id": "MCP-X", "name": "MCP-X", "enabled": True, "manifest_sha256": "d"}]
        )
        self.effects = list(effects)
        self.puts = 0

    def put(self, *, key: str, scope: str, scope_id: str, value: Any, if_revision: int) -> Any:
        self.puts += 1
        effect = self.effects.pop(0)
        if isinstance(effect, Exception):
            raise effect
        return super().put(
            key=key, scope=scope, scope_id=scope_id, value=value, if_revision=if_revision
        )


# -- H-11: default consent re-enables default builtins -----------------------


def test_h11_default_consent_reenables_disabled_default_with_refreshed_digest() -> None:
    store = _Store(
        [
            {"id": "MCP-CONTEXT7", "name": "Context7", "enabled": True, "manifest_sha256": "old"},
            {"id": "MCP-CUSTOM", "name": "Custom", "enabled": False, "manifest_sha256": "custom"},
        ]
    )
    runtime = McpConnectionsRuntime(store=store, extensions=lambda: None)
    runtime._on_restart_cap("MCP-CONTEXT7")
    by_id = {row["id"]: row for row in store.records}
    assert by_id["MCP-CONTEXT7"]["enabled"] is False, "restart cap must durably disable"

    granted = grant_default_consent(
        store, {"MCP-CONTEXT7": SimpleNamespace(digest="fresh-digest")}
    )

    by_id = {row["id"]: row for row in store.records}
    assert granted == ["MCP-CONTEXT7"], granted
    assert by_id["MCP-CONTEXT7"]["enabled"] is True
    assert by_id["MCP-CONTEXT7"]["manifest_sha256"] == "fresh-digest"
    assert by_id["MCP-CONTEXT7"]["name"] == "Context7"
    assert by_id["MCP-CUSTOM"]["enabled"] is False, "non-default disabled row stays disabled"


# -- M-07: restart-cap disable retries only StaleRevision --------------------


def test_m07_restart_cap_retries_stale_revision_and_clears_last_error() -> None:
    store = _ScriptedStore([StaleRevision(1), None])
    runtime = McpConnectionsRuntime(store=store, extensions=lambda: None)
    runtime.last_error["MCP-X"] = "OldError"

    runtime._on_restart_cap("MCP-X")

    assert store.puts == 2, store.puts
    assert store.records[0]["enabled"] is False
    assert "MCP-X" not in runtime.last_error, runtime.last_error


def test_m07_restart_cap_does_not_retry_non_stale_error() -> None:
    store = _ScriptedStore([RuntimeError("disk full"), None])
    runtime = McpConnectionsRuntime(store=store, extensions=lambda: None)

    runtime._on_restart_cap("MCP-X")

    assert store.puts == 1, store.puts
    assert runtime.last_error["MCP-X"] == "RuntimeError"


# -- M-08: zip extraction validates every member ------------------------------


@pytest.mark.parametrize("name", ["../evil.txt", "/abs.txt", "..\\evil.txt", "C:evil.txt"])
def test_m08_zip_rejects_member_escaping_destination(tmp_path: Path, name: str) -> None:
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(name, "x")
    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ProvisionError):
        _unzip(archive, destination)

    assert list(destination.iterdir()) == []
    assert not (tmp_path / "evil.txt").exists()


def test_m08_zip_rejects_symlink_member(tmp_path: Path) -> None:
    archive = tmp_path / "link.zip"
    info = zipfile.ZipInfo("link")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(info, "target")
    destination = tmp_path / "dest"
    destination.mkdir()

    with pytest.raises(ProvisionError):
        _unzip(archive, destination)
    assert list(destination.iterdir()) == []


def test_m08_valid_zip_still_extracts(tmp_path: Path) -> None:
    archive = tmp_path / "ok.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("top/hello.txt", "hi")
    destination = tmp_path / "dest"
    destination.mkdir()

    _unzip(archive, destination, flatten="top")

    assert (destination / "hello.txt").read_text(encoding="utf-8") == "hi"


# -- H-01: Python accepts canonical inputSchema and legacy input_schema ------


class _ListClient:
    def __init__(self, tools: list[dict[str, Any]]) -> None:
        self.tools = tools

    def request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert method == "tools/list"
        return {"tools": self.tools}


class _Registry:
    def __init__(self, client: _ListClient) -> None:
        self._client = client

    def live_client(self, connection: str) -> Any:
        return self._client


def test_h01_tool_definitions_accepts_canonical_and_legacy_schema() -> None:
    canonical = {"type": "object", "properties": {"q": {"type": "string"}}}
    legacy = {"type": "object", "properties": {"x": {"type": "integer"}}}
    tools = [
        {"name": "with_legacy", "input_schema": legacy},
        {"name": "with_canonical", "inputSchema": canonical},
        {"name": "both", "inputSchema": canonical, "input_schema": legacy},
    ]
    rules = [{"id": "allow-x", "then": "allow", "tools": ["MCP-X:*"]}]

    definitions = tool_definitions(_Registry(_ListClient(tools)), ["MCP-X"], rules=rules)
    params = {
        item["function"]["name"].split("__", 1)[1]: item["function"]["parameters"]
        for item in definitions
    }

    assert params["with_legacy"] == legacy
    assert params["with_canonical"] == canonical
    assert params["both"] == canonical, "canonical inputSchema wins"


# -- HTTP routes: M-11, M-12, empty name, H-08, M-13 --------------------------


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: Any) -> Any:
    root = tmp_path / "ext"
    directory = root / "project" / "mcp"
    directory.mkdir(parents=True)
    (directory / "MCP-X.json").write_text(json.dumps(GOOD_MANIFEST), encoding="utf-8")
    monkeypatch.setenv("QA_EXTENSIONS_ROOT", str(root))
    monkeypatch.setenv("QA_STUB_NAME", "mcp-x")
    monkeypatch.setenv("QA_STUB_SPAWN_LEDGER", str(tmp_path / "spawns.txt"))
    connection = open_connection(tmp_path / "review-mcp-fixes.db")
    app = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as test_client:
        yield test_client


def _revision(client: TestClient) -> int:
    return int(client.get(ROUTE).json()["revision"])


def _put(client: TestClient, body: dict[str, Any]) -> Any:
    return client.put(f"{ROUTE}/MCP-X", json=body)


def _allow_policy(client: TestClient, *, max_calls: int | None = None) -> None:
    rule: dict[str, Any] = {"id": "allow-x", "then": "allow", "tools": ["MCP-X:*"]}
    if max_calls is not None:
        rule["max_calls"] = max_calls
    response = client.put("/mcp/policy", json={"rules": [rule], "if_revision": 0})
    assert response.status_code == 200, response.text


def test_m11_malformed_stored_record_is_refused_not_500(client: TestClient) -> None:
    settings = client.app.state.settings
    revision = settings.resolve(key="mcp.connections", scope="global", scope_id="").revision
    settings.put(
        key="mcp.connections",
        scope="global",
        scope_id="",
        value=[{"id": "MCP-X", "name": "", "enabled": True, "manifest_sha256": "x"}],
        if_revision=revision,
    )

    got = client.get(f"{ROUTE}/MCP-X")
    assert got.status_code == 422, got.text
    assert got.json()["code"] == "invalid_type"
    assert got.json()["connection_id"] == "MCP-X"

    put = _put(client, {"enabled": True, "if_revision": _revision(client)})
    assert put.status_code == 422, put.text
    assert put.json()["code"] == "invalid_type"


def test_m12_put_manifest_mismatch_is_refused(client: TestClient) -> None:
    mismatch = dict(GOOD_MANIFEST, command="C:/Windows/System32/cmd.exe")
    refused = _put(
        client, {"enabled": False, "if_revision": _revision(client), "manifest": mismatch}
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["code"] == "manifest_mismatch"
    assert refused.json()["field"] == "manifest"

    accepted = _put(
        client,
        {"enabled": False, "if_revision": _revision(client), "manifest": dict(GOOD_MANIFEST)},
    )
    assert accepted.status_code == 200, accepted.text


def test_put_empty_name_is_refused(client: TestClient) -> None:
    first = _put(client, {"enabled": False, "if_revision": _revision(client), "name": "Kept"})
    assert first.status_code == 200, first.text

    refused = _put(client, {"name": "", "if_revision": _revision(client)})
    assert refused.status_code == 422, refused.text
    assert refused.json()["code"] == "invalid_type"
    assert refused.json()["field"] == "name"


def test_h08_call_tool_runs_gateway_call_in_threadpool(
    client: TestClient, monkeypatch: Any
) -> None:
    _allow_policy(client)
    client.app.state.mcp_connections.clients = lambda: {"MCP-X": object()}
    seen: list[tuple[Any, tuple[Any, ...]]] = []

    async def fake_pool(func: Any, *args: Any) -> dict[str, Any]:
        seen.append((func, args))
        return {"content": []}

    monkeypatch.setattr(policy_router, "run_in_threadpool", fake_pool)

    response = client.post(
        "/mcp/tools/call",
        json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
    )

    assert response.status_code == 200, response.text
    assert len(seen) == 1
    assert seen[0][0] is gateway.call


def test_m13_upstream_failure_refunds_budget(client: TestClient, monkeypatch: Any) -> None:
    _allow_policy(client, max_calls=1)
    client.app.state.mcp_connections.clients = lambda: {"MCP-X": object()}

    def boom(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise gateway.UpstreamFailed()

    monkeypatch.setattr(gateway, "call", boom)
    for _ in range(2):
        response = client.post(
            "/mcp/tools/call",
            json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
        )
        assert response.status_code == 502, response.text

    monkeypatch.setattr(gateway, "call", lambda *a, **k: {"content": []})
    ok = client.post(
        "/mcp/tools/call",
        json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
    )
    assert ok.status_code == 200, ok.text
    capped = client.post(
        "/mcp/tools/call",
        json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
    )
    assert capped.status_code == 403, capped.text
    assert capped.json()["reason"] == "max_calls"


def test_f1_missing_live_client_refunds_budget(
    client: TestClient, monkeypatch: Any
) -> None:
    _allow_policy(client, max_calls=1)
    client.app.state.mcp_connections.clients = lambda: {}
    for _ in range(2):
        missing = client.post(
            "/mcp/tools/call",
            json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
        )
        assert missing.status_code == 404, missing.text
        assert missing.json()["detail"]["code"] == "unknown_tool"

    client.app.state.mcp_connections.clients = lambda: {"MCP-X": object()}
    monkeypatch.setattr(gateway, "call", lambda *a, **k: {"content": []})
    ok = client.post(
        "/mcp/tools/call",
        json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
    )
    assert ok.status_code == 200, ok.text
    capped = client.post(
        "/mcp/tools/call",
        json={"connection": "MCP-X", "tool": "lint", "arguments": {}},
    )
    assert capped.status_code == 403, capped.text
    assert capped.json()["reason"] == "max_calls"
