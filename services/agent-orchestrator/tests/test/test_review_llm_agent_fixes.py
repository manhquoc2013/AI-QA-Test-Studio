"""Regression oracles for the LLM/agents review findings (TRI-1797320297711-d3e5).

Each test names the finding it pins: M-01, M-02, M-03, M-04, M-05, M-06,
M-09, M-10, M-38.
"""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import BaseModel

from app.agents import keys
from app.agents.orchestrator import DONE, FAILED, DagStep, Orchestrator
from app.agents.reasoning_settings import read_override
from app.agents.runner_healer import RunnerHealer, _ResultPersisted
from app.agents.runtime import AgentRuntime, StepFailed, estimate_tokens
from app.api.events import WS_EVENT_NAMES
from app.llm.adapter import (
    LLMError,
    LLMHTTPError,
    LLMReply,
    OpenAICompatibleClient,
    ScriptedLLM,
    ToolCall,
    _parse_tool_calls,
)
from app.llm.factory import FallbackClient, LLMFactory
from app.mcp.tool_calling import qualified_name
from app.models.bindings import BINDINGS_KEY, PROVIDERS_KEY
from app.repository.repository import Repository
from app.security.secret_masker import mask_value
from app.settings.registry import SettingValueError, UnknownSettingKey
from app.settings.resolve import ScopeError, normalize_workspace_id
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate

ALLOW = {"id": "allow", "then": "allow", "tools": ["MCP-X:*"]}
ROLES = ("test_architect", "analyzer", "optimizer", "runner_healer", "orchestrator")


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


def _call() -> ToolCall:
    return ToolCall(id="c1", name=qualified_name("MCP-X", "ping"), arguments={})


# -- M-01: /healthz status validates fallback provider and secret refs --------


class _Store:
    def __init__(self, values: dict[str, Any]) -> None:
        self.values = values

    def resolve(self, *, key: str, scope: str, scope_id: str) -> SimpleNamespace:
        value = self.values.get(key)
        return SimpleNamespace(
            value=value,
            revision=1,
            is_set=key in self.values,
            source={"scope": "global", "scope_id": ""},
        )


def _provider(ident: str, *, enabled: bool = True, secret_ref: str = "env://QA_STUDIO_MODEL") -> dict:
    return {
        "id": ident,
        "name": ident,
        "kind": "openai_compatible",
        "base_url": "https://api.example.com/v1",
        "enabled": enabled,
        "secret_ref": secret_ref,
    }


def _bindings(fallback: dict | None, *, role: str = "test_architect") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in ROLES:
        entry: dict[str, Any] = {"provider_id": "p1", "model": "m1"}
        if name == role and fallback is not None:
            entry["fallback"] = fallback
        out[name] = entry
    return out


def test_m01_status_ready_with_valid_fallback() -> None:
    store = _Store(
        {
            PROVIDERS_KEY: [_provider("p1"), _provider("p2")],
            BINDINGS_KEY: _bindings({"provider_id": "p2", "model": "m2"}),
        }
    )
    status = LLMFactory(store).status()
    assert status["status"] == "ready", status
    assert status["missing_roles"] == []


@pytest.mark.parametrize(
    "providers,fallback",
    [
        ([_provider("p1"), _provider("p2", enabled=False)], {"provider_id": "p2", "model": "m2"}),
        ([_provider("p1")], {"provider_id": "ghost", "model": "m2"}),
        ([_provider("p1"), _provider("p2")], {"provider_id": "p2", "model": ""}),
        (
            [_provider("p1"), _provider("p2", secret_ref="not-a-ref")],
            {"provider_id": "p2", "model": "m2"},
        ),
    ],
)
def test_m01_status_rejects_invalid_fallback(providers: list[dict], fallback: dict) -> None:
    store = _Store({PROVIDERS_KEY: providers, BINDINGS_KEY: _bindings(fallback)})
    status = LLMFactory(store).status()
    assert status["status"] == "degraded", status
    assert "test_architect" in status["missing_roles"], status


def test_m01_status_rejects_malformed_primary_secret_ref() -> None:
    store = _Store(
        {
            PROVIDERS_KEY: [_provider("p1", secret_ref="bogus")],
            BINDINGS_KEY: _bindings(None),
        }
    )
    status = LLMFactory(store).status()
    assert status["status"] == "degraded"
    assert "test_architect" in status["missing_roles"]


# -- M-02: FallbackClient forwards model override ----------------------------


