"""Wave-1 acceptance oracle for M-017/F-063 — enforcement and explainability.

Every test names the criterion it grades (F-063-AC-1..AC-7). No test carries a
skip or xfail marker: the developer landed the behaviour, so each one executes
for real. Map: ``docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w1.md``.

The frozen seed oracle ``tests/test/test_reasoning_complexity.py`` keeps grading
the payload shape for a non-declaring client; this file adds the declaring-client
half, the ceiling arithmetic, the per-attempt trail and the preview route.
"""
from __future__ import annotations

import importlib
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.complexity import LEVELS, MAX_TOKENS_MULTIPLIER, decide_effort
from app.agents.runtime import AgentRuntime, StepFailed, estimate_tokens
from app.api.server import create_app
from app.mcp.connection_keys import MCP_SETTING_KEYS
from app.models.model_keys import MODEL_SETTING_KEYS
from app.storage import open_connection

REASONS = {
    "auto_complexity",
    "retry_escalation",
    "override_global",
    "override_workspace",
    "override_project",
    "kill_switch",
    "profile_clamp",
}

_REASONING_MODULES = (
    "app.agents.reasoning_settings",
    "app.agents.reasoning",
    "app.agents.effort_policy",
    "app.reasoning.keys",
    "app.models.reasoning_keys",
    "app.settings.reasoning_keys",
)


class _Out(BaseModel):
    answer: str


class _Recorder:
    """Declares whether it accepts reasoning_effort; records every payload."""

    def __init__(self, replies: list[str], *, supports: bool = True) -> None:
        self.calls: list[dict[str, Any]] = []
        self._replies = list(replies)
        if supports:
            self.supports_reasoning_effort = True

    def complete(self, **kwargs: Any) -> str:
        self.calls.append(dict(kwargs))
        return self._replies.pop(0)


class _DeclaredRecorder(_Recorder):
    """A client that declares the exact set of effort levels it accepts."""

    def __init__(self, replies: list[str], declared: set[str]) -> None:
        super().__init__(replies, supports=True)
        # DR-01 OD-1 names the declared set; accept both spellings the design may use.
        self.supported_efforts = frozenset(declared)
        self.supported_reasoning_efforts = frozenset(declared)
        self.reasoning_efforts = frozenset(declared)


def _reasoning_keys() -> tuple[Any, ...]:
    for name in _REASONING_MODULES:
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue
        keys = getattr(module, "REASONING_SETTING_KEYS", None)
        if keys is not None:
            return tuple(keys)
    pytest.fail(
        f"no module exposes REASONING_SETTING_KEYS (looked in {_REASONING_MODULES})",
        pytrace=False,
    )


def _reasoning_symbol(name: str) -> Any:
    for module_name in _REASONING_MODULES:
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        symbol = getattr(module, name, None)
        if symbol is not None:
            return symbol
    pytest.fail(f"no reasoning module exposes {name} (F-063-AC-6 names it)", pytrace=False)


def _field(record: Any, name: str) -> Any:
    if hasattr(record, name):
        return getattr(record, name)
    if isinstance(record, dict) and name in record:
        return record[name]
    pytest.fail(f"trail record has no {name!r} field: {record!r}", pytrace=False)


def _assert_failed_reason(exc: StepFailed, expected: str) -> None:
    reason = getattr(exc, "reason", None)
    assert reason == expected or expected in str(exc), (reason, str(exc))


# --------------------------------------------------------------------------- AC-1


def test_f063_ac1_unsupported_provider_payload_has_no_effort_field() -> None:
    """F-063-AC-1: no declared support -> the payload never carries reasoning_effort."""
    llm = _Recorder(['{"answer": "ok"}'], supports=False)
    AgentRuntime(llm).run_step("quick.answer", system="s", user="u", schema=_Out)
    payload = llm.calls[0]
    assert "reasoning_effort" not in payload, payload
    assert set(payload) == {"system", "user", "max_tokens"}, payload


def test_f063_ac1_supporting_provider_receives_the_decided_effort() -> None:
    """F-063-AC-1: a declaring client gets exactly the decided effort."""
    llm = _Recorder(['{"answer": "ok"}'], supports=True)
    runtime = AgentRuntime(llm)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    payload = llm.calls[0]
    assert "reasoning_effort" in payload, payload
    assert payload["reasoning_effort"] in LEVELS
    assert payload["reasoning_effort"] == runtime.reasoning_decisions[0][1]


# --------------------------------------------------------------------------- AC-2


