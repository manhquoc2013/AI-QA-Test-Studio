"""Scan report evidence builder and verifier (M-024 / F-084, D-9).

The report is recorded as the existing ``scan_report`` evidence kind under
``<root>/<project_id>/<run_id>/scan/`` — no new evidence bundle kind is added.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable

from app.evidence.store import EvidenceRecord, EvidenceStore, verify_bundle_dir
from app.security.secret_masker import mask

from .errors import ScanError
from .matrix import CONFIDENCES, SEVERITIES, TIERS, tier_for
from .settings import read_fail_on
from .store import (
    COMPLETED_STATUSES,
    evidence_root_for,
    get_run,
    get_scope,
    list_findings,
    now_iso,
)

REPORT_SCHEMA_VERSION = 1
REPORT_KIND = "scan_report"
REPORT_FILENAME = "scan_report.json"


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    try:
        return obj[key]
    except (KeyError, IndexError, TypeError):
        return getattr(obj, key, default)


def _masked_text(value: Any) -> str:
    return mask("" if value is None else str(value))


def build_scan_report(
    run: Any,
    findings: Iterable[Any],
    *,
    scope_origin: str,
    fail_on: str,
) -> dict[str, Any]:
    """Deterministic masked report payload for one completed scan run."""
    severity_counts = {name: 0 for name in SEVERITIES}
    confidence_counts = {name: 0 for name in CONFIDENCES}
    tier_counts = {name: 0 for name in TIERS}
    rows: list[dict[str, Any]] = []
    for finding in findings:
        severity = str(_get(finding, "severity", "") or "")
        confidence = str(_get(finding, "confidence", "") or "")
        tier = _get(finding, "tier", None)
        if tier not in TIERS:
            tier = tier_for(severity, confidence)
        rows.append(
            {
                "rule_id": _masked_text(_get(finding, "rule_id", "")),
                "title": _masked_text(_get(finding, "title", "")),
                "severity": severity,
                "confidence": confidence,
                "tier": tier,
                "target_url": _masked_text(_get(finding, "target_url", "")),
                "dedupe_key": _masked_text(_get(finding, "dedupe_key", "")),
                "method": _masked_text(_get(finding, "method", "") or "GET").upper(),
            }
        )
        if severity in severity_counts:
            severity_counts[severity] += 1
        if confidence in confidence_counts:
            confidence_counts[confidence] += 1
        if tier in tier_counts:
            tier_counts[tier] += 1
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "scan_run_id": _masked_text(_get(run, "id", "")),
        "project_id": _masked_text(_get(run, "project_id", "")),
        "scope_origin": _masked_text(scope_origin),
        "mode": _masked_text(_get(run, "mode", "")),
        "status": _masked_text(_get(run, "status", "")),
        "budget": int(_get(run, "budget", 0) or 0),
        "fail_on": _masked_text(fail_on or "off"),
        "generated_at": now_iso(),
        "counts": {
            "severity": severity_counts,
            "confidence": confidence_counts,
            "tier": tier_counts,
        },
        "findings": rows,
    }


def record_scan_report(
    conn: Any,
    scan_run_id: str,
    *,
    evidence_store: Any = None,
    settings: Any = None,
) -> EvidenceRecord | None:
    """Write ``scan_report`` evidence for a completed run; non-completed ⇒ None."""
    run = get_run(conn, scan_run_id)
    if run is None:
        raise ScanError("NOT_FOUND", f"unknown scan run {scan_run_id!r}")
    if run["status"] not in COMPLETED_STATUSES:
        return None
    project_id = run["project_id"]
    scope_row = get_scope(conn, project_id, run["scope_id"])
    origin = scope_row["origin"] if scope_row else ""
    fail_on = read_fail_on(settings, project_id)
    findings = list_findings(conn, scan_run_id)
    report = build_scan_report(
        run, findings, scope_origin=origin, fail_on=fail_on
    )
    text = json.dumps(report, sort_keys=True, ensure_ascii=False, indent=2)
    store = (
        evidence_store
        if evidence_store is not None
        else EvidenceStore(evidence_root_for(conn, project_id))
    )
    record = store.record_masked_text(
        kind=REPORT_KIND,
        filename=REPORT_FILENAME,
        text=text,
        project_id=project_id,
        run_id=scan_run_id,
        case_id="scan",
    )
    root = getattr(store, "root", None)
    if root is not None and record is not None:
        _normalize_scan_manifest(Path(root) / project_id / scan_run_id / "scan")
    return record


def _normalize_scan_manifest(directory: Path) -> None:
    """Rewrite the scan bundle manifest as ``{"entries": [...]}`` (D-9).

    ``verify_bundle_dir`` accepts both the bare list and this object form; the
    scan bundle carries the object form with each entry exposing ``filename``
    beside ``file`` so report tooling reads one stable shape.
    """
    manifest_path = directory / "manifest.json"
    try:
        parsed = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    changed = False
    if isinstance(parsed, list):
        entries: list[Any] = []
        for item in parsed:
            if isinstance(item, dict):
                entry = dict(item)
                if "filename" not in entry and isinstance(entry.get("file"), str):
                    entry["filename"] = entry["file"]
                entries.append(entry)
            else:
                entries.append(item)
        payload: Any = {"entries": entries}
        changed = True
    elif isinstance(parsed, dict) and isinstance(parsed.get("entries"), list):
        payload = parsed
        for item in payload["entries"]:
            if (
                isinstance(item, dict)
                and "filename" not in item
                and isinstance(item.get("file"), str)
            ):
                item["filename"] = item["file"]
                changed = True
    else:
        return
    if not changed:
        return
    temp = manifest_path.with_name(manifest_path.name + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, manifest_path)


def verify_scan_report(
    evidence_root: str | Path, project_id: str, scan_run_id: str
) -> tuple[dict[str, Any] | None, str | None]:
    """Verify bundle hash/size and parse the report; ``(report, None)`` on success."""
    directory = Path(evidence_root) / str(project_id) / str(scan_run_id) / "scan"
    try:
        bundle = verify_bundle_dir(directory, required=(REPORT_KIND,))
    except Exception:
        return None, "scan report bundle could not be verified"
    if bundle.get("status") != "complete":
        return None, "scan report missing or failed integrity verification"
    entry = None
    for item in bundle.get("entries", []):
        if (
            isinstance(item, dict)
            and item.get("kind") == REPORT_KIND
            and item.get("file") == REPORT_FILENAME
        ):
            entry = item
            break
    if entry is None:
        return None, "scan report entry missing from manifest"
    try:
        raw = (directory / REPORT_FILENAME).read_bytes()
        report = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None, "scan report is not valid JSON"
    if not isinstance(report, dict):
        return None, "scan report is not a JSON object"
    if (
        str(report.get("scan_run_id")) != str(scan_run_id)
        or str(report.get("project_id")) != str(project_id)
    ):
        return None, "scan report identity mismatch"
    if report.get("status") not in COMPLETED_STATUSES:
        return None, "scan report status is not a completed run"
    return report, None