class _RecordingClient:
    supports_reasoning_effort = False

    def __init__(self, fail: Exception | None = None) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._fail = fail

    def complete(self, **kwargs: Any) -> str:
        self.calls.append(("complete", kwargs))
        if self._fail is not None:
            raise self._fail
        return "ok"

    def chat(self, **kwargs: Any) -> LLMReply:
        self.calls.append(("chat", kwargs))
        if self._fail is not None:
            raise self._fail
        return LLMReply(content="ok")


def test_m02_complete_forwards_model_override_primary_and_fallback() -> None:
    primary = _RecordingClient(fail=LLMHTTPError(503))
    fallback = _RecordingClient()
    client = FallbackClient(primary, fallback)  # type: ignore[arg-type]
    assert client.complete(system="s", user="u", model="override-model") == "ok"
    assert primary.calls[0][1]["model"] == "override-model"
    assert fallback.calls[0][1]["model"] == "override-model"


def test_m02_chat_forwards_model_override_primary_and_fallback() -> None:
    primary = _RecordingClient(fail=LLMHTTPError(503))
    fallback = _RecordingClient()
    client = FallbackClient(primary, fallback)  # type: ignore[arg-type]
    reply = client.chat(
        messages=[{"role": "user", "content": "hi"}],
        model="override-model",
        max_tokens=5,
    )
    assert reply.content == "ok"
    assert primary.calls[0][1]["model"] == "override-model"
    assert fallback.calls[0][1]["model"] == "override-model"


# -- M-03: OpenAICompatibleClient masks outbound payloads at egress ----------


class _Response:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


class _Opener:
    def __init__(self) -> None:
        self.bodies: list[dict[str, Any]] = []

    def open(self, request: Any, timeout: float | None = None) -> _Response:
        self.bodies.append(json.loads(request.data.decode("utf-8")))
        return _Response(
            json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode("utf-8")
        )


def test_m03_chat_and_complete_mask_secrets_but_keep_secret_refs() -> None:
    opener = _Opener()
    client = OpenAICompatibleClient(
        "https://llm.example/v1", "k", model="m", opener=opener
    )
    client.chat(
        messages=[
            {"role": "user", "content": "token=verysecretvalue"},
            {"role": "user", "content": {"$secret": "env://QA_SECRET_REF"}},
        ],
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "f",
                    "description": "password=hunter2-secret",
                    "parameters": {
                        "type": "object",
                        "properties": {"$secret": {"$secret": "keyring://svc/key"}},
                    },
                },
            }
        ],
    )
    client.complete(system="s", user="token=verysecretvalue")
    first = json.dumps(opener.bodies[0])
    assert "verysecretvalue" not in first
    assert "hunter2-secret" not in first
    assert "[REDACTED" in first
    assert opener.bodies[0]["messages"][1]["content"] == {"$secret": "env://QA_SECRET_REF"}
    assert opener.bodies[0]["tools"][0]["function"]["parameters"]["properties"]["$secret"] == {
        "$secret": "keyring://svc/key"
    }
    assert "verysecretvalue" not in json.dumps(opener.bodies[1])


# -- M-04: tool_defs + forced final costs, per-invocation ledger -------------


def _tool_round_tokens(*, max_tokens: int | None) -> tuple[int, list[Any]]:
    llm = ScriptedLLM(['{"ok": true}'])
    runtime = AgentRuntime(llm)
    runtime.run_step(
        "defs-step",
        system="sys",
        user="ping it",
        schema=_Out,
        max_tokens=max_tokens,
        mcp_servers=("MCP-X",),
        mcp_registry=_Registry(),
        mcp_rules=(ALLOW,),
    )
    return runtime.tokens_used, llm.chat_calls[0]["tools"]


def test_m04_tool_definitions_are_charged_to_the_step() -> None:
    with_tools, tools_sent = _tool_round_tokens(max_tokens=None)
    plain = AgentRuntime(ScriptedLLM(['{"ok": true}']))
    plain.run_step("plain-step", system="sys", user="ping it", schema=_Out)
    defs_tokens = estimate_tokens(json.dumps(mask_value(tools_sent), ensure_ascii=False))
    assert defs_tokens > 0
    assert with_tools == plain.tokens_used + defs_tokens


def test_m04_tool_definitions_participate_in_the_budget() -> None:
    plain = AgentRuntime(ScriptedLLM(['{"ok": true}']))
    plain.run_step("plain-step", system="sys", user="ping it", schema=_Out)
    runtime = AgentRuntime(ScriptedLLM(['{"ok": true}']), token_budget=plain.tokens_used + 1)
    with pytest.raises(StepFailed) as failed:
        runtime.run_step(
            "defs-budget",
            system="sys",
            user="ping it",
            schema=_Out,
            mcp_servers=("MCP-X",),
            mcp_registry=_Registry(),
            mcp_rules=(ALLOW,),
        )
    assert failed.value.reason == "budget_exceeded"


