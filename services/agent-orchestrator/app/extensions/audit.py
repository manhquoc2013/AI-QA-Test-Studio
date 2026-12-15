"""Append-only plugin audit writer — one row per state change, fail-closed.

C4 of the M-014 design plan (ADR-011). Every row goes through the single writer
thread (``Repository.write_tx``), so the log is serialized with the rest of the
database and a concurrent plugin cannot interleave a half-written decision.

Three rules the rest of the runtime depends on:

* **masked + bounded detail** — ``detail`` passes ``SecretMasker`` and is cut at
  512 characters, so an audit line can never become a leak channel (T-01);
* **re-entrancy is a bug, not a deadlock** — calling the writer from inside the
  writer thread (a plugin hook invoked during a write) raises
  ``AuditWriterReentered`` immediately instead of blocking the queue forever;
* **fail closed** — a write that does not commit raises ``AuditWriteFailed``;
  callers must refuse the action rather than run it unwritten (T-10).
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from app.security.secret_masker import mask_value

#: The closed ``plugin_audit.event`` enum (ADR-011).
EVENTS = frozenset({"loaded", "rejected", "override", "deny", "restart", "failed"})
#: Events a re-run of the same load must NOT duplicate (ADR-009 dedupe by key).
DEDUPED_EVENTS = frozenset({"loaded", "override", "rejected"})
KINDS = frozenset({"rule", "skill", "mcp"})
LEVELS = frozenset({"builtin", "workspace", "project"})
#: Two triggers guard the log; the writer verifies them at load time.
TRIGGERS = frozenset({"plugin_audit_no_update", "plugin_audit_no_delete"})
MAX_DETAIL_CHARS = 512
WRITER_THREAD_NAME = "storage-single-writer"

_COLUMNS = (
    "plugin_id",
    "plugin_version",
    "event",
    "level",
    "kind",
    "target",
    "decision",
    "detail",
    "project_id",
    "manifest_sha256",
    "actor",
    "at",
)


class AuditWriterReentered(RuntimeError):
    """The audit writer was called from the writer thread it delegates to."""


class AuditWriteFailed(RuntimeError):
    """The row did not commit; the caller must refuse the guarded action."""


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _render_detail(detail: Any) -> Optional[str]:
    """Mask every value, serialize, then bound — the order keeps a truncated
    secret from ever reaching the log."""
    if detail is None:
        return None
    if isinstance(detail, dict):
        masked: Any = {str(key): mask_value(value) for key, value in detail.items()}
    elif isinstance(detail, str):
        masked = mask_value(detail)
    else:
        masked = mask_value(detail)
    text = masked if isinstance(masked, str) else json.dumps(masked, sort_keys=True, default=str)
    return text[:MAX_DETAIL_CHARS]


def _require(value: Optional[str], allowed: frozenset[str], field: str) -> Optional[str]:
    if value is None:
        return None
    if value not in allowed:  # pragma: no cover - programmer error, not user input
        raise ValueError(f"{field} {value!r} is outside the closed enum")
    return value


class PluginAuditWriter:
    """Writes ``plugin_audit`` rows through the repository's single writer."""

    def __init__(self, write_tx: Callable[[Callable[[Any], Any]], Any]) -> None:
        self._write_tx = write_tx

    # -- public seam ------------------------------------------------------

    def append(
        self,
        event: str,
        level: Optional[str],
        kind: Optional[str],
        plugin_id: Optional[str],
        target: Optional[str],
        decision: Optional[str],
        *,
        plugin_version: Optional[str] = None,
        detail: Any = None,
        project_id: Optional[str] = None,
        manifest_sha256: Optional[str] = None,
        actor: str = "system:loader",
    ) -> None:
        """Write exactly one row; raises rather than returning a failure."""
        self._insert(
            event=event,
            level=_require(level, LEVELS, "level"),
            kind=_require(kind, KINDS, "kind"),
            plugin_id=plugin_id,
            target=target,
            decision=decision,
            plugin_version=plugin_version,
            detail=detail,
            project_id=project_id,
            manifest_sha256=manifest_sha256,
            actor=actor,
        )

    def append_once(
        self,
        event: str,
        level: Optional[str],
        kind: Optional[str],
        plugin_id: Optional[str],
        target: Optional[str],
        decision: Optional[str],
        *,
        plugin_version: Optional[str] = None,
        detail: Any = None,
        project_id: Optional[str] = None,
        manifest_sha256: Optional[str] = None,
        actor: str = "system:loader",
    ) -> bool:
        """Idempotent variant for load-time events: a re-run writes no duplicate.

        The key is ``(event, level, kind, plugin_id, plugin_version,
        manifest_sha256, project_id, target)`` — the same manifest at the same
        level with the same bytes is the same fact. The full identity is matched
        in SQL, so an interleaved rejection for another target cannot make the
        first one look new again (M-18). Events outside ``DEDUPED_EVENTS`` (a
        denial, a restart) always append: those are per-action facts, not state.
        """
        if event not in DEDUPED_EVENTS:
            self.append(
                event,
                level,
                kind,
                plugin_id,
                target,
                decision,
                plugin_version=plugin_version,
                detail=detail,
                project_id=project_id,
                manifest_sha256=manifest_sha256,
                actor=actor,
            )
            return True
        return bool(
            self._insert(
                event=event,
                level=_require(level, LEVELS, "level"),
                kind=_require(kind, KINDS, "kind"),
                plugin_id=plugin_id,
                target=target,
                decision=decision,
                plugin_version=plugin_version,
                detail=detail,
                project_id=project_id,
                manifest_sha256=manifest_sha256,
                actor=actor,
                dedupe=True,
            )
        )

    def verify_triggers(self) -> bool:
        """Both append-only triggers present? A missing one is a fail-closed state."""
        names = {
            row[0]
            for row in self._run(
                lambda conn: conn.execute(
                    "SELECT name FROM sqlite_master"
                    " WHERE type = 'trigger' AND tbl_name = 'plugin_audit'"
                ).fetchall()
            )
        }
        return TRIGGERS <= names

    # -- internals --------------------------------------------------------

    def _run(self, fn: Callable[[Any], Any]) -> Any:
        if threading.current_thread().name == WRITER_THREAD_NAME:
            raise AuditWriterReentered(
                "plugin audit write from the single-writer thread would deadlock"
            )
        try:
            return self._write_tx(fn)
        except AuditWriterReentered:
            raise
        except Exception as exc:  # closed queue, aborted trigger, disk error …
            raise AuditWriteFailed(f"plugin_audit write failed: {exc}") from exc

    def _insert(
        self,
        *,
        event: str,
        level: Optional[str],
        kind: Optional[str],
        plugin_id: Optional[str],
        target: Optional[str],
        decision: Optional[str],
        plugin_version: Optional[str],
        detail: Any,
        project_id: Optional[str],
        manifest_sha256: Optional[str],
        actor: str,
        dedupe: bool = False,
    ) -> Optional[int]:
        _require(event, EVENTS, "event")
        row = (
            plugin_id,
            plugin_version,
            event,
            level,
            kind,
            target,
            decision,
            _render_detail(detail),
            project_id,
            manifest_sha256,
            actor,
            _utcnow(),
        )
        placeholders = ", ".join("?" for _ in _COLUMNS)
        columns = ", ".join(_COLUMNS)
        statement = f"INSERT INTO plugin_audit ({columns}) VALUES ({placeholders})"

        def _op(conn: Any) -> Optional[int]:
            if dedupe:
                existing = conn.execute(
                    "SELECT 1 FROM plugin_audit"
                    " WHERE event = ? AND plugin_id IS ? AND level IS ? AND kind IS ?"
                    " AND plugin_version IS ? AND manifest_sha256 IS ?"
                    " AND project_id IS ? AND target IS ? LIMIT 1",
                    (
                        event,
                        plugin_id,
                        level,
                        kind,
                        plugin_version,
                        manifest_sha256,
                        project_id,
                        target,
                    ),
                ).fetchone()
                if existing is not None:
                    return None
            cursor = conn.execute(statement, row)
            return int(cursor.lastrowid or 0)

        return self._run(_op)
