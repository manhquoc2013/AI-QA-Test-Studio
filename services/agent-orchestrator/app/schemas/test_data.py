"""Data-contract schema for the M-012 binding pass (F-041).

A contract is the only place a case names the data it needs: the persona, the
provider and the dataset kind. It never carries a credential value — a
``secret_ref`` is a pointer that the in-process resolver opens (F-044 / AC-19).

The schema is closed (``extra="forbid"``) and the provider list is a literal
tuple, deliberately duplicated in ``app.data.providers.base.REGISTRY``: two
independent oracles, so a fifth provider must update both plus an AC.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any, Literal, Mapping

from pydantic import BaseModel, ConfigDict, ValidationError

from app.security.secret_masker import mask

PROVIDERS: tuple[str, str, str, str] = (
    "api_seed",
    "db_fixture",
    "static_fixture",
    "generated",
)
DEFAULT_PROVIDER = "api_seed"
DEV_ONLY_PROVIDERS: tuple[str, ...] = ("db_fixture",)
DataContractStatus = Literal["BOUND", "CONTRACT_ONLY", "MISSING_CONTRACT"]

#: Fixed dump order so two renders of the same contract are byte-identical (AC-4).
_FIELD_ORDER = (
    "persona_ref",
    "provider",
    "dataset_kind",
    "dataset_key",
    "seed_key",
    "status",
    "missing_reason",
)


class InvalidDataContractError(ValueError):
    """The contract does not match the closed schema."""


class SecretLiteralRefusedError(InvalidDataContractError):
    """A contract field holds a credential literal instead of a secret ref."""


class DataContract(BaseModel):
    model_config = ConfigDict(extra="forbid")

    persona_ref: str = ""
    provider: str = DEFAULT_PROVIDER
    dataset_kind: str = ""
    dataset_key: str | None = None
    seed_key: str = ""
    status: DataContractStatus = "CONTRACT_ONLY"
    missing_reason: str | None = None


def derive_seed_key(
    case_key: Any, persona_ref: Any, provider: Any, dataset_kind: Any
) -> str:
    """BR-3: deterministic from (case_key, persona_ref, provider, dataset_kind)."""
    # Length-prefixed fields: a free-form value can never shift a "|" boundary
    # into a collision with another (persona_ref, dataset_kind) pair (security T6).
    parts = [
        str(part if part is not None else "").strip()
        for part in (case_key, persona_ref, provider, dataset_kind)
    ]
    material = "".join(f"{len(part)}:{part}" for part in parts)
    return sha256(material.encode("utf-8")).hexdigest()


def _as_mapping(payload: Any) -> dict[str, Any]:
    if isinstance(payload, DataContract):
        return payload.model_dump()
    dump = getattr(payload, "model_dump", None)
    if callable(dump):
        dumped: Any = dump()
        return {str(key): value for key, value in dict(dumped).items()}
    if isinstance(payload, Mapping):
        return {str(key): value for key, value in payload.items()}
    raise InvalidDataContractError(
        f"data contract must be a mapping, got {type(payload).__name__}"
    )


def _scan_literals(contract: DataContract) -> None:
    for name in ("persona_ref", "provider", "dataset_kind", "dataset_key", "missing_reason"):
        value = getattr(contract, name)
        if isinstance(value, str) and mask(value) != value:
            raise SecretLiteralRefusedError(
                f"data contract field {name!r} holds a credential literal;"
                " use a secret_ref instead"
            )


def _check_provider(contract: DataContract) -> None:
    if contract.provider not in PROVIDERS:
        raise InvalidDataContractError(
            f"unknown provider {contract.provider!r}; expected one of {list(PROVIDERS)}"
        )


def normalise_contract(payload: Any, *, require_persona: bool = False) -> DataContract:
    """Validate a contract; the binder's entry, where persona may still be open."""
    try:
        contract = DataContract.model_validate(_as_mapping(payload))
    except ValidationError as exc:
        raise InvalidDataContractError(
            f"invalid data contract: {exc.errors(include_url=False)}"
        ) from exc
    _scan_literals(contract)
    _check_provider(contract)
    if require_persona and not contract.persona_ref.strip():
        raise InvalidDataContractError("data contract persona_ref must not be empty")
    return contract


def validate_data_contract(payload: Any) -> DataContract:
    """Public entry: the closed schema plus the non-empty persona rule."""
    return normalise_contract(payload, require_persona=True)


def contract_dict(contract: DataContract) -> dict[str, Any]:
    """Dump in the fixed field order declared above."""
    dumped = contract.model_dump()
    return {name: dumped.get(name) for name in _FIELD_ORDER}
