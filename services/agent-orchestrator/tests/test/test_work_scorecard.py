"""M-030 / F-100 acceptance oracles — Work Quality Scorecard (AC-5..AC-8).

Wave 1, test-first: written from ``ba/00-lean-spec.md`` and the frozen F-100
brief before implementation. Expected red until ``app/campaigns/scorecard.py``,
``GET /campaigns/{id}/scorecard`` and the report scorecard block ship. All
fixtures are seeded straight into a temp v8 SQLite DB; 0 network, 0 LLM.
"""
from __future__ import annotations

import json

import pytest

from work_evaluation_oracle_support import (
    PROJECT_ID,
    column_names,
    fresh_db,
    insert_execution_run,
    insert_healing_patch,
    make_app,
    no_network,
    seed_campaign_fixture,
    seed_usage_row,
    snapshot_counts,
    table_names,
)

SUMMARY_COUNTS = ("pass", "fail", "blocked", "indeterminate", "unknown", "missing")


def _unwrap(body):
    """Accept either a bare scorecard JSON object or one nested under 'scorecard'."""
    if isinstance(body, dict) and isinstance(body.get("scorecard"), dict):
        nested = body["scorecard"]
        if "counts" in nested or "pass_rate" in nested:
            return nested
    return body


def _get_scorecard(client, campaign_id: str):
    resp = client.get(f"/campaigns/{campaign_id}/scorecard")
    assert resp.status_code == 200, (
        f"GET /campaigns/{campaign_id}/scorecard -> {resp.status_code}: {resp.text[:500]!r}"
    )
    return _unwrap(resp.json())


def _stable(payload: dict) -> dict:
    drop = {"computed_at", "generated_at", "created_at"}
    return {k: v for k, v in payload.items() if k not in drop}


# --------------------------------------------------------------------- AC-5


def test_f100_ac5_twenty_case_counts_pass_rate_and_verdict(tmp_path):
    """AC-5: 20-case fixture (10 PASS / 5 FAIL / 3 UNKNOWN / 2 BLOCKED) -> exact counts + 0.5."""
    from app.campaigns.service import CampaignService
    from app.repository.repository import Repository

    conn = fresh_db(tmp_path, "scorecard-ac5.db")
    fixture = seed_campaign_fixture(
        conn,
        evidence_root=tmp_path / "evidence",
        evidence_absent=(19, 20),
        failure_branches={11: "retry", 12: "retry", 13: "retry", 14: "escalation", 15: "escalation"},
    )
    campaign_id = fixture["campaign_id"]
    status = CampaignService(Repository(conn)).status(campaign_id)
    assert status["verdict"] == "FAIL", f"fixture aggregate must be FAIL: {status['verdict']}"

    _, client = make_app(conn)
    card = _get_scorecard(client, campaign_id)

    counts = card.get("counts")
    assert isinstance(counts, dict), f"scorecard must expose a counts object: {card!r}"
    for key in SUMMARY_COUNTS:
        assert key in counts, f"counts missing {key!r}: {counts!r}"
    assert counts["pass"] == 10, counts
    assert counts["fail"] == 5, counts
    assert counts["unknown"] == 3, counts
    assert counts["blocked"] == 2, counts
    assert counts["indeterminate"] == 0, counts
    assert counts["missing"] == 0, counts
    assert sum(counts[k] for k in SUMMARY_COUNTS) == 20, counts
    assert card["total"] == 20, card
    assert card["pass_rate"] == pytest.approx(0.5, abs=1e-9), card
    assert card["verdict"] == status["verdict"] == "FAIL", card
    # unknown/skip is reported separately, never folded into pass or fail
    assert counts["unknown"] + counts["blocked"] == 5, counts


# --------------------------------------------------------------------- AC-6


