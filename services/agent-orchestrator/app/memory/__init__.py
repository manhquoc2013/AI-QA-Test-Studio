"""Project memory (M-023 / F-081): settings keys, store, recall, sweep.

Public surface consumed by the API router and the acceptance oracles:
``MEMORY_SETTING_KEYS``, ``MemoryStore``, ``recall(...)``, ``sweep(...)``,
``KINDS``, ``ROW_KEYS`` and ``MemoryError``.
"""
from __future__ import annotations

import sqlite3
from typing import Any

from app.memory.errors import CODE_STATUS, MemoryError
from app.memory.recall import estimate_tokens, recall
from app.memory.settings import (
    ENABLED_KEY,
    MAX_TOKENS_KEY,
    MEMORY_SETTING_KEYS,
    TOP_K_KEY,
    read_enabled,
    read_max_tokens,
    read_recall_max_tokens,
    read_recall_top_k,
    read_top_k,
)
from app.memory.store import KINDS, ROW_KEYS, MemoryStore


def sweep(
    connection: sqlite3.Connection,
    project_id: str | None = None,
    settings: Any = None,
) -> int:
    """Expire due ``active`` rows for ``project_id`` (or every project)."""
    return MemoryStore(connection, settings=settings).sweep(project_id)


__all__ = [
    "CODE_STATUS",
    "ENABLED_KEY",
    "KINDS",
    "MAX_TOKENS_KEY",
    "MEMORY_SETTING_KEYS",
    "MemoryError",
    "MemoryStore",
    "ROW_KEYS",
    "TOP_K_KEY",
    "estimate_tokens",
    "read_enabled",
    "read_max_tokens",
    "read_recall_max_tokens",
    "read_recall_top_k",
    "read_top_k",
    "recall",
    "sweep",
]
