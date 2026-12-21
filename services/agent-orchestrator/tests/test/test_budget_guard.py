"""M-029 / F-097 acceptance oracles — budget guard, settings keys, /usage/budget.

Covers AC-9, AC-10, AC-11 and AC-12 against current code (expected red until the
runtime guard, the three settings keys, ``/usage/budget`` and v8 land).
"""
from __future__ import annotations

import json
import urllib.request
from decimal import Decimal
from typing import Any

import pytest
from pydantic import BaseModel

import usage_oracle_support as support
from usage_oracle_support import (
    COOLDOWN_KEY,
    COST_KEY,
    LLM_USAGE_COLUMNS,
    TOKENS_KEY,
    Harness,
    decimal_of,
    insert_project,
    insert_run,
    insert_usage,
    make_factory,
    need_module,
    pick_priced_model,
    require_setting_keys,
    require_v8,
    runtime_with_client,
    spec_by_key,
)


class _Out(BaseModel):
    ok: bool


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    try:
        yield harness
    finally:
        harness.close()


def _prereqs(h: Harness) -> tuple[Any, Any]:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY, COOLDOWN_KEY)
    runtime_mod = need_module("app.agents.runtime")
    budget_exc = getattr(runtime_mod, "BudgetExceeded", None)
    if budget_exc is None:
        pytest.fail("app.agents.runtime must export BudgetExceeded", pytrace=False)
    return runtime_mod, budget_exc


def _roleless_runtime(h: Harness, *, run_id: str | None = None, project_id: str | None = None) -> Any:
    factory = make_factory(h.store)
    return runtime_with_client(
        factory.client_for("test_architect"),
        h.store,
        role=None,
        run_id=run_id,
        project_id=project_id,
    )


# -- AC-9: token budget guard ------------------------------------------------


def test_ac9_token_limit_allows_equal_boundary_and_runs_under_limit(h: Harness) -> None:
    runtime_mod, _ = _prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P9")
    insert_run(h.conn, "R9", "P9")
    probe = _roleless_runtime(h, run_id="R9", project_id="P9")
    charge = probe.attempt_charge("SYS!", "USR!", 10)
    assert charge > 0
    insert_usage(h.conn, row_id="seed-r9", run_id="R9", model="gpt-4o-mini", tokens_in=100, tokens_out=50)
    spent = 150
    limit = spent + charge  # exact boundary: spent + estimated == limit is allowed
    assert h.set_setting(TOKENS_KEY, limit).status_code == 200

    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    runtime = _roleless_runtime(h, run_id="R9", project_id="P9")
    result = runtime.run_step(
        "budget.allowed", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
    )
    assert result.ok is True
    assert h.net.count("pa.m029.test") == 1
    assert len(h.usage_rows("run_id = ?", ("R9",))) == 2
    assert runtime_mod.estimate_tokens("SYS!", "USR!") >= 0


