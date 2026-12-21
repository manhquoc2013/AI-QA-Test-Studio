"""M-030 / F-101 acceptance oracles — Reasoning Policy v2 (AC-9, AC-11, AC-13 behaviour).

Wave 1, test-first: written from ``ba/00-lean-spec.md`` and the frozen F-101
brief before implementation. Expected red until ``complexity`` bumps to
``m017.2``, ``AgentRuntime`` folds the four new local signals into
``TaskSignals``, profiles clamp the effort with reason ``profile_clamp`` and
``reasoning.calibrated`` exists. Fully offline: scripted LLM, temp SQLite DB.
"""
from __future__ import annotations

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
    signal_value,
)


class _Out(BaseModel):
    answer: str


def _trace(runtime):
    records = getattr(runtime, "reasoning_decisions", None)
    if records is None:
        records = getattr(runtime, "reasoning_trace", None)
    assert records, (
        "AgentRuntime must record the step's reasoning decision on reasoning_decisions"
    )
    return list(records)[-1]


# --------------------------------------------------------------------- AC-9


def test_f101_ac9_runtime_loads_seven_signals_and_factor_breakdown_sums_to_score(
    tmp_path, monkeypatch
):
    """AC-9: all 7 signals reach TaskSignals; the 7 clamped factors sum to the score."""
    complexity = need_module("app.agents.complexity")
    TaskSignals = need_attr(complexity, "TaskSignals")
    factor_breakdown = need_attr(complexity, "factor_breakdown", hint="7 (name, points) terms")
    decide_effort = need_attr(complexity, "decide_effort")
    score = need_attr(complexity, "score")
    from app.agents.runtime import AgentRuntime

    assert need_attr(complexity, "POLICY_VERSION") == "m017.2"

    signals = TaskSignals(
        prompt_chars=1600,
        context_items=12,
        required_tools=3,
        ambiguity_markers=2,
        task_class="analysis",
        retry_count=1,
        artifact_kind="artifact",
    )
    factors = factor_breakdown(signals)
    assert [name for name, _ in factors] == [
        "prompt",
        "context",
        "tools",
        "ambiguity",
        "artifact",
        "task_class",
        "retry",
    ], f"factor_breakdown must expose the 7 fixed factors: {factors!r}"
    assert dict(factors) == {
        "prompt": 4,      # 1600 // 400
        "context": 20,    # min(12 * 3, 20)
        "tools": 12,      # min(3 * 4, 20)
        "ambiguity": 8,   # min(2 * 4, 12)
        "artifact": 5,    # other artifact = 5
        "task_class": 10, # analysis
        "retry": 15,      # 1 * 15, cap 30
    }, f"clamped factor constants drifted: {dict(factors)}"
    assert sum(points for _, points in factors) == score(signals) == 74
    decision = decide_effort(task_signals=signals, supported=complexity.LEVELS)
    assert decision.score == 74 and decision.level == "high" and decision.effort == "high", decision
    assert getattr(decision, "policy_version", None) == "m017.2", (
        f"ReasoningDecision must carry policy_version m017.2: {decision!r}"
    )
    # same signals -> same answer (no clock, no I/O)
    assert factor_breakdown(signals) == factors

    # runtime: the step's local signal intake reaches TaskSignals + trace.
    monkeypatch.delenv("QA_REASONING_DISABLED", raising=False)
    llm = ScriptedLLM(['{"answer": "ok"}'], supports=True)
    runtime = AgentRuntime(llm)
    runtime.run_step(
        "analysis.design",
        system="s",
        user="u",
        schema=_Out,
        context_items=12,
        required_tools=3,
        ambiguity_markers=2,
        artifact_kind="artifact",
    )
    record = _trace(runtime)
    assert record.policy_version == "m017.2", f"trace policy_version: {record.policy_version!r}"
    observed = {name: signal_value(record, name) for name in SIGNAL_NAMES}
    assert observed["prompt_chars"] == 2, observed
    assert observed["context_items"] == 12, observed
    assert observed["required_tools"] == 3, observed
    assert observed["ambiguity_markers"] == 2, observed
    assert observed["artifact_kind"] == "artifact", observed
    assert observed["retry_count"] == 0, observed
    assert isinstance(observed["task_class"], str), observed

    expected_total = 0 + 20 + 12 + 8 + 5 + complexity.TASK_CLASS_WEIGHT.get(
        observed["task_class"], 0
    ) + 0
    assert record.score == expected_total, (
        f"runtime score {record.score} must equal the 7 fitted factors ({expected_total})"
    )
    assert record.level == complexity.level_for_score(expected_total), record
    assert record.effort == record.level, record
    assert llm.calls[0].get("reasoning_effort") == record.effort_sent == record.effort, (
        f"effort/sent mismatch: trace={record!r} call={llm.calls[0]!r}"
    )


# -------------------------------------------------------------------- AC-11


def _profile_put(client, profiles: dict, *, if_revision: int):
    return client.put(
        "/agents/profiles",
        json={
            "profiles": profiles,
            "if_revision": if_revision,
            "scope": "project",
            "scope_id": PROJECT_ID,
        },
    )