def test_f063_ac2_remap_picks_highest_supported_at_or_below_level() -> None:
    """F-063-AC-2: level high against {low, medium} is sent as medium."""
    decision = decide_effort(
        system="x" * 12000,
        user="",
        task_class="healing",
        retry_count=2,
        supported=frozenset({"low", "medium"}),
    )
    assert decision.level == "high", decision
    assert decision.effort == "medium", decision


def test_f063_ac2_runtime_sends_the_remapped_effort() -> None:
    """F-063-AC-2: the runtime applies that remap to the wire payload."""
    # level medium (healing 14 + prompt 30) against a client that only accepts
    # {minimal, low}: the highest supported level at or below medium is low.
    llm = _DeclaredRecorder(['{"answer": "ok"}'], declared={"minimal", "low"})
    AgentRuntime(llm).run_step("healing.plan", system="", user="x" * 12000, schema=_Out)
    assert llm.calls[0]["reasoning_effort"] == "low", llm.calls[0]


def test_f063_ac2_ladder_below_and_above_the_declared_set() -> None:
    """F-063-AC-2: no supported level <= level -> lowest supported; else the next one down."""
    high_floor = set()
    for supported, task_class, retry, prompt in (
        (frozenset({"minimal", "high"}), "analysis", 0, 16000),  # level medium
        (frozenset({"medium", "high"}), "quick", 0, 0),  # level minimal
    ):
        decision = decide_effort(
            system="x" * prompt,
            user="",
            task_class=task_class,
            retry_count=retry,
            supported=supported,
        )
        high_floor.add((decision.level, decision.effort))
    assert high_floor == {("medium", "minimal"), ("minimal", "medium")}, high_floor


def test_f063_ac2_present_but_empty_declaration_sends_no_effort() -> None:
    """F-063-AC-2 / DR-01 OD-1: a present-but-empty set declares "nothing accepted"."""

    class _EmptyDeclared(_Recorder):
        def __init__(self) -> None:
            super().__init__(['{"answer": "ok"}'])
            self.supported_efforts = frozenset()

    llm = _EmptyDeclared()
    AgentRuntime(llm).run_step("quick.answer", system="s", user="u", schema=_Out)
    assert "reasoning_effort" not in llm.calls[0], llm.calls[0]


def test_f063_ac2_unsupported_provider_keeps_the_level_ceiling() -> None:
    """F-063-AC-2: no effort is sent, but the level ceiling still applies (BR-063-3)."""
    llm = _Recorder(['{"answer": "ok"}'], supports=False)
    runtime = AgentRuntime(llm, base_max_tokens=1024)
    runtime.run_step("healing.plan", system="", user="x" * 12000, schema=_Out)
    assert runtime.reasoning_decisions[0][1] == "medium"
    assert "reasoning_effort" not in llm.calls[0], llm.calls[0]
    assert llm.calls[0]["max_tokens"] == 1536, llm.calls[0]


# --------------------------------------------------------------------------- AC-3


def test_f063_ac3_multiplier_table_is_the_spec_table() -> None:
    """F-063-AC-3: the four published multipliers, in level order."""
    assert MAX_TOKENS_MULTIPLIER == {
        "minimal": 1.0,
        "low": 1.25,
        "medium": 1.5,
        "high": 2.0,
    }, MAX_TOKENS_MULTIPLIER


def test_f063_ac3_binding_base_is_scaled_onto_the_wire_and_trail() -> None:
    """F-063-AC-3: base = the M-016 binding, scaled by the level multiplier."""
    llm = _Recorder(['{"answer": "ok"}'])
    runtime = AgentRuntime(llm, base_max_tokens=1024)
    runtime.run_step("analysis.design", system="", user="x" * 16000, schema=_Out)
    assert runtime.reasoning_decisions[0][1] == "medium"
    assert llm.calls[0]["max_tokens"] == 1536, llm.calls[0]
    assert _field(runtime.reasoning_decisions[0], "token_ceiling") == 1536


def test_f063_ac3_charge_is_estimate_plus_the_level_ceiling() -> None:
    """F-063-AC-3: charge = estimate + the level ceiling, so one token less is refused."""
    system, user, base = "", "x" * 16000, 1024
    estimate = estimate_tokens(system, user)
    refused = _Recorder(['{"answer": "ok"}'])
    with pytest.raises(StepFailed):
        AgentRuntime(refused, token_budget=estimate + 1535, base_max_tokens=base).run_step(
            "analysis.design", system=system, user=user, schema=_Out
        )
    assert refused.calls == [], "the provider must not be called when the charge exceeds budget"


