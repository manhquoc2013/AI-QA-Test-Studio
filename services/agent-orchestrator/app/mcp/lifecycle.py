"""Start the bundled MCP servers with the orchestrator (M-007 F-023).

The desktop shell bundles ``qa-runner-mcp`` and ``qa-workspace-mcp`` next to the
orchestrator sidecar and passes their paths in ``QA_RUNNER_MCP_BIN`` and
``QA_WORKSPACE_MCP_BIN``. At startup this module spawns each server, performs
the MCP ``initialize`` handshake and one ``tools/list`` probe, and keeps the
child process alive for the life of the service — so opening the desktop app is
the only step a user takes.

A missing path or a failing binary is reported, not fatal: the HTTP service and
the UI must still come up, and ``/healthz`` says which server is not ready.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from app.browser.playwright_binding import McpRunnerClient
from app.security.secret_masker import mask

#: Environment variables the desktop shell sets to the bundled binaries.
RUNNER_ENV = "QA_RUNNER_MCP_BIN"
WORKSPACE_ENV = "QA_WORKSPACE_MCP_BIN"

READY = "ready"
NOT_CONFIGURED = "not-configured"


@dataclass
class _Server:
    name: str
    status: str = NOT_CONFIGURED
    tools: int = 0
    client: McpRunnerClient | None = field(default=None, repr=False)


class McpLifecycle:
    """Owns the child MCP servers for one orchestrator process."""

    def __init__(self, env: Mapping[str, str] | None = None) -> None:
        source = os.environ if env is None else env
        self._paths: dict[str, str] = {
            "runner": str(source.get(RUNNER_ENV) or ""),
            "workspace": str(source.get(WORKSPACE_ENV) or ""),
        }
        self._servers: dict[str, _Server] = {
            name: _Server(name) for name in self._paths
        }

    def start(
        self, workspace_root: str | Path | None = None, evidence_root: str | Path | None = None
    ) -> dict[str, str]:
        """Spawn and probe every configured server; return the status map."""
        for name, binary in self._paths.items():
            server = self._servers[name]
            # D-07: a repeated start() must close the previously spawned child
            # before spawning a new one, or the first process is orphaned.
            previous, server.client = server.client, None
            if previous is not None:
                try:
                    previous.close()
                except Exception:  # noqa: BLE001 - best effort on a dead child
                    pass
                server.status = NOT_CONFIGURED
                server.tools = 0
            if not binary or not Path(binary).is_file():
                server.status = NOT_CONFIGURED
                continue
            client = McpRunnerClient(
                binary, workspace_root=workspace_root, evidence_root=evidence_root
            )
            try:
                client._ensure_process()  # spawns + `initialize`
                listing = client._request("tools/list", {})
                tools = listing.get("result", {}).get("tools") or []
                server.client = client
                server.tools = len(tools)
                server.status = READY
            except Exception as exc:  # noqa: BLE001 - reported, never fatal
                # D-08: the exception text can carry a credential (e.g. a
                # Bearer token); mask it before exposing status/healthz.
                detail = mask(str(exc)) or type(exc).__name__
                server.status = f"error: {detail}"
                server.tools = 0
                try:
                    client.close()
                except Exception:  # noqa: BLE001 - best effort on a dead child
                    pass
        return self.status()

    def status(self) -> dict[str, str]:
        return {name: server.status for name, server in self._servers.items()}

    def detail(self) -> dict[str, object]:
        return {
            name: {"status": server.status, "tools": server.tools}
            for name, server in self._servers.items()
        }

    def stop(self) -> None:
        for server in self._servers.values():
            client, server.client = server.client, None
            if client is None:
                continue
            try:
                client.close()
            except Exception:  # noqa: BLE001 - shutdown must not raise
                pass
            server.status = NOT_CONFIGURED
            server.tools = 0
