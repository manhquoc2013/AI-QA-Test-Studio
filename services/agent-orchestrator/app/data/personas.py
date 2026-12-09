"""Persona store (F-041 / AC-6): idempotent upsert, refs only, never a value.

``PersonaStore`` lives beside the binding pass because a contract's
``persona_ref`` is only resolvable through it. A persona row keeps the
``secret_ref`` pointer; the value stays in the environment or keyring and is
read in-process by :func:`app.security.secrets.resolve_secret`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.test_data import InvalidDataContractError, SecretLiteralRefusedError
from app.security.secrets import InvalidSecretRefError, parse_secret_ref

_PERSONA_COLUMNS = (
    "persona_key",
    "display_name",
    "tenant",
    "environment",
    "roles_json",
    "secret_ref",
    "version",
)
_CONTENT_FIELDS = ("display_name", "tenant", "environment", "roles", "secret_ref")


class PersonaRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    persona_key: str
    display_name: str = ""
    tenant: str = ""
    environment: str = ""
    roles: list[str] = Field(default_factory=list)
    secret_ref: str
    version: int = 1


def _persona_record(persona: Any) -> PersonaRecord:
    payload: dict[str, Any] | None = dict(persona) if isinstance(persona, Mapping) else None
    if payload is None:
        dump = getattr(persona, "model_dump", None)
        if callable(dump):
            dumped: Any = dump()
            payload = {str(k): v for k, v in dict(dumped).items()}
        else:
            payload = dict(vars(persona))
    if not str(payload.get("persona_key") or "").strip():
        raise InvalidDataContractError("persona_key must not be empty")
    ref = str(payload.get("secret_ref") or "").strip()
    try:
        parse_secret_ref(ref)
    except InvalidSecretRefError as exc:
        # Never echo the value: only the key and the fact that it is not a ref.
        raise SecretLiteralRefusedError(
            f"persona {payload.get('persona_key')!r} secret_ref must be a ref, not a value"
        ) from exc
    roles = payload.get("roles") or []
    return PersonaRecord(
        persona_key=str(payload["persona_key"]).strip(),
        display_name=str(payload.get("display_name") or ""),
        tenant=str(payload.get("tenant") or ""),
        environment=str(payload.get("environment") or ""),
        roles=[str(role) for role in roles],
        secret_ref=ref,
        version=int(payload.get("version") or 1),
    )


def _persona_from_row(row: Any) -> PersonaRecord:
    return PersonaRecord(
        persona_key=row[0],
        display_name=row[1],
        tenant=row[2],
        environment=row[3],
        roles=list(json.loads(row[4] or "[]")),
        secret_ref=row[5],
        version=int(row[6]),
    )


class PersonaStore:
    """Natural key ``persona_key``: a repeated upsert never adds a row."""

    def __init__(self, repository: Any) -> None:
        self._repository = repository

    def get(self, persona_key: str) -> PersonaRecord | None:
        row = self._repository.connection.execute(
            f"SELECT {', '.join(_PERSONA_COLUMNS)} FROM personas WHERE persona_key = ?",
            (str(persona_key).strip(),),
        ).fetchone()
        return None if row is None else _persona_from_row(row)

    def upsert(self, persona: Any) -> PersonaRecord:
        record = _persona_record(persona)
        return self._repository.write_tx(lambda conn: self._upsert(conn, record))

    def _upsert(self, conn: Any, record: PersonaRecord) -> PersonaRecord:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        row = conn.execute(
            f"SELECT {', '.join(_PERSONA_COLUMNS)} FROM personas WHERE persona_key = ?",
            (record.persona_key,),
        ).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO personas"
                " (persona_key, display_name, tenant, environment, roles_json,"
                " secret_ref, version, created_at, updated_at)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    record.persona_key,
                    record.display_name,
                    record.tenant,
                    record.environment,
                    json.dumps(record.roles, ensure_ascii=False),
                    record.secret_ref,
                    1,
                    now,
                    now,
                ),
            )
            return record.model_copy(update={"version": 1})
        existing = _persona_from_row(row)
        if all(getattr(existing, name) == getattr(record, name) for name in _CONTENT_FIELDS):
            return existing
        version = existing.version + 1
        conn.execute(
            "UPDATE personas SET display_name=?, tenant=?, environment=?, roles_json=?,"
            " secret_ref=?, version=?, updated_at=? WHERE persona_key=?",
            (
                record.display_name,
                record.tenant,
                record.environment,
                json.dumps(record.roles, ensure_ascii=False),
                record.secret_ref,
                version,
                now,
                record.persona_key,
            ),
        )
        return record.model_copy(update={"version": version})
