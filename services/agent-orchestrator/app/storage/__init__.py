"""M-002 storage package: SQLite WAL connections + §4.1 schema (F-006)."""
from .db import init_schema, initialize_schema, open, open_connection  # noqa: F401

__all__ = ["open_connection", "initialize_schema", "init_schema", "open"]
