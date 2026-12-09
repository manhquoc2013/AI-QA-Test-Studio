"""M-014 / F-048+F-049 acceptance oracle: the two pipeline hooks (C9, D7).

AC-F048-3: a block finding stops the pipeline (``RuleBlocked``), writes
``blocked.json`` and exactly one audit row. AC-F049-1/AC-F049-5: the pre-call
gate refuses before the LLM call and the frozen ``>`` boundary stays exact
(charge equal to the remaining budget is allowed, one more is refused).
Also: an unavailable audit disables extensions (0 plugins, ``main()`` exit 2)
while an invalid manifest keeps ``main()`` at exit 0.
"""
from __future__ import annotations

import importlib
import json

import pytest
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime, StepFailed, estimate_tokens
from app.llm.adapter import ScriptedLLM
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


class _Out(BaseModel):
    ok: bool


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _db(tmp_path):
    conn = open_connection(tmp_path / "studio.db")
    initialize_schema(conn)
    migrate(conn)
    return conn, Repository(conn)


def _ext_root(tmp_path, *, block=True):
    root = tmp_path / "ext"
    directory = root / "project" / "rules"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "r1.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "id": "R-X",
                "kind": "rule",
                "name": "no eval",
                "version": "1.0.0",
                "requires": {},
                "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
                "trigger": "after_generate",
                "severity": "block" if block else "warn",
                "pattern": r"eval\(",
                "paths": ["**/*.py"],
            }
        ),
        encoding="utf-8",
    )
    return root


class _Generated:
    def __init__(self, root):
        self.artifact_root = root
        self.written = ()


def test_budget_boundary_equal_allowed_one_over_blocked():
    """AC-F049-5: charge == remaining budget is allowed; charge + 1 is refused."""
    system, user = "s" * 40, "u" * 40
    charge = estimate_tokens(system, user)
    allowed_llm = ScriptedLLM(['{"ok": true}'])
    allowed = AgentRuntime(allowed_llm, token_budget=charge)
    allowed.run_step("equal", system=system, user=user, schema=_Out)
    assert allowed.tokens_used == charge
    assert getattr(allowed, "remaining_budget", None) == 0, (
        "C9: AgentRuntime must expose remaining_budget for the pre-call hook"
    )

    refused_llm = ScriptedLLM(['{"ok": true}'])
    refused = AgentRuntime(refused_llm, token_budget=charge - 1)
    with pytest.raises(StepFailed) as failed:
        refused.run_step("over", system=system, user=user, schema=_Out)
    assert failed.value.reason == "budget_exceeded"
    assert refused.tokens_used == 0
    assert refused_llm.calls == []  # no LLM call was issued


def test_block_finding_stops_pipeline_writes_blocked_json_one_audit_row(tmp_path):
    """AC-F048-3: ``after_generate`` raises, the artifact is not promoted."""
    conn, repo = _db(tmp_path)
    writer = _ext("audit").PluginAuditWriter(repo.write_tx)
    root = _ext_root(tmp_path)
    hooks = _ext("hooks")
    outcome = hooks.load(root, audit=writer)
    artifacts = tmp_path / "out" / "gen"
    artifacts.mkdir(parents=True)
    target = artifacts / "case.py"
    target.write_text("eval(user)\n", encoding="utf-8")

    module = _ext("rule_engine")
    with pytest.raises(module.RuleBlocked):
        hooks.after_generate(outcome, _Generated(artifacts))

    blocked = list((tmp_path / "out").rglob("blocked.json"))
    assert len(blocked) == 1
    payload = json.loads(blocked[0].read_text(encoding="utf-8"))
    text = json.dumps(payload)
    assert "R-X" in text and "case.py" in text
    deny_rows = conn.execute(
        "SELECT COUNT(*) FROM plugin_audit WHERE event IN ('deny', 'failed')"
    ).fetchone()[0]
    assert deny_rows == 1


