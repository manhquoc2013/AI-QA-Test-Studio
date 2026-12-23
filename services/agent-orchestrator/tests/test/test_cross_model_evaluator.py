"""M-030 / F-127 acceptance oracles — Cross-Model Evaluator (AC-14..AC-20).

Wave 1, test-first: written from ``ba/00-lean-spec.md``, the frozen F-127 brief
and ``design/00-design-plan.md`` before implementation. Expected red until
``app.evaluation.cross_model``, the ``evaluation.cross_model.enabled`` setting,
the repository ``flag_cases_for_review`` transaction and ``POST /eval/cross-model``
ship. Everything is offline: temp SQLite DB, in-process HTTP, and either a fake
factory wired to the real ``AgentRuntime`` or a scripted ``FakeNet`` for the one
route-to-provider egress path.
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import usage_oracle_support as usage_support
from usage_oracle_support import Harness
from work_evaluation_oracle_support import (
    SettingsPut,
    error_code,
    fresh_db,
    make_app,
    need_attr,
    need_module,
    no_network,
    seed_project,
    setting_spec,
    snapshot_counts,
    table_names,
    table_row,
)

PROJECT_ID = "P-127"
OTHER_PROJECT_ID = "P-127-OTHER"
ENABLED_KEY = "evaluation.cross_model.enabled"
JUDGE_HOST = "judge.m030.test"
JUDGE_REASON = "reason-marker-127-a1b2"
JUDGE_HINT = "hint-marker-127-c3d4"

# Assembled from fragments so the repository secret scanner does not flag the
# file; the runtime values are the shapes SecretMasker must redact.
API_KEY_SENTINEL = "sk-" + "proj-F127SentinelAbCdEf1234567890xyz"
JWT_SENTINEL = ".".join(
    ["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiJmMTI3LWp3dCJ9", "c2lnbmF0dXJlMTI3"]
)
PASSWORD_SENTINEL = "hunter2-f127-password"

SENTINELS = (API_KEY_SENTINEL, JWT_SENTINEL, PASSWORD_SENTINEL)


# --------------------------------------------------------------------- helpers


def _cross_model() -> Any:
    return need_module(
        "app.evaluation.cross_model"
    )


def _evaluate(**kwargs: Any) -> Any:
    module = _cross_model()
    fn = need_attr(
        module,
        "evaluate_cases",
        hint="design: evaluate_cases(...) -> dict[str, Any]",
    )
    return fn(**kwargs)


def _judge_json(
    verdict: str = "aligned",
    confidence: float = 0.9,
    *,
    reason: str = JUDGE_REASON,
    hint: str = "",
) -> str:
    return json.dumps(
        {
            "verdict": verdict,
            "confidence": confidence,
            "reason": reason,
            "regeneration_hint": hint,
        }
    )


def _enable(client: Any) -> None:
    resp = SettingsPut(client).ok(ENABLED_KEY, True, scope="global")
    assert resp.status_code == 200, resp.text[:300]


def insert_case(
    conn: sqlite3.Connection,
    *,
    case_id: str,
    title: str,
    project_id: str = PROJECT_ID,
    objective: str = "verify the requirement",
    steps: list[dict[str, str]] | None = None,
    review_flag: str = "VERIFIED",
    updated_at: str = "2026-12-22T00:00:00Z",
    payload_extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    story_id = f"ST-{case_id}"
    scenario_id = f"SC-{case_id}"
    conn.execute(
        "INSERT OR IGNORE INTO test_stories (id, project_id, code, title, description,"
        " created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (story_id, project_id, story_id, f"Story {case_id}", "", updated_at),
    )
    conn.execute(
        "INSERT OR IGNORE INTO test_scenarios (id, story_id, code, title, description,"
        " created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (scenario_id, story_id, scenario_id, f"Scenario {case_id}", "", updated_at),
    )
    payload: dict[str, Any] = {
        "title": title,
        "objective": objective,
        "steps": steps if steps is not None else [],
        "review_flag": review_flag,
    }
    if payload_extra:
        payload.update(payload_extra)
    payload_text = json.dumps(payload)
    conn.execute(
        "INSERT OR REPLACE INTO test_cases (id, scenario_id, code, title, objective,"
        " test_type, priority, binding_status, review_flag, payload_json, script_path,"
        " last_run_status, heal_confidence, updated_at)"
        " VALUES (?, ?, ?, ?, ?, 'ui', 'P1', 'UNBOUND', ?, ?, NULL, 'PENDING', NULL, ?)",
        (
            case_id,
            scenario_id,
            case_id,
            title,
            objective,
            review_flag,
            payload_text,
            updated_at,
        ),
    )
    conn.commit()
    return {
        "id": case_id,
        "scenario_id": scenario_id,
        "code": case_id,
        "title": title,
        "objective": objective,
        "review_flag": review_flag,
        "payload_json": payload_text,
        "updated_at": updated_at,
    }


def _seed_chunk(
    conn: sqlite3.Connection,
    *,
    chunk_id: str,
    content: str,
    project_id: str = PROJECT_ID,
    section_path: str = "Requirements/Test",
) -> None:
    conn.execute(
        "INSERT INTO document_chunks_fts (chunk_id, project_id, section_path, content)"
        " VALUES (?, ?, ?, ?)",
        (chunk_id, project_id, section_path, content),
    )
    conn.commit()


def _table_rows(conn: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    cursor = conn.execute(f'SELECT * FROM "{table}"')
    keys = [desc[0] for desc in cursor.description]
    return [dict(zip(keys, tuple(row))) for row in cursor.fetchall()]


def _all_text(conn: sqlite3.Connection, *, skip: tuple[str, ...] = ()) -> str:
    parts: list[str] = []
    for table in sorted(table_names(conn)):
        if table in skip:
            continue
        try:
            rows = _table_rows(conn, table)
        except sqlite3.Error:
            continue
        for row in rows:
            for column, value in row.items():
                if isinstance(value, str):
                    parts.append(f"{table}.{column}={value}")
    return "\n".join(parts)


def _seeded_input_tables(conn: sqlite3.Connection) -> tuple[str, ...]:
    """Tables this test seeds itself: case rows and FTS chunk content.

    ``insert_case`` writes ``test_cases`` and ``_seed_chunk`` writes the
    ``document_chunks_fts`` virtual table (whose FTS5 shadow tables, e.g.
    ``document_chunks_fts_content``, hold the same text). Sentinels in those
    rows are test input; the persisted-text oracle must skip them so it only
    inspects rows the product wrote.
    """
    return tuple(
        name
        for name in table_names(conn)
        if name == "test_cases" or name.startswith("document_chunks")
    )


def _usage_rows(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return _table_rows(conn, "llm_usage")


def _case_row(conn: sqlite3.Connection, case_id: str) -> dict[str, Any]:
    row = table_row(conn, "test_cases", "id = ?", (case_id,))
    assert row is not None, f"seeded case {case_id!r} disappeared"
    return row


class _ProxyRepo:
    """Delegates to the real repository while recording grounding/flag calls."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.search_calls: list[dict[str, Any]] = []
        self.flag_calls: list[tuple[str, list[str]]] = []

    def list_project_test_cases(self, project_id: str) -> list[dict[str, Any]]:
        return self._inner.list_project_test_cases(project_id)

    def search_chunks(self, project_id: str, query: str, limit: int = 10) -> list[dict[str, Any]]:
        self.search_calls.append({"project_id": project_id, "query": query, "limit": limit})
        return self._inner.search_chunks(project_id, query, limit)

    def flag_cases_for_review(self, project_id: str, case_ids: list[str]) -> int:
        self.flag_calls.append((project_id, list(case_ids)))
        return self._inner.flag_cases_for_review(project_id, case_ids)


