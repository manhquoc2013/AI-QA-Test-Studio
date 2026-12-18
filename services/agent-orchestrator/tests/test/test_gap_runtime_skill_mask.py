"""Gap tests (full-system-review-20261217): skill prompts stay masked before the LLM.

Regression for the zero-leak outbound rule (MASTER_SPECIFICATION.md §7.1 / ADR-006):
the prompt appended by skill selection is part of the system text sent to the model,
so any credential literal in it must reach the client only as a placeholder.
"""
from __future__ import annotations

import json
from types import SimpleNamespace

from pydantic import BaseModel

from app.agents.runtime import AgentRuntime
from app.llm.adapter import ScriptedLLM
from app.security.secret_masker import API_KEY, PASSWORD


class _Out(BaseModel):
    ok: bool = True


def test_skill_prompt_appended_to_system_is_masked_before_llm(monkeypatch):
    raw_password = "hunter2-" + "skillsecret"
    raw_api_key = "sk-" + "skill-" + "abcdef0123456789"
    prompt = f"Use credentials password={raw_password} api_key={raw_api_key}"

    def fake_select(self, *args, **kwargs):
        return SimpleNamespace(prompt=prompt, selected=[])

    monkeypatch.setattr(AgentRuntime, "_select_skills", fake_select)
    llm = ScriptedLLM([json.dumps({"ok": True})])
    runtime = AgentRuntime(llm, max_retries=1)
    runtime.run_step(
        "gap-skill-mask",
        system="system prompt",
        user="run the step",
        schema=_Out,
        skills=["skill-x"],
    )
    assert len(llm.calls) == 1
    sent_system = llm.calls[0]["system"]
    assert raw_password not in sent_system
    assert raw_api_key not in sent_system
    assert PASSWORD in sent_system
    assert API_KEY in sent_system
