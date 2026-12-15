"""M-014 hardening regression: S-1, S-3, S-4, ACT-1, POST-RUN.

Each node fails on the pre-fix code and passes only with the hardened one:

* S-1 — a linked ``rules``/``skills``/``mcp`` directory (symlink or win32
  junction) is reported, never scanned; ``is_dir()`` used to follow it.
* S-3 — the scope guard refuses a linked parent/leaf *before* ``os.open`` and
  re-checks the parent identity of a leaf it creates.
* S-4 — the ``failed`` audit row is appended before the child is killed, and a
  row that cannot be written still kills the child and propagates.
* ACT-1 — ``generate_all`` and ``create_app`` arm the rule gate once per process
  from ``QA_EXTENSIONS_ROOT``, audited through a repository.
* POST-RUN — a generation files its load report in the evidence store once the
  gate verdict is in (``write_extension_report`` finally has a product caller).

Contract: no MCP child is ever started by loading, and with no tree the chain
stays byte-identical to M-011.
"""
from __future__ import annotations

import importlib
import json
import os
import stat as stat_module

import pytest

from app.evidence.store import EvidenceStore
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection


def _module(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:  # pragma: no cover - a missing seam is the failure
        raise AssertionError(f"missing seam {name}: {type(exc).__name__}: {exc}") from exc


def _db(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    return conn, Repository(conn)


@pytest.fixture(autouse=True)
def _isolated_process(tmp_path, monkeypatch):
    """One clean process-wide extension state per node; no write outside tmp_path."""
    hooks = _module("app.extensions.hooks")
    monkeypatch.setenv("QA_DB_PATH", str(tmp_path / "process.db"))
    monkeypatch.setenv("QA_EVIDENCE_ROOT", str(tmp_path / "home-evidence"))
    monkeypatch.delenv("QA_EXTENSIONS_ROOT", raising=False)
    hooks.deactivate()
    try:
        yield hooks
    finally:
        hooks.deactivate()


class _Info:
    """The slice of ``os.stat_result`` the link checks read."""

    def __init__(self, *, mode: int, attributes: int = 0) -> None:
        self.st_mode = mode
        self.st_dev = 1
        self.st_ino = 2
        self.st_file_attributes = attributes


def _pretend_linked(monkeypatch, module, target, *, as_junction: bool = False) -> None:
    """Report ``target`` as a link: a real symlink needs a privilege win32 lacks."""
    real = os.lstat
    key = os.path.normcase(os.fspath(target))
    if as_junction:
        # A junction is a directory with the reparse bit, not ``S_ISLNK``.
        monkeypatch.setattr(
            module.stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400, raising=False
        )
    mode = (stat_module.S_IFDIR | 0o755) if as_junction else (stat_module.S_IFLNK | 0o777)

    def fake(path, *args, **kwargs):
        if os.path.normcase(os.fspath(path)) == key:
            return _Info(mode=mode, attributes=0x400 if as_junction else 0)
        return real(path, *args, **kwargs)

    monkeypatch.setattr(module.os, "lstat", fake)


def _rule(root, *, severity: str = "block", pattern: str = r".", plugin_id: str = "R-X"):
    directory = root / "project" / "rules"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "r1.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "id": plugin_id,
                "kind": "rule",
                "name": "hardening probe",
                "version": "1.0.0",
                "requires": {},
                "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
                "trigger": "after_generate",
                "severity": severity,
                "pattern": pattern,
                "paths": ["**/*.json"],
            }
        ),
        encoding="utf-8",
    )
    return root


def _project(tmp_path):
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "tests" / "ok.py").write_text("print('ok')\n", encoding="utf-8")
    return root


def _guard(root, monkeypatch=None):
    module = _module("app.extensions.permissions")
    spec = module.ScopeSpec(fs_read=["tests"], fs_write=["tests"], hosts=[])
    return module.PermissionGuard(root, spec), module


def _site_model():
    fixtures = _module("tests.test.generator_fixtures")
    return fixtures.build_site_model(flows=1)


# ---------------------------------------------------------------------------
# S-1: a linked level/group directory is rejected, never scanned
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("as_junction", [False, True])
def test_s1_linked_group_directory_is_rejected_not_scanned(tmp_path, monkeypatch, as_junction):
    loader = _module("app.extensions.loader")
    root = _rule(tmp_path / "ext")
    rules = root / "project" / "rules"
    _pretend_linked(monkeypatch, loader, rules, as_junction=as_junction)
    _conn, repo = _db(tmp_path)

    outcome = loader.load_extensions(
        root, audit=_module("app.extensions.audit").PluginAuditWriter(repo.write_tx)
    )

    rejected = list(getattr(outcome, "rejected", ()) or ())
    assert [item.reason_code for item in rejected] == ["symlink_manifest"], rejected
    assert "linked_directory" in str(getattr(rejected[0], "detail", ""))
    assert list(getattr(outcome.report, "loaded", ()) or ()) == [], (
        "a linked group directory must not contribute a plugin"
    )