def test_f100_ac6_heal_retry_usage_latency_and_evidence_match_db(tmp_path, monkeypatch):
    """AC-6: heal bands, retry/escalation, tokens/cost/latency and evidence match the DB."""
    conn = fresh_db(tmp_path, "scorecard-ac6.db")
    fixture = seed_campaign_fixture(
        conn,
        evidence_root=tmp_path / "evidence",
        evidence_absent=(19, 20),
        failure_branches={11: "retry", 12: "retry", 13: "retry", 14: "escalation", 15: "escalation"},
    )
    campaign_id = fixture["campaign_id"]
    run_ids = fixture["run_ids"]
    case_ids = fixture["case_ids"]

    # heal: two patches on two PASS runs, confidences 0.9 (high) and 0.6 (medium)
    insert_healing_patch(
        conn, patch_id="HP-1", run_id=run_ids[0], case_id=case_ids[0], confidence=0.9
    )
    insert_healing_patch(
        conn, patch_id="HP-2", run_id=run_ids[1], case_id=case_ids[1], confidence=0.6
    )
    conn.execute(
        "UPDATE test_cases SET heal_confidence = 0.9, last_run_status = 'PASS' WHERE id = ?",
        (case_ids[0],),
    )
    conn.execute(
        "UPDATE test_cases SET heal_confidence = 0.6, last_run_status = 'PASS' WHERE id = ?",
        (case_ids[1],),
    )
    conn.commit()

    # usage: 4 calls on PASS runs, gpt-4o-mini (0.15 in / 0.60 out USD per 1M tokens)
    for index, latency in enumerate((100, 200, 300, 400)):
        seed_usage_row(
            conn,
            usage_id=f"U-{index + 1}",
            run_id=run_ids[index],
            model="gpt-4o-mini",
            tokens_in=1000,
            tokens_out=500,
            latency_ms=latency,
            created_at=f"2026-12-21T00:0{index + 1}:00Z",
        )

    attempts = no_network(monkeypatch)
    _, client = make_app(conn)
    card = _get_scorecard(client, campaign_id)
    assert attempts == [], f"scorecard computation attempted network: {attempts}"

    heal = card.get("heal")
    assert isinstance(heal, dict), f"scorecard must expose a heal block: {card!r}"
    assert heal["success"] == 2, heal
    assert heal["total"] == 2, heal
    assert heal["success_rate"] == pytest.approx(1.0, abs=1e-9), heal
    assert heal["confidence_bands"] == {"high": 1, "medium": 1, "low": 0}, heal

    retry = card.get("retry_escalation")
    assert isinstance(retry, dict), f"scorecard must expose a retry_escalation block: {card!r}"
    assert retry.get("retry") == 3, retry
    assert retry.get("escalation") == 2, retry

    tokens = card.get("tokens")
    assert tokens == {"in": 4000, "out": 2000, "calls": 4}, tokens
    assert card.get("cost_usd") == pytest.approx(0.0018, abs=1e-12), card.get("cost_usd")
    latency = card.get("latency_ms")
    assert isinstance(latency, dict), f"scorecard must expose a latency_ms block: {card!r}"
    # nearest-rank percentiles over [100, 200, 300, 400]
    assert latency.get("p50") == 200, latency
    assert latency.get("p95") == 400, latency

    evidence = card.get("evidence_completeness")
    assert isinstance(evidence, dict), f"scorecard must expose evidence_completeness: {card!r}"
    assert evidence["complete"] == 18, evidence
    assert evidence["total"] == 20, evidence
    assert evidence["rate"] == pytest.approx(0.9, abs=1e-9), evidence


