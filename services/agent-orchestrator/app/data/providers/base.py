"""Provider contract and shared value types (F-042 / AC-7..AC-12).

Four providers share one interface — ``capability`` / ``provision`` /
``teardown`` — and one registry. ``REGISTRY`` is assigned by the package
``__init__`` so a provider module never imports the registry back.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class ProviderError(ValueError):
    """Base class for every named provider refusal."""


class UnknownProviderError(ProviderError):
    """The contract names a provider outside the closed registry."""


class ProviderNotAllowedError(ProviderError):
    """The provider refuses this environment (db_fixture is dev-only)."""


class ProviderSecretRefusedError(ProviderError):
    """Provider rows carry a raw credential literal; refused before any write."""


class LeakedDatasetError(ProviderError):
    """A previous teardown failed and the dataset is still dirty."""


@dataclass(frozen=True)
class Dataset:
    dataset_key: str = ""
    rows: list[dict[str, Any]] = field(default_factory=list)
    secret_refs: list[str] = field(default_factory=list)
    reused: bool = False
    provider: str = ""
    dataset_kind: str = ""
    seed_key: str = ""

    def __str__(self) -> str:
        return self.dataset_key


@dataclass(frozen=True)
class TeardownReceipt:
    dataset_key: str
    cleaned: bool
    checked: list[str] = field(default_factory=list)
    status: str = "cleaned"
    reason: str | None = None

    def __str__(self) -> str:
        return self.status


REGISTRY: dict[str, Any] = {}


def get_provider(name: str) -> Any:
    try:
        return REGISTRY[str(name)]
    except KeyError:
        raise UnknownProviderError(
            f"unknown provider {name!r}; expected one of {sorted(REGISTRY)}"
        ) from None
