"""F-053 AC-41 — the contract surface stays additive and the old shape oracle is frozen.

Kept out of ``test_f053_verdict_rules.py`` on purpose: AC-41 is a contract-file
criterion, so it must be executable even while ``app.campaigns`` does not exist.

AC-41 says both suites remain the oracle: ``tools_contract.rs`` is not ours to
edit, and ``checks`` arrives as an OPTIONAL property of ``run_tests`` (no new
tool, no changed required list).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
SCHEMA_PATH = WORKSPACE_ROOT / "crates/qa-core-py/contracts/ipc.schema.json"
TOOLS_CONTRACT = WORKSPACE_ROOT / "crates/qa-runner-mcp/tests/tools_contract.rs"


def test_ac41_checks_is_additive_and_runner_tool_shape_is_unchanged():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    tools = {tool["name"]: tool for tool in schema["tools"]}

    for name in ("run_tests", "collect_evidence", "snapshot"):
        assert name in tools, f"tool {name} disappeared from the IPC schema"
    assert len(tools) == 7, (
        "the IPC surface keeps its 7 tools; `checks` is an argument of run_tests, not a new tool"
    )

    run_tests = tools["run_tests"]["input_schema"]
    assert run_tests["required"] == ["command", "timeout_sec"], (
        "run_tests.required changed: `checks` must stay optional (AC-38 additive rule)"
    )
    assert "checks" in run_tests["properties"], "run_tests.input_schema.properties.checks is missing"
    assert run_tests["properties"]["checks"].get("type") == "array"


def test_ac41_tools_contract_oracle_was_not_rewritten_to_fit_the_new_tool():
    source = TOOLS_CONTRACT.read_text(encoding="utf-8")

    assert re.search(r"tools\.len\(\)\s*,\s*3", source), "the exactly-3-tools assertion was removed"
    for pinned in ('"collect_evidence".to_owned()', '"run_tests".to_owned()', '"snapshot".to_owned()'):
        assert pinned in source, f"pinned tool name {pinned} was removed from tools_contract.rs"
    assert source.count('"collect_evidence".to_owned()') == 1, (
        "tools_contract.rs was rewritten: a second pinned-name assertion appeared"
    )
