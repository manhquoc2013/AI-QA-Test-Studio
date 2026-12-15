"""Regression tests for review findings C-01, H-03, H-12, M-16..M-20, M-24.

Each node pins one fail-open/security finding in the extension core so the old
implementation fails it and the fix passes.
"""
from __future__ import annotations

import json
import os
import stat
from types import SimpleNamespace

import pytest

from app.extensions import audit as audit_module
from app.extensions import hooks, loader, manifest, permissions
from app.extensions.mcp import registry as mcp_registry
from app.extensions.rules import RuleBlocked, RuleEngine
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


def _permissions() -> dict:
    return {"fs_read": [], "fs_write": [], "hosts": []}


def _rule_json(rule_id: str, *, severity="warn", pattern="MARK", **extra) -> bytes:
    payload = {
        "schema_version": 1,
        "id": rule_id,
        "kind": "rule",
        "name": f"rule {rule_id}",
        "version": "1.0.0",
        "requires": {},
        "permissions": _permissions(),
        "trigger": "after_generate",
        "severity": severity,
        "pattern": pattern,
        "paths": ["**/*"],
    }
    payload.update(extra)
    return json.dumps(payload).encode("utf-8")


def _skill_json(skill_id: str = "S-9", version: str = "1.0.0") -> bytes:
    return json.dumps(
        {
            "schema_version": 1,
            "id": skill_id,
            "kind": "skill",
            "name": f"skill {skill_id}",
            "version": version,
            "requires": {"mcp": []},
            "permissions": _permissions(),
            "prompt": "use evidence",
            "token_budget": 1000,
        }
    ).encode("utf-8")


def _write_manifest(root, level: str, group: str, name: str, raw: bytes):
    directory = root / level / group
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.json"
    path.write_bytes(raw)
    return path


def _extensions_root(tmp_path, raw: bytes | None = None):
    root = tmp_path / "extensions"
    _write_manifest(
        root,
        "project",
        "rules",
        "r",
        raw or _rule_json("R-WARN", severity="warn", pattern="NEVERMATCH"),
    )
    return root


def _loaded(tmp_path, raw: bytes | None = None):
    return hooks.load(_extensions_root(tmp_path, raw), activate_as=False)