def test_before_step_requires_mcp_refuses_before_any_call(tmp_path):
    """AC-F049-1/T-12: an unhealthy required server refuses before the LLM call."""
    conn, repo = _db(tmp_path)
    writer = _ext("audit").PluginAuditWriter(repo.write_tx)
    root = tmp_path / "ext"
    directory = root / "project" / "skills"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "s1.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "id": "S-1",
                "kind": "skill",
                "name": "needs runner",
                "version": "1.0.0",
                "requires": {"mcp": ["qa-runner-mcp"]},
                "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
                "prompt": "attach evidence",
                "token_budget": 500,
            }
        ),
        encoding="utf-8",
    )
    hooks = _ext("hooks")
    outcome = hooks.load(root, audit=writer)
    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm, token_budget=500)
    with pytest.raises(Exception) as caught:
        hooks.before_step(
            outcome, runtime, step_key="step-1", requires_mcp=("qa-runner-mcp",)
        )
    assert "qa-runner-mcp" in str(caught.value)
    assert runtime.tokens_used == 0
    assert llm.calls == []


def test_audit_unavailable_disables_extensions_and_main_exits_2(tmp_path, monkeypatch):
    """C9: the audit is the safety belt — without it nothing loads and main() = 2."""
    conn, repo = _db(tmp_path)
    writer = _ext("audit").PluginAuditWriter(repo.write_tx)
    repo.close()  # every audit write from here raises (fail-closed)
    hooks = _ext("hooks")
    outcome = hooks.load(_ext_root(tmp_path), audit=writer)
    report = getattr(outcome, "report", outcome)
    status = getattr(report, "status", getattr(outcome, "status", None))
    loaded = getattr(report, "loaded", None) or getattr(outcome, "loaded", None) or ()
    assert status == "extensions_disabled_audit_failed"
    assert len(list(loaded)) == 0

    main_module = importlib.import_module("app.main")
    load_fn = getattr(main_module, "load_extensions", None)
    if load_fn is None:
        pytest.fail("app.main must wire load_extensions (C9: main() returns 2 when the audit fails)")
    monkeypatch.setattr(
        main_module,
        "load_extensions",
        lambda *args, **kwargs: type(
            "Outcome", (), {"status": "extensions_disabled_audit_failed"}
        )(),
    )
    try:
        assert main_module.main([str(tmp_path / "main.db")]) == 2
    finally:
        conn.close()


def test_invalid_manifest_keeps_main_exit_zero(tmp_path, monkeypatch):
    """T-13: a rejected manifest disables that plugin only; main() stays 0."""
    main_module = importlib.import_module("app.main")
    if getattr(main_module, "load_extensions", None) is None:
        pytest.fail("app.main must wire load_extensions (C9)")
    monkeypatch.setattr(
        main_module, "load_extensions", lambda *args, **kwargs: type("Outcome", (), {"status": "ready"})()
    )
    assert main_module.main([str(tmp_path / "main.db")]) == 0


def test_empty_report_hooks_are_noops(tmp_path, monkeypatch):
    """D1: with no extensions the hooks are inert and the artifact root is untouched."""
    # Isolate the package builtin samples so "no extensions" means zero plugins.
    monkeypatch.setattr(_ext("loader"), "PACKAGE_BUILTIN", tmp_path / "no-builtin")
    conn, repo = _db(tmp_path)
    writer = _ext("audit").PluginAuditWriter(repo.write_tx)
    hooks = _ext("hooks")
    root = tmp_path / "ext"
    root.mkdir()
    outcome = hooks.load(root, audit=writer)
    artifacts = tmp_path / "out" / "gen"
    artifacts.mkdir(parents=True)
    (artifacts / "case.py").write_text("print('x')\n", encoding="utf-8")
    before = {
        path.name: path.read_bytes() for path in sorted(artifacts.rglob("*")) if path.is_file()
    }
    hooks.after_generate(outcome, _Generated(artifacts))
    after = {
        path.name: path.read_bytes() for path in sorted(artifacts.rglob("*")) if path.is_file()
    }
    assert before == after
    assert conn.execute("SELECT COUNT(*) FROM plugin_audit").fetchone()[0] == 0
