"""Provider registry and the dataset service (F-042 / AC-7..AC-12).

The service owns the policy the providers must not: capability is checked before
a backend is ever called, rows are scanned for credential literals before the
``datasets`` row is written, and one natural key ``(provider, dataset_kind,
seed_key)`` maps to one row so a repeat provision is a reuse, never a duplicate.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any, Mapping

from app.data.providers.api_seed import ApiSeedProvider
from app.data.providers.base import (
    Dataset,
    LeakedDatasetError,
    ProviderNotAllowedError,
    ProviderSecretRefusedError,
    TeardownReceipt,
    UnknownProviderError,
    get_provider,  # noqa: F401 — public re-export of the provider registry lookup
)
from app.data.providers.db_fixture import DbFixtureProvider
from app.data.providers.generated import GeneratedProvider
from app.data.providers.static_fixture import StaticFixtureProvider
from app.security.secret_masker import mask, mask_value

from app.data.providers import base as _base

REGISTRY: dict[str, Any] = {
    "api_seed": ApiSeedProvider(),
    "db_fixture": DbFixtureProvider(),
    "static_fixture": StaticFixtureProvider(),
    "generated": GeneratedProvider(),
}
_base.REGISTRY = REGISTRY

WRAPPED_ROW_KEYS = ("rows", "secret_refs")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def dataset_key_for(provider: str, dataset_kind: str, seed_key: str) -> str:
    material = f"{provider}|{dataset_kind}|{seed_key}".encode("utf-8")
    return "ds-" + sha256(material).hexdigest()[:16]


def _environments(capability: Any) -> set[str]:
    if isinstance(capability, Mapping):
        for key in ("environments", "environment", "envs", "allowed_environments", "allowed"):
            value = capability.get(key)
            if value is None:
                continue
            if isinstance(value, str):
                return {value}
            return {str(item) for item in value}
    return set()


def _scan_rows(rows: Any) -> None:
    for row in rows or ():
        # ``mask_value`` also covers secret-named keys (refresh_token, sessionId, …),
        # not only textual shapes (security review R2 / design S3).
        if mask_value(row) != row:
            raise ProviderSecretRefusedError(
                "provider rows carry a credential literal; use a secret_ref"
            )


def _decode(rows_json: str) -> tuple[list[dict[str, Any]], list[str]]:
    try:
        payload = json.loads(rows_json or "[]")
    except ValueError:
        return [], []
    if isinstance(payload, Mapping):
        return list(payload.get("rows") or []), [str(item) for item in payload.get("secret_refs") or []]
    if isinstance(payload, list):
        return list(payload), []
    return [], []


class DatasetService:
    def __init__(self, repository: Any, providers: Mapping[str, Any] | None = None) -> None:
        self._repository = repository
        self._providers = dict(providers) if providers is not None else dict(REGISTRY)

    def _provider(self, name: str) -> Any:
        try:
            return self._providers[str(name)]
        except KeyError:
            raise UnknownProviderError(
                f"unknown provider {name!r}; expected one of {sorted(self._providers)}"
            ) from None

    def _row(self, conn: Any, provider: str, dataset_kind: str, seed_key: str) -> Any:
        return conn.execute(
            "SELECT dataset_key, status, leak_reason, rows_json FROM datasets"
            " WHERE provider=? AND dataset_kind=? AND seed_key=?",
            (provider, dataset_kind, seed_key),
        ).fetchone()

    def provision(self, contract: Any, environment: str = "dev") -> Dataset:
        provider_name = str(getattr(contract, "provider", "") or "")
        provider = self._provider(provider_name)
        capability = provider.capability(environment=environment)
        allowed = _environments(capability)
        if environment not in allowed:  # fail closed: no declared environment, no write
            raise ProviderNotAllowedError(
                f"provider {provider_name!r} is not allowed in environment {environment!r}"
            )
        dataset_kind = str(getattr(contract, "dataset_kind", "") or "")
        seed_key = str(getattr(contract, "seed_key", "") or "")
        dataset_key = dataset_key_for(provider_name, dataset_kind, seed_key)

        def op(txn: Any) -> Dataset:
            # Read and claim the natural key inside the same write transaction:
            # a concurrent provision sees the committed row and reuses it instead
            # of provisioning the backend twice or overwriting the first result.
            existing = self._row(txn, provider_name, dataset_kind, seed_key)
            if existing is not None:
                if existing[1] == "LEAKED":
                    raise LeakedDatasetError(
                        f"dataset {existing[0]!r} is LEAKED ({existing[2]}); clean it before reuse"
                    )
                if existing[1] == "ACTIVE":
                    rows, refs = _decode(existing[3])
                    return Dataset(
                        dataset_key=existing[0],
                        rows=rows,
                        secret_refs=refs,
                        reused=True,
                        provider=provider_name,
                        dataset_kind=dataset_kind,
                        seed_key=seed_key,
                    )

            dataset = provider.provision(contract, seed_key=seed_key, environment=environment)
            # BR-3: the natural key + identity fields come from the contract,
            # never from the backend (providers return them empty).
            dataset = _replace_dataset(
                dataset,
                dataset_key,
                provider=provider_name,
                dataset_kind=dataset_kind,
                seed_key=seed_key,
            )
            _scan_rows(dataset.rows)
            payload = json.dumps(
                {
                    "rows": mask_value(list(dataset.rows)),
                    "secret_refs": list(dataset.secret_refs),
                },
                ensure_ascii=False,
                sort_keys=True,
            )
            txn.execute(
                "INSERT INTO datasets"
                " (dataset_key, provider, dataset_kind, seed_key, rows_json, secret_refs_json,"
                " status, leak_reason, created_at, torn_down_at)"
                " VALUES (?,?,?,?,?,?, 'ACTIVE', NULL, ?, NULL)"
                " ON CONFLICT(provider, dataset_kind, seed_key) DO UPDATE SET"
                " dataset_key=excluded.dataset_key, rows_json=excluded.rows_json,"
                " secret_refs_json=excluded.secret_refs_json, status='ACTIVE',"
                " leak_reason=NULL, torn_down_at=NULL",
                (
                    dataset_key,
                    provider_name,
                    dataset_kind,
                    seed_key,
                    payload,
                    json.dumps(list(dataset.secret_refs), ensure_ascii=False),
                    _now(),
                ),
            )
            return dataset

        return self._repository.write_tx(op)

    def teardown(self, dataset: Any) -> TeardownReceipt:
        dataset_key = str(getattr(dataset, "dataset_key", "") or "")

        def op(txn: Any) -> TeardownReceipt:
            # Check, provider cleanup and status update run in ONE write
            # transaction: a concurrent teardown waits for this claim and then
            # observes TORN_DOWN instead of cleaning the backend twice.
            row = txn.execute(
                "SELECT provider, status FROM datasets WHERE dataset_key=?", (dataset_key,)
            ).fetchone()
            if row is None:
                return TeardownReceipt(
                    dataset_key=dataset_key,
                    cleaned=False,
                    checked=["datasets"],
                    status="not_found",
                    reason=f"dataset {dataset_key!r} does not exist",
                )
            if row[1] == "TORN_DOWN":
                return TeardownReceipt(
                    dataset_key=dataset_key,
                    cleaned=True,
                    checked=["datasets"],
                    status="already_cleaned",
                )
            provider = self._provider(row[0])
            try:
                provider.teardown(dataset)
            except Exception as exc:  # a dirty dataset must never read as cleaned
                reason = mask(str(exc)) or type(exc).__name__
                receipt_json = _receipt_json(False, "failed", reason)
                txn.execute(
                    "UPDATE datasets SET status='LEAKED', leak_reason=?, teardown_receipt=?"
                    " WHERE dataset_key=?",
                    (reason, receipt_json, dataset_key),
                )
                return TeardownReceipt(
                    dataset_key=dataset_key,
                    cleaned=False,
                    checked=["datasets"],
                    status="failed",
                    reason=reason,
                )
            txn.execute(
                "UPDATE datasets SET status='TORN_DOWN', torn_down_at=?, leak_reason=NULL,"
                " teardown_receipt=?"
                " WHERE dataset_key=?",
                (_now(), _receipt_json(True, "cleaned"), dataset_key),
            )
            return TeardownReceipt(
                dataset_key=dataset_key,
                cleaned=True,
                checked=["datasets", "provider"],
                status="cleaned",
            )

        return self._repository.write_tx(op)


def _receipt_json(cleaned: bool, status: str, reason: str | None = None) -> str:
    """The persisted receipt of a teardown (F-042:94) is the cleanup proof."""
    return json.dumps(
        {"cleaned": cleaned, "status": status, "reason": reason}, sort_keys=True
    )


def _replace_dataset(
    dataset: Dataset,
    dataset_key: str,
    *,
    provider: str = "",
    dataset_kind: str = "",
    seed_key: str = "",
) -> Dataset:
    return Dataset(
        dataset_key=dataset_key,
        rows=list(dataset.rows),
        secret_refs=list(dataset.secret_refs),
        reused=dataset.reused,
        provider=provider or dataset.provider,
        dataset_kind=dataset_kind or dataset.dataset_kind,
        seed_key=seed_key or dataset.seed_key,
    )
