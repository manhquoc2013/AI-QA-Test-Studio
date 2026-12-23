"""M-035 / F-115 acceptance oracles — Misunderstanding Detector (AC-8..AC-13).

Wave 1, test-first: written from ``ba/00-lean-spec.md``, the frozen F-115 brief
and ``design/00-design-plan.md``. Expected red until ``app.learning.misunderstanding``
and the ``POST /learning/misunderstanding-scan`` route exist.

Seams pinned by the design plan:
- ``app.learning.misunderstanding.scan_misunderstandings(connection, settings,
  repository, llm_factory=None, *, project_id, case_ids=None) -> dict``
- F-127 seam ``app.evaluation.cross_model.evaluate_cases`` (the only judge path)
- entries in ``project_memories`` via ``MemoryStore``: kind ``decision``,
  source_kind ``learning.misunderstanding``.
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from learning_oracle_support import (
    API_KEY_SENTINEL,
    CROSS_MODEL_KEY,
    ENABLED_KEY,
    JUDGE_HOST,
    MASKED_API_KEY,
    OTHER_PROJECT_ID,
    PROJECT_ID,
    FakeFactory,
    SettingsPut,
    binding_map,
    case_row,
    enabled_app,
    error_code,
    fresh_db,
    harness_env,
    insert_case,
    judge_json,
    learning_rows,
    module,
    need_fn,
    no_network,
    parse_provenance,
    flatten_values,
    row_counts,
    seed_chunk,
    seed_project,
    setting_spec,
    snapshot_counts,
)
from usage_oracle_support import provider_body

MIS_MODULE = "app.learning.misunderstanding"
ROUTE = "/learning/misunderstanding-scan"


class _ProxyRepo:
    """Delegating repository that records every review-flag write."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.flag_calls: list[Any] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def flag_cases_for_review(self, *args: Any, **kwargs: Any) -> Any:
        self.flag_calls.append((args, kwargs))
        return self._inner.flag_cases_for_review(*args, **kwargs)


def _scan() -> Any:
    return need_fn(
        MIS_MODULE,
        "scan_misunderstandings",
        hint="design: scan_misunderstandings(connection, settings, repository, "
        "llm_factory=None, *, project_id, case_ids=None) -> dict",
    )


def _judge_factory(settings: Any, rules: list[tuple[str, Any]], default: str | None = None) -> FakeFactory:
    return FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o"},
        default_reply=default or judge_json("aligned", 0.9, hint=""),
        rules=rules,
    )


def _judge_ok(reply: str) -> dict[str, Any]:
    return {"content": reply, "usage": {"prompt_tokens": 120, "completion_tokens": 30}}


def _seed_case_with_chunk(
    conn: Any,
    case_id: str,
    marker: str,
    *,
    project_id: str = PROJECT_ID,
    chunk_id: str | None = None,
    title_extra: str = "",
    chunk_extra: str = "",
    review_flag: str = "VERIFIED",
) -> dict[str, Any]:
    title = f"Refund approval rule {marker} {title_extra}".strip()
    row = insert_case(
        conn,
        case_id=case_id,
        title=title,
        project_id=project_id,
        objective=f"verify refund approval rule {marker}",
        steps=[{"step_no": 1, "action": f"open {marker}", "expected_result": "rule holds"}],
        review_flag=review_flag,
        payload_extra={
            "requirement_ref": f"ref-{marker}",
            "assertions": [{"kind": "text", "target": "body", "expected": "rule holds"}],
            "test_data": {"marker": marker},
        },
    )
    if chunk_id is not None:
        seed_chunk(
            conn,
            chunk_id=chunk_id,
            project_id=project_id,
            content=f"Refund approval rule {marker} limit 500 {chunk_extra}".strip(),
        )
    return row


def _entry_rows(conn: Any, project_id: str = PROJECT_ID) -> list[dict[str, Any]]:
    return learning_rows(conn, project_id, source_kind="learning.misunderstanding")


def _product_counts(conn: Any) -> dict[str, int]:
    """Row counts for every table except the ``llm_usage`` call ledger.

    A failed judge still burns AgentRuntime retry attempts and each attempt
    appends one ``llm_usage`` row (F-127 AC-19/AC-20); no case, review flag,
    learning entry or other product row may change on that failure.
    """
    counts = snapshot_counts(conn)
    counts.pop("llm_usage", None)
    return counts


