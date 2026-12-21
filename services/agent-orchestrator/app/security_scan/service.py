"""Security scan service (M-024 / F-082, D-1..D-4, D-7, D-11/D-12).

Owns scope upserts and scan-run creation. The passive engine, report/gate and
active adapter live in sibling modules and are imported lazily at the call site
so each work order stays independently loadable.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from . import settings as scan_settings
from . import store
from .errors import ScanError
from .scope import normalize_origin

_ALLOWED_MODES = ("passive", "active")


def _coerce_opt_in(raw: Any) -> int:
    if raw is None:
        return 0
    if isinstance(raw, bool):
        return 1 if raw else 0
    if isinstance(raw, int) and raw in (0, 1):
        return raw
    raise ScanError("INVALID_ARGS", "opt_in must be 0, 1 or a boolean")


class SecurityScanService:
    """Scope + run orchestration over one SQLite connection."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        *,
        settings: Any = None,
        evidence_store: Any = None,
        active_adapter: Any = None,
        active_approval: Any = None,
    ) -> None:
        self._conn = conn
        self._settings = settings
        self._evidence_store = evidence_store
        self._active_adapter = active_adapter
        self._active_approval = active_approval

    @property
    def conn(self) -> sqlite3.Connection:
        return self._conn

    @property
    def settings(self) -> Any:
        return self._settings

    def _require_project(self, project_id: Any) -> str:
        if not isinstance(project_id, str) or not store.project_exists(
            self._conn, project_id
        ):
            raise ScanError("NOT_FOUND", f"unknown project {project_id!r}")
        return project_id

    # -- scopes ---------------------------------------------------------

    def create_scope(
        self, project_id: Any, origin: Any, opt_in: Any = 0
    ) -> dict[str, Any]:
        pid = self._require_project(project_id)
        normalized = normalize_origin(origin)
        flag = _coerce_opt_in(opt_in)
        return store.upsert_scope(self._conn, pid, normalized, flag)

    def list_scopes(self, project_id: Any) -> list[dict[str, Any]]:
        pid = self._require_project(project_id)
        return store.list_scopes(self._conn, pid)

    # -- runs / findings ------------------------------------------------

    def list_runs(self, project_id: Any) -> list[dict[str, Any]]:
        pid = self._require_project(project_id)
        return store.list_runs(self._conn, pid)

    def list_findings(
        self, project_id: Any, scan_run_id: str | None = None
    ) -> list[dict[str, Any]]:
        pid = self._require_project(project_id)
        return store.list_findings_for_project(
            self._conn, pid, scan_run_id or None
        )

    def begin_scan(
        self,
        project_id: Any,
        scope_id: Any,
        *,
        mode: Any = "passive",
        budget: Any = 0,
    ) -> dict[str, Any]:
        """Create one ``running`` run row after every lock and scope check (D-11)."""
        conn = self._conn
        pid = self._require_project(project_id)
        if not scan_settings.is_scan_enabled(self._settings, pid):
            raise ScanError(
                "SCAN_DISABLED", "security.scan.enabled is false for this project"
            )
        if mode not in _ALLOWED_MODES:
            raise ScanError("INVALID_ARGS", f"unknown scan mode {mode!r}")
        if mode == "active":
            from .active import check_active_gate

            check_active_gate(
                self._settings,
                pid,
                adapter=self._active_adapter,
                approval=self._active_approval,
            )
        if not isinstance(scope_id, str) or not scope_id:
            raise ScanError("NOT_FOUND", "unknown scan scope")
        scope = store.get_scope(conn, pid, scope_id)
        if scope is None:
            raise ScanError("NOT_FOUND", f"unknown scan scope {scope_id!r}")
        if int(scope["opt_in"]) != 1:
            raise ScanError("SCOPE_NOT_OPTED_IN", "scan scope is not opted in")
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
            raise ScanError("INVALID_ARGS", "budget must be a non-negative integer")
        # R1: validate include/exclude patterns before inserting the row so a
        # 422 never leaves a permanent ``running`` run behind.
        scan_settings.read_patterns(self._settings, pid, scan_settings.INCLUDE_KEY)
        scan_settings.read_patterns(self._settings, pid, scan_settings.EXCLUDE_KEY)
        return store.insert_run(conn, pid, scope_id, mode, budget)

    def run_scan(
        self,
        scan_run_id: str,
        *,
        candidates: Any = None,
        network_entries: Any = None,
    ) -> dict[str, Any]:
        """Execute an existing ``running`` run row and record its report."""
        run = store.get_run(self._conn, scan_run_id)
        if run is None:
            raise ScanError("NOT_FOUND", f"unknown scan run {scan_run_id!r}")
        if run["status"] != "running":
            raise ScanError("INVALID_ARGS", "scan run is not running")
        try:
            if run["mode"] == "passive":
                from .passive import run_passive_scan

                result = run_passive_scan(
                    self._conn,
                    scan_run_id,
                    settings=self._settings,
                    candidates=candidates,
                    network_entries=network_entries,
                )
            else:
                from .active import run_active_scan

                result = run_active_scan(
                    self._conn,
                    scan_run_id,
                    settings=self._settings,
                    adapter=self._active_adapter,
                    approval=self._active_approval,
                    network_entries=network_entries,
                )
        except Exception:
            current = store.get_run(self._conn, scan_run_id)
            if current is not None and current.get("status") == "running":
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                store.update_run(
                    self._conn,
                    scan_run_id,
                    "failed",
                    finished_at=store.now_iso(),
                    commit=True,
                )
            raise
        # F-084 AC-1 / review B1: every completed run (passive + active, HTTP or
        # service) must record its verifiable scan_report evidence.
        if result.get("status") in store.COMPLETED_STATUSES:
            from .report import record_scan_report

            record_scan_report(
                self._conn,
                scan_run_id,
                evidence_store=self._evidence_store,
                settings=self._settings,
            )
        return result

    def run_passive_scan(
        self,
        project_id: Any,
        scope_id: Any,
        *,
        candidates: Any = None,
        budget: int = 0,
    ) -> dict[str, Any]:
        """Convenience: begin a passive run and execute it via ``run_scan``."""
        run = self.begin_scan(project_id, scope_id, mode="passive", budget=budget)
        return self.run_scan(run["id"], candidates=candidates)
