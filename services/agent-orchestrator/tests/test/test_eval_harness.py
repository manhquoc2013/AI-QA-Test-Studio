"""M-030 / F-099 acceptance oracles — Agent Output Evaluation Harness (AC-1..AC-4).

Wave 1, test-first: written from ``ba/00-lean-spec.md`` and the frozen F-099
brief before implementation. Expected red until ``app.evaluation``, the
``eval run`` CLI verb and the ``/eval/*`` routes ship. Everything is offline:
temp SQLite DB, in-process CLI, network forbidden by ``no_network``.
"""
from __future__ import annotations

import json

import pytest

from work_evaluation_oracle_support import (
    baseline_suite_info,
    broken_fixture_dir,
    column_names,
    copy_fixtures_mutating_one_expected,
    error_code,
    find_dict_with_keys,
    fresh_db,
    make_app,
    need_attr,
    need_module,
    no_network,
    parse_cli_json,
    run_cli,
    snapshot_counts,
    table_names,
    table_row,
)

EVAL_COLUMNS = [
    "id",
    "suite",
    "variant",
    "prompt_version",
    "model_key",
    "policy_version",
    "score",
    "passed",
    "total",
    "details_json",
    "created_at",
]

SCORE_KEYS = ("passed", "total", "score")


def _scorecard_rows(conn, suite: str | None = None) -> list[dict]:
    sql = "SELECT * FROM eval_scorecards"
    params: tuple = ()
    if suite is not None:
        sql += " WHERE suite = ?"
        params = (suite,)
    sql += " ORDER BY created_at, id"
    cursor = conn.execute(sql, params)
    keys = [desc[0] for desc in cursor.description]
    return [dict(zip(keys, tuple(row))) for row in cursor.fetchall()]


def _stable_row(row: dict) -> dict:
    """A scorecard row without the per-run identity/timestamp columns."""
    return {k: v for k, v in row.items() if k not in ("id", "created_at")}


def _cli_scores(result) -> dict:
    payload = parse_cli_json(result.out)
    assert payload is not None, (
        f"--json produced no JSON document (exit {result.code}): "
        f"stdout={result.out[:600]!r} stderr={result.err[:600]!r}"
    )
    scores = find_dict_with_keys(payload, SCORE_KEYS)
    assert scores is not None, f"CLI JSON has no passed/total/score object: {payload!r}"
    return scores


# --------------------------------------------------------------------- AC-1


def test_f099_ac1_baseline_suite_scores_ten_of_ten_exit_zero_and_one_row(
    tmp_path, capsys, monkeypatch
):
    """AC-1: frozen 10-case suite across 3 agents -> 10/10, score 1.0, exit 0, one row."""
    conn = fresh_db(tmp_path, "eval-baseline.db")
    info = baseline_suite_info()
    suite = info["suite"]
    agents = info["agents"]
    for token in ("testarchitect", "browsercoder", "analyzer"):
        assert token in agents, f"fixture suite must cover {token}: {agents[:200]}"

    result = run_cli(
        ["eval", "run", "--suite", suite, "--variant", "baseline", "--json"],
        capsys,
        monkeypatch,
        db_path=tmp_path / "eval-baseline.db",
    )
    assert result.code == 0, (
        f"baseline suite must exit 0 (threshold gate): rc={result.code} "
        f"out={result.out[:600]!r} err={result.err[:600]!r}"
    )
    scores = _cli_scores(result)
    assert scores["passed"] == 10, scores
    assert scores["total"] == 10, scores
    assert scores["score"] == 1.0, scores

    rows = _scorecard_rows(conn)
    assert len(rows) == 1, f"one CLI run must write exactly one row: {len(rows)}"
    row = rows[0]
    assert row["suite"] == suite and row["variant"] == "baseline", row
    assert row["passed"] == 10 and row["total"] == 10 and row["score"] == 1.0, row
    assert row["created_at"], "created_at must be recorded"
    details = json.loads(row["details_json"])
    assert details, "details_json must carry the per-case detail"
    cases = details.get("cases") if isinstance(details, dict) else None
    if cases is not None:
        assert len(cases) == 10, f"details must list 10 cases: {len(cases)}"
    serialized = json.dumps(details).lower().replace("_", "").replace("-", "")
    for token in ("testarchitect", "browsercoder", "analyzer"):
        assert token in serialized, f"details_json must name the agent {token!r}"