def test_f063_ac3_budget_refusal_precedes_the_provider_call() -> None:
    """F-063-AC-3: an over-budget attempt never reaches the provider."""
    llm = _Recorder(['{"answer": "ok"}'])
    runtime = AgentRuntime(llm, token_budget=1)
    with pytest.raises(StepFailed) as caught:
        runtime.run_step("quick.answer", system="s", user="u", schema=_Out, max_tokens=10)
    _assert_failed_reason(caught.value, "budget_exceeded")
    assert llm.calls == [], "the provider must not be called when the charge exceeds budget"
    assert runtime.records[-1].status == "FAILED"


def test_f063_ac3_minimal_level_keeps_the_base_ceiling() -> None:
    """F-063-AC-3: multiplier 1.0 means the caller's max_tokens is forwarded unchanged."""
    llm = _Recorder(['{"answer": "ok"}'])
    runtime = AgentRuntime(llm)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out, max_tokens=4000)
    assert runtime.reasoning_decisions[0][1] == "minimal"
    assert llm.calls[0]["max_tokens"] == 4000


def test_f063_ac3_explicit_base_is_never_inflated_on_the_wire() -> None:
    """F-063-AC-3: a caller's explicit max_tokens is the base and is forwarded unchanged.

    Two independent oracles per level: the level really was medium/high (so the
    multiplier differs) and the wire value did not move. The scaled half of AC-3
    (floor(base x multiplier)) only fires when the caller passes no explicit
    max_tokens; that path is reported as a named gap in the wave-1 report because
    the test seam here has no provider-binding base to scale.
    """
    medium = _Recorder(['{"answer": "ok"}'])
    runtime = AgentRuntime(medium)
    runtime.run_step("analysis.design", system="", user="x" * 16000, schema=_Out, max_tokens=4000)
    assert runtime.reasoning_decisions[0][1] == "medium"
    assert medium.calls[0]["max_tokens"] == 4000, medium.calls[0]

    high = _Recorder(["not json", "not json", '{"answer": "ok"}'])
    retrying = AgentRuntime(high, max_retries=2)
    retrying.run_step("healing.plan", system="", user="x" * 12000, schema=_Out, max_tokens=4000)
    assert retrying.reasoning_decisions[-1][1] == "high"
    assert high.calls[-1]["max_tokens"] == 4000, high.calls[-1]


def test_f063_ac3_charge_stays_between_base_and_double_base() -> None:
    """F-063-AC-3: the charge is at least base and never more than 2x base (absolute ceiling)."""
    system, user = "", "x" * 16000
    base = 4000
    estimate = estimate_tokens(system, user)
    assert estimate > 0

    allowed = _Recorder(['{"answer": "ok"}'])
    AgentRuntime(allowed, token_budget=estimate + 2 * base).run_step(
        "analysis.design", system=system, user=user, schema=_Out, max_tokens=base
    )
    assert len(allowed.calls) == 1

    refused = _Recorder(['{"answer": "ok"}'])
    with pytest.raises(StepFailed) as caught:
        AgentRuntime(refused, token_budget=estimate + base - 1).run_step(
            "analysis.design", system=system, user=user, schema=_Out, max_tokens=base
        )
    _assert_failed_reason(caught.value, "budget_exceeded")
    assert refused.calls == []


# --------------------------------------------------------------------------- AC-4


def test_f063_ac4_trail_has_one_record_per_attempt() -> None:
    """F-063-AC-4: 3 attempts -> 3 records, index 0/1/2 = step_key/level/score."""
    llm = _Recorder(["not json", "not json", '{"answer": "ok"}'])
    runtime = AgentRuntime(llm, max_retries=2)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    assert len(runtime.reasoning_decisions) == 3, runtime.reasoning_decisions
    for record in runtime.reasoning_decisions:
        assert record[0] == "quick.answer"
        assert record[1] in LEVELS
        assert isinstance(record[2], int) and 0 <= record[2] <= 100


def test_f063_ac4_replay_appends_no_record() -> None:
    """F-063-AC-4: a redelivered step replays and does not grow the trail."""
    llm = _Recorder(['{"answer": "ok"}'])
    runtime = AgentRuntime(llm)
    first = runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    trail = list(runtime.reasoning_decisions)
    second = runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    assert first == second
    assert runtime.reasoning_decisions == trail
    assert len(llm.calls) == 1


