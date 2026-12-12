"""M-018 / F-064 acceptance oracle — connection management (design v2).

Carries the mandatory matrix of ``_features/F-064-mcp-connection-management/
feature-brief.md:84`` and the negative oracles at :85 (a)-(e):

* ``test_manifest_invalid_422_field`` — manifest 422 ``code``+``field`` matrix:
  literal ``env``, empty ``env`` value, ``max_restarts`` -1/0/3/4, ``backoff_ms``
  499/500/30000/30001, unknown field, wrong ``kind``; ``.yaml`` at the parser.
* ``test_refusal_writes_nothing`` — (a) a 422 leaves 0 rows and the revision
  unchanged (no partial write).
* ``test_env_literal_zero_leak`` — (b) the literal never reaches the response,
  the settings row or the audit table (scan by hand: ``scan_db`` is not shipped).
* ``test_enable_file_never_spawns`` — (c) a repo enable-file spawns nothing.
* ``test_restarts_match_audit_rows`` — (d) ``restarts`` equals the ``restart``
  rows in ``plugin_audit``.
* ``test_record_rejects_argv_fields`` — sec F-5 closure: ``command``/``args``/
  ``env`` in a record body is 422 ``unknown_field`` with 0 rows.
* ``test_schema_lists_mcp_keys`` / ``test_routes_401_before_any_statement`` —
  F-064-AC-1.

Seams (design ``00-design-plan.md`` §Seams and contracts): keys in
``app/mcp/connection_keys.MCP_SETTING_KEYS``; routes under ``/mcp``; extensions
root via ``QA_EXTENSIONS_ROOT`` with ``<root>/project/mcp/<id>.json``.

Review fixes (engineering-backend-developer-wave-1, ``VERIFICATION_SUITE_RED_OWNED_BY_QA``):

* (b) ``test_over_capacity_third_connection_is_refused`` asserted set equality
  (``known == {A,B,C}``); the loader merges the builtin level
  (``MCP-LOCAL-FIXTURE``) into the report by design, so it now asserts
  ``{A,B,C} <= known`` and the cap invariant is the *concurrent* running set,
  not the cumulative ledger length. The remaining red in this case is the
  product's missing ``over_capacity`` surface, not the assertion.
* the companion finding on ``test_mcp_lifecycle.py`` (``_allow_all`` already
  wraps its kwargs, so ``when={...}`` nested twice) is fixed there by calling
  ``_allow_all(client, role=["not_a_role"])``.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient

from app.api.server import create_app
from app.extensions import hooks
from app.extensions.mcp import McpRegistry
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.storage import open_connection

ROUTE = "/mcp/connections"
STUB = Path(__file__).resolve().parent / "fixtures" / "extensions" / "stub_mcp_server.py"

LEAK = "sk-" + "live-" + "fedcba9876543210fedcba9876543210"

GOOD_MANIFEST: dict[str, Any] = {
    "schema_version": 1,
    "id": "MCP-X",
    "kind": "mcp",
    "name": "MCP-X",
    "version": "1.0.0",
    "transport": "stdio",
    "command": sys.executable,
    "args": [str(STUB)],
    # Child KEYS stay ``STUB_*``; the ``env://`` refs must sit in the namespace
    # ``resolve_secret`` opens (``QA_/TEST_/E2E_``) since the security fix.
    "env": {"STUB_NAME": "env://QA_STUB_NAME", "STUB_SPAWN_LEDGER": "env://QA_STUB_SPAWN_LEDGER"},
    "health": {"timeout_ms": 2000, "interval_ms": 1000, "tool": "initialize"},
    "restart": {"max_restarts": 3, "backoff_ms": 500},
    "permissions": {},
}


# -- harness -----------------------------------------------------------------


@pytest.fixture(autouse=True)
def _isolated_extensions() -> Any:
    """``hooks`` memoises one load per process (ACT-1); every case needs its own tree."""
    hooks.deactivate()
    yield
    hooks.deactivate()


def _manifest(root: Path, connection_id: str = "MCP-X", **overrides: Any) -> Path:
    directory = root / "project" / "mcp"
    directory.mkdir(parents=True, exist_ok=True)
    payload = dict(GOOD_MANIFEST, id=connection_id, name=connection_id)
    payload.update(overrides)
    path = directory / f"{connection_id}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _env(monkeypatch: Any, root: Path, ledger: Path) -> None:
    monkeypatch.setenv("QA_EXTENSIONS_ROOT", str(root))
    monkeypatch.setenv("QA_STUB_NAME", "mcp-x")
    monkeypatch.setenv("QA_STUB_SPAWN_LEDGER", str(ledger))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: Any):
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    connection = open_connection(tmp_path / "mcp-conn.db")
    app = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as test_client:
        test_client.ledger = ledger  # type: ignore[attr-defined]
        yield test_client


def _items(client: TestClient) -> list[dict[str, Any]]:
    response = client.get(ROUTE)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _item(client: TestClient, connection_id: str = "MCP-X") -> dict[str, Any]:
    for item in _items(client):
        if item["id"] == connection_id:
            return item
    pytest.fail(f"{connection_id} missing from {ROUTE}", pytrace=False)


def _revision(client: TestClient) -> int:
    return int(client.get(ROUTE).json()["revision"])


def _put(client: TestClient, body: dict[str, Any], connection_id: str = "MCP-X"):
    return client.put(f"{ROUTE}/{connection_id}", json=body)


def _enable(client: TestClient, connection_id: str = "MCP-X"):
    return _put(client, {"enabled": True, "if_revision": _revision(client)}, connection_id)


def _wait(predicate: Callable[[], bool], timeout: float = 12.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return True
        except AssertionError:
            pass
        time.sleep(0.2)
    return False


def _spawns(ledger: Path) -> list[str]:
    if not ledger.exists():
        return []
    return [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]


def _db_findings(connection: Any, needle: str) -> list[str]:
    """Every text cell of the settings/audit tables that carries ``needle``."""
    hits: list[str] = []
    tables = [
        row[0]
        for row in connection.execute(
            "select name from sqlite_master where type='table'"
        ).fetchall()
    ]
    for table in tables:
        if table.startswith("sqlite_"):
            continue
        columns = [row[1] for row in connection.execute(f'pragma table_info("{table}")')]
        for column in columns:
            rows = connection.execute(
                f'select "{column}" from "{table}" where cast("{column}" as text) like ?',
                (f"%{needle}%",),
            ).fetchall()
            for _ in rows:
                hits.append(f"{table}.{column}")
    return hits


# -- F-064-AC-1: keys and the gate -------------------------------------------


def test_schema_lists_mcp_keys(client: TestClient) -> None:
    schema = client.get("/settings/schema").json()
    items = {item["key"]: item for item in schema["items"]}
    connections = items["mcp.connections"]
    policy = items["mcp.policy"]
    assert connections["type"] == "list" and policy["type"] == "object"
    assert connections["secret"] is False and policy["secret"] is False
    for entry in (connections, policy):
        scopes = entry.get("scopes") or entry.get("scope") or entry.get("allowed_scopes")
        assert set(scopes) == {"global", "workspace", "project"}, entry


def test_routes_401_before_any_statement(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    _manifest(root)
    _env(monkeypatch, root, ledger)
    connection = open_connection(tmp_path / "mcp-auth.db")
    app = create_app(connection=connection, token="s3cret", settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as guarded:
        assert guarded.get(ROUTE).status_code == 401
        assert guarded.put("/mcp/policy", json={"value": {"version": 1, "rules": []}}).status_code == 401
        assert guarded.get("/mcp/tools").status_code == 401


# -- F-064-AC-2: the manifest matrix (brief :84) -----------------------------


def _bad(manifest: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in manifest.items() if key in ("env", "restart", "kind")}


@pytest.mark.parametrize(
    ("label", "overrides", "code"),
    [
        ("env literal", {"env": {"A": "plain-value"}}, "env_literal"),
        ("env empty value", {"env": {"A": ""}}, "env_literal"),
        ("max_restarts -1", {"restart": {"max_restarts": -1, "backoff_ms": 500}}, "restart_out_of_range"),
        ("max_restarts 4", {"restart": {"max_restarts": 4, "backoff_ms": 500}}, "restart_out_of_range"),
        ("backoff_ms 499", {"restart": {"max_restarts": 3, "backoff_ms": 499}}, "restart_out_of_range"),
        ("backoff_ms 30001", {"restart": {"max_restarts": 3, "backoff_ms": 30001}}, "restart_out_of_range"),
        ("unknown field", {"permissions": {}, "bogus": 1}, "schema_invalid"),
    ],
)
def test_manifest_invalid_422_field(
    client: TestClient, label: str, overrides: dict[str, Any], code: str
) -> None:
    manifest = dict(GOOD_MANIFEST, **overrides)
    response = _put(client, {"enabled": True, "if_revision": _revision(client), "manifest": manifest})
    assert response.status_code == 422, (label, response.status_code, response.text)
    body = response.json()
    assert body["code"] == code, (label, body)
    assert body.get("field"), (label, body)


def test_manifest_wrong_kind_is_refused(client: TestClient) -> None:
    manifest = dict(GOOD_MANIFEST, kind="rule")
    response = _put(client, {"enabled": True, "if_revision": _revision(client), "manifest": manifest})
    assert response.status_code == 422, response.text
    # The brief names "kind sai" without pinning the code; both closed-set codes
    # are acceptable readings of a wrong discriminator.
    assert response.json()["code"] in {"kind_mismatch", "schema_invalid"}, response.text


def test_yaml_manifest_is_unsupported() -> None:
    from app.extensions.manifest import ManifestInvalid, parse_manifest

    with pytest.raises(ManifestInvalid) as caught:
        parse_manifest(b"id: MCP-X\nkind: mcp\n", suffix=".yaml")
    assert caught.value.reason_code == "unsupported_format", caught.value.reason_code


@pytest.mark.parametrize(
    "restart",
    [
        {"max_restarts": 0, "backoff_ms": 500},
        {"max_restarts": 3, "backoff_ms": 500},
        {"max_restarts": 3, "backoff_ms": 30000},
    ],
)
def test_manifest_boundary_values_are_accepted(client: TestClient, restart: dict[str, int]) -> None:
    manifest = dict(GOOD_MANIFEST, restart=restart)
    response = _put(client, {"enabled": True, "if_revision": _revision(client), "manifest": manifest})
    assert response.status_code == 200, (restart, response.status_code, response.text)


# -- F-064-AC-2/AC-3 negatives (brief :85 a,b,d) ----------------------------


def test_refusal_writes_nothing(client: TestClient) -> None:
    before_revision = _revision(client)
    before_enabled = _item(client)["enabled"]
    bad = dict(GOOD_MANIFEST, env={"A": LEAK})
    response = _put(client, {"enabled": True, "if_revision": before_revision, "manifest": bad})
    assert response.status_code == 422, response.text
    assert _revision(client) == before_revision, "a refusal must not bump the revision"
    assert _item(client)["enabled"] is before_enabled, "a refusal must not flip enabled"


def test_env_literal_zero_leak(client: TestClient) -> None:
    bad = dict(GOOD_MANIFEST, env={"A": LEAK})
    response = _put(client, {"enabled": True, "if_revision": _revision(client), "manifest": bad})
    assert response.status_code == 422, response.text
    assert LEAK not in response.text, "422 body must not quote the input bytes"
    connection = getattr(client.app, "state").connection
    assert _db_findings(connection, LEAK) == [], "the literal reached a stored row"


def test_record_rejects_argv_fields(client: TestClient) -> None:
    revision = _revision(client)
    for field, value in (("command", "calc.exe"), ("args", ["-c", "x"]), ("env", {"A": "env://A"})):
        response = _put(client, {"enabled": True, "if_revision": revision, field: value})
        assert response.status_code == 422, (field, response.text)
        body = response.json()
        assert body["code"] == "unknown_field" and body["field"] == field, (field, body)
    assert _revision(client) == revision
    assert _item(client)["enabled"] is False


# -- F-064-AC-4 / AC-5 / AC-6 ------------------------------------------------


def test_enable_file_never_spawns(client: TestClient, tmp_path: Path) -> None:
    enable_file = tmp_path / "ext" / ".qa" / "extensions"
    enable_file.mkdir(parents=True, exist_ok=True)
    (enable_file / "enabled-mcp.json").write_text(json.dumps(["MCP-X"]), encoding="utf-8")
    ledger = client.ledger  # type: ignore[attr-defined]
    app = create_app(
        connection=getattr(client.app, "state").connection, settings_keys=MCP_SETTING_KEYS
    )
    with TestClient(app):
        time.sleep(0.5)
    assert _spawns(ledger) == [], "a repo-supplied enable file is not operator consent"


def test_opt_in_then_restart_spawns(client: TestClient) -> None:
    policy = client.put(
        "/mcp/policy",
        json={"rules": [{"id": "allow-x", "then": "allow", "tools": ["MCP-X:*"]}], "if_revision": 0},
    )
    assert policy.status_code == 200, policy.text
    response = _enable(client)
    assert response.status_code == 200, response.text
    assert response.json()["applied"] is True, response.text
    ledger = client.ledger  # type: ignore[attr-defined]
    assert _wait(lambda: len(_spawns(ledger)) == 1), _spawns(ledger)
    item = _item(client)
    assert item["enabled"] is True
    assert item["manifest_sha256"], "the route must pin the loader's digest"


def test_stale_revision_is_409(client: TestClient) -> None:
    assert _enable(client).status_code == 200
    stale = _put(client, {"enabled": False, "if_revision": 0})
    assert stale.status_code == 409, stale.text
    assert stale.json()["detail"]["code"] == "stale_revision", stale.text


def test_restarts_match_audit_rows(client: TestClient, tmp_path: Path, monkeypatch: Any) -> None:
    # The crash spec must be *declared*: a PUT body ``manifest`` is validated,
    # compared and discarded (security M18-1), so the spawn input is the load
    # report only. Reboot on a crash manifest instead of shipping argv in a PUT.
    _manifest(
        tmp_path / "ext",
        env={
            "STUB_NAME": "env://QA_STUB_NAME",
            "STUB_SPAWN_LEDGER": "env://QA_STUB_SPAWN_LEDGER",
            "STUB_FAIL_AFTER_INIT": "env://QA_STUB_FAIL_AFTER_INIT",
        },
    )
    monkeypatch.setenv("QA_STUB_FAIL_AFTER_INIT", "1")
    hooks.deactivate()  # the reboot must re-read the crash manifest
    connection = getattr(client.app, "state").connection
    app = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as fresh:
        assert _put(fresh, {"enabled": True, "if_revision": 0}).status_code == 200
        assert _wait(lambda: _item(fresh)["state"] == "failed", timeout=25.0), _item(fresh)
        restarts = _item(fresh)["restarts"]
    rows = connection.execute(
        "select count(*) from plugin_audit where event = 'restart'"
    ).fetchone()[0]
    assert restarts == rows, (restarts, rows)


def test_over_capacity_third_connection_is_refused(tmp_path: Path, monkeypatch: Any) -> None:
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    for ident in ("MCP-A", "MCP-B", "MCP-C"):
        _manifest(root, ident)
    _env(monkeypatch, root, ledger)
    connection = open_connection(tmp_path / "mcp-cap.db")
    app = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as client:
        listed = client.get(ROUTE).json()
        known = {item["id"] for item in listed.get("items") or []}
        # The loader merges the builtin level (MCP-LOCAL-FIXTURE) into the report,
        # so the three project manifests must be a subset, not the whole set.
        assert {"MCP-A", "MCP-B", "MCP-C"} <= known, (known, listed)
        for ident in ("MCP-A", "MCP-B", "MCP-C"):
            assert _enable(client, ident).status_code == 200
        # The cap is on *concurrent* children (ADR-012: at most two servers),
        # not on cumulative spawns, so the invariant is the running set.
        assert _wait(
            lambda: sum(1 for item in _items(client) if item.get("state") == "running") >= 2
        ), _items(client)
        time.sleep(1.0)
        running = [item["id"] for item in _items(client) if item.get("state") == "running"]
        assert len(running) == 2, f"cap is 2 concurrent custom children, saw {running}"
        assert len(_spawns(ledger)) >= 2, _spawns(ledger)
        # The brief (feature-brief.md:84) names `over_capacity` for 3 enabled ids;
        # the surface may be a rejected decision or the record's own reason, so
        # the oracle accepts either and prints whichever body it saw.
        third = client.get(ROUTE).json()
        assert "over_capacity" in json.dumps(third), third


def test_over_capacity_refusal_names_the_third_id(tmp_path: Path, monkeypatch: Any) -> None:
    """F-064-AC-5: the third enabled id is refused *by id*, not by a body substring.

    ``GET /mcp/connections`` returns ``rejected`` as one row per id (router list
    contract, ``mcp_connections_router.py:157``), and the registry appends
    ``{"id": ..., "decision": "over_capacity"}`` for the overflow spec
    (``registry.py:174-176``). The oracle pins that row, so a decision reported
    against the wrong id fails here, and the third connection stays ``declared``:
    no process exists for it.
    """
    root, ledger = tmp_path / "ext", tmp_path / "spawns.txt"
    for ident in ("MCP-A", "MCP-B", "MCP-C"):
        _manifest(root, ident)
    _env(monkeypatch, root, ledger)
    connection = open_connection(tmp_path / "mcp-cap-id.db")
    app = create_app(connection=connection, settings_keys=MCP_SETTING_KEYS)
    with TestClient(app) as client:
        for ident in ("MCP-A", "MCP-B", "MCP-C"):
            assert _enable(client, ident).status_code == 200
        assert _wait(
            lambda: sum(1 for item in _items(client) if item.get("state") == "running") == 2
        ), _items(client)
        listed = client.get(ROUTE).json()
        over = [row for row in listed.get("rejected") or [] if row.get("decision") == "over_capacity"]
        assert [row.get("id") for row in over] == ["MCP-C"], listed
        third = _item(client, "MCP-C")
        assert third["state"] == "declared", third
        assert third.get("reason") == "not_started", third
        # The closed reason code cannot explain itself, so the list carries the
        # bound and the action: a person must see *why* the third is idle.
        assert listed.get("capacity") == 2, listed
        assert over and over[0].get("message"), listed
        assert third.get("message"), third
    assert len(_spawns(ledger)) >= 2, _spawns(ledger)


def test_duplicate_id_is_refused_at_the_registry(tmp_path: Path, monkeypatch: Any) -> None:
    """F-064-AC-5: a second spec with the same id is refused, never merged.

    The loader report carries at most one entry per id, so a duplicate can only
    be constructed at the seam the runtime feeds: ``McpRegistry.start`` refuses
    the repeat with ``duplicate_id`` (``registry.py:163-166``) *before* it can
    reach a spawn. One child for the id, one refusal row, and the refusal names
    that id.
    """
    ledger = tmp_path / "spawns.txt"
    monkeypatch.setenv("QA_STUB_NAME", "mcp-dup")
    monkeypatch.setenv("QA_STUB_SPAWN_LEDGER", str(ledger))
    spec = dict(
        GOOD_MANIFEST,
        env={"STUB_NAME": "env://QA_STUB_NAME", "STUB_SPAWN_LEDGER": "env://QA_STUB_SPAWN_LEDGER"},
    )
    registry = McpRegistry()
    with registry:
        registry.start([spec, dict(spec)], enabled={"MCP-X"})
        assert {"id": "MCP-X", "decision": "duplicate_id"} in registry.rejected, registry.rejected
        assert [row["decision"] for row in registry.rejected] == ["duplicate_id"], registry.rejected
        assert len(registry.list_servers()) == 1, registry.list_servers()
    assert len(_spawns(ledger)) == 1, f"a duplicate must not spawn a second child: {_spawns(ledger)}"


def test_ten_probe_cycles_keep_restarts_zero(client: TestClient) -> None:
    """F-064-AC-6: ten health/probe cycles accrue no restart and no audit row.

    The count is the contract: a healthy child is probed at ``interval_ms``
    (1000 ms in ``GOOD_MANIFEST``), so ten cycles span ten probe intervals. If a
    read ever restarted the child — or a probe were audited as a lifecycle event
    — ``restarts`` would leave 0 or a new ``plugin_audit`` row would appear. Both
    are asserted independently, on the row and in the store.
    """
    connection = getattr(client.app, "state").connection
    assert _put(client, {"enabled": True, "if_revision": 0}).status_code == 200
    assert _wait(lambda: _item(client)["state"] == "running", timeout=20.0), _item(client)
    audit_before = connection.execute("select count(*) from plugin_audit").fetchone()[0]
    restarts_before = connection.execute(
        "select count(*) from plugin_audit where event = 'restart'"
    ).fetchone()[0]
    assert restarts_before == 0, restarts_before
    for cycle in range(10):
        listed = client.get(ROUTE)
        assert listed.status_code == 200, listed.text
        assert [item for item in listed.json()["items"] if item["id"] == "MCP-X"], listed.json()
        assert _item(client)["restarts"] == 0, (cycle, _item(client))
        health = client.get("/healthz")
        assert health.status_code == 200, health.text
        rows = [row for row in health.json()["mcp"]["connections"] if row["id"] == "MCP-X"]
        assert rows, health.json()["mcp"]
        assert rows[0]["restarts"] == 0, (cycle, rows[0])
        time.sleep(1.0)
    restarts_after = connection.execute(
        "select count(*) from plugin_audit where event = 'restart'"
    ).fetchone()[0]
    audit_after = connection.execute("select count(*) from plugin_audit").fetchone()[0]
    assert _item(client)["restarts"] == 0, _item(client)
    assert restarts_after == 0, f"ten probe cycles restarted the child {restarts_after} time(s)"
    assert audit_after == audit_before, (audit_before, audit_after, "a probe write an audit row")
