"""Deterministic work-quality scorecard for one campaign (M-030 / F-100).

Pure SQL aggregates and integer/Decimal arithmetic — no LLM, no network, no new
table. ``compute_scorecard`` is read-only; ``store_scorecard`` upserts exactly
one ``campaign_scorecards`` row per campaign with canonical JSON.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.campaigns.service import CampaignService
from app.models import pricing_catalog
from app.repository.repository import Repository

#: Count keys the scorecard exposes (``stale`` is excluded by design).
SUMMARY_COUNT_KEYS: tuple[str, ...] = (
    "pass",
    "fail",
    "blocked",
    "indeterminate",
    "unknown",
    "missing",
)

#: Confidence band edges for healing patches (high >= 0.8, medium >= 0.5).
HEAL_HIGH = 0.8
HEAL_MEDIUM = 0.5


class CampaignNotFound(KeyError):
    """No campaign row exists for the requested id."""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _canonical(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _nearest_rank(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(percentile * len(ordered)) - 1))
    return ordered[index]


def _confidence_band(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "low"
    number = float(value)
    if not math.isfinite(number):
        return "low"
    if number >= HEAL_HIGH:
        return "high"
    if number >= HEAL_MEDIUM:
        return "medium"
    return "low"


def _latest_runs(connection: Any, campaign_id: str) -> dict[str, dict[str, Any]]:
    cursor = connection.execute(
        "SELECT id, case_id, verdict, evidence_dir, failure_branch, created_at"
        " FROM execution_runs WHERE campaign_id = ? ORDER BY created_at ASC, id ASC",
        (campaign_id,),
    )
    columns = [description[0] for description in cursor.description]
    latest: dict[str, dict[str, Any]] = {}
    for row in cursor.fetchall():
        record = dict(zip(columns, tuple(row)))
        latest[record["case_id"]] = record
    return latest


def _heal_block(connection: Any, campaign_id: str, latest: dict[str, dict[str, Any]]) -> dict[str, Any]:
    cursor = connection.execute(
        "SELECT hp.confidence, hp.approval_status, hp.case_id"
        " FROM healing_patches hp JOIN execution_runs er ON er.id = hp.run_id"
        " WHERE er.campaign_id = ?",
        (campaign_id,),
    )
    patches = cursor.fetchall()
    total = len(patches)
    success = 0
    bands = {"high": 0, "medium": 0, "low": 0}
    for confidence, approval_status, case_id in patches:
        bands[_confidence_band(confidence)] += 1
        run = latest.get(case_id) or {}
        if approval_status == "APPLIED" or run.get("verdict") == "PASS":
            success += 1
    return {
        "success": success,
        "total": total,
        "success_rate": (success / total) if total else None,
        "confidence_bands": bands,
    }


def _retry_escalation_block(latest: dict[str, dict[str, Any]]) -> dict[str, int]:
    retry = 0
    escalation = 0
    for run in latest.values():
        branch = run.get("failure_branch")
        if branch == "retry":
            retry += 1
        elif branch == "escalation":
            escalation += 1
    return {"retry": retry, "escalation": escalation}


def _usage_blocks(
    connection: Any, run_ids: list[str]
) -> tuple[dict[str, int] | None, float | None, dict[str, float | None] | None]:
    if not run_ids:
        return None, None, None
    placeholders = ",".join("?" for _ in run_ids)
    cursor = connection.execute(
        f"SELECT model, tokens_in, tokens_out, latency_ms FROM llm_usage"
        f" WHERE run_id IN ({placeholders})",
        tuple(run_ids),
    )
    rows = cursor.fetchall()
    if not rows:
        return None, None, None
    tokens_in = 0
    tokens_out = 0
    latencies: list[float] = []
    total_cost: Decimal | None = Decimal("0")
    for model, in_tokens, out_tokens, latency in rows:
        in_value = int(in_tokens or 0)
        out_value = int(out_tokens or 0)
        tokens_in += in_value
        tokens_out += out_value
        if latency is not None:
            latencies.append(float(latency))
        entry = pricing_catalog.lookup(model)
        cost = pricing_catalog.cost_for(in_value, out_value, entry)
        if cost is None:
            total_cost = None
        elif total_cost is not None:
            total_cost += cost
    tokens = {"in": tokens_in, "out": tokens_out, "calls": len(rows)}
    cost_usd = float(total_cost) if total_cost is not None else None
    latency_block = {
        "p50": _nearest_rank(latencies, 0.50),
        "p95": _nearest_rank(latencies, 0.95),
    }
    return tokens, cost_usd, latency_block


def _evidence_block(latest: dict[str, dict[str, Any]], total: int) -> dict[str, Any]:
    complete = 0
    for run in latest.values():
        evidence = run.get("evidence_dir")
        if isinstance(evidence, str) and evidence.strip():
            try:
                if Path(evidence).is_dir():
                    complete += 1
            except OSError:
                continue
    return {
        "complete": complete,
        "total": total,
        "rate": (complete / total) if total else None,
    }


def compute_scorecard(connection: Any, campaign_id: str) -> dict[str, Any]:
    """Compute the 11-key deterministic scorecard from current DB state (read-only)."""
    row = connection.execute(
        "SELECT id FROM campaigns WHERE id = ?", (campaign_id,)
    ).fetchone()
    if row is None:
        raise CampaignNotFound(campaign_id)
    service = CampaignService(Repository(connection))
    status = service.status(campaign_id)
    raw_counts = status["counts"]
    counts = {key: int(raw_counts.get(key, 0) or 0) for key in SUMMARY_COUNT_KEYS}
    total = sum(counts.values())
    pass_rate = (counts["pass"] / total) if total else None
    latest = _latest_runs(connection, campaign_id)
    run_ids = [
        run_id
        for (run_id,) in connection.execute(
            "SELECT id FROM execution_runs WHERE campaign_id = ?", (campaign_id,)
        ).fetchall()
    ]
    tokens, cost_usd, latency_ms = _usage_blocks(connection, run_ids)
    return {
        "verdict": status["verdict"],
        "counts": counts,
        "total": total,
        "pass_rate": pass_rate,
        "unknown_or_skip": {"unknown": counts["unknown"], "skip": counts["missing"]},
        "heal": _heal_block(connection, campaign_id, latest),
        "retry_escalation": _retry_escalation_block(latest),
        "tokens": tokens,
        "cost_usd": cost_usd,
        "latency_ms": latency_ms,
        "evidence_completeness": _evidence_block(latest, total),
    }


def store_scorecard(
    repo: Any,
    campaign_id: str,
    summary: dict[str, Any],
    clock: Any = None,
) -> dict[str, Any]:
    """Upsert one ``campaign_scorecards`` row (PK campaign_id) and return the payload."""
    computed_at = clock() if callable(clock) else _now()
    payload = {"campaign_id": campaign_id, **summary}
    summary_json = _canonical(payload)

    def _upsert(connection: Any) -> None:
        connection.execute(
            "INSERT INTO campaign_scorecards (campaign_id, summary_json, computed_at)"
            " VALUES (?, ?, ?) ON CONFLICT(campaign_id) DO UPDATE SET"
            " summary_json = excluded.summary_json, computed_at = excluded.computed_at",
            (campaign_id, summary_json, computed_at),
        )

    repo.write_tx(_upsert)
    return {**payload, "computed_at": computed_at}


__all__ = [
    "CampaignNotFound",
    "HEAL_HIGH",
    "HEAL_MEDIUM",
    "SUMMARY_COUNT_KEYS",
    "compute_scorecard",
    "store_scorecard",
]
