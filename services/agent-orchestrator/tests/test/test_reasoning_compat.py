"""M-030 / F-101 acceptance oracles — compat, API and settings (AC-10, AC-12, AC-13).

Wave 1, test-first: written from ``ba/00-lean-spec.md`` and the frozen F-101
brief before implementation. Covers the m017.1 golden compatibility (AC-10 +
AC-12), the read-only ``/reasoning/*`` contract with the 7 v2 signals (AC-12)
and the ``reasoning.calibrated`` setting through the M-015 ladder, audit and
422 refusal (AC-13). Fully offline: scripted LLM, temp SQLite DB.
"""
from __future__ import annotations

import json

import pytest
from pydantic import BaseModel

from work_evaluation_oracle_support import (
    PROJECT_ID,
    SIGNAL_NAMES,
    ScriptedLLM,
    SettingsPut,
    fresh_db,
    make_app,
    need_attr,
    need_module,
    no_network,
    row_counts,
    seed_project,
    setting_spec,
    snapshot_counts,
)


class _Out(BaseModel):
    answer: str


def _factor_map(rows) -> dict[str, int]:
    mapped: dict[str, int] = {}
    for row in rows:
        if isinstance(row, dict):
            name = row.get("signal", row.get("name"))
            points = row.get("points", row.get("value"))
        else:
            name, points = row[0], row[1]
        assert name is not None and points is not None, f"malformed factor row: {row!r}"
        mapped[str(name)] = int(points)
    return mapped


def _signal_names(raw) -> set[str]:
    parsed = json.loads(raw) if isinstance(raw, str) else raw
    if isinstance(parsed, dict):
        if set(parsed) == set(SIGNAL_NAMES):
            return set(parsed)
        for key in ("signals", "names", "items"):
            nested = parsed.get(key)
            if isinstance(nested, dict):
                return set(nested)
            if isinstance(nested, list):
                return set(nested)
        return set(parsed)
    if isinstance(parsed, (list, tuple)):
        return set(parsed)
    pytest.fail(f"signals_json is not a signal mapping/list: {raw!r}")


# -------------------------------------------------------------------- AC-10


def test_f101_ac10_default_policy_golden_matches_m017_1_and_keeps_knobs(
    tmp_path, monkeypatch
):
    """AC-10: with the 4 new signals at defaults the decision is byte-identical to m017.1."""
    complexity = need_module("app.agents.complexity")
    TaskSignals = need_attr(complexity, "TaskSignals")
    decide_effort = need_attr(complexity, "decide_effort")
    score = need_attr(complexity, "score")
    factor_breakdown = need_attr(complexity, "factor_breakdown")
    from app.agents.runtime import AgentRuntime

    assert need_attr(complexity, "POLICY_VERSION") == "m017.2", (
        "the policy version must bump to m017.2 while the m017.1 decisions stay golden"
    )
    assert tuple(complexity.BAND_THRESHOLDS) == (15, 35, 60)
    assert tuple(complexity.LEVELS) == ("minimal", "low", "medium", "high")
    assert dict(complexity.TASK_CLASS_WEIGHT) == {
        "quick": 0,
        "generation": 8,
        "analysis": 10,
        "healing": 14,
    }

    goldens = (
        ({"prompt_chars": 0, "task_class": "quick"}, 0, "minimal", 1.0),
        ({"prompt_chars": 1200, "task_class": "generation"}, 11, "minimal", 1.0),
        ({"prompt_chars": 4000, "task_class": "healing", "retry_count": 1}, 39, "medium", 1.5),
        ({"prompt_chars": 12000, "task_class": "analysis"}, 40, "medium", 1.5),
        (
            {"prompt_chars": 12000, "task_class": "healing", "retry_count": 1},
            59,
            "medium",
            1.5,
        ),
        (
            {"prompt_chars": 12000, "task_class": "healing", "retry_count": 2},
            74,
            "high",
            2.0,
        ),
        (
            {"prompt_chars": 100000, "task_class": "healing", "retry_count": 100},
            30 + 14 + 30,
            "high",
            2.0,
        ),
    )
    for kwargs, expected_score, expected_level, expected_multiplier in goldens:
        signals = TaskSignals(**kwargs)
        # the four new signals must default to zero/empty (m017.1 compatibility)
        assert getattr(signals, "context_items", 0) == 0, kwargs
        assert getattr(signals, "required_tools", 0) == 0, kwargs
        assert getattr(signals, "ambiguity_markers", 0) == 0, kwargs
        assert not getattr(signals, "artifact_kind", ""), kwargs
        assert score(signals) == expected_score, f"{kwargs}: score drifted"
        decision = decide_effort(task_signals=signals, supported=complexity.SUPPORTED_EFFORTS)
        assert decision.score == expected_score, (kwargs, decision)
        assert decision.level == expected_level, (kwargs, decision)
        assert decision.effort == expected_level, (kwargs, decision)
        assert decision.max_tokens_multiplier == expected_multiplier, (kwargs, decision)
        assert getattr(decision, "policy_version", None) == "m017.2", decision

    for total, band in (
        (0, "minimal"),
        (14, "minimal"),
        (15, "low"),
        (34, "low"),
        (35, "medium"),
        (59, "medium"),
        (60, "high"),
        (100, "high"),
    ):
        assert complexity.level_for_score(total) == band, f"band boundary {total} drifted"

    capped = TaskSignals(
        prompt_chars=1_000_000,
        context_items=500,
        required_tools=500,
        ambiguity_markers=500,
        artifact_kind="diff",
        task_class="healing",
        retry_count=500,
    )
    assert tuple(factor_breakdown(capped)) == (
        ("prompt", 30),
        ("context", 20),
        ("tools", 20),
        ("ambiguity", 12),
        ("artifact", 10),
        ("task_class", 14),
        ("retry", 30),
    ), "the existing per-factor caps must not change"

    # kill-switch stays a no-op on the wire while still scoring the level
    monkeypatch.setenv("QA_REASONING_DISABLED", "1")
    llm = ScriptedLLM(['{"answer": "ok"}'], supports=True)
    runtime = AgentRuntime(llm)
    runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    records = getattr(runtime, "reasoning_decisions", None)
    if records is None:
        records = getattr(runtime, "reasoning_trace", None)
    assert records, "AgentRuntime must record the reasoning decision on reasoning_decisions"
    record = list(records)[-1]
    assert "reasoning_effort" not in llm.calls[0], llm.calls[0]
    assert record.effort_sent is None, record
    assert record.reason == "kill_switch", record
    assert record.level in complexity.LEVELS, record


