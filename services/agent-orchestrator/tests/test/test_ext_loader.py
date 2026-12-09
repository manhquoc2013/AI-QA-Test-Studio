"""M-014 / F-048+F-049+F-050 acceptance oracle: the three-level loader (C2, D1-D3).

Layout pinned here: ``<root>/<builtin|workspace|project>/<rules|skills|mcp>/*.json``
(``project_root`` overrides the project level). Rank order is builtin <
workspace < project and the HIGHER level wins; every shadowed manifest writes
exactly one ``override`` audit row (``append_once``, so two identical loads add
no row and produce an identical digest).

AC: AC-F048-1, AC-F048-4, AC-F048-5, AC-F049-3, AC-F050-5.
Security: T-01 (malformed / symlink / yaml / overlay file), T-09, T-10 (capacity).
"""
from __future__ import annotations

import importlib
import json

import pytest

from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _permissions():
    return {"fs_read": [], "fs_write": [], "hosts": []}


def _rule(marker, severity="warn"):
    return {
        "schema_version": 1,
        "id": "R-01",
        "kind": "rule",
        "name": f"rule {marker}",
        "version": "1.0.0",
        "requires": {},
        "permissions": _permissions(),
        "trigger": "after_generate",
        "severity": severity,
        "pattern": f"MARK_{marker}",
        "paths": ["**/*.py"],
    }


def _skill(marker, budget=1000):
    return {
        "schema_version": 1,
        "id": "S-9",
        "kind": "skill",
        "name": f"skill {marker}",
        "version": "1.0.0",
        "requires": {"mcp": []},
        "permissions": _permissions(),
        "prompt": f"prompt {marker}",
        "token_budget": budget,
    }


def _mcp(marker):
    return {
        "schema_version": 1,
        "id": "MCP-9",
        "kind": "mcp",
        "name": f"mcp {marker}",
        "version": "1.0.0",
        "requires": {},
        "permissions": _permissions(),
        "transport": "stdio",
        "command": ["python", "stub_mcp_server.py"],
        "env": {},
        "health": {"timeout_ms": 2000, "interval_ms": 5000, "tool": "initialize"},
        "restart": {"max_restarts": 3, "backoff_ms": 500},
    }


def _write(root, level, group, payload, name=None):
    directory = root / level / group
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name or f"{payload.get('id', 'x')}.json")
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _db(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    return conn, _ext("audit").PluginAuditWriter(Repository(conn).write_tx)


def _load(root, *, project_root=None, audit=None):
    loader = _ext("loader")
    kwargs = {}
    if project_root is not None:
        kwargs["project_root"] = project_root
    if audit is not None:
        kwargs["audit"] = audit
    return loader.load_extensions(root, **kwargs)


def _report(outcome):
    return getattr(outcome, "report", outcome)


def _attr(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _as_dict(entry):
    for method in ("model_dump", "dict"):
        dump = getattr(entry, method, None)
        if callable(dump):
            try:
                return dump()
            except TypeError:
                continue
    return entry if isinstance(entry, dict) else vars(entry)


def _text(entry):
    return json.dumps(_as_dict(entry), default=str, sort_keys=True)


def _items(outcome, name):
    report = _report(outcome)
    value = _attr(report, name)
    if value is None:
        value = _attr(outcome, name)
    return value


def _resolved(outcome, ident):
    """Every loaded entry that carries ``ident`` (id may be nested one level)."""
    found = []
    for item in _items(outcome, "loaded") or ():
        payload = _as_dict(item)
        inner = payload.get("manifest") or payload.get("spec") or payload.get("plugin") or payload
        if _attr(inner, "id") == ident or (isinstance(inner, dict) and inner.get("id") == ident):
            found.append(inner)
    if not found:
        for holder in ("resolved", "rules", "skills", "servers"):
            value = _attr(_report(outcome), holder) or _attr(outcome, holder)
            for item in value or ():
                inner = _as_dict(item)
                ident_value = inner.get("id") or inner.get("plugin_id")
                if ident_value == ident:
                    found.append(inner)
    return found


def _override_rows(conn):
    return [
        row
        for row in conn.execute(
            "SELECT plugin_id, event, target FROM plugin_audit WHERE event = 'override'"
        ).fetchall()
    ]


def test_override_three_levels_single_row(tmp_path):
    """AC-F048-1: builtin < workspace < project, one winner, audit names the levels."""
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    _write(root, "builtin", "rules", _rule("builtin"))
    _write(root, "workspace", "rules", _rule("workspace"))
    _write(root, "project", "rules", _rule("project", severity="block"))

    outcome = _load(root, audit=writer)
    winners = _resolved(outcome, "R-01")
    assert len(winners) == 1, f"expected exactly one R-01, got {len(winners)}"
    assert "project" in _text(winners[0])
    assert "builtin" not in _text(winners[0])
    rows = _override_rows(conn)
    assert len(rows) >= 1  # one row per shadowed manifest
    assert len(rows) == len(_items(outcome, "overrides") or rows)
    joined = json.dumps(rows, default=str)
    assert "builtin" in joined and "project" in joined


def test_two_loads_byte_identical_no_duplicate_audit(tmp_path):
    """AC-F048-5: a second load has the same digest and appends no audit row."""
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    _write(root, "builtin", "rules", _rule("builtin"))
    _write(root, "project", "rules", _rule("project"))
    _write(root, "project", "skills", _skill("project"))

    first = _load(root, audit=writer)
    rows_after_first = conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0]
    second = _load(root, audit=writer)
    rows_after_second = conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0]

    assert _attr(_report(first), "digest") is not None
    assert _attr(_report(first), "digest") == _attr(_report(second), "digest")
    assert rows_after_first == rows_after_second
    assert _attr(_report(second), "status") == "ready"


