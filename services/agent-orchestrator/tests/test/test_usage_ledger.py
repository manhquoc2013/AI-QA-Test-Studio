"""M-029 / F-096 acceptance oracles — usage ledger, latency, summary, leak-scan, baseline.

Covers AC-2, AC-3, AC-4, AC-5 and AC-6 against the current code (expected red
until the v8 ledger, adapter usage/latency fields and ``/usage/summary`` land).
"""
from __future__ import annotations

import json
import logging
import urllib.request
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

import usage_oracle_support as support
from usage_oracle_support import (
    COOLDOWN_KEY,
    COST_KEY,
    LLM_USAGE_COLUMNS,
    TOKENS_KEY,
    UNKNOWN_MODEL,
    Harness,
    all_table_text,
    ceil_div4,
    decimal_of,
    inject_adapter_clock,
    insert_project,
    insert_run,
    insert_usage,
    make_factory,
    need_module,
    pick_priced_model,
    require_setting_keys,
    require_v8,
    runtime_for_role,
    runtime_with_client,
    usage_parts,
)
from app.security.secrets import scan_db

API_KEY_PLACEHOLDER = "[" + "REDACTED_" + "API_KEY" + "]"


class _Out(BaseModel):
    ok: bool


class _Answer(BaseModel):
    answer: str


def _runtime_prereqs(h: Harness) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY, COOLDOWN_KEY)