# -------------------------------------------------------------------- AC-12


def test_f101_ac12_status_and_preview_expose_v2_signals_factors_and_read_only(
    tmp_path, monkeypatch
):
    """AC-12: status lists 7 signals + m017.2; preview returns 7 factors; both read-only."""
    complexity = need_module("app.agents.complexity")
    conn = fresh_db(tmp_path, "reasoning-status.db")
    seed_project(conn, PROJECT_ID)
    attempts = no_network(monkeypatch)
    app, client = make_app(conn)

    from fastapi.testclient import TestClient

    anonymous = TestClient(app)
    assert anonymous.get("/reasoning/status").status_code == 401
    assert anonymous.post("/reasoning/preview", json={"text": "hello"}).status_code == 401

    before = snapshot_counts(conn)
    status = client.get("/reasoning/status")
    assert status.status_code == 200, f"GET /reasoning/status -> {status.status_code}: {status.text[:400]}"
    status_body = status.json()
    for key in ("is_set", "level", "scope", "scope_id", "reason"):
        assert key in status_body, f"existing status field {key!r} dropped: {status_body!r}"
    assert status_body.get("policy_version") == "m017.2", (
        f"GET /reasoning/status must report policy_version m017.2: {status_body!r}"
    )
    assert "signals_json" in status_body, (
        f"GET /reasoning/status must list the 7 v2 signals in signals_json: {status_body!r}"
    )
    assert _signal_names(status_body["signals_json"]) == set(SIGNAL_NAMES), status_body["signals_json"]

    preview_body = {
        "text": "x" * 1600,
        "task_type": "analysis",
        "context_items": 12,
        "required_tools": 3,
        "ambiguity_markers": 2,
        "artifact_kind": "artifact",
        "retry_count": 1,
    }
    preview = client.post("/reasoning/preview", json=preview_body)
    assert preview.status_code == 200, (
        f"POST /reasoning/preview with the 4 new signals -> {preview.status_code}: {preview.text[:500]}"
    )
    card = preview.json()
    assert card.get("policy_version") == "m017.2", card
    assert card.get("score") == 74, card
    assert card.get("level") == "high", card
    assert card.get("effort") == "high", card
    assert card.get("effort_sent") == "high", card
    factors = _factor_map(card.get("factors") or [])
    assert factors == {
        "prompt": 4,
        "context": 20,
        "tools": 12,
        "ambiguity": 8,
        "artifact": 5,
        "task_class": 10,
        "retry": 15,
    }, f"preview must return all 7 clamped factors: {factors}"
    assert sum(factors.values()) == card["score"]

    signals = complexity.TaskSignals(**preview_body_signals(preview_body))
    expected = complexity.decide_effort(
        task_signals=signals, supported=complexity.SUPPORTED_EFFORTS
    )
    assert (card["score"], card["level"], card["effort"]) == (
        expected.score,
        expected.level,
        expected.effort,
    ), f"preview and runtime decision core must agree: {card!r} vs {expected!r}"

    default_preview = client.post("/reasoning/preview", json={"text": "hello"})
    assert default_preview.status_code == 200, default_preview.text[:400]
    assert default_preview.json().get("policy_version") == "m017.2"
    assert len(default_preview.json().get("factors") or []) == 7

    assert snapshot_counts(conn) == before, "/reasoning/* must stay read-only"
    assert attempts == [], f"/reasoning/* attempted network calls: {attempts}"