# ------------------------------------------------------------------ AC-8


def test_ac8_flagged_case_writes_one_masked_entry_and_proposal_via_evaluate_cases(tmp_path):
    """Only flagged cases write an entry (+ proposal); aligned cases are counted only."""
    conn = fresh_db(tmp_path, "ac8.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn, cross_model=True)
    repo = app.state.repository

    it = _seed_case_with_chunk(conn, "TC-8A", "markerC8A", chunk_id="CH-8A")
    aligned_before = _seed_case_with_chunk(conn, "TC-8B", "markerC8B", chunk_id="CH-8B")

    factory = _judge_factory(
        settings,
        [
            (
                "markerC8A",
                judge_json("misunderstood", 0.85, hint="check approval limit"),
            ),
            ("markerC8B", judge_json("aligned", 0.95, hint="")),
        ],
    )
    proxy = _ProxyRepo(repo)
    result = _scan()(
        conn,
        settings,
        proxy,
        factory,
        project_id=PROJECT_ID,
        case_ids=["TC-8A", "TC-8B"],
    )

    assert result.get("status") != "disabled", result
    assert result.get("project_id") == PROJECT_ID
    assert result.get("scanned") == 2, result
    counts = result.get("counts") or {}
    assert sum(int(value) for value in counts.values()) == 2, counts

    entries = result.get("entries") or []
    assert len(entries) == 1, entries
    entry = entries[0]
    assert entry["case_id"] == "TC-8A", entry
    assert entry["created"] is True, entry
    assert entry["verdict"] == "misunderstood", entry
    assert float(entry["confidence"]) == pytest.approx(0.85)
    memory_id = entry["memory_id"]
    assert isinstance(memory_id, str) and memory_id, entry

    proposals = result.get("proposals") or []
    assert len(proposals) == 1, proposals
    proposal = proposals[0]
    assert proposal["case_id"] == "TC-8A", proposal
    assert "CH-8A" in (proposal.get("requirement_chunk_ids") or []), proposal
    assert proposal.get("regeneration_hint") == "check approval limit", proposal
    assert proposal.get("evaluator_model") == "gpt-4o", proposal
    # generator_model appears in provenance only; evaluator comes from F-127 result.
    assert "gpt-4o-mini" not in str(proposal)

    # F-127 flagged TC-8A; the aligned sibling is untouched.
    flagged_row = case_row(conn, "TC-8A")
    assert flagged_row["review_flag"] == "ASSUMPTION_NEEDS_REVIEW"
    assert json.loads(flagged_row["payload_json"]).get("review_flag") == "ASSUMPTION_NEEDS_REVIEW"
    aligned_row = case_row(conn, "TC-8B")
    assert aligned_row["review_flag"] == aligned_before["review_flag"] == "VERIFIED"
    assert aligned_row["payload_json"] == aligned_before["payload_json"]
    # F-127 is the only review-flag writer for the batch (one flagged case).
    assert len(proxy.flag_calls) == 1, proxy.flag_calls

    rows = _entry_rows(conn)
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["id"] == memory_id, row
    assert row["kind"] == "decision", row
    assert row["source_kind"] == "learning.misunderstanding", row
    content = row["content"]
    assert content.startswith("[misunderstanding]"), content
    assert "case=TC-8A" in content and "verdict=misunderstood" in content, content
    assert "CH-8A" in content, content
    assert "check approval limit" in content, content

    provenance = parse_provenance(row)
    values = flatten_values(provenance)
    assert "TC-8A" in values, provenance
    assert "misunderstood" in values, provenance
    assert "gpt-4o-mini" in values and "gpt-4o" in values, provenance
    assert "CH-8A" in values, provenance
    assert any("CH-8A" in str(item) for item in values), provenance
    assert it["review_flag"] == "VERIFIED"  # returned fixture before flagging
    # at least the verdict + case key are present as structured fields
    assert any(key in provenance for key in ("key", "case_id", "verdict")), provenance


# ------------------------------------------------------------------ AC-9


def test_ac9_rescan_is_idempotent_and_key_changes_with_verdict(tmp_path):
    """Same key -> existing active entry (created=false); a different verdict -> new entry."""
    conn = fresh_db(tmp_path, "ac9.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn, cross_model=True)
    repo = app.state.repository

    _seed_case_with_chunk(conn, "TC-9", "markerC9", chunk_id="CH-9")
    scan = _scan()

    first_factory = _judge_factory(
        settings, [("markerC9", judge_json("misunderstood", 0.8, hint="hint-a"))]
    )
    first = scan(conn, settings, repo, first_factory, project_id=PROJECT_ID, case_ids=["TC-9"])
    first_entry = first["entries"][0]
    assert first_entry["created"] is True
    memory_id = first_entry["memory_id"]
    assert len(_entry_rows(conn)) == 1

    second_factory = _judge_factory(
        settings, [("markerC9", judge_json("misunderstood", 0.8, hint="hint-b"))]
    )
    second = scan(conn, settings, repo, second_factory, project_id=PROJECT_ID, case_ids=["TC-9"])
    second_entry = second["entries"][0]
    assert second_entry["created"] is False, second_entry
    assert second_entry["memory_id"] == memory_id
    assert len(_entry_rows(conn)) == 1, "rescan must not duplicate the active entry"

    # same verdict, different hint/confidence => same semantic key
    third_factory = _judge_factory(
        settings, [("markerC9", judge_json("misunderstood", 0.72, hint="hint-c"))]
    )
    third = scan(conn, settings, repo, third_factory, project_id=PROJECT_ID, case_ids=["TC-9"])
    assert third["entries"][0]["created"] is False
    assert third["entries"][0]["memory_id"] == memory_id
    assert len(_entry_rows(conn)) == 1

    # different verdict => a distinct semantic key and a new active entry
    other_factory = _judge_factory(
        settings, [("markerC9", judge_json("uncertain", 0.55, hint="hint-d"))]
    )
    other = scan(conn, settings, repo, other_factory, project_id=PROJECT_ID, case_ids=["TC-9"])
    other_entry = other["entries"][0]
    assert other_entry["created"] is True, other_entry
    assert other_entry["memory_id"] != memory_id
    assert other_entry["verdict"] == "uncertain"
    assert len(_entry_rows(conn)) == 2

    # feedback / supersede / TTL semantics are still the plain MemoryStore ones
    from app.memory.store import MemoryStore

    feedback = MemoryStore(conn, repository=repo).feedback(memory_id, True)
    assert feedback["id"] == memory_id
    assert len(_entry_rows(conn)) == 2


# ------------------------------------------------------------------ AC-10


def test_ac10_disabled_gates_and_cross_model_errors_write_nothing(tmp_path, monkeypatch):
    """learning.enabled off -> disabled; cross_model off -> F-127 disabled; model error propagates."""
    no_network(monkeypatch)
    scan = _scan()

    # (a) learning.enabled absent/false, evaluation.cross_model.enabled true
    conn = fresh_db(tmp_path, "ac10a.sqlite")
    seed_project(conn, PROJECT_ID)
    app, client, settings = enabled_app(conn, enable=False)
    SettingsPut(client).ok(CROSS_MODEL_KEY, True, scope="global")
    _seed_case_with_chunk(conn, "TC-10A", "markerC10A", chunk_id="CH-10A")
    factory = _judge_factory(settings, [("markerC10A", judge_json("misunderstood", 0.9))])
    counts = snapshot_counts(conn)
    result = scan(conn, settings, app.state.repository, factory, project_id=PROJECT_ID)
    assert result.get("status") == "disabled", result
    assert result.get("scanned") == 0 and result.get("entries") == [] and result.get("proposals") == []
    assert factory.calls == [] and factory.runtime_calls == []
    assert snapshot_counts(conn) == counts
    assert case_row(conn, "TC-10A")["review_flag"] == "VERIFIED"

    # (b) learning.enabled true, evaluation.cross_model.enabled absent/false -> F-127 disabled
    conn = fresh_db(tmp_path, "ac10b.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn, enable=True)
    _seed_case_with_chunk(conn, "TC-10B", "markerC10B", chunk_id="CH-10B")
    factory = _judge_factory(settings, [("markerC10B", judge_json("misunderstood", 0.9))])
    counts = snapshot_counts(conn)
    result = scan(conn, settings, app.state.repository, factory, project_id=PROJECT_ID)
    assert result.get("status") == "disabled", result
    assert result.get("entries") == [] and result.get("proposals") == []
    assert factory.calls == [] and factory.runtime_calls == [], "F-115 must not call the LLM itself"
    assert factory.resolve_calls == [], "F-115 must not pick a model itself before F-127"
    assert snapshot_counts(conn) == counts
    assert case_row(conn, "TC-10B")["review_flag"] == "VERIFIED"

    # (c) both flags on but no cross-model binding -> F-127 typed error propagates, 0 writes
    conn = fresh_db(tmp_path, "ac10c.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn, cross_model=True)
    _seed_case_with_chunk(conn, "TC-10C", "markerC10C", chunk_id="CH-10C")
    single_model = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini", "optimizer": "gpt-4o-mini"},
        default_reply=judge_json("misunderstood", 0.9),
    )
    counts = snapshot_counts(conn)
    with pytest.raises(Exception) as excinfo:
        scan(conn, settings, app.state.repository, single_model, project_id=PROJECT_ID)
    assert getattr(excinfo.value, "code", None) == "cross_model_unavailable", excinfo.value
    assert snapshot_counts(conn) == counts
    assert case_row(conn, "TC-10C")["review_flag"] == "VERIFIED"

    # (d) F-127 CrossModelError pass-through (same_model) is not swallowed when the seam raises
    mis = module(MIS_MODULE)

    class _SentinelError(Exception):
        code = "same_model"
        status_code = 422

    if hasattr(mis, "evaluate_cases"):
        original = mis.evaluate_cases
        mis.evaluate_cases = lambda **kwargs: (_ for _ in ()).throw(_SentinelError("same model"))
        try:
            with pytest.raises(_SentinelError):
                scan(conn, settings, app.state.repository, single_model, project_id=PROJECT_ID)
        finally:
            mis.evaluate_cases = original
        assert snapshot_counts(conn) == counts


# ------------------------------------------------------------------ AC-11


def test_ac11_aligned_no_context_judge_error_and_unknown_case(tmp_path, monkeypatch):
    """Aligned/no-chunk cases create 0 entries; judge errors and missing cases are typed."""
    no_network(monkeypatch)
    scan = _scan()

    conn = fresh_db(tmp_path, "ac11.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    app, client, settings = enabled_app(conn, cross_model=True)
    repo = app.state.repository

    _seed_case_with_chunk(conn, "TC-AL", "markerCAL", chunk_id="CH-AL")
    _seed_case_with_chunk(conn, "TC-NR", "markerCNR", chunk_id=None)  # no matching chunk
    _seed_case_with_chunk(conn, "TC-BAD", "markerCBAD", chunk_id="CH-BAD")
    _seed_case_with_chunk(
        conn, "TC-OTHER", "markerCOTHER", project_id=OTHER_PROJECT_ID, chunk_id="CH-OTHER"
    )

    # aligned -> counted only, 0 entries, flag untouched
    aligned = _judge_factory(settings, [("markerCAL", judge_json("aligned", 0.9))])
    res = scan(conn, settings, repo, aligned, project_id=PROJECT_ID, case_ids=["TC-AL"])
    assert res.get("entries") == [] and res.get("proposals") == []
    assert res.get("scanned") == 1
    assert sum(int(v) for v in (res.get("counts") or {}).values()) == 1
    assert _entry_rows(conn) == []
    assert case_row(conn, "TC-AL")["review_flag"] == "VERIFIED"

    # no requirement context -> counted only, 0 LLM calls, 0 entries
    no_ctx = _judge_factory(settings, [("markerCNR", judge_json("misunderstood", 0.9))])
    res = scan(conn, settings, repo, no_ctx, project_id=PROJECT_ID, case_ids=["TC-NR"])
    assert res.get("entries") == []
    assert res.get("scanned") == 1
    assert sum(int(v) for v in (res.get("counts") or {}).values()) == 1
    assert no_ctx.calls == [], "a case without requirement context must not call the judge"
    assert _entry_rows(conn) == []

    # judge error -> typed F-127 error propagates, no entry, no flag, no partial writes
    broken = _judge_factory(settings, [("markerCBAD", "this is not json")])
    usage_before = snapshot_counts(conn)["llm_usage"]
    counts_before = _product_counts(conn)
    with pytest.raises(Exception) as excinfo:
        scan(conn, settings, repo, broken, project_id=PROJECT_ID, case_ids=["TC-BAD"])
    assert getattr(excinfo.value, "code", None) == "judge_failed", excinfo.value
    assert _product_counts(conn) == counts_before
    assert snapshot_counts(conn)["llm_usage"] > usage_before, (
        "each failed judge attempt still writes its llm_usage ledger row"
    )
    assert case_row(conn, "TC-BAD")["review_flag"] == "VERIFIED"

    # batch with one valid flagged case + one failing judge -> nothing persisted at all
    _seed_case_with_chunk(conn, "TC-OK", "markerCOK", chunk_id="CH-OK")
    mixed = _judge_factory(
        settings,
        [
            ("markerCOK", judge_json("misunderstood", 0.9, hint="hint-ok")),
            ("markerCBAD", "this is not json"),
        ],
    )
    usage_before_mixed = snapshot_counts(conn)["llm_usage"]
    counts_before = _product_counts(conn)
    with pytest.raises(Exception):
        scan(
            conn, settings, repo, mixed, project_id=PROJECT_ID, case_ids=["TC-OK", "TC-BAD"]
        )
    assert _product_counts(conn) == counts_before, "no partial entry/flag on a failing batch"
    assert snapshot_counts(conn)["llm_usage"] > usage_before_mixed, (
        "judge attempts in a failing batch still write llm_usage ledger rows"
    )
    assert _entry_rows(conn) == []

    # unknown case id / case from another project -> case_not_found, 0 entries
    other_factory = _judge_factory(settings, [])
    with pytest.raises(Exception) as excinfo:
        scan(
            conn, settings, repo, other_factory, project_id=PROJECT_ID, case_ids=["TC-OTHER"]
        )
    assert getattr(excinfo.value, "code", None) == "case_not_found", excinfo.value
    with pytest.raises(Exception) as excinfo:
        scan(
            conn,
            settings,
            repo,
            other_factory,
            project_id=PROJECT_ID,
            case_ids=["TC-AL", "no-such-case"],
        )
    assert getattr(excinfo.value, "code", None) == "case_not_found", excinfo.value
    assert _entry_rows(conn) == []
    assert case_row(conn, "TC-AL")["review_flag"] == "VERIFIED"

    # route mapping: 404 case_not_found and 422 extra-field rejection.
    # F-127 resolves models before reading cases (cross_model.py:425), so the route's
    # 404 path is only reachable once a cross-model binding exists (F-127 AC-19 style).
    seeded = client.put(
        "/models/providers/pjudge11",
        json={**provider_body("pjudge11", JUDGE_HOST), "if_revision": 0},
    )
    assert seeded.status_code == 200, seeded.text[:300]
    seeded = client.put(
        "/models/bindings",
        json={"bindings": binding_map("pjudge11"), "if_revision": 0},
    )
    assert seeded.status_code == 200, seeded.text[:300]
    resp_404 = client.post(
        ROUTE, json={"project_id": PROJECT_ID, "case_ids": ["TC-OTHER"]}
    )
    assert resp_404.status_code == 404, resp_404.text[:300]
    assert error_code(resp_404) == "case_not_found", resp_404.text[:300]
    resp_422 = client.post(
        ROUTE,
        json={"project_id": PROJECT_ID, "case_ids": [], "unexpected": True},
    )
    assert resp_422.status_code == 422, resp_422.text[:300]
    assert _entry_rows(conn) == []


# ------------------------------------------------------------------ AC-12


def test_ac12_proposal_is_advice_only_and_case_is_not_modified(tmp_path):
    """Proposal returns case_id/chunks/masked hint/evaluator_model; case stays untouched."""
    conn = fresh_db(tmp_path, "ac12.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn, cross_model=True)
    repo = app.state.repository

    built = _seed_case_with_chunk(
        conn,
        "TC-12",
        "markerC12",
        chunk_id="CH-12",
        review_flag="ASSUMPTION_NEEDS_REVIEW",
        chunk_extra=f"password: {API_KEY_SENTINEL}",
    )
    steps_before = json.loads(built["payload_json"])

    hint = f"adjust step 2 locator to {API_KEY_SENTINEL}"
    factory = _judge_factory(
        settings, [("markerC12", judge_json("misunderstood", 0.75, hint=hint))]
    )
    result = _scan()(conn, settings, repo, factory, project_id=PROJECT_ID, case_ids=["TC-12"])

    proposals = result.get("proposals") or []
    assert len(proposals) == 1, proposals
    proposal = proposals[0]
    assert proposal["case_id"] == "TC-12"
    assert proposal.get("requirement_chunk_ids") == ["CH-12"]
    assert proposal.get("evaluator_model") == "gpt-4o"
    returned_hint = proposal.get("regeneration_hint", "")
    assert API_KEY_SENTINEL not in returned_hint, "hint must be masked in the proposal"
    assert MASKED_API_KEY in returned_hint, returned_hint
    assert "adjust step 2" in returned_hint

    # response never leaks the raw sentinel
    assert API_KEY_SENTINEL not in json.dumps(result, ensure_ascii=False, default=str)

    # the case row (steps/test_data/objective) was not rewritten with advice
    after = case_row(conn, "TC-12")
    assert after["payload_json"] == built["payload_json"], "F-115 must not edit the case payload"
    after_payload = json.loads(after["payload_json"])
    assert after_payload["steps"] == steps_before["steps"]
    assert after_payload["test_data"] == steps_before["test_data"]
    assert "adjust step 2" not in after["payload_json"], "hint must not be applied to the case"
    assert after["review_flag"] == "ASSUMPTION_NEEDS_REVIEW", "F-115 must not clear/set the flag"
    assert after.get("script_path") in (None, "")
    assert len(repo.list_project_test_cases(PROJECT_ID)) == 1, "no extra case rows"
    assert repo.list_project_test_cases(OTHER_PROJECT_ID) == []

    # the entry stores the masked hint only
    rows = _entry_rows(conn)
    assert len(rows) == 1
    assert API_KEY_SENTINEL not in rows[0]["content"]
    assert API_KEY_SENTINEL not in rows[0]["provenance_json"]
    assert MASKED_API_KEY in rows[0]["content"]


# ------------------------------------------------------------------ AC-13


def test_ac13_route_token_gate_project_scope_masking_usage_and_settings(tmp_path, monkeypatch):
    """Route: 401 before DB, project-scoped masked listing, 1 usage row, bool setting audit."""
    harness = harness_env(tmp_path, monkeypatch, "ac13")
    try:
        conn = harness.conn
        seed_project(conn, PROJECT_ID)
        seed_project(conn, OTHER_PROJECT_ID)

        # --- token gate on both learning routes before any DB read
        from app.memory.store import MemoryStore

        def _bomb(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("DB/read reached before the loopback token gate")

        orig_list = MemoryStore.list
        orig_cases = harness.app.state.repository.list_project_test_cases
        MemoryStore.list = _bomb
        harness.app.state.repository.list_project_test_cases = _bomb
        try:
            r_no = harness.client.post(
                ROUTE, json={"project_id": PROJECT_ID, "case_ids": ["TC-13"]}
            )
            r_bad = harness.client.post(
                ROUTE,
                json={"project_id": PROJECT_ID, "case_ids": ["TC-13"]},
                headers={"Authorization": "Bearer wrong-13"},
            )
            r_get = harness.client.get(f"/projects/{PROJECT_ID}/learning")
        finally:
            MemoryStore.list = orig_list
            harness.app.state.repository.list_project_test_cases = orig_cases
        for resp in (r_no, r_bad, r_get):
            assert resp.status_code == 401, resp.text[:300]
            assert "bearer" in resp.headers.get("www-authenticate", "").lower(), resp.headers
        assert harness.net.count() == 0, "a 401 must never call a model"

        # --- settings key validation + audit
        spec = setting_spec(ENABLED_KEY)
        assert spec.type == "bool" and spec.default is False and spec.secret is False
        schema = harness.get("/settings/schema")
        assert schema.status_code == 200 and ENABLED_KEY in schema.text
        before = row_counts(conn)
        bad = harness.set_setting(ENABLED_KEY, "wrong-type")
        assert bad.status_code == 422, bad.text[:300]
        assert row_counts(conn) == before
        good = harness.put_setting_value(ENABLED_KEY, True)
        assert good.status_code == 200, good.text[:300]
        assert row_counts(conn) == (before[0] + 1, before[1] + 1)
        cross = harness.put_setting_value(CROSS_MODEL_KEY, True)
        assert cross.status_code == 200, cross.text[:300]

        # --- project data with a secret sentinel in title/chunk/hint
        # F-127 _ground_case ANDs every query token, so the title query misses (it
        # carries ``api_key:`` which the chunk deliberately does not). Seeding the
        # chunk with ``verify`` makes the objective field query ("verify refund ...
        # markerC13") match every token, so the judge runs (F-127 AC-20 style).
        _seed_case_with_chunk(
            conn,
            "TC-13",
            "markerC13",
            chunk_id="CH-13",
            title_extra=f"api_key: {API_KEY_SENTINEL}",
            chunk_extra=f"verify password: {API_KEY_SENTINEL}",
        )
        # a different project's learning entry must never surface in this project's listing
        from app.memory.store import MemoryStore as Store

        other_entry, _created = Store(
            conn, repository=harness.app.state.repository
        ).create(
            OTHER_PROJECT_ID,
            "decision",
            "other-project-learning-marker-13",
            source_kind="learning.misunderstanding",
            provenance={"case_id": "OTHER-13"},
        )

        harness.seed_provider("peval13", host=JUDGE_HOST)
        harness.seed_bindings(
            binding_map("peval13", generator_model="gpt-4o-mini", evaluator_model="gpt-4o")
        )
        hint = f"switch locator {API_KEY_SENTINEL}"
        harness.net.queue(
            JUDGE_HOST,
            _judge_ok(judge_json("misunderstood", 0.9, reason="reason-marker-13", hint=hint)),
        )

        usage_before = len(harness.usage_rows())
        resp = harness.post(ROUTE, json={"project_id": PROJECT_ID})
        assert resp.status_code == 200, resp.text[:300]
        body = resp.json()
        assert body.get("project_id") == PROJECT_ID, body
        assert body.get("scanned") == 1, body
        entries = body.get("entries") or []
        assert len(entries) == 1 and entries[0]["case_id"] == "TC-13", entries
        assert entries[0]["created"] is True, entries
        assert API_KEY_SENTINEL not in resp.text, "raw sentinel echoed in the response"

        # wire: model = evaluator (gpt-4o), masked prompt, single call
        calls = harness.net.calls_for(JUDGE_HOST)
        assert len(calls) == 1, f"expected one judge call: {calls}"
        payload = harness.net.last_payload(JUDGE_HOST)
        assert payload.get("model") == "gpt-4o", payload.get("model")
        wire = json.dumps(payload, ensure_ascii=False)
        assert API_KEY_SENTINEL not in wire, "raw sentinel leaked on the LLM wire"
        assert MASKED_API_KEY in wire, "masked placeholder expected on the wire"

        # ledger: exactly one row for this judge call
        usage_rows = harness.usage_rows()
        assert len(usage_rows) == usage_before + 1, f"expected 1 usage row: {len(usage_rows)}"
        row = usage_rows[-1]
        assert row["role"] == "optimizer", row
        assert row["model"] == "gpt-4o", row
        assert row["step_key"] == f"cross-model:{PROJECT_ID}:TC-13", row
        assert str(row["status"]).upper() == "OK", row

        # stored entry: masked, project-scoped, one row
        rows = _entry_rows(conn)
        assert len(rows) == 1, rows
        stored = rows[0]
        assert stored["id"] == entries[0]["memory_id"]
        assert API_KEY_SENTINEL not in stored["content"]
        assert API_KEY_SENTINEL not in stored["provenance_json"]
        assert "[misunderstanding]" in stored["content"]
        assert MASKED_API_KEY in stored["content"]

        # masked project-scoped listing route
        listing = harness.get(f"/projects/{PROJECT_ID}/learning")
        assert listing.status_code == 200, listing.text[:300]
        text = listing.text
        assert API_KEY_SENTINEL not in text
        assert stored["id"] in text, "current project's learning entry must be listed"
        assert other_entry["id"] not in text, "another project's entry leaked into the listing"
        assert "other-project-learning-marker-13" not in text
    finally:
        harness.close()