class _KeyedLLM:
    """Offline LLM that answers by case marker and records every outbound call."""

    def __init__(
        self,
        *,
        provider_id: str,
        model: str,
        default_reply: str,
        rules: list[tuple[str, str]] | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.model = model
        self.default_reply = default_reply
        self.rules = list(rules or [])
        self.calls: list[dict[str, Any]] = []

    def _reply(self, kwargs: dict[str, Any]) -> Any:
        from app.llm.adapter import LLMReply

        self.calls.append(dict(kwargs))
        text = json.dumps(kwargs, ensure_ascii=False, default=str)
        content = self.default_reply
        for needle, reply in self.rules:
            if needle in text:
                content = reply
                break
        return LLMReply(content=content)

    def complete(self, **kwargs: Any) -> Any:
        return self._reply(kwargs)

    def chat(self, **kwargs: Any) -> Any:
        return self._reply(kwargs)


class FakeFactory:
    """Pinned factory seam: resolve_binding(role) + runtime_for(role, ...)."""

    def __init__(
        self,
        settings: Any,
        models: dict[str, str],
        *,
        default_reply: str | None = None,
        rules: list[tuple[str, str]] | None = None,
    ) -> None:
        from app.llm.binding_resolver import ModelNotConfigured

        self.settings = settings
        self.models = dict(models)
        self.default_reply = default_reply or _judge_json()
        self.rules = list(rules or [])
        self.runtime_calls: list[dict[str, Any]] = []
        self.llms: list[_KeyedLLM] = []
        self._not_configured = ModelNotConfigured

    def _model_for(self, role: str) -> str:
        model = self.models.get(role)
        if not isinstance(model, str) or not model:
            raise self._not_configured(
                role, "no binding is configured", code="binding_unbound"
            )
        return model

    def resolve_binding(self, role: str) -> Any:
        return SimpleNamespace(model=self._model_for(role), provider_id="fake-provider")

    def runtime_for(
        self,
        role: str,
        *,
        project_id: str | None = None,
        run_id: str | None = None,
        **kwargs: Any,
    ) -> Any:
        from app.agents.runtime import AgentRuntime

        model = self._model_for(role)
        llm = _KeyedLLM(
            provider_id="fake-provider",
            model=model,
            default_reply=self.default_reply,
            rules=self.rules,
        )
        self.llms.append(llm)
        self.runtime_calls.append({"role": role, "project_id": project_id, "run_id": run_id})
        return AgentRuntime(
            llm,
            settings=self.settings,
            project_id=project_id,
            run_id=run_id,
            role=role,
        )


def _harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str = "f127.sqlite") -> Harness:
    monkeypatch.setenv(usage_support.ENV_SECRET_NAME, usage_support.RAW_SECRET)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: None)
    harness = Harness(tmp_path, keys=None)
    monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)
    return harness


def _binding_map(
    provider_id: str, *, generator_model: str, evaluator_model: str
) -> dict[str, Any]:
    return {
        "test_architect": {
            "provider_id": provider_id,
            "model": generator_model,
            "max_tokens": None,
            "fallback": None,
        },
        "optimizer": {
            "provider_id": provider_id,
            "model": evaluator_model,
            "max_tokens": None,
            "fallback": None,
        },
        "analyzer": None,
        "runner_healer": None,
        "orchestrator": None,
    }


# --------------------------------------------------------------------- AC-14


def test_ac14_evaluator_uses_a_different_model_through_runtime_and_reports_both_models(
    tmp_path: Path,
) -> None:
    """AC-14: judge runs under a binding != generator model; both models reported."""
    _cross_model()
    conn = fresh_db(tmp_path, "ac14.db")
    seed_project(conn, PROJECT_ID)
    insert_case(
        conn,
        case_id="C-14",
        title="Login rejects a wrong password",
        objective="login password error",
        steps=[{"action": "enter wrong password", "expected": "error shown"}],
    )
    _seed_chunk(
        conn,
        chunk_id="CH-14",
        content="login password error requirement",
    )
    app, client = make_app(conn)
    _enable(client)
    settings, repository = app.state.settings, app.state.repository

    # Default generator_role is test_architect; its binding model is gpt-4o-mini.
    # The only other catalog LLM role is optimizer (gpt-4o), so it must be picked.
    factory = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"},
    )
    response = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-14"],
        settings=settings,
        repository=repository,
        llm_factory=factory,
        run_id="run-ac14",
    )
    assert response["status"] != "disabled", response
    assert response["generator_role"] == "test_architect", response
    assert response["generator_model"] == "gpt-4o-mini", response
    assert response["evaluator_role"] == "optimizer", response
    assert response["evaluator_model"] == "gpt-4o", response
    assert response["evaluator_model"] != response["generator_model"], response
    assert factory.runtime_calls, "judge never built a runtime for the evaluator role"
    assert {call["role"] for call in factory.runtime_calls} == {"optimizer"}, factory.runtime_calls
    assert factory.runtime_calls[0]["project_id"] == PROJECT_ID
    assert factory.runtime_calls[0]["run_id"] == "run-ac14"
    assert factory.llms and factory.llms[0].calls, "judge call never reached the runtime LLM"
    results = response["results"]
    assert len(results) == 1 and results[0]["case_id"] == "C-14", results
    assert results[0]["verdict"] == "aligned", results[0]

    # Explicit generator_model equal to optimizer's model flips the pick to
    # test_architect (gpt-4o-mini), never judging its own generator binding.
    factory_flip = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"},
    )
    flipped = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-14"],
        settings=settings,
        repository=repository,
        llm_factory=factory_flip,
        generator_model="gpt-4o",
    )
    assert flipped["generator_model"] == "gpt-4o", flipped
    assert flipped["evaluator_role"] == "test_architect", flipped
    assert flipped["evaluator_model"] == "gpt-4o-mini", flipped
    assert {c["role"] for c in factory_flip.runtime_calls} == {"test_architect"}

    # generator_role=optimizer makes optimizer the generator; test_architect judges.
    factory_role = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"},
    )
    by_role = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-14"],
        settings=settings,
        repository=repository,
        llm_factory=factory_role,
        generator_role="optimizer",
    )
    assert by_role["generator_role"] == "optimizer", by_role
    assert by_role["generator_model"] == "gpt-4o", by_role
    assert by_role["evaluator_role"] == "test_architect", by_role
    assert by_role["evaluator_model"] == "gpt-4o-mini", by_role


