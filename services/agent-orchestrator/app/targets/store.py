"""Target profile and snapshot persistence over the v7 tables (M-021 / F-074)."""
from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.security.secret_masker import mask_value
from app.targets.errors import TargetError

PROFILE_KINDS: tuple[str, ...] = ("android", "ios", "desktop")

_PROFILE_COLUMNS = ("id", "project_id", "kind", "name", "config_json", "created_at")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_dict(row: Any, columns: tuple[str, ...]) -> dict[str, Any]:
    if isinstance(row, sqlite3.Row):
        return {name: row[name] for name in columns}
    return dict(zip(columns, row))


def project_exists(conn: sqlite3.Connection, project_id: Any) -> bool:
    if not isinstance(project_id, str) or not project_id:
        return False
    row = conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone()
    return row is not None


def _profile_from_row(row: Any) -> dict[str, Any]:
    raw = _row_dict(row, _PROFILE_COLUMNS)
    try:
        config = json.loads(raw.get("config_json") or "{}")
    except ValueError:
        config = {}
    if not isinstance(config, dict):
        config = {}
    return {
        "id": raw["id"],
        "project_id": raw["project_id"],
        "kind": raw["kind"],
        "name": raw["name"],
        "config": mask_value(config),
        "created_at": raw["created_at"],
    }


def list_profiles(conn: sqlite3.Connection, project_id: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, project_id, kind, name, config_json, created_at FROM target_profiles"
        " WHERE project_id = ? ORDER BY created_at, name, id",
        (project_id,),
    ).fetchall()
    return [_profile_from_row(row) for row in rows]


def get_profile(
    conn: sqlite3.Connection, project_id: str, profile_id: str
) -> dict[str, Any] | None:
    if not isinstance(profile_id, str) or not profile_id:
        return None
    row = conn.execute(
        "SELECT id, project_id, kind, name, config_json, created_at FROM target_profiles"
        " WHERE id = ? AND project_id = ?",
        (profile_id, project_id),
    ).fetchone()
    return _profile_from_row(row) if row is not None else None


def create_profile(
    conn: sqlite3.Connection,
    *,
    project_id: Any,
    kind: Any,
    name: Any,
    config: Any = None,
) -> dict[str, Any]:
    if not project_exists(conn, project_id):
        raise TargetError("NOT_FOUND", f"unknown project {project_id!r}")
    if kind not in PROFILE_KINDS:
        raise TargetError(
            "INVALID_ARGS",
            f"profile kind must be one of {list(PROFILE_KINDS)}",
        )
    if not isinstance(name, str) or not name.strip():
        raise TargetError("INVALID_ARGS", "profile name must be a non-empty string")
    if config is None:
        config = {}
    if not isinstance(config, dict):
        raise TargetError("INVALID_ARGS", "profile config must be an object")
    name = name.strip()
    duplicate = conn.execute(
        "SELECT 1 FROM target_profiles WHERE project_id = ? AND name = ?",
        (project_id, name),
    ).fetchone()
    if duplicate is not None:
        raise TargetError("CONFLICT", f"profile {name!r} already exists in this project")
    # TM-3: secrets are masked before the row is written — never plaintext at rest.
    masked = mask_value(config)
    config_json = json.dumps(masked, ensure_ascii=False, sort_keys=True)
    profile = {
        "id": "prof-" + secrets.token_hex(6),
        "project_id": project_id,
        "kind": kind,
        "name": name,
        "config": masked,
        "created_at": now_iso(),
    }
    conn.execute(
        "INSERT INTO target_profiles (id, project_id, kind, name, config_json, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (
            profile["id"],
            profile["project_id"],
            profile["kind"],
            profile["name"],
            config_json,
            profile["created_at"],
        ),
    )
    conn.commit()
    return profile


def insert_snapshot(
    conn: sqlite3.Connection,
    *,
    project_id: str,
    run_id: str,
    case_id: str,
    envelope: dict[str, Any],
    evidence_path: str,
) -> str:
    row_id = "ts-" + secrets.token_hex(8)
    conn.execute(
        "INSERT INTO target_snapshots (id, project_id, run_id, case_id, target_kind,"
        " snapshot_id, app_ref, device_ref, evidence_path, node_count, truncated,"
        " complete, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            row_id,
            project_id,
            run_id,
            case_id,
            envelope.get("target_kind"),
            envelope.get("snapshot_id"),
            envelope.get("app_ref"),
            envelope.get("device_ref"),
            evidence_path,
            len(envelope.get("nodes", [])),
            1 if envelope.get("truncated") else 0,
            1 if envelope.get("complete") else 0,
            now_iso(),
        ),
    )
    conn.commit()
    return row_id
