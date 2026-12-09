"""Row-level SQL for accounts and leases (F-043), always inside a write txn.

Exclusivity is the ``one_live_lease`` partial index — not a caller check — so a
race between two workers surfaces as an ``IntegrityError`` the service retries,
never as two holders on one account.
"""
from __future__ import annotations

from typing import Any

ACCOUNT_COLUMNS = ("account_id", "persona_ref", "environment", "secret_ref", "status")
LEASE_COLUMNS = (
    "lease_id",
    "account_id",
    "holder_id",
    "status",
    "acquired_at",
    "expires_at",
    "heartbeat_at",
    "lease_ttl_s",
    "released_at",
    "revoke_reason",
)


class LeaseRepository:
    def __init__(self, conn: Any) -> None:
        self._conn = conn

    def reclaim_expired(self, now: str, heartbeat_horizon: str) -> int:
        cursor = self._conn.execute(
            "UPDATE account_leases SET status = 'EXPIRED'"
            " WHERE status = 'LEASED' AND (expires_at <= ? OR heartbeat_at <= ?)",
            (now, heartbeat_horizon),
        )
        return int(cursor.rowcount)

    def free_account(self, pool: str) -> Any:
        return self._conn.execute(
            f"SELECT {', '.join('a.' + column for column in ACCOUNT_COLUMNS)} FROM accounts a"
            " WHERE a.status = 'ACTIVE' AND a.environment = ?"
            " AND NOT EXISTS (SELECT 1 FROM account_leases l"
            "  WHERE l.account_id = a.account_id AND l.status = 'LEASED')"
            " ORDER BY a.account_id LIMIT 1",
            (pool,),
        ).fetchone()

    def insert_lease(self, row: tuple[Any, ...]) -> None:
        columns = LEASE_COLUMNS[: len(row)]
        self._conn.execute(
            f"INSERT INTO account_leases ({', '.join(columns)})"
            f" VALUES ({', '.join('?' for _ in columns)})",
            row,
        )

    def lease(self, lease_id: str) -> Any:
        return self._conn.execute(
            f"SELECT {', '.join(LEASE_COLUMNS)} FROM account_leases WHERE lease_id = ?",
            (lease_id,),
        ).fetchone()

    def mark_released(self, lease_id: str, released_at: str) -> None:
        self._conn.execute(
            "UPDATE account_leases SET status = 'RELEASED', released_at = ? WHERE lease_id = ?",
            (released_at, lease_id),
        )

    def mark_revoked(self, lease_id: str, reason: str) -> None:
        self._conn.execute(
            "UPDATE account_leases SET status = 'REVOKED', revoke_reason = ? WHERE lease_id = ?",
            (reason, lease_id),
        )

    def touch(self, lease_id: str, heartbeat_at: str, expires_at: str) -> None:
        self._conn.execute(
            "UPDATE account_leases SET heartbeat_at = ?, expires_at = ? WHERE lease_id = ?",
            (heartbeat_at, expires_at, lease_id),
        )

    def account(self, account_id: str) -> Any:
        return self._conn.execute(
            f"SELECT {', '.join(ACCOUNT_COLUMNS)} FROM accounts WHERE account_id = ?",
            (account_id,),
        ).fetchone()
