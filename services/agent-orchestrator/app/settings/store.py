"""Audited settings store (M-015 / F-056): the one write path.

One ``Repository.write_tx`` per change: the revision precondition, the row upsert
(or delete) and its audit row share one ``BEGIN IMMEDIATE`` ... COMMIT, so a
refused or failed change leaves neither a row nor an audit entry behind.
``settings.changed`` is published after the commit returns — never from inside
the transaction, and never for a change that rolled back.

The actor is stamped here, not read from the request (TM-6); the module never
resolves a secret, it stores and returns the ref.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.settings.registry import (
    SettingValueError,
    UnknownSettingKey,
    canonical_json,
    mask_ref,
    validate as validate_value,
)
from app.settings.resolve import (
    check_scope,
    explain as explain_key,
    resolve as resolve_key,
    resolve_all as resolve_ladder,
)

_LOGGER = logging.getLogger(__name__)

#: The only actor this service can honestly name; there is no wire field for it.
DEFAULT_ACTOR = "local:operator"
#: One audit page; the route caps a caller's ``limit`` at the same ceiling.
MAX_AUDIT_LIMIT = 200


class StaleRevision(Exception):
    """``if_revision`` did not match the stored revision (409 on the wire)."""

    def __init__(self, current_revision: int) -> None:
        self.current_revision = current_revision
        self.etag = f'"{current_revision}"'
        super().__init__(f"stale revision: current is {current_revision}")


class MissingRow(Exception):
    """DELETE on a row that does not exist (404 on the wire)."""

    def __init__(self, key: str, scope: str, scope_id: str) -> None:
        self.key = key
        self.scope = scope
        self.scope_id = scope_id
        super().__init__(f"no stored value for {key!r} at {scope}/{scope_id}")


@dataclass(frozen=True)
class WriteResult:
    """What one accepted change is: the new revision and its ETag."""

    key: str
    scope: str
    scope_id: str
    revision: int
    etag: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "scope": self.scope,
            "scope_id": self.scope_id,
            "revision": self.revision,
            "etag": self.etag,
        }


class SettingsStore:
    """Read-through resolve plus the audited write path over one repository."""

    def __init__(self, repository: Any, catalog: Any, events: Any = None) -> None:
        self._repository = repository
        self._catalog = catalog
        self._events = events

    # -- reads (never queued; the caller's connection) ----------------------

    def resolve_all(
        self, *, scope: str, scope_id: Any = "", key: str | None = None
    ) -> list[Any]:
        return resolve_ladder(self._catalog, self._connection(), scope, scope_id, key=key)

    def resolve(self, *, key: str, scope: str, scope_id: Any = "") -> Any:
        return resolve_key(self._catalog, self._connection(), key, scope, scope_id)

    def explain(self, *, key: str, scope: str, scope_id: Any = "") -> Any:
        return explain_key(self._catalog, self._connection(), key, scope, scope_id)

    def audit(
        self,
        *,
        key: str | None = None,
        scope: str | None = None,
        scope_id: str | None = None,
        before: int | None = None,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int | None]:
        """One page of the append-only log, newest first, secret values masked."""
        clauses: list[str] = []
        params: list[Any] = []
        if key is not None:
            clauses.append("key = ?")
            params.append(key)
        if scope is not None:
            clauses.append("scope = ?")
            params.append(scope)
        if scope_id is not None:
            clauses.append("scope_id = ?")
            params.append(scope_id)
        if before is not None:
            clauses.append("id < ?")
            params.append(int(before))
        sql = (
            "SELECT id, key, scope, scope_id, revision, old_value_json,"
            " new_value_json, actor, at FROM app_settings_audit"
        )
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        rows = self._connection().execute(sql, params).fetchall()
        items = [self._audit_item(row) for row in rows]
        next_before = items[-1]["id"] if len(items) == limit else None
        return items, next_before

    def validate(
        self, *, key: str, scope: str, scope_id: Any = "", value: Any
    ) -> tuple[bool, list[dict[str, Any]], Any]:
        """Dry run: 422-worthy facts raise, an invalid value is reported inline."""
        spec = self._catalog.get(key)
        ctx = check_scope(self._connection(), scope, scope_id)
        _require_scope(spec, ctx.scope)
        try:
            normalized = validate_value(spec, value)
        except SettingValueError as exc:
            return False, [exc.as_dict()], None
        return True, [], normalized

    # -- writes (one transaction each, on the writer thread) ----------------

    def record_audit(
        self,
        *,
        key: str,
        scope: str,
        scope_id: str = "",
        revision: int = 0,
        old_value: Any = None,
        new_value: Any = None,
        actor: str = "system:prompt-registry",
    ) -> None:
        """Append one ``app_settings_audit`` row only (M-028 / F-095 fallback).

        No ``app_settings`` row is written, no revision moves and no
        ``settings.changed`` event is published — the key must still be declared
        in the catalog.
        """
        self._catalog.get(key)

        def _tx(conn: Any) -> None:
            ctx = check_scope(conn, scope, scope_id)
            conn.execute(
                "INSERT INTO app_settings_audit"
                " (key, scope, scope_id, revision, old_value_json, new_value_json, actor)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    key,
                    ctx.scope,
                    ctx.scope_id,
                    int(revision or 0),
                    None
                    if old_value is None
                    else json.dumps(old_value, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
                    None
                    if new_value is None
                    else json.dumps(new_value, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
                    actor,
                ),
            )

        self._repository.write_tx(_tx)

    def put(
        self,
        *,
        key: str,
        scope: str,
        scope_id: Any = "",
        value: Any,
        if_revision: Any,
        actor: str = DEFAULT_ACTOR,
    ) -> WriteResult:
        """Upsert ``value`` at ``(scope, scope_id)`` against ``if_revision``."""
        # F-054-AC-4: an unregistered key is refused BEFORE a transaction exists.
        # The in-transaction lookup below stays the authority, so nothing can be
        # smuggled in between; the catalog is immutable at runtime, so this
        # pre-check cannot go stale.
        self._catalog.get(key)
        wanted = _revision_argument(if_revision)

        def _tx(conn: Any) -> WriteResult:
            spec = self._catalog.get(key)
            ctx = check_scope(conn, scope, scope_id)
            _require_scope(spec, ctx.scope)
            normalized = validate_value(spec, value)
            value_json = canonical_json(normalized)
            current = conn.execute(
                "SELECT revision, value_json FROM app_settings"
                " WHERE key = ? AND scope = ? AND scope_id = ?",
                (spec.key, ctx.scope, ctx.scope_id),
            ).fetchone()
            current_revision = int(current[0]) if current is not None else 0
            if wanted != current_revision:
                raise StaleRevision(current_revision)
            revision = current_revision + 1
            now = _now()
            conn.execute(
                "INSERT INTO app_settings"
                " (key, scope, scope_id, value_json, revision, updated_at, updated_by)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(key, scope, scope_id) DO UPDATE SET"
                " value_json = excluded.value_json, revision = excluded.revision,"
                " updated_at = excluded.updated_at, updated_by = excluded.updated_by",
                (spec.key, ctx.scope, ctx.scope_id, value_json, revision, now, actor),
            )
            conn.execute(
                "INSERT INTO app_settings_audit"
                " (key, scope, scope_id, revision, old_value_json, new_value_json, actor)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    spec.key,
                    ctx.scope,
                    ctx.scope_id,
                    revision,
                    current[1] if current is not None else None,
                    value_json,
                    actor,
                ),
            )
            return WriteResult(spec.key, ctx.scope, ctx.scope_id, revision, f'"{revision}"')

        result = self._repository.write_tx(_tx)
        self._publish(result)
        return result

    def delete(
        self,
        *,
        key: str,
        scope: str,
        scope_id: Any = "",
        if_revision: Any,
        actor: str = DEFAULT_ACTOR,
    ) -> int:
        """Drop the stored value; an absent row is a 404, not a silent success."""
        self._catalog.get(key)  # F-054-AC-4: refuse before any transaction opens
        wanted = None if if_revision is None else _revision_argument(if_revision)
        captured: dict[str, Any] = {}

        def _tx(conn: Any) -> int:
            spec = self._catalog.get(key)
            ctx = check_scope(conn, scope, scope_id)
            captured.update(scope=ctx.scope, scope_id=ctx.scope_id)
            row = conn.execute(
                "SELECT revision, value_json FROM app_settings"
                " WHERE key = ? AND scope = ? AND scope_id = ?",
                (spec.key, ctx.scope, ctx.scope_id),
            ).fetchone()
            if row is None:
                raise MissingRow(spec.key, ctx.scope, ctx.scope_id)
            revision = int(row[0])
            if wanted is not None and wanted != revision:
                raise StaleRevision(revision)
            conn.execute(
                "DELETE FROM app_settings WHERE key = ? AND scope = ? AND scope_id = ?",
                (spec.key, ctx.scope, ctx.scope_id),
            )
            conn.execute(
                "INSERT INTO app_settings_audit"
                " (key, scope, scope_id, revision, old_value_json, new_value_json, actor)"
                " VALUES (?, ?, ?, ?, ?, NULL, ?)",
                (spec.key, ctx.scope, ctx.scope_id, revision, row[1], actor),
            )
            return revision

        revision = self._repository.write_tx(_tx)
        self._publish(
            WriteResult(
                key=key,
                scope=captured["scope"],
                scope_id=captured["scope_id"],
                revision=revision,
                etag=f'"{revision}"',
            )
        )
        return revision

    # -- internals ---------------------------------------------------------

    def _connection(self) -> Any:
        return self._repository.connection

    def _publish(self, result: WriteResult) -> None:
        """Announce a committed change; a bus failure never undoes the commit."""
        if self._events is None:
            return
        try:
            self._events.publish(
                "settings.changed",
                {
                    "key": result.key,
                    "scope": result.scope,
                    "scope_id": result.scope_id,
                    "revision": result.revision,
                },
            )
        except Exception:  # pragma: no cover - the bus never fails a committed write
            _LOGGER.warning("settings.changed publish failed for %s", result.key, exc_info=True)

    def _audit_item(self, row: Any) -> dict[str, Any]:
        try:
            secret = bool(self._catalog.get(row[1]).secret)
        except UnknownSettingKey:
            secret = False
        old_value = _decode(row[5]) if row[5] is not None else None
        new_value = _decode(row[6]) if row[6] is not None else None
        if secret:
            old_value = mask_ref(old_value) if old_value is not None else None
            new_value = mask_ref(new_value) if new_value is not None else None
        return {
            "id": row[0],
            "key": row[1],
            "scope": row[2],
            "scope_id": row[3],
            "revision": row[4],
            "old_value": old_value,
            "new_value": new_value,
            "actor": row[7],
            "at": row[8],
        }


def _require_scope(spec: Any, scope: str) -> None:
    if scope in spec.allowed_scopes:
        return
    raise SettingValueError(
        "scope_not_allowed",
        f"{spec.key}: scope {scope!r} is not allowed here;"
        f" allowed {list(spec.allowed_scopes)}",
        key=spec.key,
        field="scope",
        scope=scope,
        expected=", ".join(spec.allowed_scopes),
        allowed=list(spec.allowed_scopes),
    )


def _revision_argument(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise SettingValueError(
            "invalid_type",
            f"expected if_revision >= 0, got {value!r}",
            field="if_revision",
            expected="int >= 0",
        )
    return value


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _decode(text: Any) -> Any:
    return json.loads(text)