def _db(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    return conn, audit_module.PluginAuditWriter(Repository(conn).write_tx)


class _Generated:
    def __init__(self, root):
        self.artifact_root = root


@pytest.fixture(autouse=True)
def _clean_hooks(monkeypatch, tmp_path):
    monkeypatch.setenv("QA_DB_PATH", str(tmp_path / "process.db"))
    monkeypatch.delenv("QA_EXTENSIONS_ROOT", raising=False)
    hooks.deactivate()
    yield
    hooks.deactivate()


# -- C-01: rule cap must not hide blocks or pass an incomplete scan -----------


def test_c01_block_after_warn_cap_is_not_hidden():
    warn = manifest.parse_manifest(
        _rule_json("A-WARN", severity="warn", pattern="w"), suffix=".json"
    )
    block = manifest.parse_manifest(
        _rule_json("Z-BLOCK", severity="block", pattern="BLOCK"), suffix=".json"
    )
    engine = RuleEngine([warn, block])
    artifacts = {"gen/case.py": ("w\n" * 1001 + "BLOCK\n").encode("utf-8")}
    findings = engine.apply("after_generate", artifacts)
    assert any(f.rule_id == "Z-BLOCK" and f.severity == "block" for f in findings)
    with pytest.raises(RuleBlocked) as caught:
        engine.enforce("after_generate", artifacts)
    assert any(f.rule_id == "Z-BLOCK" for f in caught.value.findings)


def test_c01_cap_without_block_fails_closed():
    warn = manifest.parse_manifest(
        _rule_json("A-WARN", severity="warn", pattern="w"), suffix=".json"
    )
    engine = RuleEngine([warn])
    artifacts = {"gen/case.py": ("w\n" * 1001 + "x\n").encode("utf-8")}
    assert len(engine.apply("after_generate", artifacts)) <= 1000
    with pytest.raises(RuleBlocked) as caught:
        engine.enforce("after_generate", artifacts)
    assert caught.value.findings[0].rule_id == "rule-scan-cap"


# -- H-03: selectors alias and explicit empty paths ---------------------------


def test_h03_selectors_alias_honored_when_paths_not_set(tmp_path):
    raw = _rule_json("R-SEL", pattern="MARK", paths=None)
    payload = json.loads(raw)
    payload.pop("paths")
    payload["selectors"] = ["**/*.py"]
    rule = manifest.parse_manifest(json.dumps(payload).encode("utf-8"), suffix=".json")
    assert getattr(rule, "paths") == ["**/*.py"]
    engine = RuleEngine([rule])
    assert engine.apply("after_generate", {"gen/notes.md": b"MARK\n"}) == ()
    assert len(engine.apply("after_generate", {"gen/case.py": b"MARK\n"})) == 1


def test_h03_explicit_empty_paths_matches_nothing():
    rule = manifest.parse_manifest(
        _rule_json("R-EMPTY", pattern="MARK", paths=[]), suffix=".json"
    )
    assert getattr(rule, "paths") == []
    engine = RuleEngine([rule])
    assert engine.apply("after_generate", {"gen/case.py": b"MARK\n"}) == ()
    alias = manifest.parse_manifest(
        json.dumps(
            {**json.loads(_rule_json("R-EMPTY-SEL", pattern="MARK", paths=[])), "selectors": []}
        ).encode("utf-8"),
        suffix=".json",
    )
    assert getattr(alias, "paths") == []
    assert RuleEngine([alias]).apply("after_generate", {"case.py": b"MARK\n"}) == ()


# -- H-12: artifact scan links and cap fail closed ----------------------------


def test_h12_artifact_cap_fails_closed(tmp_path, monkeypatch):
    outcome = _loaded(tmp_path)
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    for index in range(3):
        (artifacts / f"f{index}.txt").write_text("ok\n", encoding="utf-8")
    monkeypatch.setattr(hooks, "MAX_GATE_FILES", 2)
    with pytest.raises(RuleBlocked) as caught:
        hooks.after_generate(outcome, _Generated(artifacts))
    assert caught.value.findings[0].rule_id == "artifact-scan"
    assert "more than 2" in caught.value.findings[0].message
    assert (artifacts.parent / "extensions" / "blocked.json").exists()


def test_h12_link_outside_root_is_rejected(tmp_path, monkeypatch):
    outcome = _loaded(tmp_path)
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    (artifacts / "good.txt").write_text("ok\n", encoding="utf-8")
    escape = artifacts / "escape.txt"
    escape.write_text("ok\n", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("secret\n", encoding="utf-8")

    real_lstat = os.lstat
    real_realpath = os.path.realpath
    escape_key = os.path.normcase(os.fspath(escape))

    def fake_lstat(path, *args, **kwargs):
        if os.path.normcase(os.fspath(path)) == escape_key:
            return SimpleNamespace(st_mode=stat.S_IFLNK | 0o777, st_file_attributes=0)
        return real_lstat(path, *args, **kwargs)

    def fake_realpath(path, *args, **kwargs):
        if os.path.normcase(os.fspath(path)) == escape_key:
            return str(outside)
        return real_realpath(path, *args, **kwargs)

    monkeypatch.setattr(hooks.os, "lstat", fake_lstat)
    monkeypatch.setattr(hooks.os.path, "realpath", fake_realpath)
    with pytest.raises(RuleBlocked) as caught:
        hooks.after_generate(outcome, _Generated(artifacts))
    assert caught.value.findings[0].rule_id == "artifact-scan"
    assert "link_outside_artifact_root" in caught.value.findings[0].message


# -- M-16: ensure_loaded honours no-tree/no-DB, no permanent poison -----------


def test_m16_missing_root_does_not_create_tree_or_db_and_is_not_sticky(tmp_path):
    missing_root = tmp_path / "missing-extensions"
    missing_db = tmp_path / "missing.db"
    assert hooks.ensure_loaded(root=missing_root, db_path=missing_db) is None
    assert not missing_root.exists()
    assert not missing_db.exists()

    valid_root = _extensions_root(tmp_path)
    loaded = hooks.ensure_loaded(root=valid_root, db_path=tmp_path / "valid.db")
    assert loaded is not None
    assert loaded.loaded


def test_m16_default_tree_absent_still_loads_packaged_builtins(tmp_path, monkeypatch):
    default_root = tmp_path / "default-extensions"
    monkeypatch.setattr(hooks, "extensions_root", lambda: default_root)
    _conn, writer = _db(tmp_path)
    loaded = hooks.ensure_loaded(audit=writer)
    assert loaded is not None, "a clean install must still load packaged builtins"
    assert loaded.loaded, "the builtin level ships inside the package"
    assert not default_root.exists(), "the app-data tree is still never created"


def test_h12_unreadable_artifact_directory_is_refused(tmp_path, monkeypatch):
    artifacts = tmp_path / "artifacts"
    (artifacts / "sub").mkdir(parents=True)
    (artifacts / "ok.txt").write_text("ok\n", encoding="utf-8")
    real_scandir = os.scandir
    blocked = os.path.normcase(os.fspath(artifacts / "sub"))

    def fake_scandir(path):
        if os.path.normcase(os.fspath(path)) == blocked:
            raise PermissionError(13, "denied", path)
        return real_scandir(path)

    monkeypatch.setattr(hooks.os, "scandir", fake_scandir)
    outcome = _loaded(tmp_path)
    with pytest.raises(RuleBlocked) as caught:
        hooks.after_generate(outcome, _Generated(artifacts))
    assert caught.value.findings[0].rule_id == "artifact-scan"
    assert "unreadable_directory" in caught.value.findings[0].message


# -- F-2 / F-4: fail-closed artifact scan, blocked record and directory cap ---


def test_f2_oversized_artifact_is_blocked_not_silently_truncated():
    from app.extensions.rules.pattern import MAX_FILE_BYTES

    warn = manifest.parse_manifest(
        _rule_json("A-WARN", severity="warn", pattern="NEVERMATCH"), suffix=".json"
    )
    engine = RuleEngine([warn])
    artifacts = {"gen/big.py": b"x" * (MAX_FILE_BYTES + 1)}
    findings = engine.apply("after_generate", artifacts)
    assert findings and findings[0].rule_id == "artifact-scan"
    assert "exceeds" in findings[0].message
    with pytest.raises(RuleBlocked) as caught:
        engine.enforce("after_generate", artifacts)
    assert caught.value.findings[0].severity == "block"


def test_f2_unreadable_artifact_is_blocked_not_skipped(tmp_path):
    warn = manifest.parse_manifest(
        _rule_json("A-WARN", severity="warn", pattern="NEVERMATCH"), suffix=".json"
    )
    engine = RuleEngine([warn])
    artifacts = {"gen/gone.py": tmp_path / "does-not-exist.py"}
    findings = engine.apply("after_generate", artifacts)
    assert findings and findings[0].rule_id == "artifact-scan"
    assert "unreadable_artifact" in findings[0].message
    with pytest.raises(RuleBlocked):
        engine.enforce("after_generate", artifacts)


def test_f4_blocked_record_refuses_linked_extensions_directory(tmp_path, monkeypatch):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    (artifacts / "gen.py").write_text("BLOCK\n", encoding="utf-8")
    outcome = _loaded(tmp_path, _rule_json("R-BLOCK", severity="block", pattern="BLOCK"))
    extensions_dir = tmp_path / "extensions"
    real_lstat = os.lstat
    link_key = os.path.normcase(os.fspath(extensions_dir))

    def fake_lstat(path, *args, **kwargs):
        if os.path.normcase(os.fspath(path)) == link_key:
            return SimpleNamespace(st_mode=stat.S_IFLNK | 0o777, st_file_attributes=0)
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(hooks.os, "lstat", fake_lstat)
    with pytest.raises(hooks.ArtifactScanError) as caught:
        hooks.after_generate(outcome, _Generated(artifacts))
    assert "blocked_record_dir_is_link" in caught.value.reason
    assert not (extensions_dir / "blocked.json").exists()


def test_f4_blocked_record_replace_leaves_no_temp_and_overwrites(tmp_path):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    (artifacts / "gen.py").write_text("BLOCK\n", encoding="utf-8")
    outcome = _loaded(tmp_path, _rule_json("R-BLOCK", severity="block", pattern="BLOCK"))
    extensions_dir = tmp_path / "extensions"
    extensions_dir.mkdir(exist_ok=True)
    (extensions_dir / "blocked.json").write_text("OLD", encoding="utf-8")
    with pytest.raises(RuleBlocked):
        hooks.after_generate(outcome, _Generated(artifacts))
    written = json.loads((extensions_dir / "blocked.json").read_text(encoding="utf-8"))
    assert written["reason"] == "rule_blocked"
    assert not list(extensions_dir.glob(".blocked.json.*.tmp"))


def test_f4_artifact_directory_cap_refuses_deep_tree(tmp_path, monkeypatch):
    artifacts = tmp_path / "artifacts"
    (artifacts / "a" / "b").mkdir(parents=True)
    monkeypatch.setattr(hooks, "MAX_GATE_DIRS", 1)
    with pytest.raises(hooks.ArtifactScanError) as caught:
        hooks._artifacts(artifacts)
    assert "artifact directories" in caught.value.reason


# -- M-17: pin refusal with an empty pinned view fails closed -----------------


def test_m17_pin_refusal_empty_view_raises_skill_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "PACKAGE_BUILTIN", tmp_path / "no-builtin")
    root = tmp_path / "extensions"
    _write_manifest(root, "project", "skills", "s", _skill_json("SK-9", "1.0.0"))
    outcome = loader.load_extensions(root)
    assert [item.id for item in outcome.loaded] == ["SK-9"]
    runtime = SimpleNamespace(remaining_budget=10_000, attempt_charge=lambda *a, **k: 10)
    with pytest.raises(hooks.SkillUnavailable) as caught:
        hooks.before_step(
            outcome,
            runtime,
            step_key="step-1",
            pins={"SK-9": "9.9.9"},
            system="s",
            user="u",
        )
    assert caught.value.reason == "pin_unavailable"
    assert "SK-9" in caught.value.missing


# -- M-18: append_once dedupes alternating rejections by full identity --------


def test_m18_alternating_rejections_do_not_duplicate_on_reload(tmp_path):
    conn, writer = _db(tmp_path)
    common = {
        "level": "project",
        "kind": "rule",
        "plugin_id": "R-1",
        "decision": "reject",
    }
    for _ in range(2):
        writer.append_once("rejected", target="rules/a.json", **common)
        writer.append_once("rejected", target="rules/b.json", **common)
    rows = conn.execute(
        "SELECT target FROM plugin_audit WHERE event = 'rejected' ORDER BY seq"
    ).fetchall()
    assert [row[0] for row in rows] == ["rules/a.json", "rules/b.json"]


# -- M-19: write open truncates; open failures write a deny row ---------------


def test_m19_write_open_truncates_existing_file(tmp_path):
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    target = root / "tests" / "existing.txt"
    target.write_bytes(b"A" * 100)
    guard = permissions.PermissionGuard(
        root, permissions.ScopeSpec(fs_write=["tests"])
    )
    handle = guard.check_fs("write", "tests/existing.txt")
    try:
        os.write(handle.fileno(), b"hi")
    finally:
        handle.close()
    assert target.read_bytes() == b"hi"


def test_m19_open_failure_writes_deny_audit_row(tmp_path):
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    conn, writer = _db(tmp_path)
    guard = permissions.PermissionGuard(
        root, permissions.ScopeSpec(fs_write=["tests"]), audit=writer
    )
    with pytest.raises(permissions.PermissionDenied):
        guard.check_fs("write", "tests/missing-dir/file.txt")
    rows = conn.execute(
        "SELECT event, target, detail FROM plugin_audit WHERE event = 'deny'"
    ).fetchall()
    assert len(rows) == 1
    assert rows[0][1] == "tests/missing-dir/file.txt"
    assert "open_failed" in rows[0][2]


# -- M-20: @bin/ cannot escape its binaries root ------------------------------


def test_m20_bin_resolution_confines_parent_and_absolute_paths(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    launcher = runtime / "uv" / "uvx.exe"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("", encoding="utf-8")
    outside = tmp_path / "evil.exe"
    outside.write_text("", encoding="utf-8")
    monkeypatch.setenv("QA_BINARIES_DIR", str(runtime))

    escaped_parent = mcp_registry._resolve_binaries("@bin/../evil.exe")
    assert escaped_parent == "@bin/../evil.exe"
    escaped_absolute = mcp_registry._resolve_binaries(f"@bin/{outside}")
    assert escaped_absolute == f"@bin/{outside}"
    confined = mcp_registry._resolve_binaries("@bin/uv/../uv/uvx.exe")
    assert "@bin/" not in confined
    assert confined == str(launcher)


# -- M-24: pins for ids absent from loaded emit pin_unavailable ---------------


def test_m24_pin_for_absent_skill_emits_pin_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "PACKAGE_BUILTIN", tmp_path / "no-builtin")
    root = tmp_path / "extensions"
    _write_manifest(root, "project", "skills", "s", _skill_json("SK-9", "1.0.0"))
    outcome = loader.load_extensions(root)
    assert outcome is not None
    pinned = loader.apply_pins(outcome, {"SK-9": "1.0.0", "SK-MISSING": "1.0.0"})
    assert pinned is not None
    reasons = [
        (item.plugin_id, item.reason_code) for item in pinned.report.rejected
    ]
    assert ("SK-MISSING", "pin_unavailable") in reasons
    assert [item.id for item in pinned.loaded] == ["SK-9"]


def test_m24_pin_on_empty_loaded_report_emits_pin_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr(loader, "PACKAGE_BUILTIN", tmp_path / "no-builtin")
    root = tmp_path / "extensions"
    root.mkdir()
    outcome = loader.load_extensions(root)
    assert outcome is not None
    assert outcome.loaded == ()
    pinned = loader.apply_pins(outcome, {"SK-9": "1.0.0"})
    assert pinned is not None
    reasons = [
        (item.plugin_id, item.reason_code) for item in pinned.report.rejected
    ]
    assert ("SK-9", "pin_unavailable") in reasons
