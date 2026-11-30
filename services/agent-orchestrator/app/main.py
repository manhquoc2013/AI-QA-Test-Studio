"""agent-orchestrator Phase-1 entry point (no FastAPI in GĐ1, §11).

Wires storage → Repository → AgentRuntime → TestArchitect and prints a readiness
line. A real driver swaps ScriptedLLM for OpenAICompatibleClient when a
configuration source lands (Q-03: model chosen per config).
"""
from __future__ import annotations

import sys

from app.agents.runtime import AgentRuntime
from app.agents.test_architect import TestArchitect
from app.llm.adapter import ScriptedLLM
from app.repository.repo import Repository
from app.storage import initialize_schema, open_connection


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    db_path = args[0] if args else ":memory:"
    conn = open_connection(db_path)
    try:
        initialize_schema(conn)
        repo = Repository(conn)
        runtime = AgentRuntime(ScriptedLLM([]))
        architect = TestArchitect(runtime, repo)  # wiring proof for GĐ1
    finally:
        conn.close()
    print(f"agent-orchestrator ready (db={db_path}, roles=[TestArchitect])")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
