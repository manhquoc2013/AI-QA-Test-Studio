"""agent-orchestrator entry point: persistent storage, schema ladder, bridge (M-009).

The database is a FILE by default — ``QA_DB_PATH`` or
``~/.ai-qa-test-studio/studio.db`` — because project CRUD and task checkpoints
must survive a process restart (F-027/F-028). A CLI argument still overrides
the path (``python -m app.main other.db``); ``:memory:`` remains a legal test
argument. Both schema steps run before the Repository is handed out:
``initialize_schema`` (M-002 base DDL) then ``migrate`` (user_version ladder).

The HTTP/WS service lives in ``app.api.server`` (``create_app``/``run``); this
module only wires the same storage for a CLI/readiness check.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from app.agents.runtime import AgentRuntime
from app.agents.test_architect import TestArchitect
from app.api.server import default_db_path
from app.extensions.audit import PluginAuditWriter
from app.extensions.hooks import load as load_extensions
from app.llm.adapter import ScriptedLLM
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection
from app.storage.migrations import migrate


def extensions_root() -> Path:
    """The extension tree root: ``QA_EXTENSIONS_ROOT`` or ``<app-data>/extensions``."""
    configured = os.environ.get("QA_EXTENSIONS_ROOT")
    if configured:
        return Path(configured).expanduser()
    return default_db_path().parent / "extensions"


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    db_path = Path(args[0]) if args else default_db_path()
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = open_connection(db_path)
    try:
        initialize_schema(conn)
        version = migrate(conn)
        repo = Repository(conn)
        # M-014 C9/ADR-013: the ONLY load call, before any stage runs, audited
        # through repo.write_tx. It never spawns an MCP server (ADR-012: spawn is
        # the operator's opt-in). A manifest error is not a process failure; an
        # unverifiable/unwritable audit is (fail closed, see below).
        outcome = load_extensions(
            extensions_root(), audit=PluginAuditWriter(repo.write_tx)
        )
        runtime = AgentRuntime(ScriptedLLM([]))
        architect = TestArchitect(runtime, repo)  # noqa: F841 — wiring proof for GĐ1
    finally:
        conn.close()
    if getattr(outcome, "status", "ready") != "ready":
        print(
            f"extensions: disabled ({outcome.status}) — exiting 2"
            " (no audit, no evidence of what loaded)"
        )
        return 2
    report = getattr(outcome, "report", outcome)
    loaded = tuple(getattr(report, "loaded", ()) or ())
    rejected = tuple(getattr(report, "rejected", ()) or ())
    servers = sum(1 for item in loaded if getattr(item, "kind", None) == "mcp")
    print(
        f"extensions: loaded={len(loaded)} rejected={len(rejected)}"
        f" mcp={servers} declared, 0 started"
    )
    print(
        f"agent-orchestrator ready (db={db_path}, schema=v{version},"
        " roles=[TestArchitect])"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