def test_f100_ac6_no_usage_rows_yield_null_tokens_cost_latency(tmp_path):
    """AC-6: a campaign with zero llm_usage rows reports tokens/cost_usd/latency_ms null."""
    conn = fresh_db(tmp_path, "scorecard-nousage.db")
    fixture = seed_campaign_fixture(
        conn,
        verdicts=("PASS", "PASS", "PASS"),
        evidence_root=tmp_path / "evidence",
    )
    assertion = conn.execute("SELECT COUNT(*) FROM llm_usage").fetchone()[0]
    assert int(assertion) == 0

    _, client = make_app(conn)
    card = _get_scorecard(client, fixture["campaign_id"])
    assert card.get("tokens") is None, f"tokens must be null without usage: {card.get('tokens')!r}"
    assert card.get("cost_usd") is None, f"cost_usd must be null without usage: {card.get('cost_usd')!r}"
    assert card.get("latency_ms") is None, (
        f"latency_ms must be null without usage: {card.get('latency_ms')!r}"
    )
    assert card["counts"]["pass"] == 3 and card["total"] == 3, card
    assert card["pass_rate"] == pytest.approx(1.0, abs=1e-9), card


# --------------------------------------------------------------------- AC-7


def test_f100_ac7_route_gate_404_upsert_reproducible_and_offline(tmp_path, monkeypatch):
    """AC-7/BR-5: 401 before read, 404 unknown, one upserted row, reproducible, offline."""
    conn = fresh_db(tmp_path, "scorecard-ac7.db")
    fixture = seed_campaign_fixture(conn, evidence_root=tmp_path / "evidence")
    campaign_id = fixture["campaign_id"]
    attempts = no_network(monkeypatch)
    app, client = make_app(conn)

    from fastapi.testclient import TestClient

    anonymous = TestClient(app)
    before = snapshot_counts(conn)
    denied = anonymous.get(f"/campaigns/{campaign_id}/scorecard")
    assert denied.status_code == 401, (
        f"GET scorecard must be behind the token gate: {denied.status_code} {denied.text[:300]!r}"
    )
    assert snapshot_counts(conn) == before, "a 401 must not read/write the scorecard row"

    tables_before = sorted(table_names(conn))
    missing = client.get("/campaigns/NO-SUCH-CAMPAIGN/scorecard")
    assert missing.status_code == 404, (
        f"unknown campaign must be 404: {missing.status_code} {missing.text[:300]!r}"
    )
    assert conn.execute("SELECT COUNT(*) FROM campaign_scorecards").fetchone()[0] == 0

    first = _get_scorecard(client, campaign_id)
    rows = conn.execute("SELECT * FROM campaign_scorecards").fetchall()
    assert len(rows) == 1, f"the route upserts exactly one row per campaign: {len(rows)}"
    stored = json.loads(conn.execute("SELECT summary_json FROM campaign_scorecards").fetchone()[0])
    assert _stable(_unwrap(stored)) == _stable(first), (
        "persisted summary_json must match the response (modulo computed_at)"
    )

    second = _get_scorecard(client, campaign_id)
    assert _stable(second) == _stable(first), (
        "recomputing on unchanged data must be byte-identical except computed_at"
    )
    assert conn.execute("SELECT COUNT(*) FROM campaign_scorecards").fetchone()[0] == 1, (
        "a second GET must upsert, not insert a second row"
    )

    # data change -> recompute updates the same row
    insert_execution_run(
        conn,
        run_id="RUN-EXTRA-16",
        project_id=PROJECT_ID,
        case_id=fixture["case_ids"][15],
        campaign_id=campaign_id,
        verdict="PASS",
        created_at="2026-12-21T01:00:00Z",
        evidence_dir=str(tmp_path / "evidence"),
    )
    conn.commit()
    third = _get_scorecard(client, campaign_id)
    assert third["counts"]["unknown"] == 2 and third["counts"]["pass"] == 11, third["counts"]
    assert conn.execute("SELECT COUNT(*) FROM campaign_scorecards").fetchone()[0] == 1, (
        "recompute after a data change must still leave exactly one row"
    )

    assert attempts == [], f"scorecard computation attempted network: {attempts}"
    assert sorted(table_names(conn)) == tables_before, "F-100 must not add tables"
    assert column_names(conn, "campaign_scorecards") == [
        "campaign_id",
        "summary_json",
        "computed_at",
    ]
    usage_rows = conn.execute("SELECT COUNT(*) FROM llm_usage").fetchone()[0]
    assert int(usage_rows) == 0, "scorecard computation must not call an LLM"
    from app.api.server import SHIPPED_SETTING_KEYS

    key_names = [getattr(spec, "key", "") for spec in SHIPPED_SETTING_KEYS]
    assert not any("scorecard" in name for name in key_names), (
        "F-100 must not add any setting key"
    )