def test_f101_ac11_profile_bounds_clamp_effort_and_reason_profile_clamp(
    tmp_path, monkeypatch
):
    """AC-11: effort is clamped inside [effort_min, effort_max] with reason profile_clamp."""
    from app.agents.runtime import AgentRuntime

    monkeypatch.delenv("QA_REASONING_DISABLED", raising=False)
    conn = fresh_db(tmp_path, "reasoning-clamp.db")
    seed_project(conn, PROJECT_ID)
    app, client = make_app(conn)
    store = SettingsPut(client)

    assert row_counts(conn) == (0, 0), f"clean settings baseline: {row_counts(conn)}"
    put = _profile_put(
        client, {"test_architect": {"effort_min": "medium", "effort_max": "high"}}, if_revision=0
    )
    assert put.status_code == 200, f"PUT /agents/profiles -> {put.status_code}: {put.text[:400]}"
    assert row_counts(conn) == (1, 1), (
        f"one valid profile PUT = one app_settings row + one audit row: {row_counts(conn)}"
    )

    # M-028 validation refuses a wrongly-typed field: 422, zero rows, CAS not consumed.
    invalid = _profile_put(client, {"test_architect": {"effort_min": 3}}, if_revision=1)
    assert invalid.status_code == 422, (
        f"non-string effort_min must be refused 422: {invalid.status_code} {invalid.text[:300]!r}"
    )
    assert row_counts(conn) == (1, 1), (
        f"a refused profile PUT must not touch app_settings/audit: {row_counts(conn)}"
    )

    def run(step_key: str, *, system: str = "s", user: str = "u", **signals):
        llm = ScriptedLLM(['{"answer": "ok"}'], supports=True)
        runtime = AgentRuntime(
            llm,
            settings=app.state.settings,
            project_id=PROJECT_ID,
            role="test_architect",
            base_max_tokens=2048,
        )
        runtime.run_step(step_key, system=system, user=user, schema=_Out, **signals)
        return _trace(runtime), llm

    # auto minimal (score 0) under [medium, high] -> clamped up to medium
    record, llm = run("quick.answer", system="s")
    assert record.effort == "medium", f"clamped effort must be medium: {record!r}"
    assert record.effort_sent == "medium", record
    assert record.reason == "profile_clamp", f"post-clamp reason must be profile_clamp: {record!r}"
    assert llm.calls[0].get("reasoning_effort") == "medium", llm.calls[0]

    # bounds narrowed to [minimal, low]; a high-scoring step clamps down to low
    put2 = _profile_put(
        client, {"test_architect": {"effort_min": "minimal", "effort_max": "low"}}, if_revision=1
    )
    assert put2.status_code == 200, f"PUT /agents/profiles (2) -> {put2.status_code}: {put2.text[:400]}"
    assert row_counts(conn) == (1, 2), (
        f"updating the same project layer keeps one app_settings row and audits the write: {row_counts(conn)}"
    )
    # The large text sits in `user` (what the model receives for a role-bound
    # step): the role template replaces the caller `system`, so text sent is
    # high-band under both the restored prompt_chars formula and the old one.
    record, llm = run("healing.fix", user="x" * 12000)
    assert record.score >= 35, f"fixture must score above the low band: {record!r}"
    assert record.effort == "low", record
    assert record.effort_sent == "low", record
    assert record.reason == "profile_clamp", record
    assert llm.calls[0].get("reasoning_effort") == "low", llm.calls[0]

    # inside [low, high]: medium is kept, reason stays auto_complexity
    put3 = _profile_put(
        client, {"test_architect": {"effort_min": "low", "effort_max": "high"}}, if_revision=2
    )
    assert put3.status_code == 200, f"PUT /agents/profiles (3) -> {put3.status_code}: {put3.text[:400]}"
    record, _ = run("healing.fix", user="x" * 12000)
    assert record.effort == "medium", record
    assert record.reason == "auto_complexity", f"no clamp keeps the reason: {record!r}"

    # no bounds declared -> no clamp, reason keeps auto_complexity
    put4 = _profile_put(client, {"test_architect": {"temperature": 0.0}}, if_revision=3)
    assert put4.status_code == 200, f"PUT /agents/profiles (4) -> {put4.status_code}: {put4.text[:400]}"
    assert row_counts(conn) == (1, 4), (
        f"fourth valid PUT audits once and keeps the single project layer row: {row_counts(conn)}"
    )
    record, _ = run("quick.answer", system="s")
    assert record.effort == "minimal", record
    assert record.reason == "auto_complexity", record

    # override inside bounds keeps its override reason
    put5 = _profile_put(
        client, {"test_architect": {"effort_min": "minimal", "effort_max": "high"}}, if_revision=4
    )
    assert put5.status_code == 200, put5.text[:400]
    store.ok("reasoning.override", "high", scope="project", scope_id=PROJECT_ID)
    record, _ = run("quick.answer", system="s")
    assert record.effort == "high", record
    assert str(record.reason).startswith("override"), (
        f"an in-bounds override keeps its override_* reason: {record!r}"
    )

    # kill-switch still wins last, over both the override and the profile clamp
    monkeypatch.setenv("QA_REASONING_DISABLED", "1")
    killed_llm = ScriptedLLM(['{"answer": "ok"}'], supports=True)
    killed_runtime = AgentRuntime(
        killed_llm,
        settings=app.state.settings,
        project_id=PROJECT_ID,
        role="test_architect",
        base_max_tokens=2048,
    )
    killed_runtime.run_step("quick.answer", system="s", user="u", schema=_Out)
    killed = _trace(killed_runtime)
    assert killed.reason == "kill_switch", f"kill-switch must win: {killed!r}"
    assert killed.effort_sent is None, killed
    assert "reasoning_effort" not in killed_llm.calls[0], killed_llm.calls[0]
    assert killed.effort == "high", (
        f"the in-bounds override level stays computed for explainability: {killed!r}"
    )