def test_f099_ac1_negative_control_scores_nine_of_ten_with_row_and_exit_one(
    tmp_path, capsys, monkeypatch
):
    """AC-1/BR-3: one mutated `expected` -> 9/10, score 0.9, row still written, exit 1."""
    conn = fresh_db(tmp_path, "eval-neg.db")
    info = baseline_suite_info()
    suite = info["suite"]
    mutated_dir = copy_fixtures_mutating_one_expected(tmp_path, info)

    result = run_cli(
        ["eval", "run", "--suite", suite, "--variant", "negative-control", "--json"],
        capsys,
        monkeypatch,
        db_path=tmp_path / "eval-neg.db",
        fixtures_dir=mutated_dir,
    )
    assert result.code == 1, (
        f"a 9/10 score is below the default 100% gate and must exit 1: rc={result.code} "
        f"out={result.out[:600]!r} err={result.err[:600]!r}"
    )
    scores = _cli_scores(result)
    assert scores["passed"] == 9, scores
    assert scores["total"] == 10, scores
    assert scores["score"] == 0.9, scores

    rows = _scorecard_rows(conn)
    assert len(rows) == 1, "the failing run must still persist one scorecard row"
    row = rows[0]
    assert row["variant"] == "negative-control", row
    assert row["passed"] == 9 and row["total"] == 10 and row["score"] == 0.9, row


# --------------------------------------------------------------------- AC-2


def test_f099_ac2_replay_byte_identical_and_compare_scorecards_deltas(
    tmp_path, capsys, monkeypatch
):
    """AC-2: replay is byte-identical except created_at; cross-variant deltas are deterministic."""
    conn = fresh_db(tmp_path, "eval-replay.db")
    info = baseline_suite_info()
    suite = info["suite"]
    db_path = tmp_path / "eval-replay.db"

    first = run_cli(
        ["eval", "run", "--suite", suite, "--variant", "replay", "--json"],
        capsys,
        monkeypatch,
        db_path=db_path,
    )
    assert first.code == 0, f"first baseline run: rc={first.code} err={first.err[:400]!r}"
    second = run_cli(
        ["eval", "run", "--suite", suite, "--variant", "replay", "--json"],
        capsys,
        monkeypatch,
        db_path=db_path,
    )
    assert second.code == 0, f"second baseline run: rc={second.code} err={second.err[:400]!r}"

    rows = _scorecard_rows(conn, suite)
    assert len(rows) == 2, f"each run writes one row (AC-1): {len(rows)}"
    left, right = rows[0], rows[1]
    assert left["id"] != right["id"], "two runs are two distinct rows"
    raw_fixture_data = info.get("data")
    fixture_meta = raw_fixture_data if isinstance(raw_fixture_data, dict) else {}
    expected_prompt = fixture_meta.get("prompt_version")
    expected_model = fixture_meta.get("model_key")
    assert isinstance(expected_prompt, str) and expected_prompt, (
        f"the fixture suite must declare prompt_version: {expected_prompt!r}"
    )
    assert isinstance(expected_model, str) and expected_model, (
        f"the fixture suite must declare model_key: {expected_model!r}"
    )
    for row in (left, right):
        assert row["suite"] == suite, row
        assert row["variant"] == "replay", row
        assert row["prompt_version"] == expected_prompt, (
            f"AC-2: the stored row must record the suite prompt_version "
            f"{expected_prompt!r}, got {row['prompt_version']!r}"
        )
        assert row["model_key"] == expected_model, (
            f"AC-2: the stored row must record the suite model_key "
            f"{expected_model!r}, got {row['model_key']!r}"
        )
        assert row["policy_version"] == "m017.2", (
            f"AC-2: the stored row must record policy_version 'm017.2', "
            f"got {row['policy_version']!r}"
        )
        assert row["created_at"], "created_at must be recorded"
    assert _stable_row(left) == _stable_row(right), (
        "replaying the same suite + fixture must be byte-identical except id/created_at"
    )
    assert json.loads(left["details_json"]) == json.loads(right["details_json"])

    # A different variant over a mutated fixture: 9/10 vs 10/10.
    mutated_dir = copy_fixtures_mutating_one_expected(tmp_path, info)
    variant = run_cli(
        ["eval", "run", "--suite", suite, "--variant", "variant-b", "--json"],
        capsys,
        monkeypatch,
        db_path=db_path,
        fixtures_dir=mutated_dir,
    )
    assert variant.code == 1, f"variant-b is 9/10 and must exit 1: rc={variant.code}"
    rows = _scorecard_rows(conn, suite)
    assert len(rows) == 3, rows
    variant_row = next(row for row in rows if row["variant"] == "variant-b")

    evaluation = need_module("app.evaluation")
    compare = need_attr(
        evaluation,
        "compare_scorecards",
        hint="expected app.evaluation.compare_scorecards(left, right) -> delta dict",
    )
    base = {"score": left["score"], "passed": left["passed"], "total": left["total"]}
    other = {
        "score": variant_row["score"],
        "passed": variant_row["passed"],
        "total": variant_row["total"],
    }
    delta = compare(base, other)
    assert isinstance(delta, dict), f"compare_scorecards must return a dict: {delta!r}"
    for key in ("score", "passed", "total"):
        assert key in delta, f"delta missing {key!r}: {delta!r}"
    assert delta["passed"] == -1, delta
    assert delta["total"] == 0, delta
    assert delta["score"] == pytest.approx(-0.1, abs=1e-9), delta
    assert compare(base, other) == delta, "comparison must be deterministic"


