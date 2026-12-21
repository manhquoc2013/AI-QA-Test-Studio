"""Stateless policy/budget/circuit gate for vision fallback (M-025 / F-086 / D1).

Everything the gate decides is recomputed from the M-015 settings store and the
existing v7 ``vision_traces`` rows: no schema change, no in-memory counter.
Refusals other than the kill switch persist one row each (image_hash NULL).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from app.vision.outcomes import (
    CALL_OUTCOMES,
    FAILURE_OUTCOMES,
    REFUSAL_OUTCOMES,
    RESET_OUTCOMES,
    VisionTraceRow,
)
from app.vision.settings import VisionSettings, read_vision_settings


@dataclass(frozen=True)
class ModelBinding:
    """Parsed ``<provider>:<model>`` binding."""

    provider: str
    model: str


def default_binding_resolver(text: str) -> ModelBinding | None:
    """Parse ``"<provider>:<model>"``; empty or malformed yields ``None``."""
    if not isinstance(text, str):
        return None
    if ":" not in text:
        return None
    provider, model = text.split(":", 1)
    provider = provider.strip()
    model = model.strip()
    if not provider or not model:
        return None
    return ModelBinding(provider=provider, model=model)


@dataclass(frozen=True)
class PolicyDecision:
    """The typed answer of :meth:`VisionPolicy.evaluate`."""

    allowed: bool
    refusal: str | None
    reason: str
    settings: VisionSettings | None = None
    provider: str | None = None
    model: str | None = None

    @property
    def code(self) -> str:
        return "OK" if self.allowed else str(self.refusal or "GUARD_ERROR")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


_MARK_CALLS = ",".join("?" for _ in CALL_OUTCOMES)


class VisionTraceStore:
    """Read/write seam over ``vision_traces`` (v7 DDL, unchanged)."""

    def __init__(self, connection: Any) -> None:
        self._conn = connection

    @staticmethod
    def _row(
        *,
        project_id: str | None,
        run_id: str | None,
        case_id: str | None,
        step_no: int | None,
        provider: str | None,
        model: str | None,
        image_hash: str | None,
        redacted: int,
        outcome: str,
        reason: str | None,
    ) -> VisionTraceRow:
        return VisionTraceRow(
            id=uuid.uuid4().hex,
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
            step_no=step_no,
            provider=provider,
            model=model,
            image_hash=image_hash,
            redacted=int(redacted),
            outcome=outcome,
            reason=reason,
            created_at=_now(),
        )

    def count_calls(
        self,
        project_id: str | None,
        run_id: str | None,
        case_id: str | None = None,
        step_no: int | None = None,
    ) -> int:
        sql = (
            "SELECT COUNT(*) FROM vision_traces"
            " WHERE project_id = ? AND run_id = ? AND outcome IN (" + _MARK_CALLS + ")"
        )
        params: list[Any] = [project_id, run_id, *CALL_OUTCOMES]
        if case_id is not None and step_no is not None:
            sql += " AND case_id = ? AND step_no = ?"
            params.extend([case_id, step_no])
        row = self._conn.execute(sql, tuple(params)).fetchone()
        return int(row[0]) if row else 0

    def trailing_failures(self, project_id: str | None, run_id: str | None) -> int:
        rows = self._conn.execute(
            "SELECT outcome FROM vision_traces"
            " WHERE project_id = ? AND run_id = ? ORDER BY rowid DESC",
            (project_id, run_id),
        ).fetchall()
        streak = 0
        for row in rows:
            outcome = str(row[0])
            if outcome in FAILURE_OUTCOMES:
                streak += 1
                continue
            if outcome in RESET_OUTCOMES:
                break
            # Refusal rows neither count as failure nor reset the streak.
        return streak

    def insert(self, row: VisionTraceRow) -> None:
        try:
            self._conn.execute(
                "INSERT INTO vision_traces"
                " (id, project_id, run_id, case_id, step_no, provider, model,"
                " image_hash, redacted, outcome, reason, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    row.id,
                    row.project_id,
                    row.run_id,
                    row.case_id,
                    row.step_no,
                    row.provider,
                    row.model,
                    row.image_hash,
                    row.redacted,
                    row.outcome,
                    row.reason,
                    row.created_at,
                ),
            )
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise


class VisionPolicy:
    """Fail-closed gate: settings -> binding -> circuit -> budget."""

    def __init__(
        self,
        connection: Any,
        settings: Any,
        binding_resolver: Callable[[str], ModelBinding | None] | None = None,
    ) -> None:
        self._conn = connection
        self._settings = settings
        self._resolver = binding_resolver or default_binding_resolver
        self._trace = VisionTraceStore(connection)

    def _refusal(
        self,
        *,
        code: str,
        reason: str,
        project_id: str,
        run_id: str,
        case_id: str,
        step_no: int,
        settings: VisionSettings | None = None,
        provider: str | None = None,
        model: str | None = None,
        persist: bool = True,
    ) -> PolicyDecision:
        if persist and code in REFUSAL_OUTCOMES:
            row = VisionTraceStore._row(
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                provider=provider or "",
                model=model or "",
                image_hash=None,
                redacted=1,
                outcome=code,
                reason=reason,
            )
            try:
                self._trace.insert(row)
            except Exception:
                return PolicyDecision(
                    allowed=False,
                    refusal="GUARD_ERROR",
                    reason="trace_insert_failed",
                    settings=self._settings_value(settings),
                    provider=provider,
                    model=model,
                )
        return PolicyDecision(
            allowed=False,
            refusal=code,
            reason=reason,
            settings=settings,
            provider=provider,
            model=model,
        )

    @staticmethod
    def _settings_value(settings: VisionSettings | None) -> VisionSettings | None:
        return settings

    def evaluate(
        self,
        *,
        project_id: str,
        run_id: str,
        case_id: str,
        step_no: int,
    ) -> PolicyDecision:
        try:
            resolved = read_vision_settings(
                self._settings, scope="project", scope_id=project_id
            )
        except Exception:
            resolved = None
        if resolved is None or not resolved.enabled:
            # The kill switch reflects settings drift: zero trace rows.
            return PolicyDecision(
                allowed=False,
                refusal="VISION_DISABLED",
                reason="vision_disabled",
                settings=resolved,
            )
        try:
            binding = self._resolver(resolved.model_binding)
        except Exception:
            binding = None
        if binding is None:
            return self._refusal(
                code="MODEL_UNAVAILABLE",
                reason="model_binding_missing",
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                settings=resolved,
                provider=None,
                model=None,
            )
        if self._trace.trailing_failures(project_id, run_id) >= resolved.close_after_fail:
            return self._refusal(
                code="CIRCUIT_OPEN",
                reason="consecutive_failures",
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                settings=resolved,
                provider=binding.provider,
                model=binding.model,
            )
        step_calls = self._trace.count_calls(project_id, run_id, case_id, step_no)
        if step_calls >= resolved.max_calls_per_step:
            return self._refusal(
                code="BUDGET_EXHAUSTED",
                reason="step_budget_exhausted",
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                settings=resolved,
                provider=binding.provider,
                model=binding.model,
            )
        run_calls = self._trace.count_calls(project_id, run_id)
        if run_calls >= resolved.max_calls_per_run:
            return self._refusal(
                code="BUDGET_EXHAUSTED",
                reason="run_budget_exhausted",
                project_id=project_id,
                run_id=run_id,
                case_id=case_id,
                step_no=step_no,
                settings=resolved,
                provider=binding.provider,
                model=binding.model,
            )
        return PolicyDecision(
            allowed=True,
            refusal=None,
            reason="ok",
            settings=resolved,
            provider=binding.provider,
            model=binding.model,
        )

    def authorize(
        self,
        *,
        project_id: str,
        run_id: str,
        case_id: str,
        step_no: int,
    ) -> PolicyDecision:
        """Alias named by the design plan (D1)."""
        return self.evaluate(
            project_id=project_id,
            run_id=run_id,
            case_id=case_id,
            step_no=step_no,
        )


VisionPolicyGate = VisionPolicy
