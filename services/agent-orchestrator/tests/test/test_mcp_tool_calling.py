"""Model-driven MCP tool calling: the wire shape, the per-step scope, the loop.

Three pins, in the order the request asked for them:

* the adapter sends ``tools`` and parses ``tool_calls`` back (one OpenAI-shaped
  turn), while ``complete`` keeps the text-only surface every old caller uses;
* a step is offered only the tools of the servers it names — an idle server is
  never even asked for ``tools/list`` — and every call still passes the policy
  gate before it reaches the gateway;
* ``run_step`` loops: a tool call is executed, its result is fed back as a
  ``tool`` message, and the loop is bounded.
"""
from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import BaseModel

from app.agents.runtime import AgentRuntime
from app.llm.adapter import (
    LLMHTTPError,
    LLMReply,
    OpenAICompatibleClient,
    ScriptedLLM,
    ToolCall,
)
from app.llm.factory import FallbackClient
from app.mcp.tool_calling import execute, qualified_name, tool_definitions

ALLOW_PLAYWRIGHT = {"id": "allow-browser", "then": "allow", "tools": ["MCP-PLAYWRIGHT:*"]}
DENY_NAVIGATE = {"id": "deny-nav", "then": "deny", "tools": ["MCP-PLAYWRIGHT:browser_navigate"]}


class _Out(BaseModel):
    ok: bool


class _StubClient:
    """One live child: answers ``tools/list`` and ``tools/call``, records traffic."""

    def __init__(self, tools: list[dict[str, Any]], result: Any = None) -> None:
        self.tools = tools
        self.result = result if result is not None else {"content": [{"type": "text", "text": "navigated"}]}
        self.calls: list[tuple[str, Any]] = []

    def request(self, method: str, params: Any, timeout: float | None = None) -> Any:
        self.calls.append((method, params))
        if method == "tools/list":
            return {"tools": self.tools}
        if method == "tools/call":
            return self.result
        return {}


class _Registry:
    def __init__(self, clients: dict[str, Any]) -> None:
        self._clients = dict(clients)

    def live_client(self, ident: str) -> Any:
        return self._clients.get(ident)


def _navigate_tool() -> dict[str, Any]:
    return {
        "name": "browser_navigate",
        "description": "Mở một URL",
        "inputSchema": {"type": "object", "properties": {"url": {"type": "string"}}},
    }


class _Opener:
    """Captures the request body and replays one JSON response."""

    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.payloads: list[dict[str, Any]] = []

    def open(self, request: Any, timeout: float | None = None) -> Any:
        self.payloads.append(json.loads(request.data.decode("utf-8")))
        return _Response(self.response)


class _Response:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *_exc: object) -> None:
        return None


# -- the adapter -------------------------------------------------------------


def test_chat_sends_tools_and_parses_tool_calls() -> None:
    opener = _Opener(
        {
            "choices": [
                {
                    "message": {
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "c1",
                                "type": "function",
                                "function": {
                                    "name": "MCP-PLAYWRIGHT__browser_navigate",
                                    "arguments": '{"url": "https://example.test"}',
                                },
                            }
                        ],
                    }
                }
            ]
        }
    )
    client = OpenAICompatibleClient(
        base_url="https://llm.test/v1", api_key="k", model="m", opener=opener
    )
    tool = {"type": "function", "function": {"name": "MCP-PLAYWRIGHT__browser_navigate"}}

    reply = client.chat(
        messages=[{"role": "user", "content": "mở trang"}], tools=[tool]
    )

    assert opener.payloads[0]["tools"] == [tool]
    assert opener.payloads[0]["tool_choice"] == "auto"
    assert reply.tool_calls == (
        ToolCall(
            id="c1",
            name="MCP-PLAYWRIGHT__browser_navigate",
            arguments={"url": "https://example.test"},
        ),
    )


def test_complete_still_sends_no_tools() -> None:
    opener = _Opener({"choices": [{"message": {"content": '{"ok": true}'}}]})
    client = OpenAICompatibleClient(
        base_url="https://llm.test/v1", api_key="k", model="m", opener=opener
    )

    assert client.complete(system="s", user="u") == '{"ok": true}'
    assert "tools" not in opener.payloads[0]


# -- what a step may offer ---------------------------------------------------


def test_only_the_named_servers_tools_are_offered() -> None:
    playwright = _StubClient([_navigate_tool()])
    markitdown = _StubClient([{"name": "convert_to_markdown", "inputSchema": {}}])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright, "MCP-MARKITDOWN": markitdown})

    definitions = tool_definitions(
        registry, ("MCP-PLAYWRIGHT",), rules=[ALLOW_PLAYWRIGHT]
    )

    assert [item["function"]["name"] for item in definitions] == [
        qualified_name("MCP-PLAYWRIGHT", "browser_navigate")
    ]
    # The server the step did not name is never asked, so it costs no schema tokens.
    assert markitdown.calls == []


def test_a_policy_denied_tool_is_not_offered() -> None:
    playwright = _StubClient([_navigate_tool()])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright})

    assert tool_definitions(
        registry, ("MCP-PLAYWRIGHT",), rules=[ALLOW_PLAYWRIGHT, DENY_NAVIGATE]
    ) == ()

    outcome = execute(
        registry,
        qualified_name("MCP-PLAYWRIGHT", "browser_navigate"),
        {"url": "https://example.test"},
        rules=[ALLOW_PLAYWRIGHT, DENY_NAVIGATE],
    )
    assert outcome["ok"] is False, outcome
    assert [call for call in playwright.calls if call[0] == "tools/call"] == []