def preview_body_signals(body: dict) -> dict:
    return {
        "prompt_chars": len(body["text"]),
        "context_items": body["context_items"],
        "required_tools": body["required_tools"],
        "ambiguity_markers": body["ambiguity_markers"],
        "task_class": body["task_type"],
        "retry_count": body["retry_count"],
        "artifact_kind": body["artifact_kind"],
    }


# -------------------------------------------------------------------- AC-13


def _resolved_value(resolved) -> object:
    if isinstance(resolved, dict):
        return resolved.get("value")
    return getattr(resolved, "value", resolved)


def test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app(tmp_path):
    """AC-13/BR-10: bool default false, non-secret, ladder + 1 audit/write, 422 bad type."""
    conn = fresh_db(tmp_path, "reasoning-calibrated-setting.db")
    seed_project(conn, PROJECT_ID)
    app, client = make_app(conn)
    store = SettingsPut(client)

    spec = setting_spec("reasoning.calibrated")
    assert spec.type == "bool", f"reasoning.calibrated must be a bool setting: {spec!r}"
    assert spec.default is False, f"reasoning.calibrated must default to false: {spec!r}"
    assert spec.secret is False, f"reasoning.calibrated must be non-secret: {spec!r}"

    schema = client.get("/settings/schema")
    assert schema.status_code == 200, schema.text[:300]
    schema_items = schema.json().get("items", [])
    schema_spec = next(
        (item for item in schema_items if isinstance(item, dict) and item.get("key") == "reasoning.calibrated"),
        None,
    )
    assert schema_spec is not None, "reasoning.calibrated missing from GET /settings/schema"
    assert schema_spec.get("default") is False, schema_spec
    assert schema_spec.get("secret") is False, schema_spec
    assert schema_spec.get("type", schema_spec.get("value_type")) == "bool", schema_spec

    listed = client.get("/settings", params={"key": "reasoning.calibrated", "scope": "global"})
    assert listed.status_code == 200, listed.text[:300]
    for item in listed.json().get("items", []):
        if isinstance(item, dict) and item.get("key") == "reasoning.calibrated" and item.get("scope") == "global":
            assert item.get("value") is False, f"unset default must read false: {item!r}"

    # wrong type -> 422 typed, zero rows written
    before = row_counts(conn)
    bad = store.put("reasoning.calibrated", "maybe", scope="global")
    assert bad.status_code == 422, (
        f"a non-bool value must be refused 422: {bad.status_code} {bad.text[:300]!r}"
    )
    assert row_counts(conn) == before == (0, 0), (
        f"a refused write must not touch app_settings/audit: {row_counts(conn)}"
    )

    # valid write at global appends exactly one app_settings row + one audit row
    ok = store.ok("reasoning.calibrated", True, scope="global")
    assert ok.status_code == 200
    assert row_counts(conn) == (1, 1), f"one write = one row + one audit row: {row_counts(conn)}"

    # project layer wins over global through the M-015 ladder
    ok_project = store.ok("reasoning.calibrated", False, scope="project", scope_id=PROJECT_ID)
    assert ok_project.status_code == 200
    assert row_counts(conn) == (2, 2), f"second write = second audit row: {row_counts(conn)}"
    settings_store = app.state.settings
    project_value = settings_store.resolve(
        key="reasoning.calibrated", scope="project", scope_id=PROJECT_ID
    )
    global_value = settings_store.resolve(
        key="reasoning.calibrated", scope="global", scope_id=""
    )
    assert _resolved_value(project_value) is False, (
        f"project layer must override global: {project_value!r}"
    )
    assert _resolved_value(global_value) is True, f"global layer holds true: {global_value!r}"

    # bare app (DEFAULT_SETTING_KEYS = ()) still boots; the key is shipped, not required
    from app.api.server import DEFAULT_SETTING_KEYS

    assert tuple(DEFAULT_SETTING_KEYS) == (), "DEFAULT_SETTING_KEYS must stay empty"
    bare_app, bare_client = make_app(conn, keys="bare")
    assert bare_client.get("/reasoning/status").status_code == 200, (
        "a bare app without shipped setting keys must still boot and serve /reasoning/status"
    )
