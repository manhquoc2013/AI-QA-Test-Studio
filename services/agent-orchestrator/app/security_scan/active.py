"""Active scan adapter seam with a double lock (M-024 / F-085, D-11/D-12).

No scanner ships in this repository: the default adapter is
:class:`NullActiveScanAdapter`, and an injected adapter only runs after both
settings flags, a valid approval with verified licence, and an available
non-null engine that matches the approval's name/version.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Protocol, Sequence, runtime_checkable

from app.security.secret_masker import mask

from .dedupe import dedupe_key
from .engine import CandidateObservation, Finding, mask_target_url
from .errors import ScanError
from .matrix import tier_for
from .passive import canonical_sort_key, collect_candidates
from .scope import ScopeFilter, canonicalize_path, canonicalize_url_path
from .settings import (
    EXCLUDE_KEY,
    INCLUDE_KEY,
    is_active_scan_enabled,
    is_scan_enabled,
    read_patterns,
)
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
    "ActiveScanAdapter",
    "ActiveScanApproval",
    "NullActiveScanAdapter",
    "check_active_gate",
    "run_active_scan",
]


@runtime_checkable
class ActiveScanAdapter(Protocol):
    """Injected scanner contract; implementations live outside this module."""

    name: str
    version: str

    def available(self) -> bool: ...

    def run(
        self,
        scope: ScopeFilter,
        candidates: Sequence[CandidateObservation],
        budget: int,
    ) -> list[Any]: ...


class NullActiveScanAdapter:
    """Default adapter: always unavailable, never performs a request."""

    name = "null"
    version = "0"

    def available(self) -> bool:
        return False

    def run(
        self,
        scope: ScopeFilter,
        candidates: Sequence[CandidateObservation],
        budget: int,
    ) -> list[Any]:
        raise ScanError(
            "ENGINE_UNAVAILABLE", "no active scan engine is configured"
        )


@dataclass(frozen=True)
class ActiveScanApproval:
    """Operator approval record required before any active scan engine runs."""

    engine_name: str
    engine_version: str
    licence_verified: bool
    approved_by: str
    approved_at: str
    decision_ref: str

    def is_valid(self) -> bool:
        if self.licence_verified is not True:
            return False
        for value in (
            self.engine_name,
            self.engine_version,
            self.approved_by,
            self.approved_at,
            self.decision_ref,
        ):
            if not isinstance(value, str) or not value.strip():
                return False
        return True


def check_active_gate(
    settings: Any,
    project_id: str,
    *,
    adapter: Any = None,
    approval: Any = None,
) -> None:
    """Double lock: settings flags, approval + licence, then adapter availability."""
    if not is_scan_enabled(settings, project_id):
        raise ScanError(
            "SCAN_DISABLED", "security.scan.enabled is false for this project"
        )
    if not is_active_scan_enabled(settings, project_id):
        raise ScanError(
            "ACTIVE_SCAN_DISABLED",
            "security.scan.active_enabled is false for this project",
        )
    if approval is None or not approval.is_valid():
        raise ScanError(
            "ACTIVE_NOT_APPROVED",
            "active scan requires a valid approval with verified licence",
        )
    if (
        adapter is None
        or isinstance(adapter, NullActiveScanAdapter)
        or not adapter.available()
    ):
        raise ScanError(
            "ENGINE_UNAVAILABLE", "no approved active scan engine is available"
        )
    if approval.engine_name != getattr(adapter, "name", None) or (
        approval.engine_version != getattr(adapter, "version", None)
    ):
        raise ScanError(
            "ACTIVE_NOT_APPROVED",
            "approval does not match the injected engine name/version",
        )


def _mask_observation(obs: CandidateObservation) -> CandidateObservation:
    headers = tuple(
        (str(name), mask(str(value))) for name, value in (obs.headers or ())
    )
    cookies = tuple(mask(str(cookie)) for cookie in (obs.set_cookies or ()))
    path_template = obs.path_template
    if path_template is not None:
        path_template = mask(canonicalize_path(str(path_template)))
    return CandidateObservation(
        source=obs.source,
        method=obs.method or "GET",
        url=mask_target_url(canonicalize_url_path(obs.url or "")),
        path_template=path_template,
        status=obs.status,
        resource_type=obs.resource_type,
        headers=headers,
        set_cookies=cookies,
    )


def _field(item: Any, key: str, default: Any = None) -> Any:
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def _normalize_adapter_findings(raw: Any) -> list[Finding]:
    if raw is None:
        return []
    if not isinstance(raw, (list, tuple)):
        raise ScanError("INVALID_ARGS", "active engine returned a non-list result")
    out: list[Finding] = []
    seen: set[str] = set()
    for item in raw:
        rule_id = str(_field(item, "rule_id", "") or "")
        if not rule_id:
            raise ScanError("INVALID_ARGS", "active engine finding has no rule_id")
        severity = str(_field(item, "severity", "") or "")
        confidence = str(_field(item, "confidence", "") or "")
        tier = tier_for(severity, confidence)
        method = str(_field(item, "method", "GET") or "GET").upper()
        target_url = mask_target_url(str(_field(item, "target_url", "") or ""))
        key = dedupe_key(rule_id, method, target_url)
        if key in seen:
            continue
        seen.add(key)
        title = mask(str(_field(item, "title", "") or rule_id))
        out.append(
            Finding(
                rule_id=mask(rule_id),
                title=title,
                severity=severity,
                confidence=confidence,
                tier=tier,
                method=method,
                target_url=target_url,
                dedupe_key=key,
            )
        )
    return out


def run_active_scan(
    conn: Any,
    scan_run_id: str,
    *,
    settings: Any = None,
    adapter: Any = None,
    approval: Any = None,
    network_entries: Any = None,
) -> dict[str, Any]:
    """Run the injected adapter once under the re-checked lock; never retries."""
    run = get_run(conn, scan_run_id)
    if run is None:
        raise ScanError("NOT_FOUND", f"unknown scan run {scan_run_id!r}")
    if run["mode"] != "active":
        raise ScanError("INVALID_ARGS", "scan run is not an active scan")
    project_id = run["project_id"]
    scope_row = get_scope(conn, project_id, run["scope_id"])
    if scope_row is None or int(scope_row["opt_in"]) != 1:
        raise ScanError("SCOPE_NOT_OPTED_IN", "scan scope is not opted in")
    check_active_gate(settings, project_id, adapter=adapter, approval=approval)
    include = read_patterns(settings, project_id, INCLUDE_KEY)
    exclude = read_patterns(settings, project_id, EXCLUDE_KEY)
    scope_filter = ScopeFilter(scope_row["origin"], include, exclude)
    observations = collect_candidates(
        conn,
        project_id,
        scope_row["origin"],
        network_entries=network_entries,
    )
    in_scope = [
        obs for obs in observations if obs.url and scope_filter.matches_url(obs.url)
    ]
    in_scope.sort(key=canonical_sort_key)
    budget_value = int(run["budget"] or 0)
    limit = budget_value if budget_value > 0 else DEFAULT_SCAN_BUDGET
    truncated = len(in_scope) > limit
    selected = [_mask_observation(obs) for obs in in_scope[:limit]]
    now = now_iso()
    try:
        raw_findings = adapter.run(scope_filter, selected, limit)
        findings = _normalize_adapter_findings(raw_findings)
        insert_findings(conn, scan_run_id, project_id, findings, commit=False)
        status = "completed_truncated" if truncated else "completed"
        updated = update_run(conn, scan_run_id, status, finished_at=now, commit=False)
        conn.commit()
        return updated
    except Exception:
        _LOGGER.exception("active scan run failed: run_id=%s", scan_run_id)
        conn.rollback()
        return update_run(conn, scan_run_id, "failed", finished_at=now, commit=True)