# --------------------------------------------------------------------- AC-3


def test_f099_ac3_broken_fixture_is_typed_error_without_partial_row(
    tmp_path, capsys, monkeypatch
):
    """AC-3/BR-3: malformed or incomplete fixtures fail typed (no crash) and write no row."""
    conn = fresh_db(tmp_path, "eval-broken.db")
    broken_dir, names = broken_fixture_dir(tmp_path)
    db_path = tmp_path / "eval-broken.db"

    for kind, suite_name in names.items():
        result = run_cli(
            ["eval", "run", "--suite", suite_name, "--variant", "broken", "--json"],
            capsys,
            monkeypatch,
            db_path=db_path,
            fixtures_dir=broken_dir,
        )
        combined = f"{result.out}\n{result.err}"
        lowered = combined.lower()
        assert result.code != 0, f"{kind} fixture must not exit 0: out={result.out[:400]!r}"
        assert "Traceback (most recent call last)" not in combined, (
            f"{kind} fixture crashed with a traceback: {combined[:800]!r}"
        )
        # An unimplemented `eval` verb (argparse usage error) must not pass this oracle.
        assert (
            "usage:" not in lowered
            and "invalid choice" not in lowered
            and "unknown command" not in lowered
            and "unrecognized" not in lowered
        ), f"{kind} fixture hit a CLI usage error instead of a typed fixture error: {combined[:600]!r}"
        typed = any(token in lowered for token in ("code", "error", "invalid", "fixture", "suite"))
        assert typed, f"{kind} fixture must report a typed error, got: {combined[:600]!r}"
        assert any(
            token in lowered for token in (suite_name.lower(), "fixture", "suite", "case")
        ), f"{kind} fixture error must name what is broken: {combined[:600]!r}"

    rows = _scorecard_rows(conn)
    assert rows == [], f"a broken fixture must never leave a partial scorecard row: {rows}"


