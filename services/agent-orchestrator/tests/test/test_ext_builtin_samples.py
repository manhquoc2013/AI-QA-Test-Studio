"""M-014 / F-048 acceptance oracle: the three builtin sample manifests (C2, D1).

AC-F048-2: a clean install loads the three samples with ``rejected == []``, each
loaded report carries ``manifest_sha256``, overriding a builtin id records the
builtin hash, and the ``mcp`` sample is DECLARED but not started (0 spawn, 0
network syscalls during load).

Security: T-05, T-13, T-15.
"""
from __future__ import annotations

import importlib
import json
import socket

import pytest

from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _db(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    return conn, _ext("audit").PluginAuditWriter(Repository(conn).write_tx)


def _as_dict(entry):
    for method in ("model_dump", "dict"):
        dump = getattr(entry, method, None)
        if callable(dump):
            try:
                return dump()
            except TypeError:
                continue
    return entry if isinstance(entry, dict) else vars(entry)


def _attr(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _items(outcome, name):
    report = getattr(outcome, "report", outcome)
    value = _attr(report, name)
    return value if value is not None else _attr(outcome, name)


def test_clean_install_loads_the_builtin_samples(tmp_path, monkeypatch):
    """AC-F048-2: the samples load, 0 rejected, hashes present, no spawn, no network.

    The count moved from 3 to 13 when the product owner asked for the default
    MCP servers and system skills to ship built in (M-020): the three original
    samples plus the four `mcp/*.json` servers and the six `skills/*.json`
    declarations. What this oracle still guarantees is the part that matters —
    every one of them is *declared*, none is started at load, and no socket opens.
    """
    def _no_network(*args, **kwargs):
        raise AssertionError("loading extensions opened a network socket (T-05)")

    monkeypatch.setattr(socket, "socket", _no_network)
    conn, writer = _db(tmp_path)
    root = tmp_path / "empty-project"
    root.mkdir()
    outcome = _ext("hooks").load(root, audit=writer)

    loaded = [_as_dict(item) for item in _items(outcome, "loaded") or ()]
    rejected = list(_items(outcome, "rejected") or ())
    assert rejected == [], f"builtin samples must load cleanly: {rejected}"
    assert len(loaded) == 13
    kinds = {_attr(item, "kind") for item in loaded}
    assert kinds == {"rule", "skill", "mcp"}
    for item in loaded:
        assert _attr(item, "manifest_sha256"), f"{_attr(item, 'id')} report has no manifest_sha256"

    servers = [item for item in loaded if _attr(item, "kind") == "mcp"]
    assert len(servers) == 5
    for server in servers:
        assert _attr(server, "started") in (False, None)  # declared, never started
    assert conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0] >= 13
    builtin = _items(outcome, "builtin_root")
    assert builtin is None or "builtin" in str(builtin)


def test_builtin_override_records_hash_and_one_row(tmp_path):
    """T-13/T-15: a project manifest may shadow a builtin, recorded once with its hash."""
    conn, writer = _db(tmp_path)
    root = tmp_path / "project"
    builtin_dir = root / "project" / "rules"
    builtin_dir.mkdir(parents=True, exist_ok=True)

    first = _ext("hooks").load(root, audit=writer)
    loaded = [_as_dict(item) for item in _items(first, "loaded") or ()]
    ids = [_attr(item, "id") for item in loaded]
    assert len(ids) == 13
    # Shadow a builtin RULE: the override manifest below declares ``kind: rule``,
    # so the target must be the rule sample for the (kind, id) chain to collide.
    target = next(
        _attr(item, "id") for item in loaded if _attr(item, "kind") == "rule"
    )

    (builtin_dir / "override.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "id": target,
                "kind": "rule",
                "name": "local override",
                "version": "9.9.9",
                "requires": {},
                "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
                "trigger": "after_generate",
                "severity": "warn",
                "pattern": "LOCAL",
                "paths": ["**/*.py"],
            }
        ),
        encoding="utf-8",
    )
    second = _ext("hooks").load(root, audit=writer)
    rows = conn.execute(
        "SELECT plugin_id, event FROM plugin_audit WHERE event = 'override'"
    ).fetchall()
    assert len([row for row in rows if row[0] == target]) == 1
    override = next(item for item in _items(second, "overrides") or () if _attr(item, "plugin_id") == target)
    assert _attr(override, "manifest_sha256")
