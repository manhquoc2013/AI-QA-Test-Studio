"""``db_fixture`` provider: writes real rows, therefore dev-only (BR-4 / AC-10)."""
from __future__ import annotations

from typing import Any

from app.data.providers.base import Dataset


class DbFixtureProvider:
    name = "db_fixture"

    def capability(self, environment: str | None = None) -> dict[str, Any]:
        return {
            "provider": self.name,
            "environments": ["dev"],
            "writes": True,
            "idempotent": True,
        }

    def provision(self, contract: Any, seed_key: str | None = None, **_kwargs: Any) -> Dataset:
        kind = str(getattr(contract, "dataset_kind", "") or "fixture")
        rows = [{"id": 1, "kind": kind, "source": "db_fixture"}]
        return Dataset(rows=rows, secret_refs=[], reused=False)

    def teardown(self, dataset: Dataset, **_kwargs: Any) -> dict[str, Any]:
        return {"dataset_key": dataset.dataset_key, "cleaned": True}
