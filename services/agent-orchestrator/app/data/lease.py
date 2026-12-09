"""Account lease service (F-043 / AC-13..AC-17).

One account serves one holder at a time: the ``one_live_lease`` partial index is
the guarantee, this service only picks a free account, stamps a lease and maps a
lost or raced lease onto a named error. A crashed holder is reclaimed after
``GRACE_S`` seconds without a heartbeat, or the moment its TTL expires.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from app.repository.lease_repository import LeaseRepository
from app.security.secret_masker import mask

ISO = "%Y-%m-%dT%H:%M:%SZ"
GRACE_S = 120
DEFAULT_TTL_S = 900
DEFAULT_WAIT_MS = 5000
POLL_S = 0.01


class NoLeaseAvailableError(RuntimeError):
    """No free account in the pool inside the caller's wait window."""


class LeaseLostError(RuntimeError):
    """The lease expired or was reclaimed; the holder must stop working."""


class NotLeaseHolderError(PermissionError):
    """Another holder owns this lease; the call changed nothing."""


@dataclass(frozen=True)
class Lease:
    lease_id: str
    account_id: str
    holder_id: str
    status: str
    secret_ref: str = ""
    persona_ref: str = ""
    acquired_at: str = ""
    expires_at: str = ""
    heartbeat_at: str = ""
    lease_ttl_s: int = DEFAULT_TTL_S
    released_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return self.status


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(moment: datetime) -> str:
    return moment.strftime(ISO)


def _parse(value: str) -> datetime:
    return datetime.strptime(value, ISO).replace(tzinfo=timezone.utc)


