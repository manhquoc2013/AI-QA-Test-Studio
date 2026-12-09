"""Account store (F-043): an account row holds a persona and a secret ref only."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict


class InvalidAccountError(ValueError):
    """The account row is incomplete or names something it cannot point at."""


class AccountRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    account_id: str
    persona_ref: str
    environment: str = "qa"
    secret_ref: str
    status: str = "ACTIVE"


def _record(payload: Mapping[str, Any] | AccountRecord) -> AccountRecord:
    from app.security.secrets import InvalidSecretRefError, parse_secret_ref

    data = payload if isinstance(payload, Mapping) else payload.model_dump()
    record = AccountRecord.model_validate(dict(data))
    try:
        parse_secret_ref(record.secret_ref)
    except InvalidSecretRefError as exc:
        raise InvalidAccountError(
            f"account {record.account_id!r} secret_ref must be a ref, not a value"
        ) from exc
    return record


class AccountStore:
    def __init__(self, repository: Any) -> None:
        self._repository = repository

    def get(self, account_id: str) -> AccountRecord | None:
        row = self._repository.connection.execute(
            "SELECT account_id, persona_ref, environment, secret_ref, status FROM accounts"
            " WHERE account_id = ?",
            (str(account_id),),
        ).fetchone()
        if row is None:
            return None
        return AccountRecord(
            account_id=row[0],
            persona_ref=row[1],
            environment=row[2],
            secret_ref=row[3],
            status=row[4],
        )

    def upsert(self, account: Mapping[str, Any] | AccountRecord) -> AccountRecord:
        record = _record(account)

        def op(conn: Any) -> AccountRecord:
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            conn.execute(
                "INSERT INTO accounts"
                " (account_id, persona_ref, environment, secret_ref, status, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?)"
                " ON CONFLICT(account_id) DO UPDATE SET"
                " persona_ref=excluded.persona_ref, environment=excluded.environment,"
                " secret_ref=excluded.secret_ref, status=excluded.status,"
                " updated_at=excluded.updated_at",
                (
                    record.account_id,
                    record.persona_ref,
                    record.environment,
                    record.secret_ref,
                    record.status,
                    now,
                    now,
                ),
            )
            return record

        return self._repository.write_tx(op)