def test_s1_linked_level_directory_is_rejected(tmp_path, monkeypatch):
    loader = _module("app.extensions.loader")
    root = _rule(tmp_path / "ext")
    project = root / "project"
    _pretend_linked(monkeypatch, loader, project, as_junction=True)
    _conn, repo = _db(tmp_path)

    outcome = loader.load_extensions(
        root, audit=_module("app.extensions.audit").PluginAuditWriter(repo.write_tx)
    )

    assert [item.reason_code for item in outcome.rejected] == ["symlink_manifest"]
    assert "linked_directory" in str(outcome.rejected[0].detail)
    assert list(getattr(outcome.report, "loaded", ()) or ()) == []


def test_s1_real_symlink_group_directory_is_rejected(tmp_path):
    loader = _module("app.extensions.loader")
    root = tmp_path / "ext"
    (root / "project").mkdir(parents=True)
    outside = _rule(tmp_path / "outside")
    try:
        os.symlink(
            outside / "project" / "rules", root / "project" / "rules", target_is_directory=True
        )
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"this host cannot create a directory symlink: {exc}")
    _conn, repo = _db(tmp_path)

    outcome = loader.load_extensions(
        root, audit=_module("app.extensions.audit").PluginAuditWriter(repo.write_tx)
    )

    assert [item.reason_code for item in outcome.rejected] == ["symlink_manifest"]
    assert list(getattr(outcome.report, "loaded", ()) or ()) == []


# ---------------------------------------------------------------------------
# S-3: linked parent/leaf refused before the open, parent identity re-checked
# ---------------------------------------------------------------------------
def test_s3_linked_parent_is_refused_before_open(tmp_path, monkeypatch):
    root = _project(tmp_path)
    (root / "tests" / "linked").mkdir()
    guard, module = _guard(root)
    _pretend_linked(monkeypatch, module, root / "tests" / "linked", as_junction=True)

    with pytest.raises(module.PermissionDenied) as caught:
        guard.check_fs("write", "tests/linked/x.py")

    assert "linked_path" in str(caught.value)
    assert not (root / "tests" / "linked" / "x.py").exists(), "nothing may be created"


def test_s3_linked_leaf_is_refused(tmp_path, monkeypatch):
    root = _project(tmp_path)
    guard, module = _guard(root)
    _pretend_linked(monkeypatch, module, root / "tests" / "ok.py")

    with pytest.raises(module.PermissionDenied) as caught:
        guard.check_fs("read", "tests/ok.py")

    assert "linked_path" in str(caught.value)


def test_s3_parent_replaced_during_create_is_refused(tmp_path, monkeypatch):
    root = _project(tmp_path)
    guard, module = _guard(root)
    real = guard._parent_identity
    calls = {"n": 0}

    def drifted(path):
        calls["n"] += 1
        value = real(path)
        return value if calls["n"] == 1 else (value[0], value[1] + 1)

    monkeypatch.setattr(guard, "_parent_identity", drifted)

    with pytest.raises(module.PermissionDenied) as caught:
        guard.check_fs("write", "tests/new.py")

    assert "parent_replaced" in str(caught.value)


# ---------------------------------------------------------------------------
# S-4: row before kill, and an unwritten row still kills and propagates
# ---------------------------------------------------------------------------
class _Recorder:
    def __init__(self, order, *, fail: bool = False) -> None:
        self.order = order
        self.fail = fail

    def append(self, event, level, kind, plugin_id, target, decision, **_kwargs):
        self.order.append(f"row:{event}")
        if self.fail:
            raise RuntimeError("audit down")


class _Child:
    pid = 4242

    def __init__(self, order) -> None:
        self.order = order

    def close(self) -> None:
        self.order.append("close")


def _seeded(module, order, *, fail=False):
    registry = module.McpRegistry(audit=_Recorder(order, fail=fail))
    spec = module.ServerSpec(id="s1", argv=("stub",), level="project")
    registry._records["s1"] = module.ServerRecord(
        id="s1", state="healthy", pid=4242, started=True, tools=("ping",)
    )
    return registry, spec, _Child(order)


