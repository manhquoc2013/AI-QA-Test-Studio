"""``generated`` provider: deterministic rows derived from the seed key."""
from __future__ import annotations

from typing import Any

from app.data.providers.base import Dataset


class GeneratedProvider:
    name = "generated"

    def capability(self, environment: str | None = None) -> dict[str, Any]:
        return {
            "provider": self.name,
            "environments": ["dev", "staging", "prod"],
            "writes": False,
            "idempotent": True,
        }

    def provision(self, contract: Any, seed_key: str | None = None, **_kwargs: Any) -> Dataset:
        key = seed_key or str(getattr(contract, "seed_key", "") or "")
        kind = str(getattr(contract, "dataset_kind", "") or "fixture")
        rows = [
            {"id": 1, "kind": kind, "seed": key[:12]},
            {"id": 2, "kind": kind, "seed": key[:12]},
        ]
        return Dataset(rows=rows, secret_refs=[], reused=False)

    def teardown(self, dataset: Dataset, **_kwargs: Any) -> dict[str, Any]:
        return {"dataset_key": dataset.dataset_key, "cleaned": True}