def test_invalid_plugin_rejected_valid_ones_loaded_no_raise(tmp_path):
    """AC-F048-4: an invalid manifest is reported, not raised; peers still load."""
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    _write(root, "project", "rules", _rule("good"))
    broken = _rule("bad")
    broken["token_budget"] = "not-an-int"
    _write(root, "project", "rules", broken, name="bad.json")

    outcome = _load(root, audit=writer)
    rejected = _items(outcome, "rejected") or ()
    assert len(rejected) == 1, f"expected the broken manifest to be rejected: {rejected}"
    assert _resolved(outcome, "R-01")
    assert _attr(_report(outcome), "status") == "ready"
    events = {row[1] for row in conn.execute("SELECT plugin_id, event, target FROM plugin_audit")}
    assert "rejected" in events


def test_symlink_manifest_rejected(tmp_path):
    """T-01: a manifest that is a symlink is refused, not followed."""
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    real = _write(root, "project", "rules", _rule("real"))
    link = root / "project" / "rules" / "link.json"
    try:
        link.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("this filesystem cannot create symlinks without elevation")
    outcome = _load(root, audit=writer)
    rejected = _items(outcome, "rejected") or ()
    assert any("symlink" in json.dumps(_as_dict(item), default=str) for item in rejected)


def test_yaml_and_overlay_files_rejected(tmp_path, monkeypatch):
    """T-01: only ``*.json`` is a manifest; yaml/hidden overlays are refused."""
    # Isolate the package builtin samples so the count reflects this tree alone.
    monkeypatch.setattr(_ext("loader"), "PACKAGE_BUILTIN", tmp_path / "no-builtin")
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    directory = root / "project" / "rules"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "r.yaml").write_text("id: R-01\n", encoding="utf-8")
    (directory / "._r.json").write_text(json.dumps(_rule("overlay")), encoding="utf-8")
    (directory / "r.json").write_text(json.dumps(_rule("project")), encoding="utf-8")

    outcome = _load(root, audit=writer)
    loaded = _items(outcome, "loaded") or ()
    assert len(loaded) == 1, "yaml and AppleDouble overlay files must not load"
    rejected = json.dumps([_as_dict(item) for item in _items(outcome, "rejected") or ()], default=str)
    assert "unsupported_format" in rejected


def test_capacity_cap_reports_over_capacity(tmp_path):
    """T-09/T-10: more than the declared cap entries => ``over_capacity``, bounded time."""
    import time

    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    directory = root / "project" / "rules"
    directory.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(_rule("flood"))
    for index in range(250):  # the manifest cap is 200 (C2)
        (directory / f"r{index}.json").write_text(payload, encoding="utf-8")

    started = time.monotonic()
    outcome = _load(root, audit=writer)
    elapsed = time.monotonic() - started
    events = {row[1] for row in conn.execute("SELECT plugin_id, event FROM plugin_audit")}
    text = json.dumps([_as_dict(item) for item in _items(outcome, "rejected") or ()], default=str)
    assert "over_capacity" in text or "over_capacity" in events
    assert elapsed < 3.0
    assert _items(outcome, "loaded") is not None


def test_skill_override_shadowed_once(tmp_path):
    """AC-F049-3: workspace skill shadowed by the project one, exactly one row."""
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    _write(root, "workspace", "skills", _skill("workspace", budget=10))
    _write(root, "project", "skills", _skill("project", budget=20))

    outcome = _load(root, audit=writer)
    winners = _resolved(outcome, "S-9")
    assert len(winners) == 1
    assert "project" in _text(winners[0])
    assert "workspace" not in _text(winners[0])
    rows = [row for row in _override_rows(conn) if row[0] == "S-9"]
    assert len(rows) == 1
    again = _load(root, audit=writer)
    assert _attr(_report(outcome), "digest") == _attr(_report(again), "digest")
    assert len([row for row in _override_rows(conn) if row[0] == "S-9"]) == 1


def test_duplicate_server_id_resolved_once(tmp_path):
    """AC-F050-5 (loader half): one spec per server id after the merge."""
    root = tmp_path / "ext"
    conn, writer = _db(tmp_path)
    _write(root, "workspace", "mcp", _mcp("workspace"))
    _write(root, "project", "mcp", _mcp("project"))
    outcome = _load(root, audit=writer)
    winners = _resolved(outcome, "MCP-9")
    assert len(winners) == 1
    assert "project" in _text(winners[0])
