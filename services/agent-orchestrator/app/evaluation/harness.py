"""Offline evaluation run, persistence and scorecard listing (F-099 AC-1..AC-4).

The harness never calls a provider and never opens a socket: each fixture case
is compared in-process through :mod:`app.evaluation.metrics`. The threshold gate
uses exact ``Decimal`` arithmetic; a failing gate still persists its row and is
mapped to exit 1 by the CLI (the HTTP route answers 200 with ``gate.passed``
false).
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.agents.complexity import POLICY_VERSION
from app.agents.prompts import contains_secret_literal
from app.evaluation.fixtures import Suite, load_suite
from app.evaluation.metrics import compare_scorecards, evaluate_case

#: Default threshold gate: every case must pass (BR-3: configurable fraction).
DEFAULT_MIN_SCORE = 1.0

#: Bound on free-text scorecard labels (CWE-532 hardening, SEC-M030-02).
MAX_LABEL_CHARS = 64


class EvalError(Exception):
    """A typed evaluation failure carrying a stable wire code and status."""

    def __init__(self, code: str, message: str, *, status: int = 422) -> None:
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


#: Alias kept for callers that prefer the longer name.
EvaluationError = EvalError


@dataclass(frozen=True)
class Scorecard:
    id: str
    suite: str
    variant: str
    prompt_version: str | None
    model_key: str | None
    policy_version: str
    score: float
    passed: int
    total: int
    details: dict[str, Any]
    created_at: str

    def details_json(self) -> str:
        return json.dumps(self.details, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

    def public(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "suite": self.suite,
            "variant": self.variant,
            "prompt_version": self.prompt_version,
            "model_key": self.model_key,
            "policy_version": self.policy_version,
            "score": self.score,
            "passed": self.passed,
            "total": self.total,
            "details": self.details,
            "created_at": self.created_at,
        }

    def row(self) -> tuple[Any, ...]:
        return (
            self.id,
            self.suite,
            self.variant,
            self.prompt_version,
            self.model_key,
            self.policy_version,
            self.score,
            self.passed,
            self.total,
            self.details_json(),
            self.created_at,
        )


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _check_label(name: str, value: str | None) -> str | None:
    """Length-bound and secret-literal-scan one scorecard label (SEC-M030-02)."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise EvalError("invalid_label", f"{name} must be a string")
    text = value.strip()
    if not text:
        raise EvalError("invalid_label", f"{name} must not be blank")
    if len(text) > MAX_LABEL_CHARS:
        raise EvalError("label_too_long", f"{name} exceeds {MAX_LABEL_CHARS} characters")
    if contains_secret_literal(text):
        raise EvalError("secret_literal", f"{name} looks like a credential literal; refused")
    return text


def evaluate_suite(suite: Suite) -> tuple[list[dict[str, Any]], int, int]:
    """Evaluate every case offline; returns per-case details + passed/total."""
    details: list[dict[str, Any]] = []
    passed = 0
    for case in suite.cases:
        ok = evaluate_case(case)
        passed += 1 if ok else 0
        metrics = case.get("metrics") or ["exact"]
        if isinstance(metrics, str):
            metrics = [metrics]
        details.append(
            {
                "case_id": case.get("case_id"),
                "agent": case.get("agent"),
                "metrics": list(metrics),
                "passed": bool(ok),
            }
        )
    return details, passed, len(suite.cases)


def gate_passed(passed: int, total: int, min_score: float) -> bool:
    if total <= 0:
        return False
    achieved = Decimal(passed) / Decimal(total)
    threshold = Decimal(str(min_score))
    return achieved >= threshold


def run_eval(
    suite_name: str,
    *,
    variant: str = "baseline",
    fixtures_root: Path | None = None,
    prompt_version: str | None = None,
    model_key: str | None = None,
    min_score: float = DEFAULT_MIN_SCORE,
) -> dict[str, Any]:
    """Load a fixture suite, score it offline and return scorecard + gate."""
    clean_variant = _check_label("variant", variant) or "baseline"
    clean_prompt = _check_label("prompt_version", prompt_version)
    clean_model = _check_label("model_key", model_key)
    suite = load_suite(suite_name, root=fixtures_root)
    clean_prompt = clean_prompt or _check_label("prompt_version", suite.prompt_version)
    clean_model = clean_model or _check_label("model_key", suite.model_key)
    policy_version = _check_label("policy_version", POLICY_VERSION) or POLICY_VERSION
    details, passed, total = evaluate_suite(suite)
    score = (passed / total) if total else 0.0
    card = Scorecard(
        id=f"EV-{uuid.uuid4().hex}",
        suite=suite.name,
        variant=clean_variant,
        prompt_version=clean_prompt,
        model_key=clean_model,
        policy_version=policy_version,
        score=score,
        passed=passed,
        total=total,
        details={"suite": suite.name, "version": suite.version, "cases": details},
        created_at=_now(),
    )
    return {
        "scorecard": card,
        "gate": {
            "min_score": float(min_score),
            "passed": gate_passed(passed, total, min_score),
            "threshold_gate": str(min_score),
        },
        "public": card.public(),
    }


def store_scorecard(target: Any, card: Scorecard) -> None:
    """Insert one scorecard row in a single writer transaction."""
    params = card.row()

    def _insert(connection: Any) -> None:
        connection.execute(
            "INSERT INTO eval_scorecards (id, suite, variant, prompt_version, model_key,"
            " policy_version, score, passed, total, details_json, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            params,
        )

    write_tx = getattr(target, "write_tx", None)
    if callable(write_tx):
        write_tx(_insert)
        return
    if target.in_transaction:
        target.rollback()
    target.execute("BEGIN IMMEDIATE")
    try:
        _insert(target)
        target.commit()
    except BaseException:
        target.rollback()
        raise


def _parse_details(raw: Any) -> Any:
    if not isinstance(raw, str):
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def list_scorecards(connection: Any, suite: str | None = None) -> list[dict[str, Any]]:
    """Read stored scorecards (newest last), optionally filtered by suite."""
    sql = (
        "SELECT id, suite, variant, prompt_version, model_key, policy_version,"
        " score, passed, total, details_json, created_at FROM eval_scorecards"
    )
    params: tuple[Any, ...] = ()
    if suite is not None:
        sql += " WHERE suite = ?"
        params = (suite,)
    sql += " ORDER BY created_at ASC, id ASC"
    cursor = connection.execute(sql, params)
    keys = [description[0] for description in cursor.description]
    items: list[dict[str, Any]] = []
    for row in cursor.fetchall():
        record = dict(zip(keys, tuple(row)))
        record["details"] = _parse_details(record.pop("details_json", None))
        items.append(record)
    return items


def comparison_for(items: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Delta between the two most recent rows, or ``None`` under two rows."""
    if len(items) < 2:
        return None
    return compare_scorecards(items[-2], items[-1])


__all__ = [
    "DEFAULT_MIN_SCORE",
    "EvalError",
    "EvaluationError",
    "MAX_LABEL_CHARS",
    "Scorecard",
    "comparison_for",
    "evaluate_suite",
    "gate_passed",
    "list_scorecards",
    "run_eval",
    "store_scorecard",
]