# --------------------------------------------------------------------- AC-15


def test_ac15_no_different_model_returns_typed_error_and_changes_no_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-15: all roles share the generator model (or none bound) -> typed error, 0 writes."""
    _cross_model()
    conn = fresh_db(tmp_path, "ac15.db")
    seed_project(conn, PROJECT_ID)
    insert_case(conn, case_id="C-15", title="Refund approval rule")
    before_case = _case_row(conn, "C-15")
    _seed_chunk(conn, chunk_id="CH-15", content="Refund approval rule requirement")
    app, client = make_app(conn)
    _enable(client)
    settings, repository = app.state.settings, app.state.repository

    baseline_counts = snapshot_counts(conn)

    # Every LLM role shares gpt-4o-mini: auto-pick has no different model.
    same = {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o-mini"}
    factory_same = FakeFactory(settings, same)
    with pytest.raises(Exception) as info:
        _evaluate(
            project_id=PROJECT_ID,
            case_ids=["C-15"],
            settings=settings,
            repository=repository,
            llm_factory=factory_same,
        )
    assert getattr(info.value, "code", None) == "cross_model_unavailable", repr(info.value)
    assert factory_same.runtime_calls == [], "no judge may be built without a different model"

    # Explicit evaluator_role whose binding model equals the generator model.
    factory_explicit = FakeFactory(settings, same)
    with pytest.raises(Exception) as info:
        _evaluate(
            project_id=PROJECT_ID,
            case_ids=["C-15"],
            settings=settings,
            repository=repository,
            llm_factory=factory_explicit,
            evaluator_role="optimizer",
        )
    assert getattr(info.value, "code", None) == "same_model", repr(info.value)
    assert factory_explicit.runtime_calls == []

    # Only the generator role is bound: the other role is unbound.
    factory_unbound = FakeFactory(settings, {"test_architect": "gpt-4o-mini"})
    with pytest.raises(Exception) as info:
        _evaluate(
            project_id=PROJECT_ID,
            case_ids=["C-15"],
            settings=settings,
            repository=repository,
            llm_factory=factory_unbound,
        )
    assert getattr(info.value, "code", None) == "cross_model_unavailable", repr(info.value)
    assert factory_unbound.runtime_calls == []

    assert _case_row(conn, "C-15") == before_case, "a refused pre-check must not touch review_flag"
    assert snapshot_counts(conn) == baseline_counts, "0 LLM/DB writes expected on same-model refusal"

    # Route-level typed errors (409) with zero egress and zero rows written.
    harness = _harness(tmp_path, monkeypatch)
    try:
        seed_project(harness.conn, PROJECT_ID)
        insert_case(harness.conn, case_id="C-15R", title="Refund approval rule route")
        _seed_chunk(harness.conn, chunk_id="CH-15R", content="Refund approval rule route")
        enable = harness.set_setting(ENABLED_KEY, True)
        assert enable.status_code == 200, enable.text[:300]
        harness.seed_provider("peval15", host=JUDGE_HOST)
        harness.seed_bindings(
            _binding_map("peval15", generator_model="gpt-4o-mini", evaluator_model="gpt-4o-mini")
        )
        route_before = snapshot_counts(harness.conn)
        case_before = _case_row(harness.conn, "C-15R")

        resp = harness.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-15R"]},
        )
        assert resp.status_code == 409, f"{resp.status_code} {resp.text[:300]}"
        assert error_code(resp) == "cross_model_unavailable", resp.text[:300]

        resp_explicit = harness.post(
            "/eval/cross-model",
            json={
                "project_id": PROJECT_ID,
                "case_ids": ["C-15R"],
                "evaluator_role": "optimizer",
            },
        )
        assert resp_explicit.status_code == 409, f"{resp_explicit.status_code} {resp_explicit.text[:300]}"
        assert error_code(resp_explicit) == "same_model", resp_explicit.text[:300]

        assert harness.net.count() == 0, f"same-model refusal called the network: {harness.net.requests}"
        assert snapshot_counts(harness.conn) == route_before
        assert _case_row(harness.conn, "C-15R") == case_before
    finally:
        harness.close()


def test_ac15_real_binding_fallback_never_self_judges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """F127-R1: real LLMFactory bindings — a fallback equal to the generator is refused."""
    _cross_model()
    harness = _harness(tmp_path, monkeypatch)
    try:
        conn = harness.conn
        seed_project(conn, PROJECT_ID)
        insert_case(conn, case_id="C-15F", title="Refund approval fallback case")
        _seed_chunk(
            conn, chunk_id="CH-15F", content="Refund approval fallback case requirement"
        )
        enable = harness.set_setting(ENABLED_KEY, True)
        assert enable.status_code == 200, enable.text[:300]
        harness.seed_provider("pevalfb1", host=JUDGE_HOST)
        harness.seed_provider("pevalfb2", host="fallback.m030.test")

        def _real_binding_map(optimizer_fallback_model: str) -> dict[str, Any]:
            return {
                "test_architect": {
                    "provider_id": "pevalfb1",
                    "model": "gpt-4o-mini",
                    "max_tokens": None,
                    "fallback": None,
                },
                "optimizer": {
                    "provider_id": "pevalfb1",
                    "model": "gpt-4o",
                    "max_tokens": None,
                    "fallback": {
                        "provider_id": "pevalfb2",
                        "model": optimizer_fallback_model,
                    },
                },
                "analyzer": None,
                "runner_healer": None,
                "orchestrator": None,
            }

        # Optimizer's primary model differs but its paired fallback is the generator
        # model (test_architect -> gpt-4o-mini). An open breaker or provider error
        # would let the runtime judge with the generator model, so: explicit role
        # -> 409 same_model, auto-pick skips optimizer -> 409 cross_model_unavailable.
        harness.seed_bindings(_real_binding_map("gpt-4o-mini"))
        case_before = _case_row(conn, "C-15F")
        counts_before = snapshot_counts(conn)

        explicit = harness.post(
            "/eval/cross-model",
            json={
                "project_id": PROJECT_ID,
                "case_ids": ["C-15F"],
                "evaluator_role": "optimizer",
            },
        )
        assert explicit.status_code == 409, f"{explicit.status_code} {explicit.text[:300]}"
        assert error_code(explicit) == "same_model", explicit.text[:300]

        auto = harness.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-15F"]},
        )
        assert auto.status_code == 409, f"{auto.status_code} {auto.text[:300]}"
        assert error_code(auto) == "cross_model_unavailable", auto.text[:300]

        assert harness.net.count() == 0, (
            f"a fallback self-judge clash reached the network: {harness.net.requests}"
        )
        assert snapshot_counts(conn) == counts_before, (
            "a refused fallback clash must write 0 rows"
        )
        assert _case_row(conn, "C-15F") == case_before

        # Primary and fallback both differ from the generator: the real binding is
        # accepted and the judge runs on the evaluator primary model.
        harness.seed_bindings(_real_binding_map("gpt-4o-fallback-distinct"))
        harness.net.queue(
            JUDGE_HOST,
            {
                "content": _judge_json("aligned", 0.9),
                "usage": {"prompt_tokens": 11, "completion_tokens": 7},
            },
        )
        ok = harness.post(
            "/eval/cross-model",
            json={
                "project_id": PROJECT_ID,
                "case_ids": ["C-15F"],
                "evaluator_role": "optimizer",
            },
        )
        assert ok.status_code == 200, f"{ok.status_code} {ok.text[:300]}"
        body = ok.json()
        assert body["status"] == "ok", body
        assert body["generator_role"] == "test_architect", body
        assert body["generator_model"] == "gpt-4o-mini", body
        assert body["evaluator_role"] == "optimizer", body
        assert body["evaluator_model"] == "gpt-4o", body
        assert body["evaluator_model"] != body["generator_model"], body
        assert harness.net.count() == 1, (
            f"expected exactly one judge request: {harness.net.requests}"
        )
        assert harness.net.last_payload(JUDGE_HOST).get("model") == "gpt-4o"
    finally:
        harness.close()


# --------------------------------------------------------------------- AC-16


def test_ac16_grounding_is_project_scoped_caps_top_k_and_skips_llm_without_context(
    tmp_path: Path,
) -> None:
    """AC-16: deterministic project-scoped FTS query; no match -> no_requirement_context, 0 calls."""
    _cross_model()
    conn = fresh_db(tmp_path, "ac16.db")
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    vocabulary = "refund approval requirement"
    insert_case(
        conn,
        case_id="C-16",
        title=vocabulary,
        objective=vocabulary,
        steps=[{"action": vocabulary, "expected": vocabulary}],
    )
    # Seven matching chunks in the owning project and one decoy in another project.
    for index in range(1, 8):
        _seed_chunk(
            conn,
            chunk_id=f"CH-P1-{index}",
            content=f"{vocabulary} chunk {index}",
        )
    _seed_chunk(
        conn,
        chunk_id="CH-P2-DECOY",
        content=f"{vocabulary} belongs to another project P2-ONLY",
        project_id=OTHER_PROJECT_ID,
    )
    app, client = make_app(conn)
    _enable(client)
    settings, repository = app.state.settings, app.state.repository
    models = {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"}

    proxy = _ProxyRepo(repository)
    factory = FakeFactory(settings, models)
    response = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-16"],
        settings=settings,
        repository=proxy,
        llm_factory=factory,
    )
    assert response["status"] != "disabled", response
    result = response["results"][0]
    chunk_ids = result["requirement_chunk_ids"]
    assert isinstance(chunk_ids, list), result
    assert 1 <= len(chunk_ids) <= 5, f"default top_k must cap grounding at 5: {chunk_ids}"
    assert all(str(cid).startswith("CH-P1-") for cid in chunk_ids), chunk_ids
    assert "CH-P2-DECOY" not in chunk_ids, "grounding leaked a chunk from another project"
    assert result["verdict"] == "aligned" and 0 <= result["confidence"] <= 1, result
    assert isinstance(result["reason"], str) and result["reason"].strip(), result

    assert proxy.search_calls, "grounding never queried the chunk store"
    first_call = proxy.search_calls[0]
    assert first_call["project_id"] == PROJECT_ID, first_call
    assert first_call["limit"] == 5, f"default grounding limit must be 5: {first_call}"
    query_one = first_call["query"]
    assert "refund" in query_one and "requirement" in query_one, query_one
    assert "P2-ONLY" not in query_one, "query must be built from the case, not chunk content"
    assert factory.llms[0].calls, "judge was not called for a grounded case"

    # Same case, explicit top_k=2: deterministic query, capped result.
    factory_two = FakeFactory(settings, models)
    proxy_two = _ProxyRepo(repository)
    response_two = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-16"],
        settings=settings,
        repository=proxy_two,
        llm_factory=factory_two,
        top_k=2,
    )
    assert proxy_two.search_calls[0]["limit"] == 2, proxy_two.search_calls
    assert proxy_two.search_calls[0]["query"] == query_one, "grounding query must be deterministic"
    assert len(response_two["results"][0]["requirement_chunk_ids"]) == 2, response_two

    # A case whose requirement chunk matches nothing -> no_requirement_context, 0 LLM, 0 writes.
    insert_case(
        conn,
        case_id="C-16-NONE",
        title="zzzqqq unindexed vocabulary",
        objective="zzzqqq unindexed objective",
        steps=[{"action": "zzzqqq", "expected": "zzzqqq"}],
    )
    counts_before = snapshot_counts(conn)
    factory_none = FakeFactory(settings, models)
    response_none = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-16-NONE"],
        settings=settings,
        repository=repository,
        llm_factory=factory_none,
    )
    no_context = response_none["results"][0]
    assert no_context["status"] == "no_requirement_context", no_context
    assert no_context["requirement_chunk_ids"] == [], no_context
    assert no_context.get("verdict") is None, no_context
    assert factory_none.runtime_calls == [], "no_requirement_context must not call a model"
    assert snapshot_counts(conn) == counts_before, "no_requirement_context must write nothing"
    assert _case_row(conn, "C-16-NONE")["review_flag"] == "VERIFIED"


# --------------------------------------------------------------------- AC-17


def test_ac17_low_verdict_flags_in_one_transaction_and_high_verdict_never_clears(
    tmp_path: Path,
) -> None:
    """AC-17: verdict/confidence decision table, hint, transaction, idempotency, no auto-clear."""
    _cross_model()
    conn = fresh_db(tmp_path, "ac17.db")
    seed_project(conn, PROJECT_ID)
    app, client = make_app(conn)
    _enable(client)
    settings, repository = app.state.settings, app.state.repository
    models = {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"}

    scenarios = [
        # (case_id, judge verdict, confidence, report hint, expected flagged, expected status)
        ("C-17-MIS", "misunderstood", 0.95, "", True, "flagged"),
        ("C-17-UNC", "uncertain", 0.9, "please rewrite step 2", True, "flagged"),
        ("C-17-LOW", "aligned", 0.69, "", True, "flagged"),  # boundary below 0.7
        ("C-17-EDGE", "aligned", 0.7, "", False, "ok"),  # boundary at 0.7
        ("C-17-HIGH", "aligned", 1.0, "", False, "ok"),
    ]
    for case_id, _, _, _, _, _ in scenarios:
        insert_case(conn, case_id=case_id, title=f"Refund approval {case_id}")
        _seed_chunk(conn, chunk_id=f"CH-{case_id}", content=f"Refund approval {case_id}")

    for case_id, verdict, confidence, hint, flagged, expected_status in scenarios:
        before = _case_row(conn, case_id)
        factory = FakeFactory(
            settings,
            models,
            default_reply=_judge_json(verdict, confidence, hint=hint),
        )
        response = _evaluate(
            project_id=PROJECT_ID,
            case_ids=[case_id],
            settings=settings,
            repository=repository,
            llm_factory=factory,
        )
        result = response["results"][0]
        assert result["case_id"] == case_id, result
        assert result["status"] == expected_status, (
            f"{verdict}/{confidence} -> status {result['status']!r}, expected {expected_status!r}: {result}"
        )
        assert result["verdict"] == verdict and result["confidence"] == confidence, result
        after = _case_row(conn, case_id)
        payload = json.loads(after["payload_json"])
        if flagged:
            assert result["review_flag"] == "ASSUMPTION_NEEDS_REVIEW", result
            assert result["regeneration_hint"] and result["regeneration_hint"].strip(), (
                f"a low verdict must carry a non-empty hint: {result}"
            )
            assert after["review_flag"] == "ASSUMPTION_NEEDS_REVIEW", after
            assert payload["review_flag"] == "ASSUMPTION_NEEDS_REVIEW", payload
            assert after["updated_at"] == before["updated_at"], "updated_at must stay unchanged"
            assert after["title"] == before["title"], "case text must not be rewritten"
            assert after["objective"] == before["objective"], "case text must not be rewritten"
            assert payload["steps"] == json.loads(before["payload_json"])["steps"]
        else:
            assert result["review_flag"] is None, result
            assert result["regeneration_hint"] == "", result
            assert after == before, f"a high verdict must leave the row byte-for-byte unchanged: {after}"

    # High verdict on an already-flagged case never auto-clears the flag.
    insert_case(
        conn,
        case_id="C-17-KEEP",
        title="Refund approval keep flag",
        review_flag="ASSUMPTION_NEEDS_REVIEW",
        updated_at="2026-12-21T00:00:00Z",
    )
    _seed_chunk(conn, chunk_id="CH-KEEP", content="Refund approval keep flag")
    keep_before = _case_row(conn, "C-17-KEEP")
    factory_keep = FakeFactory(
        settings, models, default_reply=_judge_json("aligned", 0.95, hint="ignored")
    )
    kept = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-17-KEEP"],
        settings=settings,
        repository=repository,
        llm_factory=factory_keep,
    )["results"][0]
    assert kept["status"] == "ok" and kept["regeneration_hint"] == "", kept
    assert _case_row(conn, "C-17-KEEP") == keep_before, "an aligned verdict must not clear review_flag"

    # Batch mixed low/high: one transaction flags only the low case.
    insert_case(conn, case_id="C-17-B1", title="Batch approval one")
    insert_case(conn, case_id="C-17-B2", title="Batch approval two")
    _seed_chunk(conn, chunk_id="CH-B1", content="Batch approval one requirement")
    _seed_chunk(conn, chunk_id="CH-B2", content="Batch approval two requirement")
    high_before = _case_row(conn, "C-17-B2")
    factory_batch = FakeFactory(
        settings,
        models,
        default_reply=_judge_json("misunderstood", 0.9, hint="fix it"),
        rules=[
            ("C-17-B1", _judge_json("misunderstood", 0.9, hint="fix it")),
            ("C-17-B2", _judge_json("aligned", 0.95)),
        ],
    )
    batch = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-17-B1", "C-17-B2"],
        settings=settings,
        repository=repository,
        llm_factory=factory_batch,
    )
    by_id = {item["case_id"]: item for item in batch["results"]}
    assert by_id["C-17-B1"]["status"] == "flagged", by_id
    assert by_id["C-17-B2"]["status"] == "ok", by_id
    assert _case_row(conn, "C-17-B1")["review_flag"] == "ASSUMPTION_NEEDS_REVIEW"
    assert _case_row(conn, "C-17-B2") == high_before

    # Idempotency: judging the same low case twice keeps the same flag and updated_at.
    row_once = _case_row(conn, "C-17-B1")
    repeat = _evaluate(
        project_id=PROJECT_ID,
        case_ids=["C-17-B1"],
        settings=settings,
        repository=repository,
        llm_factory=FakeFactory(
            settings, models, default_reply=_judge_json("misunderstood", 0.9, hint="fix it")
        ),
    )["results"][0]
    assert repeat["status"] == "flagged"
    assert _case_row(conn, "C-17-B1") == row_once, "re-flagging must be idempotent"

    # The repository write is one transaction: a missing row rolls back the whole batch.
    flag_fn = need_attr(
        repository,
        "flag_cases_for_review",
        hint="design: Repository.flag_cases_for_review(project_id, case_ids) -> int",
    )
    insert_case(
        conn,
        case_id="C-17-ATOMIC",
        title="Atomic rollback case",
        updated_at="2026-12-20T00:00:00Z",
    )
    atomic_before = _case_row(conn, "C-17-ATOMIC")
    with pytest.raises(KeyError):
        flag_fn(PROJECT_ID, ["C-17-ATOMIC", "C-MISSING-127"])
    assert _case_row(conn, "C-17-ATOMIC") == atomic_before, (
        "flag_cases_for_review must roll back the whole transaction when one case is missing"
    )
    with pytest.raises(KeyError):
        flag_fn(OTHER_PROJECT_ID, ["C-17-ATOMIC"])
    assert _case_row(conn, "C-17-ATOMIC") == atomic_before, (
        "flag_cases_for_review must scope the update to the owning project"
    )
    # Sanity: a valid single-case flag still works through the same seam.
    seeded = insert_case(
        conn, case_id="C-17-WRITE", title="Direct flag write", updated_at="2026-12-20T00:00:00Z"
    )
    flag_fn(PROJECT_ID, ["C-17-WRITE"])
    written = _case_row(conn, "C-17-WRITE")
    assert written["review_flag"] == "ASSUMPTION_NEEDS_REVIEW", written
    assert json.loads(written["payload_json"])["review_flag"] == "ASSUMPTION_NEEDS_REVIEW"
    assert written["updated_at"] == seeded["updated_at"]
    assert written["title"] == seeded["title"]


# --------------------------------------------------------------------- AC-18


def test_ac18_default_disabled_reports_disabled_and_keeps_the_harness_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-18: opt-in default false, fail-closed, ladder; F-099 stays 0-LLM/0-network."""
    _cross_model()
    conn = fresh_db(tmp_path, "ac18.db")
    seed_project(conn, PROJECT_ID)
    insert_case(conn, case_id="C-18", title="Disabled by default case")
    app, client = make_app(conn)
    attempts = no_network(monkeypatch)

    # Setting registry: bool, default false, non-secret, shipped in SHIPPED_SETTING_KEYS.
    spec = setting_spec(ENABLED_KEY)
    assert spec.type == "bool", spec
    assert spec.default is False, spec
    assert spec.secret is False, spec
    from app.api.server import DEFAULT_SETTING_KEYS

    assert tuple(DEFAULT_SETTING_KEYS) == (), "DEFAULT_SETTING_KEYS must stay empty (bare app boots)"

    schema = client.get("/settings/schema")
    assert schema.status_code == 200, schema.text[:300]
    schema_items = schema.json().get("items", [])
    schema_spec = next(
        (item for item in schema_items if isinstance(item, dict) and item.get("key") == ENABLED_KEY),
        None,
    )
    assert schema_spec is not None, f"{ENABLED_KEY} missing from GET /settings/schema"
    assert schema_spec.get("default") is False, schema_spec
    assert schema_spec.get("secret") is False, schema_spec
    assert schema_spec.get("type", schema_spec.get("value_type")) == "bool", schema_spec

    before_case = _case_row(conn, "C-18")
    counts_before = snapshot_counts(conn)
    response = client.post(
        "/eval/cross-model",
        json={"project_id": PROJECT_ID, "case_ids": ["C-18"]},
    )
    assert response.status_code == 200, f"{response.status_code} {response.text[:300]}"
    body = response.json()
    assert body["status"] == "disabled", body
    assert body["evaluator_role"] is None and body["evaluator_model"] is None, body
    assert body["generator_model"] is None, body
    results = body["results"]
    assert len(results) == 1 and results[0]["case_id"] == "C-18", results
    assert results[0]["status"] == "disabled", results[0]
    assert results[0]["review_flag"] is None and results[0]["verdict"] is None, results[0]
    assert snapshot_counts(conn) == counts_before, "disabled must write 0 rows"
    assert _case_row(conn, "C-18") == before_case
    assert attempts == [], f"disabled route attempted network: {attempts}"

    # Explicit false at global keeps it disabled (0 rows written by the call itself).
    store = SettingsPut(client)
    store.ok(ENABLED_KEY, False, scope="global")
    counts_false = snapshot_counts(conn)
    disabled_false = client.post(
        "/eval/cross-model",
        json={"project_id": PROJECT_ID, "case_ids": ["C-18"]},
    )
    assert disabled_false.status_code == 200, disabled_false.text[:300]
    assert disabled_false.json()["status"] == "disabled", disabled_false.json()
    assert snapshot_counts(conn) == counts_false

    # M-015 ladder: project layer wins over global on the reader path.
    store.ok(ENABLED_KEY, True, scope="global")
    store.ok(ENABLED_KEY, False, scope="project", scope_id=PROJECT_ID)
    resolved_project = app.state.settings.resolve(
        key=ENABLED_KEY, scope="project", scope_id=PROJECT_ID
    )
    resolved_global = app.state.settings.resolve(key=ENABLED_KEY, scope="global", scope_id="")
    project_value = (
        resolved_project.get("value")
        if isinstance(resolved_project, dict)
        else getattr(resolved_project, "value", resolved_project)
    )
    global_value = (
        resolved_global.get("value")
        if isinstance(resolved_global, dict)
        else getattr(resolved_global, "value", resolved_global)
    )
    assert project_value is False and global_value is True, (project_value, global_value)
    ladder_off = client.post(
        "/eval/cross-model",
        json={"project_id": PROJECT_ID, "case_ids": ["C-18"]},
    )
    assert ladder_off.status_code == 200 and ladder_off.json()["status"] == "disabled", (
        f"project false must override global true: {ladder_off.status_code} {ladder_off.text[:300]}"
    )

    # Bare app (no shipped keys) boots and fails closed to disabled, 0 network.
    bare_app, bare_client = make_app(conn, keys="bare")
    bare = bare_client.post(
        "/eval/cross-model",
        json={"project_id": PROJECT_ID, "case_ids": ["C-18"]},
    )
    assert bare.status_code == 200, (
        f"bare app must boot and answer disabled: {bare.status_code} {bare.text[:300]}"
    )
    assert bare.json()["status"] == "disabled", bare.json()
    assert attempts == [], f"route attempted network: {attempts}"

    # F-099 harness import graph never pulls the cross-model module, and its
    # route still scores offline with zero llm_usage rows.
    service_root = Path(__file__).resolve().parents[2]
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, app.evaluation; "
            "assert 'app.evaluation.cross_model' not in sys.modules; print('offline')",
        ],
        cwd=str(service_root),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert probe.returncode == 0, f"{probe.stdout}\n{probe.stderr}"
    assert "offline" in probe.stdout
    score_resp = client.post("/eval/run", json={"suite": "agent-baseline"})
    assert score_resp.status_code == 200, f"{score_resp.status_code} {score_resp.text[:300]}"
    assert _usage_rows(conn) == [], "the F-099 eval harness must never write an llm_usage row"
    assert attempts == [], f"F-099 offline harness attempted network: {attempts}"