def test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx(tmp_path, monkeypatch):
    """AC-3/BR-1/BR-3: /eval routes are behind the token gate; bad input is typed 4xx."""
    conn = fresh_db(tmp_path, "eval-api.db")
    # Keep pre-existing startup extension arming out of the 401 gate proof.
    empty_extensions = tmp_path / "no-extensions"
    empty_extensions.mkdir()
    monkeypatch.setenv("QA_EXTENSIONS_ROOT", str(empty_extensions))
    app, client = make_app(conn)
    fresh_before = snapshot_counts(conn)
    info = baseline_suite_info()
    suite = info["suite"]

    from fastapi.testclient import TestClient

    anonymous = TestClient(app)
    unauth_run = anonymous.post("/eval/run", json={"suite": suite, "variant": "anon"})
    assert unauth_run.status_code == 401, (
        f"POST /eval/run must require the loopback token: {unauth_run.status_code} {unauth_run.text[:300]!r}"
    )
    assert unauth_run.headers.get("www-authenticate", "").lower().startswith("bearer"), (
        f"a 401 must challenge with WWW-Authenticate: Bearer: {dict(unauth_run.headers)!r}"
    )
    unauth_list = anonymous.get("/eval/scorecards", params={"suite": suite})
    assert unauth_list.status_code == 401, (
        f"GET /eval/scorecards must require the loopback token: {unauth_list.status_code}"
    )
    assert unauth_list.headers.get("www-authenticate", "").lower().startswith("bearer"), (
        f"a 401 must challenge with WWW-Authenticate: Bearer: {dict(unauth_list.headers)!r}"
    )
    assert snapshot_counts(conn) == fresh_before, "a 401 must not write a row"

    ran = client.post("/eval/run", json={"suite": suite, "variant": "api-baseline"})
    assert ran.status_code == 200, f"POST /eval/run -> {ran.status_code}: {ran.text[:400]!r}"
    body = ran.json()
    scores = find_dict_with_keys(body, SCORE_KEYS)
    assert scores is not None, f"POST /eval/run body has no scorecard fields: {body!r}"
    assert scores["passed"] == 10 and scores["total"] == 10 and scores["score"] == 1.0, scores
    stored = table_row(conn, "eval_scorecards", "variant = ?", ("api-baseline",))
    assert stored is not None, "POST /eval/run must persist the scorecard row"
    assert stored["suite"] == suite and stored["passed"] == 10, stored

    listed = client.get("/eval/scorecards", params={"suite": suite})
    assert listed.status_code == 200, f"GET /eval/scorecards -> {listed.status_code}"
    list_body = listed.json()
    items = list_body if isinstance(list_body, list) else None
    if items is None and isinstance(list_body, dict):
        for key in ("items", "scorecards", "rows"):
            if isinstance(list_body.get(key), list):
                items = list_body[key]
                break
    assert items is not None, f"GET /eval/scorecards must return a row list: {list_body!r}"
    assert any(
        isinstance(item, dict)
        and item.get("variant") == "api-baseline"
        and item.get("passed") == 10
        and item.get("suite") == suite
        for item in items
    ), f"listed scorecards must include the api-baseline row: {items!r}"

    before_bad = snapshot_counts(conn)
    unknown = client.post(
        "/eval/run", json={"suite": "no-such-suite-m030", "variant": "api-baseline"}
    )
    assert unknown.status_code in (400, 404, 422), (
        f"unknown suite must be a typed 4xx: {unknown.status_code} {unknown.text[:300]!r}"
    )
    assert error_code(unknown), f"unknown suite must carry a typed code: {unknown.text[:300]!r}"
    malformed = client.post("/eval/run", json={"variant": "api-baseline"})
    assert malformed.status_code == 422, (
        f"a body without suite must be refused 422: {malformed.status_code}"
    )
    assert snapshot_counts(conn) == before_bad, "refused requests must not write a row"


# --------------------------------------------------------------------- AC-4


def test_f099_ac4_zero_network_zero_llm_and_schema_v8_untouched(
    tmp_path, capsys, monkeypatch
):
    """AC-4: the harness is offline (0 network, 0 LLM call) and only consumes schema v8."""
    conn = fresh_db(tmp_path, "eval-offline.db")
    attempts = no_network(monkeypatch)
    tables_before = sorted(table_names(conn))
    columns_before = column_names(conn, "eval_scorecards")
    info = baseline_suite_info()
    suite = info["suite"]

    result = run_cli(
        ["eval", "run", "--suite", suite, "--variant", "offline", "--json"],
        capsys,
        monkeypatch,
        db_path=tmp_path / "eval-offline.db",
    )
    assert result.code == 0, f"offline baseline run: rc={result.code} err={result.err[:400]!r}"
    assert attempts == [], f"harness attempted network calls: {attempts}"

    assert column_names(conn, "eval_scorecards") == columns_before == EVAL_COLUMNS, (
        "eval_scorecards must keep the exact 11 v8 columns"
    )
    assert column_names(conn, "campaign_scorecards") == [
        "campaign_id",
        "summary_json",
        "computed_at",
    ], "campaign_scorecards must keep the exact 3 v8 columns"
    tables_after = sorted(table_names(conn))
    assert tables_after == tables_before, (
        f"eval harness must not create tables; added: {set(tables_after) - set(tables_before)}"
    )
    usage_rows = conn.execute("SELECT COUNT(*) FROM llm_usage").fetchone()[0]
    assert int(usage_rows) == 0, "scoring fixture output must never call an LLM / write usage"
    sessions = conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()[0]
    assert int(sessions) == 0, "the harness must not write settings rows"
    rows = _scorecard_rows(conn)
    assert len(rows) == 1 and rows[0]["score"] == 1.0, rows