def test_an_allowed_call_goes_through_the_gateway() -> None:
    playwright = _StubClient([_navigate_tool()])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright})

    outcome = execute(
        registry,
        qualified_name("MCP-PLAYWRIGHT", "browser_navigate"),
        {"url": "https://example.test"},
        rules=[ALLOW_PLAYWRIGHT],
    )

    assert outcome["ok"] is True, outcome
    assert playwright.calls[-1] == (
        "tools/call",
        {"name": "browser_navigate", "arguments": {"url": "https://example.test"}},
    )
    assert outcome["result"]["content"][0]["text"] == "navigated"


def test_an_unknown_qualified_name_is_refused_before_the_child() -> None:
    playwright = _StubClient([_navigate_tool()])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright})

    assert execute(registry, "not-a-tool", {}, rules=[ALLOW_PLAYWRIGHT]) == {
        "ok": False,
        "reason": "unknown_tool",
    }
    assert playwright.calls == []


# -- the loop ----------------------------------------------------------------


def test_the_step_runs_the_tool_then_answers() -> None:
    playwright = _StubClient([_navigate_tool()])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright, "MCP-MARKITDOWN": _StubClient([])})
    llm = ScriptedLLM(
        [
            LLMReply(
                tool_calls=(
                    ToolCall(
                        id="c1",
                        name=qualified_name("MCP-PLAYWRIGHT", "browser_navigate"),
                        arguments={"url": "https://example.test"},
                    ),
                )
            ),
            '{"ok": true}',
        ]
    )
    runtime = AgentRuntime(llm)

    model = runtime.run_step(
        "browse-step",
        system="sys",
        user="mở trang example.test",
        schema=_Out,
        mcp_servers=("MCP-PLAYWRIGHT",),
        mcp_registry=registry,
        mcp_rules=(ALLOW_PLAYWRIGHT,),
    )

    assert model.ok is True
    # Only the step's own server was described to the model.
    offered = [item["function"]["name"] for item in llm.chat_calls[0]["tools"]]
    assert offered == ["MCP-PLAYWRIGHT__browser_navigate"], offered
    # The child was actually asked, and the model was told what came back.
    assert [call[0] for call in playwright.calls] == ["tools/list", "tools/call"]
    fed_back = [row for row in llm.chat_calls[1]["messages"] if row.get("role") == "tool"]
    assert fed_back and fed_back[0]["tool_call_id"] == "c1"
    assert "navigated" in fed_back[0]["content"]
    assert runtime.tool_calls == [
        {
            "step_key": "browse-step",
            "round": 1,
            "tool": "MCP-PLAYWRIGHT__browser_navigate",
            "arguments": {"url": "https://example.test"},
            "ok": True,
            "reason": None,
        }
    ]


def test_a_step_that_names_no_server_offers_no_tools() -> None:
    playwright = _StubClient([_navigate_tool()])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright})
    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm)

    runtime.run_step("plain-step", system="sys", user="chỉ trả lời", schema=_Out, mcp_registry=registry)

    assert llm.chat_calls[0]["tools"] == []
    assert playwright.calls == []
    assert runtime.tool_calls == []


def test_the_loop_stops_asking_after_the_bound() -> None:
    playwright = _StubClient([_navigate_tool()])
    registry = _Registry({"MCP-PLAYWRIGHT": playwright})
    call = ToolCall(id="c1", name="MCP-PLAYWRIGHT__browser_navigate", arguments={})
    llm = ScriptedLLM(
        [LLMReply(tool_calls=(call,)), LLMReply(tool_calls=(call,)), '{"ok": true}']
    )
    runtime = AgentRuntime(llm)

    model = runtime.run_step(
        "bounded-step",
        system="sys",
        user="lặp",
        schema=_Out,
        mcp_servers=("MCP-PLAYWRIGHT",),
        mcp_registry=registry,
        mcp_rules=(ALLOW_PLAYWRIGHT,),
        max_tool_rounds=2,
    )

    assert model.ok is True
    # Last turn carries no tools, which is what forces an answer.
    assert llm.chat_calls[-1]["tools"] == []
    assert len(runtime.tool_calls) == 2


@pytest.mark.parametrize("name", ["MCP-PLAYWRIGHT__", "__browser_navigate", ""])
def test_a_call_without_a_usable_name_is_refused(name: str) -> None:
    registry = _Registry({"MCP-PLAYWRIGHT": _StubClient([_navigate_tool()])})
    assert execute(registry, name, {}, rules=[ALLOW_PLAYWRIGHT])["ok"] is False


class _DownClient:
    """A provider that answers 503 on every surface."""

    def complete(self, **_kwargs: Any) -> str:
        raise LLMHTTPError(503)

    def chat(self, **_kwargs: Any) -> LLMReply:
        raise LLMHTTPError(503)


def test_the_fallback_client_forwards_a_tool_turn() -> None:
    fallback = ScriptedLLM([LLMReply(tool_calls=(ToolCall(id="c1", name="x", arguments={}),))])
    client = FallbackClient(_DownClient(), fallback)
    tool = {"type": "function", "function": {"name": "x"}}

    reply = client.chat(messages=[{"role": "user", "content": "u"}], tools=[tool])

    assert reply.tool_calls[0].name == "x"
    assert fallback.chat_calls[0]["tools"] == [tool]
