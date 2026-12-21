"""Project memory store (M-023 / F-081): CRUD, dedupe, supersede, TTL, feedback.

Every write runs inside one transaction — ``repository.write_tx`` when the
router passes the app's single-writer queue, otherwise a local ``BEGIN
IMMEDIATE`` on the caller's connection (tests, direct recall). Content is masked
with the canonical ``SecretMasker`` BEFORE fingerprinting, storage and the FTS
document (AC-5); every row handed out is re-masked. All SQL binds every caller
value as ``?`` and every query carries ``project_id = ?``.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from app.memory.errors import MemoryError
from app.security.secret_masker import mask, mask_value

KINDS: tuple[str, ...] = (
    "fact",
    "convention",
    "flaky",
    "timing",
    "selector",
    "decision",
)

ROW_KEYS: tuple[str, ...] = (
    "id",
    "project_id",
    "kind",
    "content",
    "fingerprint",
    "source_kind",
    "provenance_json",
    "created_at",
    "updated_at",
    "status",
    "superseded_by",
    "expires_at",
    "confidence",
    "source_id",
    "use_count",
    "last_used_at",
)

MAX_CONTENT_CHARS = 16_000
MAX_PROVENANCE_DEPTH = 8
DEFAULT_CONFIDENCE = 5
MIN_CONFIDENCE = 1
MAX_CONFIDENCE = 10
_UTC_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
_LOGICAL_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")


def _now() -> str:
    return datetime.now(timezone.utc).strftime(_UTC_FORMAT)


def _normalize_expiry(value: Any) -> str | None:
    """Strict ISO-8601 timestamp with a zone, normalized to UTC ``…Z``."""
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise MemoryError("INVALID_ARGS")
    text = value.strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise MemoryError("INVALID_ARGS") from None
    if parsed.tzinfo is None:
        raise MemoryError("INVALID_ARGS")
    return parsed.astimezone(timezone.utc).strftime(_UTC_FORMAT)


def _check_depth(value: Any, depth: int = 0) -> None:
    if depth > MAX_PROVENANCE_DEPTH:
        raise MemoryError("INVALID_ARGS")
    if isinstance(value, dict):
        for item in value.values():
            _check_depth(item, depth + 1)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check_depth(item, depth + 1)


def _provenance_json(value: Any) -> str:
    """Compact masked JSON for ``provenance_json``; non-objects are 422."""
    if value is None:
        return "{}"
    if not isinstance(value, dict):
        raise MemoryError("INVALID_ARGS")
    try:
        _check_depth(value)
        masked = mask_value(value)
        text = json.dumps(masked, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    except MemoryError:
        raise
    except (RecursionError, TypeError, ValueError):
        raise MemoryError("INVALID_ARGS") from None
    return mask(text)


def _content(value: Any) -> str:
    if not isinstance(value, str):
        raise MemoryError("INVALID_ARGS")
    if not value.strip():
        raise MemoryError("INVALID_ARGS")
    if len(value) > MAX_CONTENT_CHARS:
        raise MemoryError("INVALID_ARGS")
    return value


def _confidence(value: Any) -> int:
    if value is None:
        return DEFAULT_CONFIDENCE
    if isinstance(value, bool) or not isinstance(value, int):
        raise MemoryError("INVALID_ARGS")
    if value < MIN_CONFIDENCE or value > MAX_CONFIDENCE:
        raise MemoryError("INVALID_ARGS")
    return value


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > 128:
        raise MemoryError("INVALID_ARGS")
    return value


def _fts_query(raw: str) -> str:
    """Quote every whitespace token for FTS5 MATCH (operators become literals)."""
    tokens = [token for token in raw.split() if token]
    return " ".join('"' + token.replace('"', '""') + '"' for token in tokens)


def _as_row(row: Any) -> dict[str, Any]:
    return {key: row[key] for key in ROW_KEYS}


class MemoryStore:
    """One seam over ``project_memories`` + ``project_memories_fts``."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        settings: Any = None,
        repository: Any = None,
    ) -> None:
        self._conn = connection
        self._settings = settings
        self._repository = repository

    # -- transactions -----------------------------------------------------

    def _write(self, fn: Callable[[sqlite3.Connection], Any]) -> Any:
        if self._repository is not None:
            return self._repository.write_tx(fn)
        conn = self._conn
        if conn.in_transaction:
            raise RuntimeError(
                "MemoryStore requires an idle caller connection; "
                "commit or roll back the open transaction first"
            )
        conn.execute("BEGIN IMMEDIATE")
        try:
            result = fn(conn)
            conn.commit()
            return result
        except BaseException:
            conn.rollback()
            raise

    # -- TTL sweep (AC-3) -------------------------------------------------

    def sweep(self, project_id: str | None = None) -> int:
        """Mark due ``active`` rows ``expired`` (rows are kept, never deleted)."""
        now = _now()
        if project_id is None:
            probe = self._conn.execute(
                "SELECT 1 FROM project_memories WHERE status='active'"
                " AND expires_at IS NOT NULL AND expires_at <= ? LIMIT 1",
                (now,),
            ).fetchone()
        else:
            probe = self._conn.execute(
                "SELECT 1 FROM project_memories WHERE project_id = ? AND status='active'"
                " AND expires_at IS NOT NULL AND expires_at <= ? LIMIT 1",
                (project_id, now),
            ).fetchone()
        if probe is None:
            return 0

        if project_id is None:
            def _do(conn: sqlite3.Connection) -> int:
                cur = conn.execute(
                    "UPDATE project_memories SET status='expired', updated_at=?"
                    " WHERE status='active' AND expires_at IS NOT NULL AND expires_at <= ?",
                    (now, now),
                )
                return int(cur.rowcount)
        else:
            def _do(conn: sqlite3.Connection) -> int:
                cur = conn.execute(
                    "UPDATE project_memories SET status='expired', updated_at=?"
                    " WHERE project_id = ? AND status='active'"
                    " AND expires_at IS NOT NULL AND expires_at <= ?",
                    (now, project_id, now),
                )
                return int(cur.rowcount)
        return self._write(_do)

    # -- create (AC-1, AC-2, AC-4, AC-5, AC-7) ----------------------------

    def create(
        self,
        project_id: str,
        kind: Any,
        content: Any,
        *,
        confidence: Any = DEFAULT_CONFIDENCE,
        expires_at: Any = None,
        provenance: Any = None,
        source_kind: Any = "manual",
        source_id: Any = None,
        supersedes: Any = None,
    ) -> tuple[dict[str, Any], bool]:
        """Insert one memory or return the active duplicate (``created=False``)."""
        if not isinstance(project_id, str) or not project_id:
            raise MemoryError("INVALID_ARGS")
        if not isinstance(kind, str) or kind not in KINDS:
            raise MemoryError("INVALID_ARGS")
        raw_content = _content(content)
        conf = _confidence(confidence)
        expiry = _normalize_expiry(expires_at)
        prov_json = _provenance_json(provenance)
        if not isinstance(source_kind, str) or not _LOGICAL_ID.match(source_kind or ""):
            raise MemoryError("INVALID_ARGS")
        source = _optional_text(source_id)
        target_id = _optional_text(supersedes)

        masked = mask(raw_content)
        stored = masked.strip()
        if not stored:
            raise MemoryError("INVALID_ARGS")
        fingerprint = hashlib.sha256(stored.encode("utf-8")).hexdigest()
        now = _now()
        memory_id = "mem-" + uuid.uuid4().hex

        def _do(conn: sqlite3.Connection) -> tuple[dict[str, Any], bool]:
            if target_id is not None:
                target = conn.execute(
                    "SELECT id, status, expires_at FROM project_memories"
                    " WHERE id = ? AND project_id = ?",
                    (target_id, project_id),
                ).fetchone()
                if target is None:
                    raise MemoryError("NOT_FOUND")
                due = target["expires_at"] is not None and target["expires_at"] <= now
                if target["status"] != "active" or due:
                    raise MemoryError("CONFLICT")
            existing = conn.execute(
                "SELECT * FROM project_memories WHERE project_id = ? AND fingerprint = ?"
                " AND status = 'active'",
                (project_id, fingerprint),
            ).fetchone()
            if existing is not None:
                return _as_row(existing), False
            try:
                conn.execute(
                    "INSERT INTO project_memories (id, project_id, kind, content,"
                    " fingerprint, source_kind, provenance_json, created_at, updated_at,"
                    " status, superseded_by, expires_at, confidence, source_id,"
                    " use_count, last_used_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', NULL, ?, ?, ?, 0, NULL)",
                    (
                        memory_id,
                        project_id,
                        kind,
                        stored,
                        fingerprint,
                        source_kind,
                        prov_json,
                        now,
                        now,
                        expiry,
                        conf,
                        source,
                    ),
                )
                conn.execute(
                    "INSERT INTO project_memories_fts (memory_id, project_id, content)"
                    " VALUES (?, ?, ?)",
                    (memory_id, project_id, stored),
                )
            except sqlite3.IntegrityError:
                # Lost a race on ``ux_pm_active``: the active row is the answer.
                existing = conn.execute(
                    "SELECT * FROM project_memories WHERE project_id = ?"
                    " AND fingerprint = ? AND status = 'active'",
                    (project_id, fingerprint),
                ).fetchone()
                if existing is not None:
                    return _as_row(existing), False
                raise
            if target_id is not None:
                conn.execute(
                    "UPDATE project_memories SET status='superseded', superseded_by=?,"
                    " updated_at=? WHERE id = ? AND project_id = ?",
                    (memory_id, now, target_id, project_id),
                )
            row = conn.execute(
                "SELECT * FROM project_memories WHERE id = ?", (memory_id,)
            ).fetchone()
            return _as_row(row), True

        row, created = self._write(_do)
        return mask_value(row), created

    # -- list (AC-7) ------------------------------------------------------

    def list(
        self,
        project_id: str,
        *,
        kind: str | None = None,
        q: str | None = None,
    ) -> list[dict[str, Any]]:
        if not isinstance(project_id, str) or not project_id:
            raise MemoryError("INVALID_ARGS")
        if kind is not None and (not isinstance(kind, str) or kind not in KINDS):
            raise MemoryError("INVALID_ARGS")
        if q is not None and not isinstance(q, str):
            raise MemoryError("INVALID_ARGS")
        self.sweep(project_id)
        if q is not None and q.strip():
            match = _fts_query(q)
            if not match:
                return []
            sql = (
                "SELECT m.* FROM project_memories_fts"
                " JOIN project_memories m ON m.id = project_memories_fts.memory_id"
                " WHERE project_memories_fts MATCH ?"
                " AND project_memories_fts.project_id = ? AND m.project_id = ?"
            )
            params: list[Any] = [match, project_id, project_id]
            if kind is not None:
                sql += " AND m.kind = ?"
                params.append(kind)
            sql += (
                " ORDER BY bm25(project_memories_fts) ASC, m.confidence DESC,"
                " m.updated_at DESC, m.id ASC"
            )
            try:
                rows = self._conn.execute(sql, tuple(params)).fetchall()
            except sqlite3.OperationalError:
                raise MemoryError("INVALID_ARGS") from None
        else:
            sql = "SELECT * FROM project_memories WHERE project_id = ?"
            params = [project_id]
            if kind is not None:
                sql += " AND kind = ?"
                params.append(kind)
            sql += " ORDER BY updated_at DESC, id ASC"
            rows = self._conn.execute(sql, tuple(params)).fetchall()
        return [mask_value(_as_row(row)) for row in rows]

    # -- delete (AC-7) ----------------------------------------------------

    def get(self, memory_id: str) -> dict[str, Any] | None:
        """Return one memory row (masked) or ``None``; read-only, no sweep."""
        if not isinstance(memory_id, str) or not memory_id:
            raise MemoryError("INVALID_ARGS")
        row = self._conn.execute(
            "SELECT * FROM project_memories WHERE id = ?", (memory_id,)
        ).fetchone()
        return None if row is None else mask_value(_as_row(row))

    def delete(self, memory_id: str, project_id: str | None = None) -> dict[str, Any]:
        if not isinstance(memory_id, str) or not memory_id:
            raise MemoryError("INVALID_ARGS")

        def _do(conn: sqlite3.Connection) -> dict[str, Any]:
            sql = "SELECT id, project_id FROM project_memories WHERE id = ?"
            params: list[Any] = [memory_id]
            if project_id:
                sql += " AND project_id = ?"
                params.append(project_id)
            row = conn.execute(sql, tuple(params)).fetchone()
            if row is None:
                raise MemoryError("NOT_FOUND")
            # Null any self-reference first so the hard DELETE never trips the
            # superseded_by foreign key, even before ON DELETE SET NULL runs.
            conn.execute(
                "UPDATE project_memories SET superseded_by = NULL WHERE superseded_by = ?",
                (memory_id,),
            )
            conn.execute(
                "DELETE FROM project_memories_fts WHERE memory_id = ?", (memory_id,)
            )
            conn.execute("DELETE FROM project_memories WHERE id = ?", (memory_id,))
            return {"deleted": True, "id": memory_id}

        return self._write(_do)

    # -- feedback (AC-9) --------------------------------------------------

    def feedback(
        self, memory_id: str, helpful: Any, project_id: str | None = None
    ) -> dict[str, Any]:
        if not isinstance(memory_id, str) or not memory_id:
            raise MemoryError("INVALID_ARGS")
        if not isinstance(helpful, bool):
            raise MemoryError("INVALID_ARGS")
        now = _now()

        def _do(conn: sqlite3.Connection) -> dict[str, Any]:
            sql = "SELECT * FROM project_memories WHERE id = ?"
            params: list[Any] = [memory_id]
            if project_id:
                sql += " AND project_id = ?"
                params.append(project_id)
            row = conn.execute(sql, tuple(params)).fetchone()
            if row is None:
                raise MemoryError("NOT_FOUND")
            confidence = int(row["confidence"]) + (1 if helpful else -1)
            confidence = max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, confidence))
            use_count = int(row["use_count"]) + (1 if helpful else 0)
            last_used = now if helpful else row["last_used_at"]
            conn.execute(
                "UPDATE project_memories SET confidence = ?, use_count = ?,"
                " last_used_at = ?, updated_at = ? WHERE id = ?",
                (confidence, use_count, last_used, now, memory_id),
            )
            updated = conn.execute(
                "SELECT * FROM project_memories WHERE id = ?", (memory_id,)
            ).fetchone()
            return _as_row(updated)

        return mask_value(self._write(_do))


def sweep(connection: sqlite3.Connection, project_id: str | None = None) -> int:
    """Module-level convenience for the TTL sweep (AC-3)."""
    return MemoryStore(connection).sweep(project_id)


__all__ = [
    "DEFAULT_CONFIDENCE",
    "KINDS",
    "MAX_CONFIDENCE",
    "MAX_CONTENT_CHARS",
    "MIN_CONFIDENCE",
    "MemoryStore",
    "ROW_KEYS",
    "sweep",
]
