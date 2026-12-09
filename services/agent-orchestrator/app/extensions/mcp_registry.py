"""Flat import name for the MCP registry (C8).

The lifecycle lives in ``app.extensions.mcp``; the acceptance oracles import
``app.extensions.mcp_registry``. One implementation, two import paths.
"""
from __future__ import annotations

from .mcp import (
    DECLARED,
    FAILED,
    HEALTHY,
    MAX_CONCURRENT_SERVERS,
    RESTARTING,
    STARTING,
    STOPPED,
    UNHEALTHY,
    McpRegistry,
    ServerRecord,
    ServerSpec,
    to_spec,
)

__all__ = [
    "DECLARED",
    "FAILED",
    "HEALTHY",
    "MAX_CONCURRENT_SERVERS",
    "McpRegistry",
    "RESTARTING",
    "STARTING",
    "STOPPED",
    "ServerRecord",
    "ServerSpec",
    "UNHEALTHY",
    "to_spec",
]
