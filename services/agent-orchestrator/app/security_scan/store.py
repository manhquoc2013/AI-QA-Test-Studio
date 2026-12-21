"""Persistence over the v7 scan tables (M-024 / F-082/F-083, D-7).

Raw SQL only — the tables ``scan_scopes``, ``scan_runs`` and
``security_findings`` are created by ``app/storage/migrations.py`` (v7) and are
not altered here. Every read is filtered by ``project_id``.
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .errors import ScanError

SCOPE_COLUMNS: tuple[str, ...] = (
    "id",
    "project_id",
    "origin",
    "opt_in",
    "created_at",
    "updated_at",
)

RUN_COLUMNS: tuple[str, ...] = (
    "id",
    "project_id",
    "scope_id",
    "mode",
    "status",
    "budget",
    "created_at",
    "finished_at",
)

FINDING_COLUMNS: tuple[str, ...] = (
    "id",
    "scan_run_id",
    "project_id",
    "rule_id",
    "title",
    "severity",
    "confidence",
    "target_url",
    "dedupe_key",
    "created_at",
)

#: Closed scan run status set (D-7).
SCAN_STATUSES: tuple[str, ...] = (
    "running",
    "completed",
    "completed_truncated",
    "failed",
    "blocked",
)

COMPLETED_STATUSES: tuple[str, ...] = ("completed", "completed_truncated")

#: Default candidate cap when a run records ``budget = 0``.
DEFAULT_SCAN_BUDGET = 200


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_dict(row: Any, columns: tuple[str, ...]) -> dict[str, Any]:
    if row is None:
        return {}
    if isinstance(row, sqlite3.Row):
        return {name: row[name] for name in columns}
    try:
        return {name: row[name] for name in columns}
    except (KeyError, IndexError, TypeError):
        return dict(zip(columns, tuple(row)))


def project_exists(conn: sqlite3.Connection, project_id: Any) -> bool:
    if not isinstance(project_id, str) or not project_id:
        return False
    row = conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone()
    return row is not None


def evidence_root_for(conn: sqlite3.Connection, project_id: str) -> Path:
    """Resolve the project evidence root (D-2), as ``targets/core.py`` does."""
    row = conn.execute(
        "SELECT evidence_root_dir FROM projects WHERE id = ?", (project_id,)
    ).fetchone()
    raw = row[0] if row is not None else None
    if isinstance(raw, str) and raw.strip():
        return Path(raw).expanduser()
    for env_name in ("AI_QA_EVIDENCE_ROOT", "QA_EVIDENCE_ROOT"):
        value = os.environ.get(env_name)
        if value and value.strip():
            return Path(value).expanduser()
    return Path.home() / ".ai-qa-test-studio" / "evidence"


def _scope_from_row(row: Any) -> dict[str, Any]:
    data = _row_dict(row, SCOPE_COLUMNS)
    if data:
        data["opt_in"] = int(data.get("opt_in") or 0)
    return data


def _run_from_row(row: Any) -> dict[str, Any]:
    return _row_dict(row, RUN_COLUMNS)


def _finding_from_row(row: Any) -> dict[str, Any]:
    return _row_dict(row, FINDING_COLUMNS)


def get_scope(
    conn: sqlite3.Connection, project_id: str, scope_id: str
) -> dict[str, Any] | None:
    if not isinstance(scope_id, str) or not scope_id:
        return None
    row = conn.execute(
        f"SELECT {', '.join(SCOPE_COLUMNS)} FROM scan_scopes"
        " WHERE id = ? AND project_id = ?",
        (scope_id, project_id),
    ).fetchone()
    return _scope_from_row(row) if row is not None else None


def list_scopes(conn: sqlite3.Connection, project_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"SELECT {', '.join(SCOPE_COLUMNS)} FROM scan_scopes"
        " WHERE project_id = ? ORDER BY created_at, origin, id",
        (project_id,),
    ).fetchall()
    return [_scope_from_row(row) for row in rows]


def upsert_scope(
    conn: sqlite3.Connection,
    project_id: str,
    origin: str,
    opt_in: int = 0,
    *,
    commit: bool = True,
) -> dict[str, Any]:
    flag = 1 if int(opt_in) else 0
    now = now_iso()
    row = conn.execute(
        "SELECT id FROM scan_scopes WHERE project_id = ? AND origin = ?",
        (project_id, origin),
    ).fetchone()
    if row is not None:
        scope_id = str(row[0])
        conn.execute(
            "UPDATE scan_scopes SET opt_in = ?, updated_at = ?"
            " WHERE id = ? AND project_id = ?",
            (flag, now, scope_id, project_id),
        )
    else:
        digest = hashlib.sha256(
            f"{project_id}:{origin}".encode("utf-8")
        ).hexdigest()[:16]
        scope_id = "scope_" + digest
        conn.execute(
            "INSERT INTO scan_scopes"
            " (id, project_id, origin, opt_in, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (scope_id, project_id, origin, flag, now, now),
        )
    if commit:
        conn.commit()
    return get_scope(conn, project_id, scope_id) or {}


def get_run(conn: sqlite3.Connection, scan_run_id: str) -> dict[str, Any] | None:
    if not isinstance(scan_run_id, str) or not scan_run_id:
        return None
    row = conn.execute(
        f"SELECT {', '.join(RUN_COLUMNS)} FROM scan_runs WHERE id = ?",
        (scan_run_id,),
    ).fetchone()
    return _run_from_row(row) if row is not None else None


def list_runs(conn: sqlite3.Connection, project_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"SELECT {', '.join(RUN_COLUMNS)} FROM scan_runs"
        " WHERE project_id = ? ORDER BY created_at DESC, rowid DESC",
        (project_id,),
    ).fetchall()
    return [_run_from_row(row) for row in rows]


def insert_run(
    conn: sqlite3.Connection,
    project_id: str,
    scope_id: str,
    mode: str,
    budget: int,
    *,
    commit: bool = True,
) -> dict[str, Any]:
    run_id = "run_" + uuid.uuid4().hex
    now = now_iso()
    conn.execute(
        "INSERT INTO scan_runs"
        " (id, project_id, scope_id, mode, status, budget, created_at, finished_at)"
        " VALUES (?, ?, ?, ?, 'running', ?, ?, NULL)",
        (run_id, project_id, scope_id, mode, int(budget), now),
    )
    if commit:
        conn.commit()
    return get_run(conn, run_id) or {}


def update_run(
    conn: sqlite3.Connection,
    scan_run_id: str,
    status: str,
    finished_at: str | None = None,
    *,
    commit: bool = True,
) -> dict[str, Any]:
    if status not in SCAN_STATUSES:
        raise ScanError("INVALID_ARGS", f"unknown scan status {status!r}")
    if finished_at is None and status != "running":
        finished_at = now_iso()
    if finished_at is not None:
        conn.execute(
            "UPDATE scan_runs SET status = ?, finished_at = ? WHERE id = ?",
            (status, finished_at, scan_run_id),
        )
    else:
        conn.execute(
            "UPDATE scan_runs SET status = ? WHERE id = ?", (status, scan_run_id)
        )
    if commit:
        conn.commit()
    return get_run(conn, scan_run_id) or {}


def latest_completed_run(
    conn: sqlite3.Connection, project_id: str
) -> dict[str, Any] | None:
    row = conn.execute(
        f"SELECT {', '.join(RUN_COLUMNS)} FROM scan_runs"
        " WHERE project_id = ? AND status IN ('completed', 'completed_truncated')"
        " ORDER BY finished_at DESC, created_at DESC, rowid DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    return _run_from_row(row) if row is not None else None


def _finding_field(finding: Any, name: str, default: Any = None) -> Any:
    if isinstance(finding, dict):
        return finding.get(name, default)
    try:
        return finding[name]
    except (KeyError, IndexError, TypeError):
        return getattr(finding, name, default)


def insert_findings(
    conn: sqlite3.Connection,
    scan_run_id: str,
    project_id: str,
    findings: Iterable[Any],
    *,
    commit: bool = True,
) -> int:
    now = now_iso()
    inserted = 0
    for finding in findings:
        rule_id = str(_finding_field(finding, "rule_id", "") or "")
        dedupe = str(_finding_field(finding, "dedupe_key", "") or "")
        if not rule_id or not dedupe:
            raise ScanError("INVALID_ARGS", "finding needs rule_id and dedupe_key")
        title = str(_finding_field(finding, "title", "") or "")
        severity = str(_finding_field(finding, "severity", "") or "")
        confidence = str(_finding_field(finding, "confidence", "") or "")
        target_url = _finding_field(finding, "target_url", None)
        target_text = None if target_url is None else str(target_url)
        finding_id = "fnd_" + hashlib.sha256(
            f"{scan_run_id}:{dedupe}".encode("utf-8")
        ).hexdigest()[:16]
        cursor = conn.execute(
            "INSERT OR IGNORE INTO security_findings"
            " (id, scan_run_id, project_id, rule_id, title, severity,"
            " confidence, target_url, dedupe_key, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                finding_id,
                scan_run_id,
                project_id,
                rule_id,
                title,
                severity,
                confidence,
                target_text,
                dedupe,
                now,
            ),
        )
        inserted += max(int(cursor.rowcount or 0), 0)
    if commit:
        conn.commit()
    return inserted


def list_findings(conn: sqlite3.Connection, scan_run_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        f"SELECT {', '.join(FINDING_COLUMNS)} FROM security_findings"
        " WHERE scan_run_id = ? ORDER BY rowid",
        (scan_run_id,),
    ).fetchall()
    return [_finding_from_row(row) for row in rows]


def list_findings_for_project(
    conn: sqlite3.Connection, project_id: str, scan_run_id: str | None = None
) -> list[dict[str, Any]]:
    sql = (
        f"SELECT {', '.join(FINDING_COLUMNS)} FROM security_findings"
        " WHERE project_id = ?"
    )
    params: list[Any] = [project_id]
    if scan_run_id:
        sql += " AND scan_run_id = ?"
        params.append(scan_run_id)
    sql += " ORDER BY created_at, rowid"
    rows = conn.execute(sql, params).fetchall()
    return [_finding_from_row(row) for row in rows]
