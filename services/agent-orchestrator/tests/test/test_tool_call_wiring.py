"""MCP production wiring: the run-scoped registry/settings pair must reach the step.

The tool-calling loop (``AgentRuntime._complete_with_tools``) and the audit row
(``tool_calling.record_call``) are only half a feature: a step that is never told
which server it may call can only answer in text. Three seams are pinned here, and
none of them needs a model or a child process:

* ``TestArchitect`` forwards ``MCP_DOCUMENT_SERVERS`` (the document step may read
  the page through markitdown) plus the **global** MCP policy rules it read from
  ``settings`` — per step, never cached;
* ``BrowserCoderAgent`` forwards ``MCP_BROWSER_SERVERS`` the same way;
* constructed **without** a registry both forward ``mcp_servers=()`` and the
  runtime is handed no tool at all — the default-deny path (a real
  ``AgentRuntime`` is asked for its offered tools, not just the agent's kwargs);
* ``Orchestrator.mcp_binding()`` is the dict a composition root splats into the
  agents it builds, so one run-scoped binding cannot be forgotten at one seam.

Each agent's own kwargs are the contract: the test records ``run_step`` and
inspects what production actually passes, so a refactor that moves the wiring
cannot silently drop it.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel

from app.agents.orchestrator import Orchestrator
from app.agents.runtime import AgentRuntime
from app.agents.test_architect import TestArchitect
from app.browser.browser_coder import BindingPlan, BrowserCoderAgent
from app.llm.adapter import ScriptedLLM
from app.mcp.policy import rules_of
from app.schemas.sop_models import SopArtifact, TestCase, TestStep

#: The stored ``mcp.policy`` value both agents must read as the global scope.
POLICY: dict[str, Any] = {
    "version": 1,
    "rules": [
        {"id": "allow-markitdown", "then": "allow", "tools": ["MCP-MARKITDOWN:*"]},
        {"id": "allow-playwright", "then": "allow", "tools": ["MCP-PLAYWRIGHT:*"]},
    ],
}

#: A reduced a11y snapshot: one node is enough for the bind step to call the model.
SNAPSHOT = {
    "nodes": [
        {"ref": "[e1]", "role": "button", "name": "Sign in"},
        {"ref": "[e2]", "role": "textbox", "name": "Email"},
    ]
}

MCP_KEYS = ("mcp_servers", "mcp_registry", "mcp_rules", "mcp_role")


class _SettingsStore:
    """Duck-typed settings store: ``resolve`` is all ``read_policy`` needs."""

    def __init__(self, value: dict[str, Any], revision: int = 3) -> None:
        self.value = value
        self.revision = revision
        self.resolved: list[dict[str, Any]] = []

    def resolve(self, *, key: str, scope: str, scope_id: str) -> SimpleNamespace:
        self.resolved.append({"key": key, "scope": scope, "scope_id": scope_id})
        return SimpleNamespace(value=self.value, revision=self.revision)


class _RecordingRuntime:
    """Stands in for ``AgentRuntime``: records the kwargs, returns the script."""

    def __init__(self, reply: Any) -> None:
        self.reply = reply
        self.calls: list[dict[str, Any]] = []

    def run_step(self, *args: Any, **kwargs: Any) -> Any:
        self.calls.append({"args": args, "kwargs": kwargs})
        return self.reply


class _RecordingRepository:
    """The two persistence seams the agents use, recorded instead of written."""

    def __init__(self) -> None:
        self.saved: list[Any] = []
        self.bindings: list[dict[str, Any]] = []

    def save_artifact(self, artifact: Any) -> None:
        self.saved.append(artifact)

    def update_case_binding(
        self, case_id: str, *, payload: dict[str, Any], binding_status: str, script_path: str | None
    ) -> None:
        self.bindings.append(
            {
                "case_id": case_id,
                "payload": payload,
                "binding_status": binding_status,
                "script_path": script_path,
            }
        )


class _Binding:
    def __init__(self, snapshot: dict[str, Any]) -> None:
        self._snapshot = snapshot

    def snapshot(self, url: str) -> dict[str, Any]:
        return self._snapshot


class _Out(BaseModel):
    ok: bool


def _case() -> TestCase:
    return TestCase(
        case_id="TC-1",
        title="Sign in",
        objective="Sign in with an email",
        test_type="functional",
        priority="High",
        steps=[TestStep(step_no=1, action="click", expected_result="clicked")],
    )


def _empty_artifact() -> SopArtifact:
    """A batch with no new cases: the document loop breaks before any save."""
    return SopArtifact(sop_version="1.0", project_id="proj-1", stories=[])


# -- TestArchitect -----------------------------------------------------------


def test_the_document_step_forwards_markitdown_registry_and_global_rules() -> None:
    registry = object()
    settings = _SettingsStore(POLICY)
    runtime = _RecordingRuntime(_empty_artifact())

    agent = TestArchitect(
        runtime, _RecordingRepository(), mcp_registry=registry, settings=settings  # type: ignore[arg-type]
    )
    agent.generate_from_document("proj-1", "Spec", "The page must be readable.")

    assert len(runtime.calls) == 1, runtime.calls
    kwargs = runtime.calls[0]["kwargs"]
    assert kwargs["mcp_servers"] == ("MCP-MARKITDOWN",)
    assert kwargs["mcp_registry"] is registry
    assert kwargs["mcp_role"] == "test_architect"
    # The rules are the validated global policy, read through the settings store.
    expected = tuple(rules_of(POLICY))
    assert kwargs["mcp_rules"] == expected
    assert expected and expected[0]["id"] == "allow-markitdown"
    assert settings.resolved[-1] == {"key": "mcp.policy", "scope": "global", "scope_id": ""}


def test_the_rules_are_re_read_per_step_not_cached() -> None:
    settings = _SettingsStore(POLICY)
    runtime = _RecordingRuntime(_empty_artifact())
    agent = TestArchitect(
        runtime, _RecordingRepository(), mcp_registry=object(), settings=settings  # type: ignore[arg-type]
    )

    agent.generate_from_document("proj-1", "Spec", "first")
    settings.value = {"version": 1, "rules": []}
    agent.generate_from_document("proj-1", "Spec", "second")

    assert runtime.calls[0]["kwargs"]["mcp_rules"] == tuple(rules_of(POLICY))
    # A policy edit applies to the next batch: deny-all forwards an empty rule list.
    assert runtime.calls[1]["kwargs"]["mcp_rules"] == ()


# -- BrowserCoderAgent -------------------------------------------------------


def test_the_bind_step_forwards_playwright_registry_and_global_rules() -> None:
    registry = object()
    settings = _SettingsStore(POLICY)
    runtime = _RecordingRuntime(BindingPlan(elements=[], missing=["no match"]))
    repository = _RecordingRepository()

    agent = BrowserCoderAgent(
        runtime=runtime,  # type: ignore[arg-type]
        binding=_Binding(SNAPSHOT),  # type: ignore[arg-type]
        repository=repository,  # type: ignore[arg-type]
        mcp_registry=registry,
        settings=settings,
    )
    outcome = agent.bind_case(_case(), project_id="proj-1", url="https://example.test/login")

    assert outcome.missing_reasons == ["no match"]
    assert len(runtime.calls) == 1, runtime.calls
    kwargs = runtime.calls[0]["kwargs"]
    assert kwargs["mcp_servers"] == ("MCP-PLAYWRIGHT",)
    assert kwargs["mcp_registry"] is registry
    assert kwargs["mcp_role"] == "browser_coder"
    assert kwargs["mcp_rules"] == tuple(rules_of(POLICY))
    assert settings.resolved[-1] == {"key": "mcp.policy", "scope": "global", "scope_id": ""}


# -- the default-deny path ---------------------------------------------------


def test_without_a_registry_both_agents_forward_no_server_and_no_tools_are_offered() -> None:
    doc_runtime = _RecordingRuntime(_empty_artifact())
    TestArchitect(doc_runtime, _RecordingRepository()).generate_from_document(  # type: ignore[arg-type]
        "proj-1", "Spec", "text"
    )
    bind_runtime = _RecordingRuntime(BindingPlan(elements=[], missing=["no snapshot"]))
    BrowserCoderAgent(
        runtime=bind_runtime,  # type: ignore[arg-type]
        binding=_Binding(SNAPSHOT),  # type: ignore[arg-type]
        repository=_RecordingRepository(),  # type: ignore[arg-type]
    ).bind_case(_case(), project_id="proj-1", url="https://example.test/login")

    for call in (doc_runtime.calls[0], bind_runtime.calls[0]):
        kwargs = call["kwargs"]
        assert kwargs["mcp_servers"] == ()
        assert kwargs["mcp_registry"] is None
        assert kwargs["mcp_rules"] == ()  # no settings store ⇒ no rules ⇒ deny

    # What the agents forwarded, handed to a real runtime: no tool is offered.
    llm = ScriptedLLM(['{"ok": true}'])
    real = AgentRuntime(llm)
    forwarded = doc_runtime.calls[0]["kwargs"]
    real.run_step(
        "wiring:no-tools",
        system="sys",
        user="answer in text",
        schema=_Out,
        **{key: forwarded[key] for key in MCP_KEYS},
    )
    assert llm.chat_calls[-1]["tools"] == []
    assert real.tool_calls == []


# -- the composition root ----------------------------------------------------


def test_an_orchestrator_binding_splats_into_the_agents_it_builds() -> None:
    registry = object()
    settings = _SettingsStore(POLICY)
    orchestrator = Orchestrator(
        repository=object(), mcp_registry=registry, settings=settings
    )

    binding = orchestrator.mcp_binding()

    assert binding == {"mcp_registry": registry, "settings": settings}
    assert orchestrator.mcp_registry is registry
    assert orchestrator.settings is settings

    # The dict is exactly the keyword set both agents accept.
    runtime = _RecordingRuntime(_empty_artifact())
    TestArchitect(runtime, _RecordingRepository(), **binding).generate_from_document(  # type: ignore[arg-type]
        "proj-9", "Spec", "text"
    )
    assert runtime.calls[0]["kwargs"]["mcp_servers"] == ("MCP-MARKITDOWN",)
    assert runtime.calls[0]["kwargs"]["mcp_registry"] is registry


def test_an_orchestrator_without_a_binding_splats_into_the_default_deny_path() -> None:
    orchestrator = Orchestrator(repository=object())

    assert orchestrator.mcp_binding() == {"mcp_registry": None, "settings": None}

    runtime = _RecordingRuntime(BindingPlan(elements=[], missing=["unbound"]))
    agent = BrowserCoderAgent(
        runtime=runtime,  # type: ignore[arg-type]
        binding=_Binding(SNAPSHOT),  # type: ignore[arg-type]
        repository=_RecordingRepository(),  # type: ignore[arg-type]
        **orchestrator.mcp_binding(),
    )
    agent.bind_case(_case(), project_id="proj-1", url="https://example.test/login")
    assert runtime.calls[0]["kwargs"]["mcp_servers"] == ()


# -- review regressions: masking, ledger, healer/analyzer hardening ----------


class _SecretClient:
    def request(self, method: str, params: Any, timeout: float | None = None) -> Any:
        if method == "tools/list":
            return {
                "tools": [
                    {
                        "name": "ping",
                        "description": "uses password=supersecret",
                        "inputSchema": {"type": "object", "properties": {}},
                    }
                ]
            }
        return {"content": [{"type": "text", "text": "token=abcdef123456"}]}


class _SecretRegistry:
    def __init__(self, ident: str) -> None:
        self.ident = ident

    def live_client(self, ident: str) -> Any:
        return _SecretClient() if ident == self.ident else None


def _tool_rule(ident: str, **extra: Any) -> dict[str, Any]:
    return {"id": "allow", "then": "allow", "tools": [f"{ident}:*"], **extra}


def test_the_tool_loop_masks_outbound_messages_and_tool_definitions() -> None:
    import json

    from app.llm.adapter import LLMReply, ScriptedLLM, ToolCall
    from app.mcp.tool_calling import qualified_name

    call = ToolCall(
        id="c1",
        name=qualified_name("MCP-S", "ping"),
        arguments={"password": "hunter2-secret", "q": "Bearer abc.def.ghi"},
    )
    llm = ScriptedLLM([LLMReply(tool_calls=(call,)), LLMReply(content='{"ok": true}')])
    runtime = AgentRuntime(llm)
    runtime.run_step(
        "mask-step",
        system="sys",
        user="token=mysecretvalue",
        schema=_Out,
        mcp_servers=("MCP-S",),
        mcp_registry=_SecretRegistry("MCP-S"),  # type: ignore[arg-type]
        mcp_rules=(_tool_rule("MCP-S"),),
    )

    outbound = json.dumps(llm.chat_calls, ensure_ascii=False)
    for secret in ("hunter2-secret", "supersecret", "abcdef123456", "mysecretvalue"):
        assert secret not in outbound, f"secret leaked outbound: {secret}"
    assert "REDACTED_API_KEY" in outbound
    assert "hunter2-secret" not in json.dumps(runtime.tool_calls)
    description = llm.chat_calls[-1]["tools"][0]["function"]["description"]
    assert "uses" in description and "REDACTED_PASSWORD" in description


def test_the_tool_loop_passes_a_ledger_so_max_calls_is_enforced() -> None:
    from app.llm.adapter import LLMReply, ScriptedLLM, ToolCall
    from app.mcp.tool_calling import qualified_name

    name = qualified_name("MCP-S", "ping")
    calls = (
        ToolCall(id="c1", name=name, arguments={}),
        ToolCall(id="c2", name=name, arguments={}),
    )
    llm = ScriptedLLM([LLMReply(tool_calls=calls), LLMReply(content='{"ok": true}')])
    runtime = AgentRuntime(llm)
    runtime.run_step(
        "ledger-step",
        system="sys",
        user="u",
        schema=_Out,
        mcp_servers=("MCP-S",),
        mcp_registry=_SecretRegistry("MCP-S"),  # type: ignore[arg-type]
        mcp_rules=(_tool_rule("MCP-S", max_calls=1),),
    )

    assert runtime.tool_calls[0]["ok"] is True
    assert runtime.tool_calls[1]["ok"] is False
    assert runtime.tool_calls[1]["reason"] == "max_calls"


def test_runner_healer_rejects_malformed_candidates_and_hardened_diffs() -> None:
    from app.agents.runner_healer import RunnerHealer, _diff_is_safe

    valid = {
        "confidence": 0.9,
        "old_selector": "#a",
        "new_selector": "#b",
        "file_path": "pom/login.py",
        "old_source": 'X = "#a"\n',
        "new_source": 'X = "#b"\n',
    }
    assert RunnerHealer._valid_candidate(valid) == valid
    missing = dict(valid)
    del missing["new_selector"]
    assert RunnerHealer._valid_candidate(missing) is None
    assert RunnerHealer._valid_candidate({**valid, "confidence": "high"}) is None
    assert RunnerHealer._valid_candidate({**valid, "confidence": 1.2}) is None
    assert RunnerHealer._valid_candidate({**valid, "old_selector": 5}) is None
    assert not _diff_is_safe('X = "#a"\n', 'X = "#b"; import os\n')
    assert not _diff_is_safe('X = "#a"\n', 'X = "#b" + "\\x5f\\x5f"\n')


def test_analyzer_reason_skips_metadata_and_prefers_error_lines() -> None:
    from app.agents.analyzer import Analyzer

    log = (
        "run_id=R1\ncase_id=TC-1\nexit_code=1\ntimed_out=False\n"
        "--- stdout_tail ---\ninfo line\n--- stderr_tail ---\n"
        "AssertionError: expected 1 but got 2\n"
    )
    assert Analyzer._reason(log) == "AssertionError: expected 1 but got 2"
