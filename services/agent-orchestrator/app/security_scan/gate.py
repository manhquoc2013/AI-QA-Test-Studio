"""Finding gate decision over scan reports and stored findings (M-024 / F-084, D-10).

Pure ``evaluate_finding_gate`` maps one project's verified findings to a
verdict override; ``evaluate_project_scan_gate`` resolves the latest completed
run, verifies its report against the evidence bundle and the stored rows.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from app.security.secret_masker import mask

from .errors import ScanError
from .matrix import FAIL_ON_RANK, SEVERITY_RANK, tier_for
from .report import verify_scan_report
from .settings import is_scan_enabled, read_fail_on
from .store import evidence_root_for, latest_completed_run, list_findings


@dataclass(frozen=True)
class FindingGateDecision:
    verdict_override: str | None = None
    reason: str = ""
    blocking_rule_ids: tuple[str, ...] = ()
    blocking_dedupe_keys: tuple[str, ...] = ()


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    try:
        return obj[key]
    except (KeyError, IndexError, TypeError):
        return getattr(obj, key, default)


def is_gate_active(settings: Any, project_id: str) -> tuple[bool, str]:
    """Gate is active only when scan is enabled and ``fail_on`` is not ``off``."""
    fail_on = read_fail_on(settings, project_id)
    enabled = is_scan_enabled(settings, project_id)
    return bool(enabled and fail_on != "off"), fail_on


def evaluate_finding_gate(
    *,
    enabled: bool,
    fail_on: str,
    findings: Iterable[Any],
    report_verified: bool,
    report_reason: str | None = None,
) -> FindingGateDecision:
    """Pure gate evaluation: ``None`` override means no change to PASS."""
    if not enabled or fail_on == "off":
        return FindingGateDecision()
    if not report_verified:
        reason = report_reason or "scan report missing or unverified"
        return FindingGateDecision(
            "UNKNOWN", mask(f"security scan gate: {reason}"), (), ()
        )
    threshold = FAIL_ON_RANK.get(str(fail_on), 0)
    if threshold <= 0:
        return FindingGateDecision()
    blocking: list[Any] = []
    for finding in findings:
        severity = str(_get(finding, "severity", "") or "")
        confidence = str(_get(finding, "confidence", "") or "")
        try:
            tier = tier_for(severity, confidence)
        except ScanError:
            return FindingGateDecision(
                "UNKNOWN",
                "security scan gate: finding has unsupported severity/confidence",
                (),
                (),
            )
        if tier == "gate" and SEVERITY_RANK.get(severity, 0) >= threshold:
            blocking.append(finding)
    if not blocking:
        return FindingGateDecision()
    rule_ids: list[str] = []
    dedupe_keys: list[str] = []
    labels: list[str] = []
    for finding in blocking:
        rule_id = str(_get(finding, "rule_id", "") or "")
        key = str(_get(finding, "dedupe_key", "") or "")
        if rule_id and rule_id not in rule_ids:
            rule_ids.append(rule_id)
        if key and key not in dedupe_keys:
            dedupe_keys.append(key)
        labels.append(f"{rule_id}[{key}]")
    summary = ", ".join(sorted(set(labels)))
    reason = mask(
        f"security scan gate: {len(blocking)} blocking finding(s)"
        f" at/above {fail_on}: {summary}"
    )
    return FindingGateDecision(
        "FAIL", reason, tuple(rule_ids), tuple(dedupe_keys)
    )


def _finding_signature(items: Iterable[Any]) -> set[tuple[str, str, str, str]]:
    out: set[tuple[str, str, str, str]] = set()
    for item in items:
        if isinstance(item, dict) or hasattr(item, "__getitem__"):
            out.add(
                (
                    str(_get(item, "rule_id", "") or ""),
                    str(_get(item, "severity", "") or ""),
                    str(_get(item, "confidence", "") or ""),
                    str(_get(item, "dedupe_key", "") or ""),
                )
            )
    return out


def evaluate_project_scan_gate(
    conn: Any,
    project_id: str,
    *,
    settings: Any = None,
    evidence_root: str | Path | None = None,
) -> FindingGateDecision:
    """Gate one project's verdict from its latest completed scan + report."""
    active, fail_on = is_gate_active(settings, project_id)
    if not active:
        return FindingGateDecision()
    run = latest_completed_run(conn, project_id)
    if run is None:
        return FindingGateDecision(
            "UNKNOWN",
            "security scan gate: no completed scan run or report for this project",
            (),
            (),
        )
    root = (
        Path(evidence_root)
        if evidence_root is not None
        else evidence_root_for(conn, project_id)
    )
    report, reason = verify_scan_report(root, project_id, run["id"])
    if report is None:
        detail = reason or "scan report missing or unverified"
        return FindingGateDecision(
            "UNKNOWN", mask(f"security scan gate: {detail}"), (), ()
        )
    db_findings = list_findings(conn, run["id"])
    report_findings = report.get("findings")
    if not isinstance(report_findings, list):
        return FindingGateDecision(
            "UNKNOWN", "security scan gate: scan report findings are malformed", (), ()
        )
    if _finding_signature(db_findings) != _finding_signature(report_findings):
        return FindingGateDecision(
            "UNKNOWN",
            "security scan gate: scan report diverges from stored findings",
            (),
            (),
        )
    return evaluate_finding_gate(
        enabled=True,
        fail_on=fail_on,
        findings=db_findings,
        report_verified=True,
    )