def test_s4_failed_row_is_appended_before_the_child_is_killed(monkeypatch):
    module = _module("app.extensions.mcp.registry")
    order: list[str] = []
    registry, spec, child = _seeded(module, order)
    monkeypatch.setattr(module, "kill_tree", lambda pid: order.append("kill"))
    registry._clients["s1"] = child

    registry._fail(spec, child)

    assert order == ["row:failed", "kill", "close"], (
        "the failed row must be on disk before the child dies (S-4)"
    )
    assert registry._records["s1"].state == "failed"
    assert registry._records["s1"].tools == ()
    assert registry.loaded["s1"] == {"started": False, "reason": "restart_cap"}


def test_s4_unwritten_row_still_kills_the_child_and_propagates(monkeypatch):
    module = _module("app.extensions.mcp.registry")
    order: list[str] = []
    registry, spec, child = _seeded(module, order, fail=True)
    monkeypatch.setattr(module, "kill_tree", lambda pid: order.append("kill"))
    registry._clients["s1"] = child

    with pytest.raises(RuntimeError, match="audit down"):
        registry._fail(spec, child)

    assert order == ["row:failed", "kill", "close"]
    assert registry.audit_errors and registry.audit_errors[0].startswith("RuntimeError")
    assert registry._records["s1"].state == "failed"
    assert "s1" not in registry._clients


# ---------------------------------------------------------------------------
# ACT-1: generate_all + create_app arm the gate once per process
# ---------------------------------------------------------------------------
def test_act1_generate_all_runs_the_gate_from_an_explicit_root(tmp_path):
    generator = _module("app.generator")
    rules = _module("app.extensions.rules")
    root = _rule(tmp_path / "ext", severity="block")
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()

    with pytest.raises(rules.RuleBlocked):
        generator.generate_all(
            _site_model(),
            project_id="project-1",
            artifact_root=artifacts,
            extensions_root=root,
        )

    assert (artifacts.parent / "extensions" / "blocked.json").is_file()


def test_act1_generate_all_without_a_tree_is_unchanged(tmp_path):
    generator = _module("app.generator")
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()

    result = generator.generate_all(
        _site_model(), project_id="project-1", artifact_root=artifacts
    )

    assert result.written, "the chain must still write artifacts with no extensions"
    assert not (artifacts.parent / "extensions").exists()


def test_act1_ensure_loaded_is_idempotent_per_process(tmp_path):
    hooks = _module("app.extensions.hooks")
    root = _rule(tmp_path / "ext", severity="warn")

    first = hooks.ensure_loaded(root=root)
    second = hooks.ensure_loaded(root=root)

    assert first is second, "one load per process (ACT-1)"
    assert hooks.active() is first
    assert list(first.report.loaded)


def test_act1_api_server_arms_the_gate(tmp_path, monkeypatch):
    server = _module("app.api.server")
    root = _rule(tmp_path / "ext", severity="warn")
    monkeypatch.setenv("QA_EXTENSIONS_ROOT", str(root))
    conn, _repo = _db(tmp_path)

    app = server.create_app(connection=conn, token="test-token")

    assert app.state.extensions is not None
    assert app.state.extensions_status == "ready"
    assert list(app.state.extensions.report.loaded), (
        "the bridge process must carry the loaded set, not only main()"
    )
    rows = conn.execute("SELECT COUNT(*) FROM plugin_audit WHERE event = 'loaded'").fetchone()
    assert rows[0] >= 1, "the load is audited through the bridge repository"


# ---------------------------------------------------------------------------
# POST-RUN: the generation files its provenance after the gate verdict
# ---------------------------------------------------------------------------
def test_post_run_files_the_load_report_after_the_gate_verdict(tmp_path):
    generator = _module("app.generator")
    root = _rule(tmp_path / "ext", severity="warn")
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    store = EvidenceStore(tmp_path / "evidence")

    result = generator.generate_all(
        _site_model(),
        project_id="project-1",
        artifact_root=artifacts,
        extensions_root=root,
        extensions_store=store,
    )

    written = sorted(store.root.rglob("extensions.json"))
    assert len(written) == 1, "exactly one provenance record per generation run"
    payload = json.loads(written[0].read_text(encoding="utf-8"))
    assert payload["report_digest"], payload
    assert payload["loaded"], payload
    assert "project-1" in written[0].parts
    assert "generate" in written[0].parts
    assert result.site_hash in written[0].parts or result.site_hash == ""
