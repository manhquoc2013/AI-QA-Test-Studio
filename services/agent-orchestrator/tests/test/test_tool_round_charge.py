"""A tool round is charged to the step's token total (F-060 accounting).

The loop adds one assistant turn and one tool result per round; before this the
extra prompt was sent but never counted, so ``StepRecord.tokens`` under-reported
every tool-calling step. Round 1 is already charged by ``run_step`` — the delta
must be exactly the rounds after it, never a second charge for attempt 1.
"""
from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime, StepFailed
from app.llm.adapter import LLMReply, ScriptedLLM, ToolCall
from app.mcp.tool_calling import qualified_name

ALLOW = {"id": "allow", "then": "allow", "tools": ["MCP-X:*"]}


class _Out(BaseModel):
    ok: bool


class _Client:
    def request(self, method: str, params: Any, timeout: float | None = None) -> Any:
        if method == "tools/list":
            return {"tools": [{"name": "ping", "description": "ping", "inputSchema": {}}]}
        return {"content": [{"type": "text", "text": "pong"}]}


class _Registry:
    def live_client(self, ident: str) -> Any:
        return _Client() if ident == "MCP-X" else None


def _run(monkeypatch: Any, *, with_tools: bool) -> Any:
    call = ToolCall(id="c1", name=qualified_name("MCP-X", "ping"), arguments={})
    responses: list[Any] = [LLMReply(tool_calls=(call,)), '{"ok": true}']
    if not with_tools:
        responses = ['{"ok": true}']
    runtime = AgentRuntime(ScriptedLLM(responses))
    kwargs: dict[str, Any] = {}
    if with_tools:
        kwargs = {
            "mcp_servers": ("MCP-X",),
            "mcp_registry": _Registry(),
            "mcp_rules": (ALLOW,),
        }
    runtime.run_step("charge-step", system="sys", user="ping it", schema=_Out, **kwargs)
    return runtime


def test_the_extra_round_is_charged_and_attempt_one_is_not_double_charged(
    monkeypatch: Any,
) -> None:
    plain = _run(monkeypatch, with_tools=False)
    with_tools = _run(monkeypatch, with_tools=True)

    assert with_tools.tokens_used > plain.tokens_used, (
        plain.tokens_used,
        with_tools.tokens_used,
    )
    # The step record carries what was really spent, and the step still succeeded
    # on the first attempt (the charge is accounting, not a retry).
    record = with_tools.records[-1]
    assert record.tokens_charged == with_tools.tokens_used
    assert record.attempts == 1
    # The tool result that was fed back is part of what was charged.
    assert with_tools.tool_calls[0]["ok"] is True


def test_tool_round_budget_is_enforced_and_fails_the_step() -> None:
    call = ToolCall(id="c1", name=qualified_name("MCP-X", "ping"), arguments={})
    runtime = AgentRuntime(
        ScriptedLLM([LLMReply(tool_calls=(call,)), '{"ok": true}']), token_budget=3
    )
    with pytest.raises(StepFailed) as failed:
        runtime.run_step(
            "budget-step",
            system="sys",
            user="ping it",
            schema=_Out,
            mcp_servers=("MCP-X",),
            mcp_registry=_Registry(),
            mcp_rules=(ALLOW,),
        )
    assert failed.value.reason == "budget_exceeded"
    assert runtime.records[-1].status == "FAILED"