def test_ac9_token_limit_blocks_when_spent_plus_estimate_exceeds_limit(h: Harness) -> None:
    _, budget_exc = _prereqs(h)
    from app.agents.runtime import StepFailed

    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P9")
    insert_run(h.conn, "R9", "P9")
    probe = _roleless_runtime(h, run_id="R9", project_id="P9")
    charge = probe.attempt_charge("SYS!", "USR!", 10)
    insert_usage(h.conn, row_id="seed-r9", run_id="R9", model="gpt-4o-mini", tokens_in=100, tokens_out=50)
    spent = 150
    limit = spent + charge - 1
    assert h.set_setting(TOKENS_KEY, limit).status_code == 200

    runtime = _roleless_runtime(h, run_id="R9", project_id="P9")
    with pytest.raises(budget_exc) as failed:
        runtime.run_step(
            "budget.blocked", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    exc = failed.value
    assert isinstance(exc, StepFailed)
    assert exc.reason == "budget_exceeded"
    assert exc.limit_kind == "tokens"
    assert exc.limit == limit
    assert exc.spent == spent
    assert exc.estimated == charge
    assert h.net.count() == 0, "no provider request may leave when blocked"
    assert len(h.usage_rows("run_id = ?", ("R9",))) == 1, "no ledger row for a blocked call"
    assert runtime.records[-1].status == "FAILED"
    assert str(limit) in str(exc) or str(charge) in str(exc)


def test_ac9_zero_token_limit_blocks_every_call(h: Harness) -> None:
    _, budget_exc = _prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P9")
    insert_run(h.conn, "R0", "P9")
    probe = _roleless_runtime(h, run_id="R0", project_id="P9")
    charge = probe.attempt_charge("SYS!", "USR!", 10)
    assert h.set_setting(TOKENS_KEY, 0).status_code == 200

    runtime = _roleless_runtime(h, run_id="R0", project_id="P9")
    with pytest.raises(budget_exc) as failed:
        runtime.run_step(
            "budget.zero", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    exc = failed.value
    assert exc.limit == 0 and exc.spent == 0 and exc.estimated == charge
    assert exc.limit_kind == "tokens"
    assert h.net.count() == 0
    assert h.usage_rows() == []


def test_ac9_spent_is_ledger_sum_for_run_and_in_memory_outside_run(h: Harness) -> None:
    _, budget_exc = _prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P9")
    insert_run(h.conn, "RA", "P9")
    insert_run(h.conn, "RB", "P9")
    probe = _roleless_runtime(h, run_id="RB", project_id="P9")
    charge = probe.attempt_charge("SYS!", "USR!", 10)

    # spent for RA does not count against RB; RB starts empty and may call
    insert_usage(h.conn, row_id="seed-ra", run_id="RA", model="gpt-4o-mini", tokens_in=100, tokens_out=50)
    assert h.set_setting(TOKENS_KEY, charge + 100).status_code == 200
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    rb_runtime = _roleless_runtime(h, run_id="RB", project_id="P9")
    assert (
        rb_runtime.run_step(
            "other.run", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        ).ok
        is True
    )
    assert len(h.usage_rows("run_id = ?", ("RB",))) == 1

    # RA: ledger sum 150 is spent; limit 150 + charge - 1 blocks
    assert h.put_setting_value(TOKENS_KEY, 150 + charge - 1).status_code == 200
    ra_runtime = _roleless_runtime(h, run_id="RA", project_id="P9")
    with pytest.raises(budget_exc) as failed:
        ra_runtime.run_step(
            "run.scoped", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    assert failed.value.spent == 150, "spent must be SUM(tokens_in+tokens_out) for the run"

    # outside a run, spent is the runtime's in-memory _tokens_used
    limit = 2 * charge - 1
    assert h.put_setting_value(TOKENS_KEY, limit).status_code == 200
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    outside = _roleless_runtime(h, run_id=None)
    outside.run_step("first", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={})
    with pytest.raises(budget_exc) as failed2:
        outside.run_step(
            "second", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    assert failed2.value.spent == charge
    assert failed2.value.limit == limit
    assert failed2.value.estimated == charge


# -- AC-10: cost budget guard -------------------------------------------------


def test_ac10_cost_limit_uses_catalog_price_and_exact_boundary(h: Harness) -> None:
    runtime_mod, budget_exc = _prereqs(h)
    model_id, p_in, p_out = pick_priced_model()
    h.seed_provider("pa", model=model_id)
    h.bind_all("pa", model_id)
    insert_project(h.conn, "P10")
    insert_run(h.conn, "RC", "P10")
    assert p_in > 0 and p_out > 0

    # blocked: limit 0 with any positive estimate
    assert h.set_setting(COST_KEY, 0).status_code == 200
    runtime = _roleless_runtime(h, run_id="RC", project_id="P10")
    with pytest.raises(budget_exc) as failed:
        runtime.run_step(
            "cost.blocked", system="SYS!", user="USR!", schema=_Out, max_tokens=8, skill_pins={}
        )
    exc = failed.value
    assert exc.reason == "budget_exceeded"
    assert exc.limit_kind == "cost"
    assert Decimal(str(exc.estimated)) > 0
    assert Decimal(str(exc.limit)) == Decimal("0")
    assert Decimal(str(exc.spent)) == Decimal("0")
    assert h.net.count() == 0
    assert h.usage_rows() == []

    # allowed under a generous catalog-priced budget
    assert h.put_setting_value(COST_KEY, 1000).status_code == 200
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    runtime2 = _roleless_runtime(h, run_id="RC", project_id="P10")
    result = runtime2.run_step(
        "cost.allowed", system="SYS!", user="USR!", schema=_Out, max_tokens=8, skill_pins={}
    )
    assert result.ok is True
    assert h.net.count("pa.m029.test") == 1
    assert runtime_mod.estimate_tokens("SYS!", "USR!") >= 0


def test_ac10_cost_limit_counts_spent_cost_from_ledger_rows(h: Harness) -> None:
    runtime_mod, budget_exc = _prereqs(h)
    model_id, p_in, p_out = pick_priced_model()
    h.seed_provider("pa", model=model_id)
    h.bind_all("pa", model_id)
    insert_project(h.conn, "P10")
    insert_run(h.conn, "RD", "P10")
    insert_usage(
        h.conn,
        row_id="seed-rd",
        run_id="RD",
        model=model_id,
        tokens_in=500,
        tokens_out=250,
    )
    spent_cost = (Decimal(500) * p_in + Decimal(250) * p_out) / Decimal(1_000_000)
    assert spent_cost > 0
    limit = spent_cost
    assert h.set_setting(COST_KEY, float(limit)).status_code == 200

    runtime = _roleless_runtime(h, run_id="RD", project_id="P10")
    with pytest.raises(budget_exc) as failed:
        runtime.run_step(
            "cost.spent", system="SYS!", user="USR!", schema=_Out, max_tokens=8, skill_pins={}
        )
    assert Decimal(str(failed.value.spent)) == spent_cost
    assert Decimal(str(failed.value.limit)) == limit
    assert Decimal(str(failed.value.estimated)) > 0
    assert h.net.count() == 0
    assert len(h.usage_rows("run_id = ?", ("RD",))) == 1
    assert runtime_mod.estimate_tokens("SYS!", "USR!") >= 0


# -- AC-11: settings keys, validation and /usage/budget -----------------------


def test_ac11_settings_keys_are_typed_non_secret_and_ladder_capable(h: Harness) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY, COOLDOWN_KEY)
    expected = {
        TOKENS_KEY: ("int", None),
        COST_KEY: ("number", None),
        COOLDOWN_KEY: ("int", 60),
    }
    for key, (kind, default) in expected.items():
        spec = spec_by_key(key)
        assert spec is not None, key
        assert spec.type == kind, (key, spec.type)
        assert spec.default == default, (key, spec.default)
        assert spec.secret is False, key
        assert set(spec.allowed_scopes) == {"global", "workspace", "project"}, key

    defaults = {
        TOKENS_KEY: None,
        COST_KEY: None,
        COOLDOWN_KEY: 60,
    }
    for key, value in defaults.items():
        response = h.get(
            "/settings", params={"key": key, "scope": "global", "scope_id": ""}
        )
        assert response.status_code == 200, (key, response.text)
        items = response.json()["items"]
        assert len(items) == 1 and items[0]["key"] == key, (key, items)
        assert items[0]["value"] == value

    # valid writes: int >= 0, number >= 0, explicit null, cooldown 0
    for key, values in (
        (TOKENS_KEY, [0, 5000, None]),
        (COST_KEY, [0, 0.05, 2, None]),
        (COOLDOWN_KEY, [0, 120]),
    ):
        before = support.audit_count(h.conn, key)
        for value in values:
            response = h.put_setting_value(key, value)
            assert response.status_code == 200, (key, value, response.text)
            before += 1
            assert support.audit_count(h.conn, key) == before
            assert support.count_rows(h.conn, "app_settings", "key = ?", (key,)) == 1

    # ladder scope: project > workspace > global; project delete falls back
    ws = str(h.tmp_path / "ws")
    ladder_dir = h.tmp_path / "ladder"
    ladder_dir.mkdir()
    fresh = Harness(ladder_dir)
    try:
        insert_project(fresh.conn, "P11", workspace_path=ws)
        assert fresh.set_setting(TOKENS_KEY, 100).status_code == 200
        response = fresh.set_setting(TOKENS_KEY, 5, scope="project", scope_id="P11")
        assert response.status_code == 200, response.text
        assert fresh.store.resolve(key=TOKENS_KEY, scope="project", scope_id="P11").value == 5
        assert fresh.store.resolve(key=TOKENS_KEY, scope="global", scope_id="").value == 100
        ws_resp = fresh.set_setting(TOKENS_KEY, 50, scope="workspace", scope_id=ws)
        assert ws_resp.status_code == 200, ws_resp.text
        assert fresh.store.resolve(key=TOKENS_KEY, scope="workspace", scope_id=ws).value == 50
        rev = fresh.rev_of(TOKENS_KEY, scope="project", scope_id="P11")
        deleted = fresh.delete(
            f"/settings/{TOKENS_KEY}?scope=project&scope_id=P11",
            headers={"If-Match": f'"{rev}"'},
        )
        assert deleted.status_code == 204, deleted.text
        assert fresh.store.resolve(key=TOKENS_KEY, scope="project", scope_id="P11").value == 50
    finally:
        fresh.close()


@pytest.mark.parametrize(
    ("key", "value"),
    [
        (TOKENS_KEY, -1),
        (TOKENS_KEY, 1.5),
        (TOKENS_KEY, 2.0),
        (TOKENS_KEY, "10"),
        (TOKENS_KEY, True),
        (TOKENS_KEY, False),
        (COST_KEY, -0.01),
        (COST_KEY, -1),
        (COST_KEY, "1"),
        (COST_KEY, True),
        (COOLDOWN_KEY, -1),
        (COOLDOWN_KEY, 1.5),
        (COOLDOWN_KEY, "60"),
        (COOLDOWN_KEY, True),
    ],
    ids=[
        "tokens-negative",
        "tokens-float",
        "tokens-integral-float",
        "tokens-string",
        "tokens-true",
        "tokens-false",
        "cost-negative-decimal",
        "cost-negative-int",
        "cost-string",
        "cost-true",
        "cooldown-negative",
        "cooldown-float",
        "cooldown-string",
        "cooldown-true",
    ],
)
def test_ac11_invalid_writes_are_422_typed_with_no_rows_or_audit(
    h: Harness, key: str, value: Any
) -> None:
    need_module("app.api.usage_router")
    require_setting_keys(TOKENS_KEY, COST_KEY, COOLDOWN_KEY)
    audit_before = support.audit_count(h.conn, key)
    rows_before = support.count_rows(h.conn, "app_settings", "key = ?", (key,))
    response = h.set_setting(key, value, if_revision=0)
    assert response.status_code == 422, (key, value, response.text)
    detail = response.json().get("detail")
    assert isinstance(detail, dict) and detail.get("code"), response.text
    assert support.audit_count(h.conn, key) == audit_before
    assert support.count_rows(h.conn, "app_settings", "key = ?", (key,)) == rows_before


@pytest.mark.parametrize("literal", ["NaN", "Infinity", "-Infinity"])
def test_ac11_non_finite_numbers_are_rejected_without_rows(h: Harness, literal: str) -> None:
    require_setting_keys(TOKENS_KEY, COST_KEY)
    for key in (TOKENS_KEY, COST_KEY):
        audit_before = support.audit_count(h.conn, key)
        body = '{"value": ' + literal + ', "if_revision": 0}'
        response = h.put_setting_raw(key, body)
        assert response.status_code == 422, (key, literal, response.text)
        detail = response.json().get("detail")
        assert isinstance(detail, dict) and detail.get("code"), response.text
        assert support.audit_count(h.conn, key) == audit_before
        assert support.count_rows(h.conn, "app_settings", "key = ?", (key,)) == 0


def test_ac11_invalid_write_does_not_echo_a_secret_value(h: Harness) -> None:
    require_setting_keys(TOKENS_KEY)
    bad_value = "s" + "k-" + "live" + "-invalid-sentinel"
    response = h.set_setting(TOKENS_KEY, bad_value, if_revision=0)
    assert response.status_code == 422, response.text
    assert bad_value not in response.text
    detail = response.json().get("detail")
    assert isinstance(detail, dict) and detail.get("code")
    assert support.audit_count(h.conn, TOKENS_KEY) == 0


def test_ac11_budget_route_returns_limits_spent_and_remaining(h: Harness) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY)
    model_id, p_in, p_out = pick_priced_model()
    insert_project(h.conn, "P12")
    insert_run(h.conn, "RB1", "P12")
    insert_usage(h.conn, row_id="b1", run_id="RB1", model=model_id, tokens_in=100, tokens_out=50)
    spent_cost = (Decimal(100) * p_in + Decimal(50) * p_out) / Decimal(1_000_000)

    unlimited = h.get("/usage/budget", params={"run_id": "RB1"})
    assert unlimited.status_code == 200, unlimited.text
    body = unlimited.json()
    assert body["limits"] == {"max_tokens_per_run": None, "max_cost_usd_per_run": None}
    assert body["spent"]["tokens"] == 150
    assert decimal_of(body["spent"]["cost_usd"]) == spent_cost
    assert body["remaining"] is None

    assert h.set_setting(TOKENS_KEY, 1000).status_code == 200
    assert h.set_setting(COST_KEY, 5).status_code == 200
    limited = h.get("/usage/budget", params={"run_id": "RB1"})
    assert limited.status_code == 200, limited.text
    body = limited.json()
    assert body["limits"] == {"max_tokens_per_run": 1000, "max_cost_usd_per_run": 5}
    assert body["spent"]["tokens"] == 150
    assert decimal_of(body["spent"]["cost_usd"]) == spent_cost
    assert body["remaining"]["tokens"] == 850
    assert decimal_of(body["remaining"]["cost_usd"]) == Decimal("5") - spent_cost

    # spent above the limit clamps remaining to 0 (never negative)
    assert h.put_setting_value(TOKENS_KEY, 100).status_code == 200
    clamped = h.get("/usage/budget", params={"run_id": "RB1"})
    assert clamped.status_code == 200, clamped.text
    assert clamped.json()["remaining"]["tokens"] == 0

    missing = h.get("/usage/budget", params={"run_id": "no-such-run"})
    assert missing.status_code == 200, missing.text
    assert missing.json()["spent"] is None
    assert missing.json()["remaining"] is None


# -- AC-12: defaults change nothing ------------------------------------------


def test_ac12_null_budget_defaults_keep_baseline_behaviour_and_add_no_schema(
    h: Harness,
) -> None:
    _prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini", max_tokens=None)
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    runtime = _roleless_runtime(h, run_id=None)
    result = runtime.run_step(
        "baseline.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True
    assert h.net.count("pa.m029.test") == 1
    payload = h.net.last_payload("pa.m029.test")
    assert payload["temperature"] == 0.0
    assert set(payload) <= {"model", "messages", "temperature"}
    rows = h.usage_rows()
    assert len(rows) == 1 and rows[0]["status"] == "OK"

    # no budget/cost table, column or index was added by F-097
    info = h.conn.execute("PRAGMA table_info(llm_usage)").fetchall()
    assert [row[1] for row in info] == LLM_USAGE_COLUMNS
    objects = [
        str(row[0]).lower()
        for row in h.conn.execute(
            "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]
    for name in objects:
        assert "budget" not in name, name
        if "cost" in name:
            assert name in {"llm_usage", "eval_scorecards", "campaign_scorecards"} or "idx_" in name
    assert json.dumps(info, default=str) is not None


# -- SEC-M029-C1: the run budget gate covers every adapter call -----------------


class _ToolClient:
    def request(self, method: str, params: Any, timeout: float | None = None) -> Any:
        if method == "tools/list":
            return {
                "tools": [
                    {
                        "name": "ping",
                        "description": "ping",
                        "inputSchema": {"type": "object", "properties": {}},
                    }
                ]
            }
        return {"content": [{"type": "text", "text": "pong"}]}


class _ToolRegistry:
    def __init__(self, ident: str) -> None:
        self.ident = ident

    def live_client(self, ident: str) -> Any:
        return _ToolClient() if ident == self.ident else None


def _tool_rule(ident: str) -> dict[str, Any]:
    return {"id": "allow", "then": "allow", "tools": [f"{ident}:*"]}


def _queue_tool_loop(h: Harness, host: str, tool_name: str, *, p_in: int, c_out: int) -> None:
    call = {
        "id": "call-1",
        "type": "function",
        "function": {"name": tool_name, "arguments": "{}"},
    }
    reply_with_call = {
        "content": "",
        "tool_calls": [call],
        "usage": {"prompt_tokens": p_in, "completion_tokens": c_out},
    }
    reply_final = {
        "content": '{"ok": true}',
        "usage": {"prompt_tokens": p_in, "completion_tokens": c_out},
    }
    h.net.queue(host, reply_with_call, reply_final, reply_final)


def _tool_kwargs() -> dict[str, Any]:
    return {
        "mcp_servers": ("MCP-T",),
        "mcp_registry": _ToolRegistry("MCP-T"),
        "mcp_rules": (_tool_rule("MCP-T"),),
    }


def test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop(h: Harness) -> None:
    """Closure oracle SEC-M029-C1: round 2 exceeding the run token cap is gated."""
    _, budget_exc = _prereqs(h)
    from app.mcp.tool_calling import qualified_name

    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P93")
    insert_run(h.conn, "RC1", "P93")
    probe = _roleless_runtime(h, run_id="RC1", project_id="P93")
    limit = probe.attempt_charge("SYS!", "USR!", 10) + 1
    assert h.set_setting(TOKENS_KEY, limit).status_code == 200
    _queue_tool_loop(h, "pa.m029.test", qualified_name("MCP-T", "ping"), p_in=500, c_out=100)

    runtime = _roleless_runtime(h, run_id="RC1", project_id="P93")
    with pytest.raises(budget_exc):
        runtime.run_step(
            "sec.c1.round2",
            system="SYS!",
            user="USR!",
            schema=_Out,
            max_tokens=10,
            skill_pins={},
            **_tool_kwargs(),
        )
    assert h.net.count("pa.m029.test") == 1, "round 2 must not reach the provider"
    assert len(h.usage_rows("run_id = ?", ("RC1",))) == 1


def test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds(h: Harness) -> None:
    """Closure oracle SEC-M029-C1: the final chat exceeding the run cost cap is gated."""
    _, budget_exc = _prereqs(h)
    from app.llm.usage import estimate_cost
    from app.mcp.tool_calling import qualified_name

    model_id, p_in, p_out = pick_priced_model()
    h.seed_provider("pa", model=model_id)
    h.bind_all("pa", model_id)
    insert_project(h.conn, "P94")
    insert_run(h.conn, "RC2", "P94")
    probe = _roleless_runtime(h, run_id="RC2", project_id="P94")
    charge = probe.attempt_charge("SYS!", "USR!", 10)
    est = estimate_cost(charge, model_id)
    assert est is not None
    round1_cost = (Decimal(500) * p_in + Decimal(100) * p_out) / Decimal(1_000_000)
    assert round1_cost > est
    limit = round1_cost / 2
    assert limit > est
    assert h.set_setting(COST_KEY, float(limit)).status_code == 200
    _queue_tool_loop(h, "pa.m029.test", qualified_name("MCP-T", "ping"), p_in=500, c_out=100)

    runtime = _roleless_runtime(h, run_id="RC2", project_id="P94")
    with pytest.raises(budget_exc):
        runtime.run_step(
            "sec.c1.final",
            system="SYS!",
            user="USR!",
            schema=_Out,
            max_tokens=10,
            skill_pins={},
            max_tool_rounds=1,
            **_tool_kwargs(),
        )
    assert h.net.count("pa.m029.test") == 1, "the final chat must not reach the provider"
    assert len(h.usage_rows("run_id = ?", ("RC2",))) == 1


# -- B1 / SEC-M029-C3: project-scoped cap enforced by the runtime --------------


def test_sec_m029_c3_project_scope_cap_is_enforced_by_runtime(h: Harness) -> None:
    """Closure oracle B1/SEC-M029-C3: a project-scoped cap blocks the runtime."""
    _, budget_exc = _prereqs(h)

    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P95")
    insert_run(h.conn, "R95", "P95")
    put = h.set_setting(TOKENS_KEY, 0, scope="project", scope_id="P95")
    assert put.status_code == 200, put.text
    rt = _roleless_runtime(h, run_id="R95", project_id="P95")
    with pytest.raises(budget_exc):
        rt.run_step(
            "b1.step", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    assert h.net.count("pa.m029.test") == 0
    assert h.usage_rows("run_id = ?", ("R95",)) == []
    b = h.get("/usage/budget", params={"run_id": "R95"})
    assert b.status_code == 200, b.text
    assert b.json()["limits"]["max_tokens_per_run"] == 0


# -- B4: /usage/budget without run_id and with unknown cost --------------------


def test_ac11_budget_route_without_run_id_and_with_unpriced_cost(h: Harness) -> None:
    """B4 closure: no run_id returns null spent/remaining; unknown cost is null."""
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY)
    insert_project(h.conn, "P97")
    insert_run(h.conn, "R98", "P97")
    insert_usage(
        h.conn,
        row_id="p2",
        run_id="R98",
        model=support.UNKNOWN_MODEL,
        tokens_in=40,
        tokens_out=10,
    )
    assert h.set_setting(TOKENS_KEY, 1000).status_code == 200
    assert h.set_setting(COST_KEY, 5).status_code == 200

    no_run = h.get("/usage/budget")
    assert no_run.status_code == 200, no_run.text
    body = no_run.json()
    assert body["limits"] == {"max_tokens_per_run": 1000, "max_cost_usd_per_run": 5}
    assert body["spent"] is None and body["remaining"] is None

    unpriced = h.get("/usage/budget", params={"run_id": "R98"})
    assert unpriced.status_code == 200, unpriced.text
    b = unpriced.json()
    assert b["spent"]["tokens"] == 50
    assert b["spent"]["cost_usd"] is None
    assert b["remaining"]["tokens"] == 950
    assert b["remaining"]["cost_usd"] is None
