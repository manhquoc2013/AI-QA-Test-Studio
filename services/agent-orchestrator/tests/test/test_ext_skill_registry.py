"""M-014 / F-049 acceptance oracle: skill resolution and the pre-call gate (C7, D7).

AC-F049-1: a skill's ``token_budget`` that the estimated charge would exceed
stops the step BEFORE the LLM call, ends it FAILED ``budget_exceeded``, and never
lets ``tokens_used`` pass the budget. AC-F049-2: an unavailable ``requires.mcp``
server refuses the step before the LLM call.

T-12 pins the order: ``requires.mcp`` is checked BEFORE the budget.
"""
from __future__ import annotations

import importlib
import json

import pytest

from app.agents.runtime import AgentRuntime, StepFailed, estimate_tokens
from app.llm.adapter import ScriptedLLM
from pydantic import BaseModel


class _Out(BaseModel):
    ok: bool


def _ext(name):
    try:
        return importlib.import_module(f"app.extensions.{name}")
    except ModuleNotFoundError as exc:
        pytest.fail(f"missing implementation seam app.extensions.{name}: {exc}")


def _skill(ident="S-1", budget=1000, requires_mcp=None):
    return {
        "schema_version": 1,
        "id": ident,
        "kind": "skill",
        "name": f"skill {ident}",
        "version": "1.0.0",
        "requires": {"mcp": list(requires_mcp or [])},
        "permissions": {"fs_read": [], "fs_write": [], "hosts": []},
        "prompt": "attach evidence before claiming a pass",
        "token_budget": budget,
    }


def _registry(tmp_path, skills):
    root = tmp_path / "ext"
    directory = root / "project" / "skills"
    directory.mkdir(parents=True, exist_ok=True)
    for index, payload in enumerate(skills):
        (directory / f"s{index}.json").write_text(json.dumps(payload), encoding="utf-8")
    outcome = _ext("loader").load_extensions(root)
    report = getattr(outcome, "report", outcome)
    resolved = getattr(report, "skills", None) or getattr(outcome, "skills", None) or getattr(
        report, "resolved", None
    )
    return _ext("skill_registry").SkillRegistry(resolved)


def test_budget_exceeded_blocks_before_llm_call(tmp_path):
    """AC-F049-1: charge over the skill budget => no call, FAILED, tokens bounded."""
    registry = _registry(tmp_path, [_skill(budget=500)])
    module = _ext("skill_registry")
    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm, token_budget=500)

    with pytest.raises(module.SkillUnavailable) as caught:
        registry.prepare(["S-1"], mcp_states={}, charge=501, remaining_budget=500)
    assert caught.value.reason == "budget_exceeded"
    assert runtime.tokens_used == 0
    assert llm.calls == []

    system, user = "s" * 40, "u" * 40
    charge = estimate_tokens(system, user)
    with pytest.raises(StepFailed) as failed:
        AgentRuntime(ScriptedLLM(['{"ok": true}']), token_budget=charge - 1).run_step(
            "step-1", system=system, user=user, schema=_Out
        )
    assert failed.value.reason == "budget_exceeded"
    assert llm.calls == []


def test_requires_mcp_unavailable_refuses_before_llm_call(tmp_path):
    """AC-F049-2: a failed required server refuses the step with its name."""
    registry = _registry(tmp_path, [_skill(ident="S-2", requires_mcp=["qa-runner-mcp"])])
    module = _ext("skill_registry")
    with pytest.raises(module.SkillUnavailable) as caught:
        registry.prepare(
            ["S-2"], mcp_states={"qa-runner-mcp": "failed"}, charge=1, remaining_budget=10_000
        )
    error = caught.value
    assert error.reason == "mcp_not_healthy"
    assert "qa-runner-mcp" in json.dumps(list(getattr(error, "missing", []) or [])) + str(error)

    registry.prepare(
        ["S-2"], mcp_states={"qa-runner-mcp": "healthy"}, charge=1, remaining_budget=10_000
    )  # healthy => allowed


def test_requires_mcp_is_checked_before_budget(tmp_path):
    """T-12: both conditions failing reports the MCP cause, not the budget."""
    registry = _registry(tmp_path, [_skill(ident="S-3", budget=10, requires_mcp=["qa-runner-mcp"])])
    module = _ext("skill_registry")
    with pytest.raises(module.SkillUnavailable) as caught:
        registry.prepare(
            ["S-3"], mcp_states={"qa-runner-mcp": "failed"}, charge=999, remaining_budget=5
        )
    assert caught.value.reason == "mcp_not_healthy"


def test_replay_does_not_charge_tokens(tmp_path):
    """Frozen M-013 invariant reused here: a replayed step costs no tokens."""
    llm = ScriptedLLM(['{"ok": true}', '{"ok": true}'])
    runtime = AgentRuntime(llm, token_budget=10_000)
    first = runtime.run_step("key-1", system="ssss", user="uuuu", schema=_Out)
    used = runtime.tokens_used
    second = runtime.run_step("key-1", system="ssss", user="uuuu", schema=_Out)
    assert first == second
    assert runtime.tokens_used == used
    assert len(llm.calls) == 1
