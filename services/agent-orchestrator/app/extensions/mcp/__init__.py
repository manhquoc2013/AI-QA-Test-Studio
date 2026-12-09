"""MCP package (C8/D6): the only place that spawns a child process (ADR-012).

``McpRegistry.start(specs, *, enabled)`` is the single spawn path; ``enabled``
is operator consent and is never read from the repository tree (T-14).
"""
from __future__ import annotations

from .process import ALLOWED_ENV, child_env, clamp_backoff, clamp_restarts, kill_tree
from .registry import (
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
    start_servers,
    to_spec,
)

__all__ = [
    "ALLOWED_ENV",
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
    "child_env",
    "clamp_backoff",
    "clamp_restarts",
    "kill_tree",
    "start_servers",
    "to_spec",
]