def _forced_final_tokens(max_tokens: int) -> int:
    llm = ScriptedLLM([LLMReply(tool_calls=(_call(),)), '{"ok": true}'])
    runtime = AgentRuntime(llm)
    runtime.run_step(
        f"forced-{max_tokens}",
        system="sys",
        user="ping it",
        schema=_Out,
        max_tokens=max_tokens,
        max_tool_rounds=1,
        mcp_servers=("MCP-X",),
        mcp_registry=_Registry(),
        mcp_rules=(ALLOW,),
    )
    return runtime.tokens_used


def test_m04_forced_final_call_charges_its_answer_ceiling() -> None:
    assert _forced_final_tokens(20) - _forced_final_tokens(10) == 20


def test_m04_tool_ledger_is_keyed_per_run_step_invocation() -> None:
    llm = ScriptedLLM(
        [
            LLMReply(tool_calls=(_call(),)),
            "not-json",
            LLMReply(tool_calls=(ToolCall(id="c2", name=_call().name, arguments={}),)),
            '{"ok": true}',
        ]
    )
    runtime = AgentRuntime(llm, max_retries=0)
    rule = {"id": "budget", "then": "allow", "tools": ["MCP-X:*"], "max_calls": 1}
    kwargs: dict[str, Any] = {
        "system": "sys",
        "user": "ping it",
        "schema": _Out,
        "mcp_servers": ("MCP-X",),
        "mcp_registry": _Registry(),
        "mcp_rules": (rule,),
    }
    with pytest.raises(StepFailed):
        runtime.run_step("same-step", **kwargs)
    result = runtime.run_step("same-step", **kwargs)
    assert result.ok is True
    assert [row["ok"] for row in runtime.tool_calls] == [True, True], runtime.tool_calls


# -- M-05: read_override narrows exceptions and normalises scope_id ----------


class _ScopeSettings:
    def __init__(self, level: str) -> None:
        self.level = level
        self.calls: list[tuple[str, str]] = []

    def resolve(self, *, key: str, scope: str, scope_id: str) -> SimpleNamespace:
        self.calls.append((scope, scope_id))
        if scope == "project":
            raise ScopeError("scope_unknown", "no such project")
        if scope == "workspace":
            return SimpleNamespace(
                value=self.level,
                revision=1,
                is_set=True,
                source={"scope": "workspace", "scope_id": scope_id},
            )
        raise UnknownSettingKey(key)


def test_m05_read_override_normalises_workspace_scope_id() -> None:
    settings = _ScopeSettings("low")
    raw = "D:\\Work\\Project-1\\"
    found = read_override(settings, project_id="P1", workspace_id=raw)
    assert found is not None
    assert found.scope == "workspace"
    assert found.scope_id == normalize_workspace_id(raw)
    assert found.level == "low"
    assert ("workspace", normalize_workspace_id(raw)) in settings.calls


def test_m05_read_override_does_not_swallow_unexpected_errors() -> None:
    class _Broken:
        def resolve(self, *, key: str, scope: str, scope_id: str) -> Any:
            raise RuntimeError("database is down")

    with pytest.raises(RuntimeError, match="database is down"):
        read_override(_Broken(), project_id="P1")


def test_m05_read_override_handles_expected_registry_errors() -> None:
    class _Missing:
        def resolve(self, *, key: str, scope: str, scope_id: str) -> Any:
            if scope == "global":
                raise SettingValueError(key, "bad stored value")
            raise UnknownSettingKey(key)

    assert read_override(_Missing(), project_id="P1", workspace_id="W1") is None


# -- M-06: healer retries only before persistence; masks + attempts ----------


class _CampaignRepo:
    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def record_case_result(self, **kwargs: Any) -> dict[str, Any]:
        self.records.append(kwargs)
        return {"run_id": kwargs["run_id"]}


def _healer(repo: Any) -> RunnerHealer:
    return RunnerHealer(
        repo,
        SimpleNamespace(root="."),
        runner_binary="runner",
        workspace_root=".",
    )