# --------------------------------------------------------------------- AC-8


def test_f100_ac8_campaign_report_adds_scorecard_block_only(tmp_path):
    """AC-8/BR-5: report renders the scorecard without changing existing summary fields."""
    from app.evidence import campaign_report

    evidence_root = tmp_path / "report-evidence"
    project_id = "PRJ-M030-REPORT"
    campaign_id = "CMP-M030-REPORT"
    baseline_summary = {
        "started_at": "2026-12-21T00:00:00Z",
        "finished_at": "2026-12-21T00:05:00Z",
        "duration_ms": 300_000,
        "cases": [
            {
                "case_id": "TC-01",
                "status": "PASS",
                "run_id": "RUN-1",
                "duration_ms": 1200,
                "evidence_dir": str(tmp_path / "evidence" / "RUN-1"),
            },
            {
                "case_id": "TC-02",
                "status": "FAIL",
                "run_id": "RUN-2",
                "duration_ms": 800,
                "evidence_dir": None,
            },
        ],
    }
    campaign_report.write(
        evidence_root,
        project_id=project_id,
        campaign_id=campaign_id,
        summary=baseline_summary,
    )
    summary_path = evidence_root / project_id / campaign_id / "campaign-summary.json"
    before = json.loads(summary_path.read_text(encoding="utf-8"))
    expected_existing = {
        "project_id",
        "campaign_id",
        "started_at",
        "finished_at",
        "duration_ms",
        "counts",
        "cases",
        "failures",
    }
    assert expected_existing <= set(before), f"existing summary fields missing: {sorted(before)}"

    scorecard_block = {
        "campaign_id": campaign_id,
        "verdict": "FAIL",
        "counts": {
            "pass": 10,
            "fail": 5,
            "blocked": 2,
            "indeterminate": 0,
            "unknown": 3,
            "missing": 0,
        },
        "total": 20,
        "pass_rate": 0.5,
        "unknown_or_skip": {"unknown": 3, "skip": 0},
        "heal": {"success": 2, "total": 2, "success_rate": 1.0,
                 "confidence_bands": {"high": 1, "medium": 1, "low": 0}},
        "retry_escalation": {"retry": 3, "escalation": 2},
        "tokens": {"in": 4000, "out": 2000, "calls": 4},
        "cost_usd": 0.0018,
        "latency_ms": {"p50": 200, "p95": 400},
        "evidence_completeness": {"complete": 18, "total": 20, "rate": 0.9},
    }
    summary_with_scorecard = dict(baseline_summary)
    summary_with_scorecard["scorecard"] = scorecard_block
    html_path = campaign_report.write(
        evidence_root,
        project_id=project_id,
        campaign_id=campaign_id,
        summary=summary_with_scorecard,
    )
    after = json.loads(summary_path.read_text(encoding="utf-8"))

    assert set(after) - set(before) == {"scorecard"}, (
        f"only a scorecard block may be added to campaign-summary.json: {sorted(set(after) - set(before))}"
    )
    for key in expected_existing:
        assert after[key] == before[key], f"existing field {key!r} changed: {before[key]!r} -> {after[key]!r}"
    assert after["scorecard"] == scorecard_block, "the scorecard block must be preserved verbatim"
    assert after["scorecard"]["pass_rate"] == 0.5, after["scorecard"]

    html = html_path.read_text(encoding="utf-8")
    lowered = html.lower()
    assert "scorecard" in lowered, "campaign-report.html must render the scorecard block"
    assert "0.5" in html, "campaign-report.html must show the pass_rate value"
    assert "10" in html and "18" in html, "campaign-report.html must show the scorecard metrics"