# --------------------------------------------------------------------- AC-19


def test_ac19_judge_failure_and_unknown_case_leave_db_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-19: 404 case_not_found, 502 judge_failed on provider/schema errors, no partial writes."""
    _cross_model()
    conn = fresh_db(tmp_path, "ac19.db")
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    insert_case(conn, case_id="C-19", title="Judge failure case")
    insert_case(conn, case_id="C-19B", title="Second judge case")
    insert_case(conn, case_id="C-19-OTHER", title="Other project case", project_id=OTHER_PROJECT_ID)
    _seed_chunk(conn, chunk_id="CH-19", content="Judge failure case requirement")
    _seed_chunk(conn, chunk_id="CH-19B", content="Second judge case requirement")
    _seed_chunk(
        conn,
        chunk_id="CH-19-OTHER",
        content="Other project case requirement",
        project_id=OTHER_PROJECT_ID,
    )
    app, client = make_app(conn)
    _enable(client)
    settings, repository = app.state.settings, app.state.repository
    models = {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"}

    before_c19 = _case_row(conn, "C-19")
    before_c19b = _case_row(conn, "C-19B")

    schema_violations = [
        "not-json-at-all",
        json.dumps({"verdict": "bogus", "confidence": 0.9, "reason": "x", "regeneration_hint": ""}),
        json.dumps({"verdict": "aligned", "confidence": 1.5, "reason": "x", "regeneration_hint": ""}),
        json.dumps({"verdict": "aligned", "confidence": 0.9, "reason": "", "regeneration_hint": ""}),
    ]
    for bad_reply in schema_violations:
        factory_bad = FakeFactory(settings, models, default_reply=bad_reply)
        with pytest.raises(Exception) as info:
            _evaluate(
                project_id=PROJECT_ID,
                case_ids=["C-19"],
                settings=settings,
                repository=repository,
                llm_factory=factory_bad,
            )
        assert getattr(info.value, "code", None) == "judge_failed", (
            f"bad judge output {bad_reply!r} must map to judge_failed: {info.value!r}"
        )
        assert _case_row(conn, "C-19") == before_c19, "failed judge must not mutate the case"
        assert _case_row(conn, "C-19B") == before_c19b

    # Partial batch: one case would be flagged, the next fails -> nothing may be written.
    factory_partial = FakeFactory(
        settings,
        models,
        default_reply=_judge_json("misunderstood", 0.95, hint="fix"),
        rules=[("C-19B", "not-json-at-all")],
    )
    with pytest.raises(Exception) as info:
        _evaluate(
            project_id=PROJECT_ID,
            case_ids=["C-19", "C-19B"],
            settings=settings,
            repository=repository,
            llm_factory=factory_partial,
        )
    assert getattr(info.value, "code", None) == "judge_failed", repr(info.value)
    assert _case_row(conn, "C-19") == before_c19, "judge-all-before-write must not flag case 1"
    assert _case_row(conn, "C-19B") == before_c19b

    # Pre-check errors: unknown id or a case from another project -> case_not_found, 0 LLM calls.
    for bad_ids in (["C-NOPE"], ["C-19-OTHER"], ["C-19", "C-NOPE"]):
        factory_pre = FakeFactory(settings, models)
        with pytest.raises(Exception) as info:
            _evaluate(
                project_id=PROJECT_ID,
                case_ids=bad_ids,
                settings=settings,
                repository=repository,
                llm_factory=factory_pre,
            )
        assert getattr(info.value, "code", None) == "case_not_found", (bad_ids, repr(info.value))
        assert factory_pre.runtime_calls == [], f"pre-check failure called a model for {bad_ids}"

    # Route-level: unknown case 404 + 0 egress, provider failure 502 + unchanged rows.
    harness = _harness(tmp_path, monkeypatch)
    try:
        seed_project(harness.conn, PROJECT_ID)
        insert_case(harness.conn, case_id="C-19R", title="Route judge failure case")
        _seed_chunk(harness.conn, chunk_id="CH-19R", content="Route judge failure case requirement")
        enable = harness.set_setting(ENABLED_KEY, True)
        assert enable.status_code == 200, enable.text[:300]
        harness.seed_provider("peval19", host=JUDGE_HOST)
        harness.seed_bindings(
            _binding_map("peval19", generator_model="gpt-4o-mini", evaluator_model="gpt-4o")
        )
        route_case_before = _case_row(harness.conn, "C-19R")
        route_counts_before = snapshot_counts(harness.conn)

        missing = harness.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-NOPE-ROUTE"]},
        )
        assert missing.status_code == 404, f"{missing.status_code} {missing.text[:300]}"
        assert error_code(missing) == "case_not_found", missing.text[:300]
        assert harness.net.count() == 0, "unknown-case 404 must not call any model"
        assert snapshot_counts(harness.conn) == route_counts_before

        harness.net.queue(JUDGE_HOST, "provider-said-not-json")
        failed = harness.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-19R"]},
        )
        assert failed.status_code == 502, f"{failed.status_code} {failed.text[:300]}"
        assert error_code(failed) == "judge_failed", failed.text[:300]
        assert _case_row(harness.conn, "C-19R") == route_case_before, (
            "a failed judge must leave the case row untouched"
        )

        # Provider HTTP error also maps to 502 judge_failed with no mutation.
        harness.net.queue(JUDGE_HOST, {"status": 500})
        failed_http = harness.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-19R"]},
        )
        assert failed_http.status_code == 502, f"{failed_http.status_code} {failed_http.text[:300]}"
        assert error_code(failed_http) == "judge_failed", failed_http.text[:300]
        assert _case_row(harness.conn, "C-19R") == route_case_before
    finally:
        harness.close()


# --------------------------------------------------------------------- AC-20


def test_ac20_token_gate_masks_secrets_writes_one_usage_row_and_persists_no_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-20: bearer gate before reads, masked wire, 1 ledger row, bool non-secret key."""
    from app.security.secret_masker import (
        API_KEY as MASKED_API_KEY,
        JWT as MASKED_JWT,
        PASSWORD as MASKED_PASSWORD,
    )

    _cross_model()
    harness = _harness(tmp_path, monkeypatch)
    try:
        conn = harness.conn
        seed_project(conn, PROJECT_ID)
        insert_case(
            conn,
            case_id="C-20",
            title=f"api_key: {API_KEY_SENTINEL} login requirement",
            objective=f"JWT_SENTINEL {JWT_SENTINEL} login requirement",
            steps=[{"action": "login requirement", "expected": "login requirement"}],
        )
        _seed_chunk(
            conn,
            chunk_id="CH-20",
            content=f"login requirement password: {PASSWORD_SENTINEL}",
        )
        enable = harness.set_setting(ENABLED_KEY, True)
        assert enable.status_code == 200, enable.text[:300]
        harness.seed_provider("peval20", host=JUDGE_HOST)
        harness.seed_bindings(
            _binding_map("peval20", generator_model="gpt-4o-mini", evaluator_model="gpt-4o")
        )
        case_before = _case_row(conn, "C-20")
        counts_before = snapshot_counts(conn)

        # Token gate: no bearer -> 401 + WWW-Authenticate: Bearer before any DB read or model call.
        def _forbidden_read(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("DB read before auth")

        monkeypatch.setattr(
            harness.app.state.repository, "list_project_test_cases", _forbidden_read
        )
        no_token = harness.client.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-20"]},
        )
        assert no_token.status_code == 401, f"{no_token.status_code} {no_token.text[:300]}"
        assert no_token.headers.get("www-authenticate") == "Bearer", dict(no_token.headers)
        wrong_token = harness.client.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-20"]},
            headers={"Authorization": "Bearer wrong-127"},
        )
        assert wrong_token.status_code == 401, f"{wrong_token.status_code} {wrong_token.text[:300]}"
        assert wrong_token.headers.get("www-authenticate") == "Bearer", dict(wrong_token.headers)
        assert harness.net.count() == 0, "a 401 must never reach a model"
        assert snapshot_counts(conn) == counts_before, "a 401 must never write a row"
        monkeypatch.undo()
        # Re-bind the scripted network after undo() restored the environment.
        monkeypatch.setenv(usage_support.ENV_SECRET_NAME, usage_support.RAW_SECRET)
        monkeypatch.setattr(urllib.request, "urlopen", harness.net.urlopen)

        # Key schema: bool, default false, non-secret; the M-015 store upserts the
        # existing (key, scope, scope_id) row in place (no second row) and appends
        # exactly one audit row per successful PUT.
        spec = setting_spec(ENABLED_KEY)
        assert spec.type == "bool" and spec.default is False and spec.secret is False, spec
        before_revision = harness.rev_of(ENABLED_KEY, scope="global")
        before_settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
        before_audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
        change = harness.put_setting_value(ENABLED_KEY, False)
        assert change.status_code == 200, change.text[:300]
        after_settings = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
        after_audit = conn.execute("SELECT COUNT(*) FROM app_settings_audit").fetchone()[0]
        assert (after_settings - before_settings, after_audit - before_audit) == (0, 1), (
            "an in-place setting update must keep the app_settings row count"
            " and append exactly one audit row"
        )
        assert harness.rev_of(ENABLED_KEY, scope="global") == before_revision + 1, (
            "the setting update must bump the stored revision"
        )
        key_rows = conn.execute(
            "SELECT COUNT(*) FROM app_settings WHERE key = ? AND scope = 'global'",
            (ENABLED_KEY,),
        ).fetchone()[0]
        assert key_rows == 1, f"one global row must exist for {ENABLED_KEY}: {key_rows}"
        audit_hit = conn.execute(
            "SELECT COUNT(*) FROM app_settings_audit WHERE key = ?", (ENABLED_KEY,)
        ).fetchone()[0]
        assert audit_hit >= 1, "the setting write was not audited"
        restore = harness.put_setting_value(ENABLED_KEY, True)
        assert restore.status_code == 200, restore.text[:300]
        wrong_type = harness.set_setting(ENABLED_KEY, "maybe")
        assert wrong_type.status_code == 422, f"{wrong_type.status_code} {wrong_type.text[:300]}"

        # Happy path through the real LLMFactory + scripted provider.
        counts_pre_call = snapshot_counts(conn)
        harness.net.queue(
            JUDGE_HOST,
            {
                "content": _judge_json("aligned", 0.9, reason=JUDGE_REASON, hint=""),
                "usage": {"prompt_tokens": 120, "completion_tokens": 30},
            },
        )
        resp = harness.post(
            "/eval/cross-model",
            json={"project_id": PROJECT_ID, "case_ids": ["C-20"]},
        )
        assert resp.status_code == 200, f"{resp.status_code} {resp.text[:300]}"
        body = resp.json()
        assert body["status"] == "ok", body
        assert body["evaluator_role"] == "optimizer", body
        assert body["evaluator_model"] == "gpt-4o", body
        assert body["generator_model"] == "gpt-4o-mini", body
        result = body["results"][0]
        assert result["case_id"] == "C-20" and result["verdict"] == "aligned", result
        assert result["review_flag"] is None and result["regeneration_hint"] == "", result

        # Fake-LLM wire: raw sentinels masked, placeholders present, evaluator model wired.
        captured = harness.net.calls_for(JUDGE_HOST)
        assert len(captured) == 1, f"expected one judge request: {captured}"
        payload = harness.net.last_payload(JUDGE_HOST)
        assert payload.get("model") == "gpt-4o", payload.get("model")
        wire_text = json.dumps(payload, ensure_ascii=False)
        for sentinel in SENTINELS:
            assert sentinel not in wire_text, (
                f"raw secret sentinel leaked on the LLM wire: {sentinel[:12]}"
            )
        for placeholder in (MASKED_API_KEY, MASKED_JWT, MASKED_PASSWORD):
            assert placeholder in wire_text, f"expected {placeholder} on the masked wire"

        # Response body carries no raw sentinel either.
        response_text = resp.text
        for sentinel in SENTINELS:
            assert sentinel not in response_text, (
                f"raw sentinel echoed in the response: {sentinel[:12]}"
            )

        # Exactly one llm_usage row with the runtime ledger fields.
        usage_rows = _usage_rows(conn)
        assert len(usage_rows) == 1, f"expected one llm_usage row: {usage_rows}"
        usage_row = usage_rows[0]
        assert usage_row["role"] == "optimizer", usage_row
        assert usage_row["model"] == "gpt-4o", usage_row
        assert usage_row["provider_id"] == "peval20", usage_row
        assert usage_row["step_key"] == f"cross-model:{PROJECT_ID}:C-20", usage_row
        assert usage_row["tokens_in"] == 120 and usage_row["tokens_out"] == 30, usage_row
        assert str(usage_row["status"]).upper() == "OK", usage_row

        # No new persisted rows beyond the one usage row; case row untouched.
        counts_after = snapshot_counts(conn)
        expected_counts = dict(counts_pre_call)
        expected_counts["llm_usage"] = expected_counts.get("llm_usage", 0) + 1
        assert counts_after == expected_counts, (
            f"only the llm_usage row may be added: {counts_after} vs {expected_counts}"
        )
        assert _case_row(conn, "C-20") == case_before

        # No prompt/response/verdict/reason/hint text persisted anywhere in the DB.
        # Skip only the rows this test seeded itself (test_cases + the FTS chunk
        # tables), so any product-written row carrying a sentinel is caught.
        db_text = _all_text(conn, skip=_seeded_input_tables(conn))
        for sentinel in SENTINELS:
            assert sentinel not in db_text, (
                f"raw sentinel persisted in DB rows: {sentinel[:12]}"
            )
        whole_db_text = _all_text(conn)
        assert JUDGE_REASON not in whole_db_text, "judge reason text was persisted"
        assert JUDGE_HINT not in whole_db_text, "judge hint text was persisted"
        assert "regeneration_hint" not in whole_db_text, "judge response shape was persisted"
    finally:
        harness.close()
