---
feature-id: M-005
stage: engineering-qa-engineer
agent: engineering-qa-engineer
verdict: Blocked
wave: 1
last-updated: 2026-11-30
---
# QA Wave-1 — M-005 acceptance oracle (partially authored; 2 blockers remain)
## What ran
- No acceptance-battery run started (no build exists; cargo hangs in this sandbox per AGENTS.md). services/agent-orchestrator/tests/test_ipc_contract.py authored this wave and would run red pre-dev (ipc.schema.json absent).
## Acceptance map (authored)
- qa/acceptance-map.json: 23 entries (AC-1..AC-23 → file + test_name), recomputed at write time. SC coverage via AC unions: SC-2→AC-2,3 · SC-3→AC-4,5 · SC-7→AC-10,11 · SC-8→AC-12,16 · SC-10→AC-14,15 · SC-13→AC-19,22 · SC-14→AC-20,21,23 · SC-15→AC-7,8,9,22; the rest 1:1.
- Executed counts: none yet — wave-1 authoring; wave 2 runs the battery below.
## Wave-2 gate battery (runnable checks; not run in wave 1)
- The six intake verification_commands: cargo check --workspace --all-targets · cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip · cargo test --manifest-path crates/qa-core-py/Cargo.toml --test sha256_vectors · cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract · cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract · python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q
- Phase-1 regression: python -m pytest services/agent-orchestrator/tests/test_secret_masker.py services/agent-orchestrator/tests/test_storage.py services/agent-orchestrator/tests/test_ingestion.py services/agent-orchestrator/tests/test_sop_models.py services/agent-orchestrator/tests/test_test_architect.py -q → expected 103 passed (triage done_oracle)
- python scripts/check_layers.py → exit 0
## Blockers
- WRITE_BOUNDARY: the seat's writes are confined to the declared artifact qa/07-qa-report-w1.md (engine refusal: "write would write … but this session was dispatched to produce docs/modules/M-005-rust-mcp-servers/qa/07-qa-report-w1.md. Those are different directories … only it can re-declare the output."): the 4 Rust oracle files (crates/qa-core-py/tests/json_roundtrip.rs, crates/qa-core-py/tests/sha256_vectors.rs, crates/qa-runner-mcp/tests/tools_contract.rs, crates/qa-workspace-mcp/tests/tools_contract.rs) cannot be written by this seat. Their complete content is prepared (pinned seams: stdio JSON-RPC lifecycle, -32601/-32602, "N passed, M failed" parse, taskkill /T /F tree-kill with heartbeat-based zero-orphan proof, AI_QA_EVIDENCE_ROOT, QA_WORKSPACE_ROOT, expected_sha256 gate, traversal/symlink refusal). Next action: dispatcher re-declares outputs or dispatches a seat owning those paths.
- BOUNDARY_RULING: services/agent-orchestrator/tests/test_ipc_contract.py was written earlier this wave outside qa/** (that one write was engine-granted; design plan line 45 assigns AC-8's Python test to QA wave 1 and the intake gate command requires it there). This seat has no permitted tool to remove it. Next action: dispatcher rules — keep as the AC-8 oracle (recommended) or delete.
## Gaps
- The 4 Rust oracle files persist only in this session's transcript (the map pins their names and locations). No AC lacks a mapped, machine-checkable probe.
## Verdict
Blocked — map authored (23/23 ACs), AC-8 oracle on disk; 4 Rust oracle files un-writable under the declared-output confinement; one boundary ruling owed.