# -------------------------------------------------------------------- AC-13


def test_f101_ac13_calibrated_true_deterministic_offline_and_fallback_without_eval_data(
    tmp_path, monkeypatch
):
    """AC-13/BR-10: calibrated=true bands from the reasoning_policy scorecard, offline + deterministic; no eval data -> default policy."""
    from app.agents import complexity
    from app.agents.reasoning_calibration import CALIBRATION_SUITE, thresholds_for_score
    from app.agents.runtime import AgentRuntime

    monkeypatch.delenv("QA_REASONING_DISABLED", raising=False)
    conn = fresh_db(tmp_path, "reasoning-calibrated.db")
    seed_project(conn, PROJECT_ID)
    app, client = make_app(conn)
    store = SettingsPut(client)
    attempts = no_network(monkeypatch)

    spec = __import__("work_evaluation_oracle_support").setting_spec("reasoning.calibrated")
    assert spec.type == "bool" and spec.default is False and spec.secret is False, spec

    def run_step():
        llm = ScriptedLLM(['{"answer": "ok"}'], supports=True)
        runtime = AgentRuntime(
            llm,
            settings=app.state.settings,
            project_id=PROJECT_ID,
            base_max_tokens=2048,
        )
        # Roleless step: prompt 1601 chars = 4, analysis = 10, context_items=1 = 3,
        # so the step score is 17: "low" under the default bands (15, 35, 60) but
        # "minimal" under the score-0.8 calibrated bands (20, 46, 78), which
        # discriminates the calibrated decision from the default one.
        runtime.run_step(
            "analysis.design",
            system="x" * 1600,
            user="u",
            schema=_Out,
            context_items=1,
        )
        return _trace(runtime)

    default_record = run_step()
    store.ok("reasoning.calibrated", True, scope="global")

    # no eval_scorecards rows yet -> fallback to the default weights (identical decision)
    fallback = run_step()
    assert fallback.score == default_record.score, (
        f"without eval data calibrated=true must keep the default score: "
        f"{fallback.score} vs {default_record.score}"
    )
    assert fallback.level == default_record.level and fallback.effort == default_record.effort
    assert fallback.policy_version == "m017.2", fallback

    # seed one reasoning_policy eval scorecard -> calibrated thresholds must apply
    assert CALIBRATION_SUITE == "reasoning_policy", CALIBRATION_SUITE
    calibrated_thresholds = thresholds_for_score(0.8)
    assert calibrated_thresholds != complexity.BAND_THRESHOLDS, (
        f"seed score 0.8 must move the bands: {calibrated_thresholds} vs "
        f"{complexity.BAND_THRESHOLDS}"
    )
    conn.execute(
        "INSERT INTO eval_scorecards (id, suite, variant, prompt_version, model_key,"
        " policy_version, score, passed, total, details_json, created_at)"
        " VALUES ('EV-CAL-1', ?, 'baseline', NULL, NULL, 'm017.2',"
        " 0.8, 8, 10, ?, '2026-12-21T00:00:00Z')",
        (CALIBRATION_SUITE, '{"cases": []}'),
    )
    conn.commit()
    first = run_step()
    second = run_step()
    assert first.score == second.score == default_record.score, (
        "calibration changes banding, not the deterministic score"
    )
    assert first.level == second.level and first.effort == second.effort
    assert first.policy_version == "m017.2"
    assert 0 <= first.score <= 100, first.score
    default_level = complexity.level_for_score(first.score)
    expected_level = complexity.level_for_score(
        first.score, thresholds=calibrated_thresholds
    )
    assert expected_level != default_level, (
        f"score {first.score} must fall between default {complexity.BAND_THRESHOLDS} "
        f"and calibrated {calibrated_thresholds}"
    )
    assert fallback.level == default_level, (
        f"without the reasoning_policy row the default bands must apply: "
        f"{fallback.level!r} vs {default_level!r}"
    )
    assert first.level == expected_level, (
        "calibrated=true must band by the reasoning_policy scorecard: "
        f"level={first.level!r} expected={expected_level!r} score={first.score} "
        f"thresholds={calibrated_thresholds}"
    )
    assert first.level != fallback.level and first.effort != fallback.effort, (
        f"calibrated decision must differ from the default decision: "
        f"{first.level!r} vs {fallback.level!r}"
    )
    assert attempts == [], f"calibration attempted network: {attempts}"