class LeaseService:
    def __init__(self, repository: Any, *, grace_s: int = GRACE_S) -> None:
        self._repository = repository
        self._grace_s = grace_s

    # -- acquire ----------------------------------------------------------
    def acquire(
        self,
        pool: str,
        holder_id: str,
        ttl_s: int = DEFAULT_TTL_S,
        wait_ms: int = DEFAULT_WAIT_MS,
    ) -> Lease:
        deadline = time.monotonic() + max(wait_ms, 0) / 1000.0
        while True:
            lease = self._attempt(str(pool), str(holder_id), int(ttl_s))
            if lease is not None:
                return lease
            if time.monotonic() >= deadline:
                raise NoLeaseAvailableError(
                    f"no free account in pool {pool!r} for {holder_id!r} within {wait_ms} ms"
                )
            time.sleep(POLL_S)

    def _attempt(self, pool: str, holder_id: str, ttl_s: int) -> Lease | None:
        try:
            return self._repository.write_tx(
                lambda conn: self._acquire_once(conn, pool, holder_id, ttl_s)
            )
        except Exception as exc:  # the index refused the race: retry inside wait_ms
            message = str(exc).lower()
            if "one_live_lease" in message or "unique" in message or "locked" in message or "busy" in message:
                return None
            raise

    def _acquire_once(self, conn: Any, pool: str, holder_id: str, ttl_s: int) -> Lease | None:
        rows = LeaseRepository(conn)
        now = _now()
        rows.reclaim_expired(_stamp(now), _stamp(now - timedelta(seconds=self._grace_s)))
        account = rows.free_account(pool)
        if account is None:
            return None
        account_id, persona_ref, _environment, secret_ref, _status = account
        lease_id = "lease-" + uuid4().hex[:16]
        expires_at = _stamp(now + timedelta(seconds=ttl_s))
        stamp = _stamp(now)
        rows.insert_lease(
            (lease_id, account_id, holder_id, "LEASED", stamp, expires_at, stamp, ttl_s, None)
        )
        return Lease(
            lease_id=lease_id,
            account_id=account_id,
            holder_id=holder_id,
            status="leased",
            secret_ref=secret_ref,
            persona_ref=persona_ref,
            acquired_at=stamp,
            expires_at=expires_at,
            heartbeat_at=stamp,
            lease_ttl_s=ttl_s,
        )

    # -- renew / release --------------------------------------------------
    def _current(self, conn: Any, lease_id: str, holder_id: str) -> Any:
        row = LeaseRepository(conn).lease(str(lease_id))
        if row is None:
            raise LeaseLostError(f"lease {lease_id!r} does not exist")
        if row[2] != holder_id:
            raise NotLeaseHolderError(
                f"lease {lease_id!r} is held by another holder; nothing was changed"
            )
        return row

    def renew(self, lease_id: str, holder_id: str, ttl_s: int = 0) -> Lease:
        def op(conn: Any) -> Lease | str:
            row = self._current(conn, lease_id, holder_id)
            now = _now()
            if row[3] in ("REVOKED", "RELEASED"):
                return f"lease {lease_id!r} is {row[3].lower()}; it cannot be renewed"
            ttl = int(ttl_s or row[7])
            expired = _parse(row[5]) <= now or _parse(row[6]) <= now - timedelta(seconds=self._grace_s)
            if expired:
                # Stamp EXPIRED and COMMIT, then fail: the row must not read LEASED
                # while the holder is told the lease was reclaimed.
                conn.execute("UPDATE account_leases SET status='EXPIRED' WHERE lease_id=?", (row[0],))
                return f"lease {lease_id!r} expired and was reclaimed"
            LeaseRepository(conn).touch(row[0], _stamp(now), _stamp(now + timedelta(seconds=ttl)))
            return self._lease(row[0], row[1], row[2], "renewed", row[4], now, ttl)

        outcome = self._repository.write_tx(op)
        if isinstance(outcome, str):
            raise LeaseLostError(outcome)
        return outcome

    def revoke(self, lease_id: str, reason: str = "") -> Lease:
        """Operator escape hatch: end any live lease immediately (F-043 role table)."""

        def op(conn: Any) -> Lease | str:
            row = LeaseRepository(conn).lease(str(lease_id))
            if row is None:
                return f"lease {lease_id!r} does not exist"
            now = _now()
            if row[3] != "LEASED":
                return self._lease(row[0], row[1], row[2], "already_released", row[4], now, row[7])
            LeaseRepository(conn).mark_revoked(row[0], mask(str(reason)) or "revoked by operator")
            return self._lease(row[0], row[1], row[2], "revoked", row[4], now, row[7])

        outcome = self._repository.write_tx(op)
        if isinstance(outcome, str):
            raise LeaseLostError(outcome)
        return outcome

    def release(self, lease_id: str, holder_id: str) -> Lease:
        def op(conn: Any) -> Lease:
            row = self._current(conn, lease_id, holder_id)
            now = _now()
            if row[3] in ("EXPIRED", "REVOKED"):
                raise LeaseLostError(f"lease {lease_id!r} expired; it cannot be released")
            if row[3] == "RELEASED":
                return self._lease(row[0], row[1], row[2], "already_released", row[4], now, row[7])
            LeaseRepository(conn).mark_released(row[0], _stamp(now))
            return self._lease(row[0], row[1], row[2], "released", row[4], now, row[7])

        return self._repository.write_tx(op)

    def _lease(self, lease_id, account_id, holder_id, status, acquired_at, now, ttl_s) -> Lease:
        account = self._repository.connection.execute(
            "SELECT persona_ref, secret_ref FROM accounts WHERE account_id = ?", (account_id,)
        ).fetchone()
        return Lease(
            lease_id=lease_id,
            account_id=account_id,
            holder_id=holder_id,
            status=status,
            secret_ref=account[1] if account else "",
            persona_ref=account[0] if account else "",
            acquired_at=acquired_at,
            expires_at=_stamp(now + timedelta(seconds=int(ttl_s or DEFAULT_TTL_S))),
            heartbeat_at=_stamp(now),
            lease_ttl_s=int(ttl_s or DEFAULT_TTL_S),
        )