def test_f063_ac4_trail_carries_the_explanation_fields() -> None:
    """F-063-AC-4: every record explains attempt, effort sent, ceiling, reason, version."""
    llm = _Recorder(["not json", "not json", '{"answer": "ok"}'], supports=False)
    runtime = AgentRuntime(llm, max_retries=2)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out, max_tokens=1000)

    attempts = [_field(record, "attempt") for record in runtime.reasoning_decisions]
    assert attempts == [1, 2, 3], attempts
    for record in runtime.reasoning_decisions:
        assert _field(record, "level") in LEVELS
        assert _field(record, "effort") in LEVELS
        assert _field(record, "effort_sent") is None, "a non-declaring client receives no effort"
        assert _field(record, "token_ceiling") >= 1000
        assert _field(record, "reason") in REASONS
        assert _field(record, "override_scope") in (None, "")
        version = _field(record, "policy_version")
        assert isinstance(version, str) and version


# --------------------------------------------------------------------------- AC-5


def test_f063_ac5_preview_contract_is_pure_and_gated() -> None:
    """F-063-AC-5: preview mirrors the decision, writes nothing, and sits behind TM-1."""
    conn = open_connection(":memory:")
    keys = tuple(MODEL_SETTING_KEYS) + tuple(MCP_SETTING_KEYS) + _reasoning_keys()
    app = create_app(connection=conn, settings_keys=keys, token="secret-token")
    client = TestClient(app)

    unauthenticated = client.post("/reasoning/preview", json={"text": "hello"})
    assert unauthenticated.status_code == 401, unauthenticated.text

    before = (conn.execute("SELECT COUNT(*) FROM task_steps").fetchone()[0],)
    response = client.post(
        "/reasoning/preview",
        json={"text": "hello", "task_type": "quick"},
        headers={"Authorization": "Bearer secret-token"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    for name in ("level", "score", "effort", "reason", "policy_version"):
        assert name in body, body
    expected = decide_effort(system="", user="hello", task_class="quick")
    assert (body["level"], body["score"]) == (expected.level, expected.score), body
    assert body["policy_version"], body
    assert set(body) == {
        "level",
        "score",
        "reason",
        "effort",
        "effort_sent",
        "max_tokens_multiplier",
        "factors",
        "policy_version",
    }, "BR-7: no token_ceiling and no override_scope in the read model"
    assert [set(row) for row in body["factors"]] == [
        {"signal", "points", "capped"}
    ] * 7, body["factors"]

    after = (conn.execute("SELECT COUNT(*) FROM task_steps").fetchone()[0],)
    assert after == before, "preview must not write a step row"


# --------------------------------------------------------------------------- AC-6


def test_f063_ac6_reason_set_is_closed_at_seven() -> None:
    """F-063-AC-6 + M-030/F-101: ReasoningReason has exactly seven members."""
    reason = _reasoning_symbol("ReasoningReason")
    values = {member.value for member in reason}
    assert values == REASONS, values
    assert len(values) == 7


def test_f063_ac6_out_of_set_reason_is_rejected() -> None:
    """F-063-AC-6: an invented reason is refused at the seam and on the wire."""
    parse_reason = _reasoning_symbol("parse_reason")
    error = _reasoning_symbol("UnknownReasonError")
    with pytest.raises(error) as caught:
        parse_reason("because")
    assert caught.value.code == "unknown_reason"

    conn = open_connection(":memory:")
    keys = tuple(MODEL_SETTING_KEYS) + tuple(MCP_SETTING_KEYS) + _reasoning_keys()
    client = TestClient(create_app(connection=conn, settings_keys=keys, token="secret-token"))
    auth = {"Authorization": "Bearer secret-token"}

    refused = client.post(
        "/reasoning/preview", json={"text": "hello", "reason": "because"}, headers=auth
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["detail"]["code"] == "unknown_reason", refused.json()

    accepted = client.post(
        "/reasoning/preview", json={"text": "hello", "reason": "auto_complexity"}, headers=auth
    )
    assert accepted.status_code == 200, accepted.text


# --------------------------------------------------------------------------- AC-7


def test_f063_ac7_kill_switch_suppresses_effort(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F-063-AC-7: disabled reasoning sends no effort, keeps the level, says why."""
    monkeypatch.setenv("QA_REASONING_DISABLED", "1")
    llm = _Recorder(['{"answer": "ok"}'], supports=True)
    runtime = AgentRuntime(llm)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)

    assert "reasoning_effort" not in llm.calls[0], llm.calls[0]
    record = runtime.reasoning_decisions[0]
    assert _field(record, "reason") == "kill_switch"
    assert _field(record, "level") in LEVELS, "the level is still computed for explainability"

    monkeypatch.delenv("QA_REASONING_DISABLED")
    restored = _Recorder(['{"answer": "ok"}'], supports=True)
    AgentRuntime(restored).run_step("quick.answer", system="s", user="u", schema=_Out)
    assert "reasoning_effort" in restored.calls[0], "the switch must be reversible"
