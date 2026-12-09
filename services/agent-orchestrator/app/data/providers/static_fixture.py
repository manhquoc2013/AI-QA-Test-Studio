"""``static_fixture`` provider: rows shipped with the workspace, never synthetic."""
from __future__ import annotations

from typing import Any

from app.data.providers.base import Dataset

_FIXTURES: dict[str, list[dict[str, Any]]] = {
    "cart": [{"id": 1, "kind": "cart", "items": 2}],
    "order": [{"id": 1, "kind": "order", "status": "chờ"}],
    "account": [{"id": 1, "kind": "account", "role": "buyer"}],
}


class StaticFixtureProvider:
    name = "static_fixture"

    def capability(self, environment: str | None = None) -> dict[str, Any]:
        return {
            "provider": self.name,
            "environments": ["dev", "staging", "prod"],
            "writes": False,
            "idempotent": True,
        }

    def provision(self, contract: Any, seed_key: str | None = None, **_kwargs: Any) -> Dataset:
        kind = str(getattr(contract, "dataset_kind", "") or "cart")
        rows = [dict(row) for row in _FIXTURES.get(kind, _FIXTURES["cart"])]
        return Dataset(rows=rows, secret_refs=[], reused=False)

    def teardown(self, dataset: Dataset, **_kwargs: Any) -> dict[str, Any]:
        return {"dataset_key": dataset.dataset_key, "cleaned": True}
