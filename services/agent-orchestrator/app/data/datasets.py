"""Dataset seam (F-042): the service lives with the provider registry."""
from __future__ import annotations

from app.data.providers import (  # noqa: F401 - re-exported seam
    REGISTRY,
    DatasetService,
    dataset_key_for,
)