@pytest.fixture
def h(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv(support.ENV_SECRET_NAME, support.RAW_SECRET)
    harness = Harness(tmp_path)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    try:
        yield harness
    finally:
        harness.close()


# -- AC-2: adapter usage parsing, estimation and latency ---------------------


def test_ac2_adapter_parses_provider_usage_and_measures_injected_latency(
    h: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    _runtime_prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    clock = support.FakeClock(500.0)
    inject_adapter_clock(monkeypatch, clock)
    h.net.clock = clock
    h.net.latency_seconds = 0.025
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )

    factory = make_factory(h.store)
    client = factory.client_for("analyzer")
    reply = client.chat(
        messages=[
            {"role": "system", "content": "SYS!"},
            {"role": "user", "content": "USR!"},
        ],
        model="gpt-4o-mini",
        max_tokens=16,
    )
    assert reply.content == '{"ok": true}'
    tokens_in, tokens_out, estimated = usage_parts(reply.usage)
    assert (tokens_in, tokens_out) == (120, 30)
    assert estimated in (0, None)
    latency = getattr(reply, "latency_ms", None)
    assert isinstance(latency, int) and not isinstance(latency, bool)
    assert latency == 25, f"latency must be measured around the call: {latency!r}"


def test_ac2_runtime_writes_ledger_row_from_provider_usage(h: Harness) -> None:
    _runtime_prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    factory = make_factory(h.store)
    runtime = runtime_with_client(
        factory.client_for("test_architect"), h.store, role=None, run_id=None
    )
    result = runtime.run_step("usage.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert result.ok is True
    rows = h.usage_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["role"] == "unassigned"
    assert row["run_id"] is None
    assert row["provider_id"] == "pa"
    assert row["model"] == "gpt-4o-mini"
    assert (row["tokens_in"], row["tokens_out"], row["tokens_estimated"]) == (120, 30, 0)
    assert row["status"] == "OK"
    assert row["fallback_used"] == 0
    assert row["step_key"] == "usage.step"
    assert isinstance(row["latency_ms"], int) and row["latency_ms"] >= 0
    assert isinstance(row["created_at"], str) and row["created_at"]


@pytest.mark.parametrize(
    "usage_variant",
    [
        "absent",
        None,
        {"prompt_tokens": 120},
        {"completion_tokens": 30},
        {"prompt_tokens": -1, "completion_tokens": 5},
        {"prompt_tokens": "120", "completion_tokens": 30},
        {"prompt_tokens": True, "completion_tokens": 30},
        {"prompt_tokens": 120, "completion_tokens": 30.5},
        [120, 30],
    ],
    ids=["absent", "null", "no-completion", "no-prompt", "negative", "string", "bool", "float", "list"],
)
def test_ac2_missing_or_malformed_usage_is_estimated_from_text(
    h: Harness, usage_variant: Any
) -> None:
    _runtime_prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    if usage_variant == "absent":
        h.net.queue("pa.m029.test", {"content": '{"ok": true}'})
    else:
        h.net.queue("pa.m029.test", {"content": '{"ok": true}', "usage": usage_variant})
    factory = make_factory(h.store)
    runtime = runtime_with_client(
        factory.client_for("test_architect"), h.store, role=None, run_id=None
    )
    result = runtime.run_step(
        "usage.estimated", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True
    rows = h.usage_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["tokens_estimated"] == 1
    assert row["tokens_in"] == ceil_div4("SYS!USR!") == 2
    assert row["tokens_out"] == ceil_div4('{"ok": true}') == 3
    assert row["status"] == "OK"


def test_ac2_scripted_llm_usage_fixture_keeps_old_constructors_working(h: Harness) -> None:
    _runtime_prereqs(h)
    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    default_reply = LLMReply()
    assert default_reply.content == ""
    assert getattr(default_reply, "tool_calls", ()) == ()
    assert getattr(default_reply, "usage", "missing") is None
    assert LLMReply(content="x").content == "x"

    fixture = LLMReply(content='{"ok": true}')
    reply = ScriptedLLM([fixture], usage=LLMUsage(120, 30)).chat(
        messages=[{"role": "user", "content": "hi"}]
    )
    assert reply is fixture or reply.content == '{"ok": true}'
    tokens_in, tokens_out, _ = usage_parts(getattr(reply, "usage", None))
    assert (tokens_in, tokens_out) == (120, 30)

    runtime = runtime_with_client(
        ScriptedLLM([fixture], usage=LLMUsage(120, 30)), h.store, role=None, run_id=None
    )
    result = runtime.run_step(
        "scripted.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True
    rows = h.usage_rows()
    assert len(rows) == 1
    row = rows[0]
    assert (row["tokens_in"], row["tokens_out"], row["tokens_estimated"]) == (120, 30, 0)
    assert row["provider_id"] and row["model"], "provider_id/model are NOT NULL"
    assert row["role"] == "unassigned"
    assert row["run_id"] is None


def test_ac2_tool_call_reply_without_usage_estimates_tokens_out(h: Harness) -> None:
    _runtime_prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    tool_call = {
        "id": "call_1",
        "type": "function",
        "function": {"name": "search", "arguments": "{}"},
    }
    h.net.queue("pa.m029.test", {"content": "", "tool_calls": [tool_call]})
    factory = make_factory(h.store)
    client = factory.client_for("analyzer")
    reply = client.chat(
        messages=[
            {"role": "system", "content": "SYS!"},
            {"role": "user", "content": "USR!"},
        ],
        model="gpt-4o-mini",
        tools=[{"type": "function", "function": {"name": "search", "parameters": {}}}],
    )
    assert len(reply.tool_calls) == 1
    assert getattr(reply, "usage", "missing") is None


# -- AC-3: one row per provider call -----------------------------------------


def test_ac3_role_runtime_row_carries_run_role_provider_prompt_metadata(h: Harness) -> None:
    _runtime_prereqs(h)
    insert_project(h.conn, "P1")
    insert_run(h.conn, "R1", "P1")
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 120, "completion_tokens": 30}},
    )
    factory = make_factory(h.store)
    runtime = runtime_for_role(factory, "test_architect", run_id="R1", project_id="P1")
    result = runtime.run_step(
        "role.step", system="ignored", user="do it", schema=_Out, max_tokens=64, skill_pins={}
    )
    assert result.ok is True
    rows = h.usage_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["run_id"] == "R1"
    assert row["step_key"] == "role.step"
    assert row["role"] == "test_architect"
    assert row["provider_id"] == "pa"
    assert row["model"] == "gpt-4o-mini"
    assert isinstance(row["prompt_id"], str) and row["prompt_id"]
    assert isinstance(row["prompt_version"], str) and row["prompt_version"]
    assert (row["tokens_in"], row["tokens_out"], row["tokens_estimated"]) == (120, 30, 0)
    assert row["status"] == "OK"
    assert row["fallback_used"] == 0
    assert isinstance(row["latency_ms"], int) and row["latency_ms"] >= 0


def test_ac3_roleless_runtime_outside_run_writes_two_rows_unassigned_null_run(
    h: Harness,
) -> None:
    _runtime_prereqs(h)
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 100, "completion_tokens": 10}},
        {"content": '{"ok": true}', "usage": {"prompt_tokens": 200, "completion_tokens": 20}},
    )
    factory = make_factory(h.store)
    runtime = runtime_with_client(
        factory.client_for("test_architect"), h.store, role=None, run_id=None
    )
    runtime.run_step("one", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    runtime.run_step("two", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    rows = h.usage_rows()
    assert len(rows) == 2
    assert [row["step_key"] for row in rows] == ["one", "two"]
    assert [row["role"] for row in rows] == ["unassigned", "unassigned"]
    assert [row["run_id"] for row in rows] == [None, None]
    assert [row["provider_id"] for row in rows] == ["pa", "pa"]
    assert [row["model"] for row in rows] == ["gpt-4o-mini", "gpt-4o-mini"]
    assert (rows[0]["tokens_in"], rows[0]["tokens_out"]) == (100, 10)
    assert (rows[1]["tokens_in"], rows[1]["tokens_out"]) == (200, 20)
    assert [row["prompt_id"] for row in rows] == [None, None]


def test_ac3_each_retry_attempt_writes_its_own_row(h: Harness) -> None:
    _runtime_prereqs(h)
    from app.llm.adapter import LLMReply, LLMUsage, ScriptedLLM

    llm = ScriptedLLM(
        [
            LLMReply(content="not-json", usage=LLMUsage(prompt_tokens=10, completion_tokens=2)),
            LLMReply(content='{"ok": true}', usage=LLMUsage(prompt_tokens=20, completion_tokens=3)),
        ]
    )
    runtime = runtime_with_client(llm, h.store, role=None, run_id=None, max_retries=1)
    result = runtime.run_step("retry.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert result.ok is True
    assert runtime.records[-1].attempts == 2
    rows = h.usage_rows()
    assert len(rows) == 2
    assert [(r["tokens_in"], r["tokens_out"]) for r in rows] == [(10, 2), (20, 3)]
    assert [r["status"] for r in rows] == ["OK", "OK"]
    assert {r["step_key"] for r in rows} == {"retry.step"}
    assert all(r["provider_id"] and r["model"] for r in rows)


def test_ac3_failed_provider_call_writes_one_failed_row_and_no_extra_call(h: Harness) -> None:
    _runtime_prereqs(h)
    from app.agents.runtime import StepFailed

    insert_project(h.conn, "P1")
    insert_run(h.conn, "R1", "P1")
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue("pa.m029.test", {"status": 500})
    factory = make_factory(h.store)
    runtime = runtime_for_role(factory, "test_architect", run_id="R1", max_retries=0)
    with pytest.raises(StepFailed):
        runtime.run_step("fail.step", system="SYS!", user="USR!", schema=_Out, skill_pins={})
    assert h.net.count("pa.m029.test") == 1
    rows = h.usage_rows()
    assert len(rows) == 1
    row = rows[0]
    assert row["status"] == "FAILED"
    assert row["provider_id"] == "pa"
    assert row["model"] == "gpt-4o-mini"
    assert row["step_key"] == "fail.step"
    assert row["role"] == "test_architect"
    assert row["run_id"] == "R1"
    assert row["tokens_estimated"] == 1
    assert isinstance(row["tokens_in"], int) and row["tokens_in"] >= 1
    assert isinstance(row["tokens_out"], int) and row["tokens_out"] >= 0
    assert isinstance(row["latency_ms"], int) and row["latency_ms"] >= 0


# -- AC-4: /usage/summary ----------------------------------------------------


def test_ac4_summary_route_contract_auth_and_bare_app_503(h: Harness) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)

    empty = h.get("/usage/summary")
    assert empty.status_code == 200, empty.text
    body = empty.json()
    assert set(body) == {
        "tokens_in",
        "tokens_out",
        "cost_usd",
        "calls",
        "latency_p50_ms",
        "latency_p95_ms",
        "fallback_calls",
    }
    assert body == {
        "tokens_in": 0,
        "tokens_out": 0,
        "cost_usd": None,
        "calls": 0,
        "latency_p50_ms": None,
        "latency_p95_ms": None,
        "fallback_calls": 0,
    }

    anonymous = TestClient(h.app)
    assert anonymous.get("/usage/summary").status_code == 401
    wrong = anonymous.get("/usage/summary", headers={"Authorization": "Bearer wrong"})
    assert wrong.status_code == 401
    assert anonymous.get("/usage/budget").status_code == 401

    from app.api.server import create_app

    bare_app = create_app(connection=h.conn, settings_keys=())
    bare = TestClient(bare_app)
    for path in ("/usage/summary", "/usage/budget"):
        response = bare.get(path)
        assert response.status_code == 503, (path, response.text)
        detail = response.json().get("detail")
        assert isinstance(detail, dict) and detail.get("code") == "not_registered", response.text
    assert bare.get("/healthz").status_code == 200


def test_ac4_summary_filters_aggregates_and_nearest_rank_percentiles(h: Harness) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY)
    model_id, p_in, p_out = pick_priced_model()
    insert_project(h.conn, "P1")
    insert_project(h.conn, "P2")
    insert_run(h.conn, "r1", "P1")
    insert_run(h.conn, "r2", "P2")

    rows = [
        ("u1", "r1", "test_architect", model_id, 100, 50, 10, 0, "OK", "2026-12-21T00:00:01Z"),
        ("u2", "r1", "test_architect", model_id, 200, 100, 20, 1, "OK", "2026-12-21T00:00:02Z"),
        ("u3", "r1", "optimizer", model_id, 300, 150, 30, 0, "FAILED", "2026-12-21T00:00:03Z"),
        ("u4", "r1", "optimizer", model_id, 400, 200, None, 0, "OK", "2026-12-21T00:00:04Z"),
        ("u5", "r2", "test_architect", model_id, 1000, 500, 100, 0, "OK", "2026-12-21T00:00:05Z"),
        ("u6", None, "optimizer", UNKNOWN_MODEL, 5, 5, 5, 0, "OK", "2026-12-21T00:00:06Z"),
    ]
    for rid, run_id, role, model, tin, tout, latency, fb, status, created in rows:
        insert_usage(
            h.conn,
            row_id=rid,
            run_id=run_id,
            role=role,
            model=model,
            tokens_in=tin,
            tokens_out=tout,
            latency_ms=latency,
            fallback_used=fb,
            status=status,
            created_at=created,
        )

    expected_p1 = (Decimal(1000) * p_in + Decimal(500) * p_out) / Decimal(1_000_000)

    project = h.get("/usage/summary", params={"project_id": "P1"})
    assert project.status_code == 200, project.text
    body = project.json()
    assert body["calls"] == 4
    assert body["tokens_in"] == 1000 and body["tokens_out"] == 500
    assert body["fallback_calls"] == 1
    assert body["latency_p50_ms"] == 20  # [10, 20, 30] nearest-rank ceil(0.5*3)=2
    assert body["latency_p95_ms"] == 30  # ceil(0.95*3)=3
    assert decimal_of(body["cost_usd"]) == expected_p1

    role_filter = h.get("/usage/summary", params={"project_id": "P1", "role": "test_architect"})
    assert role_filter.status_code == 200, role_filter.text
    body = role_filter.json()
    assert body["calls"] == 2
    assert body["tokens_in"] == 300 and body["tokens_out"] == 150
    assert body["fallback_calls"] == 1
    assert body["latency_p50_ms"] == 10  # [10, 20] ceil(1.0)=1
    assert body["latency_p95_ms"] == 20  # ceil(1.9)=2
    assert decimal_of(body["cost_usd"]) == (
        Decimal(300) * p_in + Decimal(150) * p_out
    ) / Decimal(1_000_000)

    optimizer = h.get("/usage/summary", params={"project_id": "P1", "role": "optimizer"})
    assert optimizer.status_code == 200, optimizer.text
    body = optimizer.json()
    assert body["calls"] == 2
    assert body["tokens_in"] == 700 and body["tokens_out"] == 350
    assert body["latency_p50_ms"] == 30
    assert body["latency_p95_ms"] == 30
    assert decimal_of(body["cost_usd"]) == (
        Decimal(700) * p_in + Decimal(350) * p_out
    ) / Decimal(1_000_000)

    by_run = h.get("/usage/summary", params={"run_id": "r2"})
    assert by_run.status_code == 200, by_run.text
    body = by_run.json()
    assert body["calls"] == 1
    assert body["tokens_in"] == 1000 and body["tokens_out"] == 500
    assert body["latency_p50_ms"] == 100 and body["latency_p95_ms"] == 100

    missing = h.get("/usage/summary", params={"run_id": "missing-run"})
    assert missing.status_code == 200, missing.text
    assert missing.json()["calls"] == 0
    assert missing.json()["cost_usd"] is None

    # unfiltered includes the NULL-run unpriced row => cost null, call counted
    unfiltered = h.get("/usage/summary")
    assert unfiltered.status_code == 200, unfiltered.text
    body = unfiltered.json()
    assert body["calls"] == 6
    assert body["tokens_in"] == 2005 and body["tokens_out"] == 1005
    assert body["cost_usd"] is None
    assert body["latency_p50_ms"] == 20  # [5, 10, 20, 30, 100] ceil(2.5)=3
    assert body["latency_p95_ms"] == 100  # ceil(4.75)=5


def test_ac4_cost_null_when_any_token_row_unpriced_and_zero_token_rows_cost_zero(
    h: Harness,
) -> None:
    need_module("app.api.usage_router")
    require_v8(h.conn)
    require_setting_keys(TOKENS_KEY, COST_KEY)
    model_id, p_in, p_out = pick_priced_model()
    insert_project(h.conn, "P3")
    for run_id in ("r3", "r4", "r5", "r6"):
        insert_run(h.conn, run_id, "P3")

    insert_usage(h.conn, row_id="x1", run_id="r3", model=model_id, tokens_in=100, tokens_out=50)
    insert_usage(h.conn, row_id="x2", run_id="r3", model=UNKNOWN_MODEL, tokens_in=1, tokens_out=0)
    r3 = h.get("/usage/summary", params={"run_id": "r3"})
    assert r3.status_code == 200, r3.text
    body = r3.json()
    assert body["calls"] == 2
    assert body["tokens_in"] == 101 and body["tokens_out"] == 50
    assert body["cost_usd"] is None

    insert_usage(h.conn, row_id="x3", run_id="r4", model=model_id, tokens_in=100, tokens_out=50)
    insert_usage(h.conn, row_id="x4", run_id="r4", model=UNKNOWN_MODEL, tokens_in=0, tokens_out=0)
    r4 = h.get("/usage/summary", params={"run_id": "r4"})
    assert r4.status_code == 200, r4.text
    body = r4.json()
    assert body["calls"] == 2
    assert decimal_of(body["cost_usd"]) == (
        Decimal(100) * p_in + Decimal(50) * p_out
    ) / Decimal(1_000_000)

    insert_usage(h.conn, row_id="x5", run_id="r5", model=UNKNOWN_MODEL, tokens_in=0, tokens_out=0)
    r5 = h.get("/usage/summary", params={"run_id": "r5"})
    assert r5.status_code == 200, r5.text
    assert r5.json()["cost_usd"] is not None
    assert decimal_of(r5.json()["cost_usd"]) == Decimal("0")

    insert_usage(
        h.conn, row_id="x6", run_id="r6", model=model_id, tokens_in=1, tokens_out=1, latency_ms=None
    )
    r6 = h.get("/usage/summary", params={"run_id": "r6"})
    assert r6.status_code == 200, r6.text
    body = r6.json()
    assert body["calls"] == 1
    assert body["latency_p50_ms"] is None and body["latency_p95_ms"] is None


# -- AC-5: prompts/responses/secrets never hit storage or responses -----------


def test_ac5_usage_table_and_responses_hold_no_prompt_response_or_secret(
    h: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    _runtime_prereqs(h)
    # Credential-shaped sentinels are assembled at runtime from fragments, so
    # no raw credential literal or assignment shape lives in source.
    body_tag = "m029" + "-leak-" + "9f8e7d6c"
    cred_one = "s" + "k-" + "live" + "-" + body_tag
    cred_two = (
        "e"
        + "yJ"
        + "hbGciOiJIUzI1NiJ9"
        + "."
        + "eyJzdWIiOiJNM"
        + "DI5In0"
        + "."
        + "c2lnbmF0dXJl"
    )
    cred_three = "P" + "@ss" + "w0rd" + "-M029-" + "Sentinel" + "!"
    pass_label = "pass" + "word"
    prompt_sentinel = "PROMPT-SENTINEL-M029"
    response_sentinel = "RESPONSE-SENTINEL-M029"
    sentinels = [cred_one, cred_two, cred_three, prompt_sentinel, response_sentinel]

    insert_project(h.conn, "P5")
    insert_run(h.conn, "R5", "P5")
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    h.net.queue(
        "pa.m029.test",
        {
            "content": json.dumps({"answer": response_sentinel}),
            "usage": {"prompt_tokens": 120, "completion_tokens": 30},
        },
    )
    caplog.set_level(logging.DEBUG)
    factory = make_factory(h.store)
    runtime = runtime_with_client(
        factory.client_for("test_architect"), h.store, role=None, run_id="R5"
    )
    user_prompt = f"{prompt_sentinel} key={cred_one} jwt={cred_two} {pass_label}={cred_three}"
    answer = runtime.run_step(
        "leak.step", system="SYS!", user=user_prompt, schema=_Answer, skill_pins={}
    )
    assert answer.answer == response_sentinel

    info = h.conn.execute("PRAGMA table_info(llm_usage)").fetchall()
    assert [row[1] for row in info] == LLM_USAGE_COLUMNS

    db_text = all_table_text(h.conn)
    for sentinel in sentinels:
        assert sentinel not in db_text, f"sentinel leaked into sqlite tables: {sentinel[:12]}"
    scan_db(h.conn)

    for suffix in ("", "-wal", "-shm"):
        path = Path(str(h.db_path) + suffix)
        if path.exists():
            blob = path.read_bytes().decode("utf-8", errors="ignore")
            for sentinel in sentinels:
                assert sentinel not in blob, f"sentinel leaked into {path.name}"

    for sentinel in sentinels:
        assert sentinel not in caplog.text, f"sentinel leaked into logs: {sentinel[:12]}"

    outbound = json.dumps(h.net.last_payload("pa.m029.test"))
    assert (
        cred_one not in outbound
        and cred_two not in outbound
        and cred_three not in outbound
    )
    assert API_KEY_PLACEHOLDER in outbound

    for path in ("/usage/summary", "/usage/budget"):
        response = h.get(path, params={"run_id": "R5"})
        assert response.status_code == 200, (path, response.text)
        for sentinel in sentinels:
            assert sentinel not in response.text, (path, sentinel[:12])

    # blocked error path must not echo secrets either
    blocked = h.put_setting_value(TOKENS_KEY, 0)
    assert blocked.status_code == 200, blocked.text
    requests_before = h.net.count()
    runtime_mod = need_module("app.agents.runtime")
    budget_exc = getattr(runtime_mod, "BudgetExceeded", None)
    assert budget_exc is not None, "app.agents.runtime must export BudgetExceeded"
    runtime2 = runtime_with_client(
        factory.client_for("test_architect"), h.store, role=None, run_id=None
    )
    with pytest.raises(budget_exc) as failed:
        runtime2.run_step(
            "leak.blocked", system="SYS!", user=user_prompt, schema=_Answer, skill_pins={}
        )
    assert h.net.count() == requests_before
    rendered = f"{failed.value} {failed.value!r}"
    for sentinel in sentinels:
        assert sentinel not in rendered


# -- AC-6: baseline compatibility --------------------------------------------


def test_ac6_default_contract_surface_unchanged_and_golden_payload_zero_diff(h: Harness) -> None:
    _runtime_prereqs(h)
    from app.agents.runtime import estimate_tokens
    from app.api.events import WS_EVENT_NAMES
    from app.models.bindings import BINDING_FIELDS
    from app.settings.registry import DEFAULT_SETTING_KEYS

    assert len(support.ROLES) == 5
    assert BINDING_FIELDS == {"provider_id", "model", "max_tokens", "fallback"}
    assert len(WS_EVENT_NAMES) == 8
    assert DEFAULT_SETTING_KEYS == ()

    h.seed_provider("pa")
    mapping = h.bind_all("pa", "gpt-4o-mini", max_tokens=None)
    assert len(mapping) == 5
    stored = h.store.resolve(key="models.bindings", scope="global", scope_id="")
    assert isinstance(stored.value, dict)
    assert set(stored.value) == set(support.ROLES)
    for entry in stored.value.values():
        assert set(entry) == {"provider_id", "model", "max_tokens", "fallback"}

    h.net.queue("pa.m029.test", {"content": '{"ok": true}'})
    factory = make_factory(h.store)
    client = factory.client_for("test_architect")
    runtime = runtime_with_client(client, h.store, role=None, run_id=None)
    result = runtime.run_step(
        "golden.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True
    runtime_payload = h.net.last_payload("pa.m029.test")

    h.net.queue("pa.m029.test", {"content": '{"ok": true}'})
    client.chat(
        messages=[
            {"role": "system", "content": "SYS!"},
            {"role": "user", "content": "USR!"},
        ],
        model="gpt-4o-mini",
        temperature=0.0,
    )
    baseline_payload = h.net.last_payload("pa.m029.test")

    assert runtime_payload == baseline_payload, "golden payload diff must be 0"
    assert runtime_payload["temperature"] == 0.0
    assert runtime_payload["model"] == "gpt-4o-mini"
    assert runtime_payload["messages"] == [
        {"role": "system", "content": "SYS!"},
        {"role": "user", "content": "USR!"},
    ]
    assert "max_tokens" not in runtime_payload
    assert set(runtime_payload) <= {"model", "messages", "temperature"}

    record = runtime.records[-1]
    assert record.status == "SUCCEEDED"
    assert record.attempts == 1
    assert record.tokens_charged == estimate_tokens("SYS!", "USR!")

    requests_before_replay = h.net.count()
    replay = runtime.run_step(
        "golden.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert replay.ok is True
    assert h.net.count() == requests_before_replay, "replay must not call the provider"
    assert len(runtime.records) == 1, "replay must not append a new StepRecord"
    assert runtime.records[-1] == record


def test_ac6_legacy_runtime_without_settings_never_touches_the_ledger(h: Harness) -> None:
    _runtime_prereqs(h)
    from app.agents.runtime import AgentRuntime
    from app.llm.adapter import ScriptedLLM

    runtime = AgentRuntime(ScriptedLLM(['{"ok": true}']))
    result = runtime.run_step(
        "legacy.step", system="SYS!", user="USR!", schema=_Out, skill_pins={}
    )
    assert result.ok is True
    assert h.usage_rows() == []
    assert h.net.count() == 0


# -- SEC-M029-01: provider usage ints beyond SQLite INT64 must not lose rows ----


def test_sec_m029_01_oversized_provider_usage_is_clamped_and_cap_does_not_fail_open(
    h: Harness,
) -> None:
    """Closure oracle SEC-M029-01 (threat model B4->B3).

    Provider-controlled usage ints beyond SQLite INT64 must be clamped to
    ``[0, INT64_MAX]`` before INSERT so no row is lost to OverflowError and an
    opted-in ``usage.budget.max_tokens_per_run`` cap cannot fail open.
    """
    _runtime_prereqs(h)
    from app.agents.runtime import BudgetExceeded
    from app.llm.usage import INT64_MAX, UsageLedger, UsageRow

    huge = 10**30
    ledger = UsageLedger(h.conn)
    ledger.record(
        UsageRow(
            run_id=None,
            step_key="sec.01",
            role="unassigned",
            provider_id="pa",
            model="gpt-4o-mini",
            prompt_id=None,
            prompt_version=None,
            tokens_in=huge,
            tokens_out=huge,
            tokens_estimated=0,
            latency_ms=huge,
            fallback_used=0,
            status="OK",
        )
    )
    rows = h.usage_rows()
    assert len(rows) == 1, "the clamped row must be stored, never lost to OverflowError"
    assert rows[0]["tokens_in"] == INT64_MAX
    assert rows[0]["tokens_out"] == INT64_MAX
    assert 0 <= rows[0]["latency_ms"] <= INT64_MAX
    h.conn.execute("DELETE FROM llm_usage")
    h.conn.commit()

    # End-to-end: call 1 reports an out-of-range usage count; the ledger row is
    # kept and the run's token cap still blocks call 2 (never fails open).
    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P91")
    insert_run(h.conn, "RS1", "P91")
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": huge, "completion_tokens": 7}},
    )
    assert h.set_setting(TOKENS_KEY, 1000).status_code == 200
    result = runtime_with_client(
        make_factory(h.store).client_for("test_architect"),
        h.store,
        role=None,
        run_id="RS1",
        project_id="P91",
    ).run_step(
        "sec.01.call1", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
    )
    assert result.ok is True
    rows = h.usage_rows("run_id = ?", ("RS1",))
    assert len(rows) == 1, "a clamped usage row must still be accounted in the run"
    assert rows[0]["tokens_in"] == INT64_MAX
    assert rows[0]["tokens_out"] == 7

    blocked = runtime_with_client(
        make_factory(h.store).client_for("test_architect"),
        h.store,
        role=None,
        run_id="RS1",
        project_id="P91",
    )
    with pytest.raises(BudgetExceeded):
        blocked.run_step(
            "sec.01.call2", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    assert h.net.count("pa.m029.test") == 1, "the cap must not fail open after a clamped row"
    assert len(h.usage_rows("run_id = ?", ("RS1",))) == 1


# -- SEC-M029-C2: aggregate overflow over two clamped rows ---------------------


def test_sec_m029_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks(
    h: Harness,
) -> None:
    """Closure oracle SEC-M029-C2 (threat model B4->B3/B5).

    Two provider calls reporting ``2**63`` write two ``INT64_MAX`` rows; the summary
    and budget routes must still answer 200 with Python-int aggregates, and the run
    token cap must still block the next call (0 requests, 0 new rows).
    """
    _runtime_prereqs(h)
    from app.agents.runtime import BudgetExceeded
    from app.llm.usage import INT64_MAX

    h.seed_provider("pa")
    h.bind_all("pa", "gpt-4o-mini")
    insert_project(h.conn, "P92")
    insert_run(h.conn, "RS2", "P92")
    huge = 2**63
    h.net.queue(
        "pa.m029.test",
        {"content": '{"ok": true}', "usage": {"prompt_tokens": huge, "completion_tokens": 1}},
        {"content": '{"ok": true}', "usage": {"prompt_tokens": huge, "completion_tokens": 1}},
    )
    for i in range(2):
        rt = runtime_with_client(
            make_factory(h.store).client_for("test_architect"),
            h.store,
            role=None,
            run_id="RS2",
            project_id="P92",
        )
        rt.run_step(
            f"c2.{i}", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    rows = h.usage_rows("run_id = ?", ("RS2",))
    assert len(rows) == 2
    for row in rows:
        assert row["tokens_in"] == INT64_MAX
        assert row["tokens_out"] == 1
    s = h.get("/usage/summary", params={"run_id": "RS2"})
    assert s.status_code == 200, s.text
    assert s.json()["tokens_in"] == 2 * INT64_MAX
    b = h.get("/usage/budget", params={"run_id": "RS2"})
    assert b.status_code == 200, b.text
    assert b.json()["spent"]["tokens"] == 2 * (INT64_MAX + 1)
    assert h.set_setting(TOKENS_KEY, 1000).status_code == 200
    b2 = h.get("/usage/budget", params={"run_id": "RS2"})
    assert b2.status_code == 200, b2.text
    assert b2.json()["remaining"]["tokens"] == 0
    rt3 = runtime_with_client(
        make_factory(h.store).client_for("test_architect"),
        h.store,
        role=None,
        run_id="RS2",
        project_id="P92",
    )
    with pytest.raises(BudgetExceeded):
        rt3.run_step(
            "c2.blocked", system="SYS!", user="USR!", schema=_Out, max_tokens=10, skill_pins={}
        )
    assert h.net.count("pa.m029.test") == 2, "no request may leave after the cap is exceeded"
    assert len(h.usage_rows("run_id = ?", ("RS2",))) == 2


# -- B3: spent cost sums priced rows even when an unpriced row is present -------


def test_ac10_spent_cost_sums_priced_rows_when_an_unpriced_row_is_present(h: Harness) -> None:
    """B3 closure: a mixed priced + unpriced run reports the priced-row sum."""
    _runtime_prereqs(h)
    from app.llm.usage import spent_totals

    model_id, p_in, p_out = pick_priced_model()
    insert_project(h.conn, "P96")
    insert_run(h.conn, "R96", "P96")
    insert_usage(h.conn, row_id="u1", run_id="R96", model=model_id, tokens_in=100, tokens_out=50)
    insert_usage(
        h.conn, row_id="u2", run_id="R96", model=UNKNOWN_MODEL, tokens_in=40, tokens_out=10
    )
    spent_tokens, spent_cost = spent_totals(h.conn, run_id="R96")
    assert spent_tokens == 200
    expected = (Decimal(100) * p_in + Decimal(50) * p_out) / Decimal(1_000_000)
    assert spent_cost == expected, f"priced rows must be summed, got {spent_cost}"
    route = h.get("/usage/budget", params={"run_id": "R96"})
    assert route.status_code == 200, route.text
    assert decimal_of(route.json()["spent"]["cost_usd"]) == expected
