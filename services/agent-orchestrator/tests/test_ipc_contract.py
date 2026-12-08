"""Wave-1 acceptance oracle — M-005 / F-016 (Python side of the shared IPC contract).

QA-owned (design plan: "QA wave 1 owns all tests/ files"; dev seats must not edit).
Asserts AC-8 / SC-15: the Python side reads crates/qa-core-py/contracts/ipc.schema.json
and pins the 7-tool set plus each tool's required params.

Expected required-param sets follow the design plan §Seams-and-contracts:
run_tests required {command, timeout_sec}; list_files has no required params
(path optional, default ""); snapshot (the additive 7th tool, M-008/F-029)
requires only {url}. Any schema drift from these sets turns this test red.
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "crates" / "qa-core-py" / "contracts" / "ipc.schema.json"

EXPECTED_REQUIRED = {
    "run_tests": {"command", "timeout_sec"},
    "collect_evidence": {"run_id"},
    "list_files": set(),
    "read_file": {"path"},
    "preview_diff": {"path", "new_content"},
    "apply_patch": {"path", "patch", "expected_sha256"},
    "snapshot": {"url"},
}


def test_ipc_schema_asserts_six_tools_and_required_params():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    tools = schema["tools"]
    assert isinstance(tools, list) and len(tools) == 7, "schema tools must be a 7-element list"
    by_name = {}
    for tool in tools:
        assert isinstance(tool["name"], str) and tool["name"], "tool name must be a non-empty string"
        assert (
            isinstance(tool["description"], str) and tool["description"]
        ), "tool description must be a non-empty string"
        by_name[tool["name"]] = tool
    assert set(by_name) == set(EXPECTED_REQUIRED), "tool-name set must equal the 7 contract tools exactly"
    for name, required in EXPECTED_REQUIRED.items():
        input_schema = by_name[name]["input_schema"]
        declared = set(input_schema.get("required", []))
        assert declared == required, f"{name} required params must be {sorted(required) or 'none'}"
