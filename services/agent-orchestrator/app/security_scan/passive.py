"""Passive scan runner over observed candidates (M-024 / F-083, D-7/D-8)."""
from __future__ import annotations

import logging
from dataclasses import replace
from typing import Any, Mapping

from .dedupe import canonical_target
from .engine import (
    CandidateObservation,
    PassiveFindingEngine,
    coerce_candidate,
    mask_target_url,
)
from .errors import ScanError
from .scope import ScopeFilter, canonicalize_url_path
from .settings import EXCLUDE_KEY, INCLUDE_KEY, read_patterns
from .store import (
    DEFAULT_SCAN_BUDGET,
    get_run,
    get_scope,
    insert_findings,
    now_iso,
    update_run,
)

_LOGGER = logging.getLogger(__name__)
__all__ = [
    "collect_candidates",
    "mask_target_url",
    "run_passive_scan",
]


def _network_items(raw: Any) -> list[Any]:
    if raw is None:
        return []
    if isinstance(raw, (list, tuple)):
        return list(raw)
    try:
        from app.browser.mcp_binding import normalize_network

        return list(normalize_network(raw))
    except Exception:
        if isinstance(raw, Mapping):
            entries = raw.get("entries", raw.get("requests", []))
            return list(entries) if isinstance(entries, (list, tuple)) else []
        return []


def _api_op_candidates(
    conn: Any, project_id: str, scope_origin: str
) -> list[CandidateObservation]:
    model: Any = None
    try:
        from app.explorer.store import SiteModelStore

        model = SiteModelStore(conn).latest(project_id)
    except Exception:
        model = None
    if not isinstance(model, Mapping):
        return []
    origin = str(scope_origin or "").rstrip("/")
    out: list[CandidateObservation] = []
    for op in model.get("api_ops") or []:
        if not isinstance(op, Mapping):
            continue
        path = str(op.get("path_template") or op.get("path") or "")
        if not path:
            continue
        url = path if "://" in path else origin + (
            path if path.startswith("/") else "/" + path
        )
        out.append(
            CandidateObservation(
                source="api_ops",
                method=str(op.get("method") or "GET").upper(),
                url=url,
                path_template=path,
                resource_type="api_op",
            )
        )
    return out


def collect_candidates(
    conn: Any,
    project_id: str,
    scope_origin: str,
    *,
    candidates: Any = None,
    network_entries: Any = None,
) -> list[CandidateObservation]:
    """Gather candidate observations from explicit input, api_ops or network."""
    out: list[CandidateObservation] = []
    if candidates is not None:
        for item in candidates:
            out.append(coerce_candidate(item, scope_origin))
    elif network_entries is None:
        out.extend(_api_op_candidates(conn, project_id, scope_origin))
    if network_entries is not None:
        for item in _network_items(network_entries):
            out.append(coerce_candidate(item, scope_origin))
    return out


def canonical_sort_key(obs: CandidateObservation) -> tuple[str, str, str, str]:
    """Deterministic candidate ordering by origin, path, method and source."""
    canonical = canonical_target(obs.url or "")
    origin = canonical
    path = "/"
    marker = canonical.find("://")
    if marker >= 0:
        rest = canonical[marker + 3 :]
        slash = rest.find("/")
        if slash >= 0:
            origin = canonical[: marker + 3 + slash]
            path = rest[slash:]
    return (
        origin.lower(),
        path,
        (obs.method or "GET").upper(),
        str(obs.source or ""),
    )


def _canonical_observation(obs: CandidateObservation) -> CandidateObservation:
    if not obs.url:
        return obs
    canonical = canonicalize_url_path(obs.url)
    if canonical == obs.url:
        return obs
    return replace(obs, url=canonical)


def run_passive_scan(
    conn: Any,
    scan_run_id: str,
    *,
    settings: Any = None,
    candidates: Any = None,
    network_entries: Any = None,
) -> dict[str, Any]:
    """Evaluate one passive run's candidates, persist findings atomically."""
    run = get_run(conn, scan_run_id)
    if run is None:
        raise ScanError("NOT_FOUND", f"unknown scan run {scan_run_id!r}")
    if run["mode"] != "passive":
        raise ScanError("INVALID_ARGS", "scan run is not a passive scan")
    project_id = run["project_id"]
    scope_row = get_scope(conn, project_id, run["scope_id"])
    if scope_row is None or int(scope_row["opt_in"]) != 1:
        raise ScanError("SCOPE_NOT_OPTED_IN", "scan scope is not opted in")
    include = read_patterns(settings, project_id, INCLUDE_KEY)
    exclude = read_patterns(settings, project_id, EXCLUDE_KEY)
    scope_filter = ScopeFilter(scope_row["origin"], include, exclude)
    observations = collect_candidates(
        conn,
        project_id,
        scope_row["origin"],
        candidates=candidates,
        network_entries=network_entries,
    )
    in_scope = [
        _canonical_observation(obs)
        for obs in observations
        if obs.url and scope_filter.matches_url(obs.url)
    ]
    in_scope.sort(key=canonical_sort_key)
    budget_value = int(run["budget"] or 0)
    limit = budget_value if budget_value > 0 else DEFAULT_SCAN_BUDGET
    truncated = len(in_scope) > limit
    selected = in_scope[:limit]
    now = now_iso()
    try:
        engine = PassiveFindingEngine()
        findings: list[Any] = []
        seen: set[str] = set()
        for obs in selected:
            for finding in engine.evaluate(obs, scope_row["origin"]):
                if finding.dedupe_key in seen:
                    continue
                seen.add(finding.dedupe_key)
                findings.append(finding)
        insert_findings(conn, scan_run_id, project_id, findings, commit=False)
        status = "completed_truncated" if truncated else "completed"
        updated = update_run(conn, scan_run_id, status, finished_at=now, commit=False)
        conn.commit()
        return updated
    except Exception:
        _LOGGER.exception("passive scan run failed: run_id=%s", scan_run_id)
        conn.rollback()
        return update_run(conn, scan_run_id, "failed", finished_at=now, commit=True)
