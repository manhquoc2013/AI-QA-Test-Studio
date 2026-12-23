"""M-035 / F-114 acceptance oracles — Coverage-Gap Case Synthesis (AC-1..AC-7).

Wave 1, test-first: written from ``ba/00-lean-spec.md``, the frozen F-114 brief
and ``design/00-design-plan.md``. Expected red until ``app.learning.*`` and the
``POST /learning/coverage-gap`` route exist.

Seams pinned by the design plan:
- ``app.learning.coverage_gap.GAP_PRIORITY`` / ``rebuild_matrix`` / ``synthesize_coverage_gaps``
- ``app.learning.hooks.after_generation_batch``
- ``app.learning.settings.ENABLED_KEY == "learning.enabled"`` in SHIPPED_SETTING_KEYS
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from learning_oracle_support import (
    API_ID,
    API_KEY_SENTINEL,
    EDGE_ID,
    ENABLED_KEY,
    FIELD_ID,
    FLOW_ID,
    GAP_HOST,
    MASKED_API_KEY,
    OTHER_PROJECT_ID,
    PROJECT_ID,
    SEEDED_INPUT_TABLES,
    FakeFactory,
    SettingsPut,
    all_text,
    binding_map,
    case_row,
    column_names,
    enabled_app,
    fresh_db,
    gap_reply,
    harness_env,
    insert_case,
    make_app,
    need_attr,
    need_fn,
    no_network,
    row_counts,
    seed_project,
    seed_site_model,
    setting_spec,
    site_model,
    snapshot_counts,
    table_names,
    table_row,
    target_ids,
)

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

COVERAGE_MODULE = "app.learning.coverage_gap"
HOOKS_MODULE = "app.learning.hooks"


# --------------------------------------------------------------------- helpers


def _synthesize() -> Any:
    return need_fn(
        COVERAGE_MODULE,
        "synthesize_coverage_gaps",
        hint="design: synthesize_coverage_gaps(connection, settings, repository, "
        "llm_factory=None, *, project_id, max_targets=10) -> dict",
    )


def _rebuild() -> Any:
    return need_fn(
        COVERAGE_MODULE,
        "rebuild_matrix",
        hint="design: rebuild_matrix(connection, repository, project_id) -> CoverageMatrix|None",
    )


def _gap_priority() -> dict[str, int]:
    return need_attr(
        COVERAGE_MODULE,
        "GAP_PRIORITY",
        hint='design: {"flow_rule": 0, "field_rule": 1, "edge": 2, "api_op": 3}',
    )


def _hook() -> Any:
    return need_fn(
        HOOKS_MODULE,
        "after_generation_batch",
        hint="design: after_generation_batch(connection, settings, repository, "
        "llm_factory=None, *, project_id, max_targets=10) -> dict",
    )


def _payload(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("payload_json")
    if isinstance(raw, dict):
        return raw
    return json.loads(raw or "{}")


def _refs(rows: list[dict[str, Any]]) -> list[Any]:
    return [_payload(row).get("requirement_ref") for row in rows]


def _cov(result: dict[str, Any], side: str) -> float:
    for key in (f"coverage_{side}", f"coverage_pct_{side}"):
        if key in result:
            return float(result[key])
    pytest.fail(f"response misses coverage {side}: {sorted(result)}")


def _golden_factory(settings: Any) -> FakeFactory:
    ids = target_ids()
    return FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini"},
        default_reply=json.dumps({"cases": []}),
        rules=[
            (ids["field_rule"], gap_reply(ids["field_rule"])),
            (ids["edge"], gap_reply(ids["edge"])),
            (ids["api_op"], gap_reply(ids["api_op"])),
        ],
    )


# ------------------------------------------------------------------ AC-1


def test_ac1_synthesizes_only_missing_rows_in_deterministic_priority_order(tmp_path):
    """Only MISSING rows are processed, ordered flow_rule > field_rule > edge > api_op."""
    conn = fresh_db(tmp_path, "ac1.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    _app, _client, settings = enabled_app(conn)
    repo = _app.state.repository
    factory = _golden_factory(settings)

    priority = _gap_priority()
    assert priority["flow_rule"] < priority["field_rule"] < priority["edge"] < priority["api_op"]
    assert set(priority) == {"flow_rule", "field_rule", "edge", "api_op"}

    result = _synthesize()(
        conn, settings, repo, factory, project_id=PROJECT_ID, max_targets=10
    )

    assert result.get("status") == "ok", result
    assert result.get("project_id") == PROJECT_ID

    # Exactly the three MISSING kinds were sent to the LLM — the flow_rule row
    # is PARTIAL (traced by the generated scenario), never re-synthesized.
    assert len(factory.calls) == 3, f"expected 3 gap calls, got {len(factory.calls)}"
    texts = factory.call_texts()
    found: dict[str, int] = {}
    for kind, item_id in (
        ("field_rule", FIELD_ID),
        ("edge", EDGE_ID),
        ("api_op", API_ID),
    ):
        hits = [index for index, text in enumerate(texts) if item_id in text]
        assert len(hits) == 1, f"{kind} target {item_id!r} must be prompted once: {hits}"
        found[kind] = hits[0]
    assert found["field_rule"] < found["edge"] < found["api_op"], found

    targets = result.get("targets") or []
    assert [target.get("kind") for target in targets] == ["field_rule", "edge", "api_op"]
    assert all(target.get("status") == "covered" for target in targets), targets
    assert all(target.get("case_ids") for target in targets), targets

    persisted = repo.list_project_test_cases(PROJECT_ID)
    assert len(persisted) == 3, persisted
    assert set(_refs(persisted)) == {FIELD_ID, EDGE_ID, API_ID}
    assert FLOW_ID not in _refs(persisted)
    for row in persisted:
        assert row.get("binding_status") == "UNBOUND", row
        assertions = _payload(row).get("assertions") or []
        assert len(assertions) >= 1, "every synthesized case carries an assertion"

    assert result.get("synthesized", {}).get("field_rule") == 1
    assert result.get("synthesized", {}).get("edge") == 1
    assert result.get("synthesized", {}).get("api_op") == 1
    assert int(result.get("llm_calls", len(factory.calls))) == 3


# ------------------------------------------------------------------ AC-2


def test_ac2_rebuild_after_synthesis_closes_gaps_and_raises_coverage(tmp_path):
    """Persisted cases raise coverage, rebuild marks targets COVERED, no target stays MISSING."""
    conn = fresh_db(tmp_path, "ac2.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository

    before_matrix = _rebuild()(conn, repo, PROJECT_ID)
    assert before_matrix is not None
    before_pct = float(before_matrix.coverage_pct)
    factory = _golden_factory(settings)

    result = _synthesize()(conn, settings, repo, factory, project_id=PROJECT_ID)

    assert result.get("status") == "ok", result
    assert _cov(result, "before") == pytest.approx(before_pct)
    after_pct = _cov(result, "after")
    assert after_pct > before_pct, (before_pct, after_pct)

    after_matrix = _rebuild()(conn, repo, PROJECT_ID)
    assert after_matrix is not None
    assert after_matrix.missing() == [], [row.row_key for row in after_matrix.missing()]
    assert _cov(result, "after") == pytest.approx(float(after_matrix.coverage_pct))

    by_id = {row.item_id: row for row in after_matrix.rows}
    assert by_id[FIELD_ID].status == "COVERED"
    assert by_id[EDGE_ID].status == "COVERED"
    assert by_id[API_ID].status == "COVERED"

    still = result.get("still_missing") or {}
    assert sum(int(count) for count in still.values()) == 0, still
    for target in result.get("targets") or []:
        assert target.get("status") == "covered", target
        assert not target.get("error"), target

    # Rebuild is deterministic: a second rebuild renders the same rows/pct.
    again = _rebuild()(conn, repo, PROJECT_ID)
    assert again is not None
    assert [(row.kind, row.item_id, row.status) for row in again.rows] == [
        (row.kind, row.item_id, row.status) for row in after_matrix.rows
    ]
    assert again.coverage_pct == after_matrix.coverage_pct


# ------------------------------------------------------------------ AC-3


def test_ac3_empty_boundaries_return_typed_status_with_zero_llm_and_zero_writes(tmp_path, monkeypatch):
    """No SiteModel / no addressable targets / no MISSING rows each short-circuit."""
    no_network(monkeypatch)
    conn = fresh_db(tmp_path, "ac3.sqlite")
    seed_project(conn, PROJECT_ID)
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository

    # (a) project without a SiteModel
    factory = FakeFactory(settings, {"test_architect": "gpt-4o-mini"})
    counts = snapshot_counts(conn)
    result = _synthesize()(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert result.get("status") == "no_site_model", result
    assert factory.calls == [] and factory.runtime_calls == []
    assert snapshot_counts(conn) == counts

    # (b) SiteModel with no addressable target rows
    seed_site_model(conn, site_model(PROJECT_ID, kind="no_targets"))
    factory = FakeFactory(settings, {"test_architect": "gpt-4o-mini"})
    counts = snapshot_counts(conn)
    result = _synthesize()(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert result.get("status") == "no_targets", result
    assert factory.calls == [] and factory.runtime_calls == []
    assert snapshot_counts(conn) == counts

    # (c) every addressable row already COVERED/PARTIAL -> no MISSING rows
    closed = site_model(PROJECT_ID, kind="closed")
    seed_site_model(conn, closed)
    insert_case(
        conn,
        case_id="TC-CLOSED",
        title="Closed gap coverage",
        project_id=PROJECT_ID,
        payload_extra={
            "requirement_ref": FIELD_ID,
            "assertions": [{"kind": "text", "target": "body", "expected": "ok"}],
        },
    )
    factory = FakeFactory(settings, {"test_architect": "gpt-4o-mini"})
    counts = snapshot_counts(conn)
    result = _synthesize()(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert result.get("status") == "no_gaps", result
    assert factory.calls == [] and factory.runtime_calls == []
    assert snapshot_counts(conn) == counts


# ------------------------------------------------------------------ AC-4


def test_ac4_disabled_flag_blocks_all_entry_points_without_side_effects(tmp_path, monkeypatch):
    """learning.enabled absent/false => typed disabled, 0 LLM, 0 writes, behaviour unchanged."""
    attempts = no_network(monkeypatch)
    conn = fresh_db(tmp_path, "ac4.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    app, client, settings = enabled_app(conn, enable=False)
    repo = app.state.repository

    from app.generator.coverage import build_coverage_matrix, render_coverage_json

    model = site_model(PROJECT_ID)
    rendered_before = render_coverage_json(build_coverage_matrix(model))
    matrix_before = _rebuild()(conn, repo, PROJECT_ID)

    # flag absent -> default false
    factory = FakeFactory(settings, {"test_architect": "gpt-4o-mini"})
    counts = snapshot_counts(conn)
    result = _synthesize()(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert result.get("status") == "disabled", result
    assert factory.calls == [] and factory.runtime_calls == []
    assert snapshot_counts(conn) == counts

    # explicit false through M-015 settings
    resp = SettingsPut(client).ok(ENABLED_KEY, False, scope="global")
    assert resp.status_code == 200, resp.text[:300]
    spec = setting_spec(ENABLED_KEY)
    assert spec.type == "bool" and spec.default is False and spec.secret is False

    hook = _hook()
    counts = snapshot_counts(conn)
    hook_result = hook(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert hook_result.get("status") == "disabled", hook_result
    assert factory.calls == [] and factory.runtime_calls == []

    route = client.post(
        "/learning/coverage-gap", json={"project_id": PROJECT_ID}
    )
    assert route.status_code == 200, route.text[:300]
    assert route.json().get("status") == "disabled", route.text[:300]
    assert snapshot_counts(conn) == counts
    assert attempts == [], f"disabled flag must never reach the network: {attempts}"

    # existing coverage behaviour is byte-identical after the disabled calls
    rendered_after = render_coverage_json(build_coverage_matrix(model))
    assert rendered_after == rendered_before
    matrix_after = _rebuild()(conn, repo, PROJECT_ID)
    assert matrix_after is not None and matrix_before is not None
    assert matrix_after.rows == matrix_before.rows

    # bare app (no settings catalog at all) still boots and fails closed
    bare_app, _bare_client = make_app(conn, keys="bare")
    bare_factory = FakeFactory(bare_app.state.settings, {"test_architect": "gpt-4o-mini"})
    bare_result = _synthesize()(
        conn, bare_app.state.settings, repo, bare_factory, project_id=PROJECT_ID
    )
    assert bare_result.get("status") == "disabled", bare_result
    assert bare_factory.calls == []


# ------------------------------------------------------------------ AC-5


def test_ac5_per_target_failure_is_isolated_typed_and_target_cap_is_enforced(tmp_path, monkeypatch):
    """A failing target keeps MISSING with a typed error; sibling targets proceed; max_targets bounds work."""
    no_network(monkeypatch)

    # --- (a) max_targets cap: one target per call, the rest remain missing
    conn = fresh_db(tmp_path, "ac5a.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository
    factory = _golden_factory(settings)
    result = _synthesize()(
        conn, settings, repo, factory, project_id=PROJECT_ID, max_targets=1
    )
    assert result.get("status") == "ok", result
    assert len(factory.calls) == 1, factory.calls
    assert len(result.get("targets") or []) == 1, result.get("targets")
    assert result["targets"][0]["kind"] == "field_rule"
    still = result.get("still_missing") or {}
    assert int(still.get("edge", 0)) == 1 and int(still.get("api_op", 0)) == 1, still
    matrix = _rebuild()(conn, repo, PROJECT_ID)
    assert matrix is not None
    missing_ids = {row.item_id for row in matrix.missing()}
    assert EDGE_ID in missing_ids and API_ID in missing_ids
    assert FIELD_ID not in missing_ids

    # --- (b) invalid draft for one target: typed error, 0 write, siblings covered
    conn = fresh_db(tmp_path, "ac5b.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository
    factory = FakeFactory(
        settings,
        {"test_architect": "gpt-4o-mini"},
        default_reply=json.dumps({"cases": []}),
        rules=[
            (FIELD_ID, json.dumps({"cases": []})),  # zero drafts -> invalid_gap_case
            (EDGE_ID, gap_reply(EDGE_ID)),
            (API_ID, gap_reply(API_ID)),
        ],
    )
    result = _synthesize()(
        conn, settings, repo, factory, project_id=PROJECT_ID, max_targets=10
    )
    assert result.get("status") == "ok", result
    by_kind = {target["kind"]: target for target in result.get("targets") or []}
    assert by_kind["field_rule"]["status"] == "error", by_kind
    assert by_kind["field_rule"].get("error"), by_kind["field_rule"]
    assert by_kind["edge"]["status"] == "covered"
    assert by_kind["api_op"]["status"] == "covered"

    persisted = repo.list_project_test_cases(PROJECT_ID)
    assert set(_refs(persisted)) == {EDGE_ID, API_ID}, _refs(persisted)
    matrix = _rebuild()(conn, repo, PROJECT_ID)
    assert matrix is not None
    missing_rows = {row.item_id: row for row in matrix.missing()}
    assert FIELD_ID in missing_rows
    assert missing_rows[FIELD_ID].reason == "no_case"
    assert (result.get("still_missing") or {}).get("field_rule") == 1

    # --- (c) LLM exception for one target: isolated, bounded retries, siblings covered
    conn = fresh_db(tmp_path, "ac5c.sqlite")
    seed_project(conn, PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository

    def responder(text: str) -> Any:
        if FIELD_ID in text:
            raise RuntimeError("provider exploded")
        for item in (EDGE_ID, API_ID):
            if item in text:
                return gap_reply(item)
        return json.dumps({"cases": []})

    factory = FakeFactory(
        settings, {"test_architect": "gpt-4o-mini"}, responder=responder
    )
    result = _synthesize()(
        conn, settings, repo, factory, project_id=PROJECT_ID, max_targets=10
    )
    assert result.get("status") == "ok", result
    by_kind = {target["kind"]: target for target in result.get("targets") or []}
    assert by_kind["field_rule"]["status"] == "error", by_kind
    assert by_kind["edge"]["status"] == "covered"
    assert by_kind["api_op"]["status"] == "covered"
    assert len(factory.calls) <= 3 + 1 + 1, f"retries must be bounded: {len(factory.calls)}"
    assert set(_refs(repo.list_project_test_cases(PROJECT_ID))) == {EDGE_ID, API_ID}

    # max_targets is validated (non-positive / non-int refused at the seam)
    with pytest.raises(Exception):
        _synthesize()(conn, settings, repo, factory, project_id=PROJECT_ID, max_targets=0)


# ------------------------------------------------------------------ AC-6


def test_ac6_route_token_gate_settings_validation_masking_and_usage_ledger(tmp_path, monkeypatch):
    """401 before DB, bool setting + 422/audit, masked wire/DB, one llm_usage row per call."""
    harness = harness_env(tmp_path, monkeypatch, "ac6")
    try:
        conn = harness.conn
        seed_project(conn, PROJECT_ID)

        # --- token gate: 401 + WWW-Authenticate Bearer before any DB read
        from app.memory.store import MemoryStore

        def _bomb(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("DB/read reached before the loopback token gate")

        orig_list = MemoryStore.list
        orig_cases = harness.app.state.repository.list_project_test_cases
        MemoryStore.list = _bomb
        harness.app.state.repository.list_project_test_cases = _bomb
        try:
            r_missing = harness.client.post(
                "/learning/coverage-gap", json={"project_id": PROJECT_ID}
            )
            r_wrong = harness.client.post(
                "/learning/coverage-gap",
                json={"project_id": PROJECT_ID},
                headers={"Authorization": "Bearer not-the-token"},
            )
            r_get = harness.client.get(f"/projects/{PROJECT_ID}/learning")
        finally:
            MemoryStore.list = orig_list
            harness.app.state.repository.list_project_test_cases = orig_cases
        for resp in (r_missing, r_wrong, r_get):
            assert resp.status_code == 401, resp.text[:300]
            assert "bearer" in resp.headers.get("www-authenticate", "").lower(), resp.headers

        # --- setting catalog: bool, default false, non-secret; 422 writes no row/audit
        spec = setting_spec(ENABLED_KEY)
        assert spec.type == "bool" and spec.default is False and spec.secret is False
        schema = harness.get("/settings/schema")
        assert schema.status_code == 200, schema.text[:300]
        assert ENABLED_KEY in schema.text
        from app.api import server

        assert tuple(server.DEFAULT_SETTING_KEYS) == ()

        before = row_counts(conn)
        bad = harness.set_setting(ENABLED_KEY, "yes")
        assert bad.status_code == 422, bad.text[:300]
        assert row_counts(conn) == before, "typed-invalid setting write must stay 0-row/0-audit"
        good = harness.put_setting_value(ENABLED_KEY, True)
        assert good.status_code == 200, good.text[:300]
        after = row_counts(conn)
        assert after == (before[0] + 1, before[1] + 1), (before, after)

        # --- secret sentinel in the SiteModel element name, masked on the LLM wire
        secret_name = f"Button {API_KEY_SENTINEL}"
        ids = target_ids(secret_name)
        seed_site_model(conn, site_model(PROJECT_ID, secret_name=secret_name))
        harness.seed_provider("pgap6", host=GAP_HOST, model="gpt-4o-mini")
        harness.seed_bindings(binding_map("pgap6", generator_model="gpt-4o-mini"))

        harness.net.queue(
            GAP_HOST,
            {
                "content": gap_reply(ids["field_rule"]),
                "usage": {"prompt_tokens": 110, "completion_tokens": 40},
            },
        )
        usage_before = len(harness.usage_rows())
        resp = harness.post(
            "/learning/coverage-gap",
            json={"project_id": PROJECT_ID, "max_targets": 1},
        )
        assert resp.status_code == 200, resp.text[:300]
        body = resp.json()
        assert body.get("status") == "ok", body
        assert body["targets"][0]["status"] == "covered", body["targets"]
        assert len(resp.json()["targets"][0].get("case_ids") or []) == 1

        captured = harness.net.calls_for(GAP_HOST)
        assert len(captured) == 1, f"expected exactly one gap call: {captured}"
        wire = json.dumps(harness.net.last_payload(GAP_HOST), ensure_ascii=False)
        assert API_KEY_SENTINEL not in wire, "raw secret sentinel leaked on the LLM wire"
        assert MASKED_API_KEY in wire, "expected the masked secret placeholder on the wire"
        assert harness.net.last_payload(GAP_HOST).get("model") == "gpt-4o-mini"
        assert API_KEY_SENTINEL not in resp.text, "raw sentinel echoed in the response"

        # one llm_usage row per LLM call (through LLMFactory/AgentRuntime)
        usage_rows = harness.usage_rows()
        assert len(usage_rows) == usage_before + len(captured), (
            f"expected {len(captured)} usage row(s), got {len(usage_rows) - usage_before}"
        )
        assert usage_rows[-1]["model"] == "gpt-4o-mini"
        assert usage_rows[-1]["status"] == "OK"
        assert str(usage_rows[-1]["step_key"]).startswith("learning:gap:")

        # persisted case is masked; seeded SiteModel tables are excluded from the scan
        seeded = harness.app.state.repository.list_project_test_cases(PROJECT_ID)
        assert len(seeded) == 1, seeded
        stored_text = json.dumps(
            {k: v for k, v in seeded[0].items() if k != "project_id"}, default=str
        )
        assert API_KEY_SENTINEL not in stored_text
        assert MASKED_API_KEY in stored_text

        db_text = all_text(conn, skip=SEEDED_INPUT_TABLES)
        assert API_KEY_SENTINEL not in db_text, "raw sentinel persisted in product rows"

        # GET /projects/{id}/learning is behind the same gate and masked too
        listing = harness.get(f"/projects/{PROJECT_ID}/learning")
        assert listing.status_code == 200, listing.text[:300]
        assert API_KEY_SENTINEL not in listing.text
    finally:
        harness.close()


# ------------------------------------------------------------------ AC-7


def test_ac7_hook_is_idempotent_project_scoped_and_preserves_existing_cases(tmp_path):
    """Hook twice => 0 new cases/LLM on the second call; project isolation; full storage untouched."""
    conn = fresh_db(tmp_path, "ac7.sqlite")
    from app.storage import migrations

    schema_version_before = migrations.current_version(conn)
    ddl_before = {table: column_names(conn, table) for table in sorted(table_names(conn))}
    seed_project(conn, PROJECT_ID)
    seed_project(conn, OTHER_PROJECT_ID)
    seed_site_model(conn, site_model(PROJECT_ID))
    seed_site_model(conn, site_model(OTHER_PROJECT_ID))
    app, _client, settings = enabled_app(conn)
    repo = app.state.repository

    # A pre-existing generator case in project A must not be mutated by the hook.
    existing = insert_case(
        conn,
        case_id="TC-KEEP",
        title="Existing generated case",
        project_id=PROJECT_ID,
        review_flag="VERIFIED",
        payload_extra={
            "requirement_ref": FLOW_ID,
            "assertions": [{"kind": "text", "target": "body", "expected": "ok"}],
        },
    )
    existing_before = case_row(conn, "TC-KEEP")

    from app.generator.coverage import build_coverage_matrix, render_coverage_json

    model = site_model(PROJECT_ID)
    rendered_before = render_coverage_json(build_coverage_matrix(model))
    b_model = site_model(OTHER_PROJECT_ID)
    b_missing_before = {
        row.item_id for row in (_rebuild()(conn, repo, OTHER_PROJECT_ID) or build_coverage_matrix(b_model)).missing()
    }

    factory = _golden_factory(settings)
    hook = _hook()
    first = hook(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert first.get("status") == "ok", first
    calls_after_first = len(factory.calls)
    assert calls_after_first == 3
    counts_after_first = snapshot_counts(conn)

    second = hook(conn, settings, repo, factory, project_id=PROJECT_ID)
    assert second.get("status") == "no_gaps", second
    assert len(factory.calls) == calls_after_first, "second hook call must issue 0 LLM calls"
    assert snapshot_counts(conn) == counts_after_first, "second hook call must add 0 rows"

    a_cases = repo.list_project_test_cases(PROJECT_ID)
    assert len(a_cases) == 4, a_cases  # existing + 3 synthesized
    assert repo.list_project_test_cases(OTHER_PROJECT_ID) == [], "no cross-project case writes"

    # project B's coverage is untouched: same MISSING rows before/after project A's runs.
    b_matrix = _rebuild()(conn, repo, OTHER_PROJECT_ID)
    assert b_matrix is not None
    assert {row.item_id for row in b_matrix.missing()} == b_missing_before

    # existing generator case row (including review_flag=VERIFIED) is byte-identical.
    existing_after = case_row(conn, "TC-KEEP")
    assert existing_after["payload_json"] == existing_before["payload_json"]
    assert existing_after["review_flag"] == existing_before["review_flag"] == "VERIFIED"
    assert existing["review_flag"] == "VERIFIED"

    # coverage module untouched: pure matrix render is byte-identical.
    assert render_coverage_json(build_coverage_matrix(model)) == rendered_before

    # no learning memory rows were written by F-114.
    assert table_row(conn, "project_memories", "project_id = ?", (PROJECT_ID,)) is None
    assert table_row(conn, "project_memories", "project_id = ?", (OTHER_PROJECT_ID,)) is None

    # schema/DDL untouched: F-114 adds no table, column or migration (design: 0 DDL,
    # SCHEMA_VERSION unchanged) and writes only existing test_cases/stories/scenarios columns.
    assert migrations.current_version(conn) == schema_version_before == migrations.SCHEMA_VERSION
    assert {table: column_names(conn, table) for table in sorted(table_names(conn))} == ddl_before