def test_m06_post_persist_failure_is_not_retried_and_masks_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _CampaignRepo()
    healer = _healer(repo)
    calls: list[str] = []

    def run_case(client: Any, campaign: dict, case_id: str) -> dict:
        calls.append(case_id)
        cause = RuntimeError("token=verysecretvalue")
        raise _ResultPersisted({"run_id": "RUN-1", "case_status": "HEALED"}, cause)

    monkeypatch.setattr(healer, "_run_case", run_case)
    row = healer._guarded_case(
        object(), {"project_id": "P1", "campaign_id": "C1"}, "TC-1"  # type: ignore[arg-type]
    )
    assert calls == ["TC-1"], "a failure after the row is persisted must not re-run"
    assert repo.records == []
    assert row["attempts"] == 1
    assert row["run_id"] == "RUN-1"
    assert "verysecretvalue" not in row["error"]
    assert "REDACTED" in row["error"]


def test_m06_pre_persist_failure_reports_attempts_and_masks_summary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _CampaignRepo()
    healer = _healer(repo)
    calls: list[str] = []

    def run_case(client: Any, campaign: dict, case_id: str) -> dict:
        calls.append(case_id)
        raise RuntimeError("token=verysecretvalue")

    monkeypatch.setattr(healer, "_run_case", run_case)
    row = healer._guarded_case(
        object(), {"project_id": "P1", "campaign_id": "C1"}, "TC-1"  # type: ignore[arg-type]
    )
    assert len(calls) == 2, "a failure before persistence is retried once"
    assert row["attempts"] == 2
    assert row["error"] is not None and "verysecretvalue" not in row["error"]
    assert len(repo.records) == 1
    summary = repo.records[0]["summary_text"]
    assert "verysecretvalue" not in summary
    assert "REDACTED" in summary


# -- M-09: identity digest is length-prefixed --------------------------------


def test_m09_identity_digest_cannot_be_forged_with_nul() -> None:
    one = keys.document_identity("P1", "a\x00b", "c")
    two = keys.document_identity("P1", "a", "b\x00c")
    assert one != two
    assert one == keys.document_identity("P1", "a\x00b", "c")


# -- M-10: malformed tool-call entries raise LLMError ------------------------


@pytest.mark.parametrize(
    "raw",
    [
        [None],
        ["not-an-object"],
        [{"function": "not-an-object"}],
        [{}],
        [{"function": {"name": "f", "arguments": "not-json"}}],
        [{"function": {"name": "f", "arguments": "[1, 2]"}}],
        [{"function": {"name": "f", "arguments": None}}],
    ],
)
def test_m10_malformed_tool_calls_raise_llm_error(raw: list[Any]) -> None:
    with pytest.raises(LLMError):
        _parse_tool_calls(raw)


def test_m10_tool_calls_non_list_payload_raises_llm_error() -> None:
    with pytest.raises(LLMError):
        _parse_tool_calls({"function": {"name": "f"}})


# -- M-38: resume requires a durable run and moves FAILED -> RUNNING --------


class _Bus:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict]] = []

    def publish(self, name: str, payload: Any = None) -> int:
        assert name in WS_EVENT_NAMES, name
        self.events.append((name, dict(payload or {})))
        return 1


@pytest.fixture
def orchestrator_env(tmp_path: Any):
    conn = open_connection(tmp_path / "orchestrator.db")
    initialize_schema(conn)
    migrate(conn)
    repository = Repository(conn)
    project = repository.create_project(name="Dự án orchestrator")
    try:
        yield repository, project, _Bus()
    finally:
        repository.close()
        conn.close()


def test_m38_resume_unknown_run_is_a_typed_lookup_error(orchestrator_env) -> None:
    repository, _project, bus = orchestrator_env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    plan = [DagStep(name="only", action=lambda key: {"key": key})]
    with pytest.raises(KeyError):
        orchestrator.resume("R-UNKNOWN", plan)
    assert repository.get_execution_run("R-UNKNOWN") == {}


def test_m38_resume_moves_failed_run_to_running(orchestrator_env) -> None:
    repository, project, bus = orchestrator_env
    orchestrator = Orchestrator(repository, runtime=None, events=bus)
    calls: list[int] = []

    def crash(_key: str) -> dict:
        raise RuntimeError("boom")

    first_plan = [DagStep(name="fails", action=crash)]
    first = orchestrator.run("R-FAILED", first_plan, project_id=project["project_id"])
    assert first.status == FAILED
    assert repository.get_execution_run("R-FAILED")["status"] == FAILED

    observed: list[str] = []

    def check(_key: str) -> dict:
        calls.append(1)
        observed.append(repository.get_execution_run("R-FAILED")["status"])
        return {"ok": True}

    report = orchestrator.resume("R-FAILED", [DagStep(name="fails", action=check)])
    assert report.status == DONE
    assert calls == [1]
    assert observed == ["RUNNING"]
    assert repository.get_execution_run("R-FAILED")["status"] == DONE
