---
module: M-005
stage: engineering-business-analyst
output: lean
source: docs/MASTER_SPECIFICATION.md §9–§13, docs/MODULE_PLAN.md §4, task brief hard reqs 1–6, TRI-1796025283268-7bc5
features: F-016, F-017, F-018
---
# Lean Spec — M-005 Rust MCP Servers & IPC Contract
## Scope & Non-Goals
Scope: zero-dependency Rust workspace (root Cargo.toml; members = qa-core-py, qa-runner-mcp, qa-workspace-mcp; resolver 2; edition 2021); F-016 std-only JSON/SHA-256/JSON-RPC lib + single-source `ipc.schema.json` (6 tools); F-017 runner server (run_tests with Windows tree-kill on timeout, collect_evidence, "N passed, M failed" parse, Q-07 evidence root); F-018 workspace server (list_files/read_file/preview_diff/apply_patch with expected_sha256 gate and root confinement); Python contract test `test_ipc_contract.py`.
Non-goals: PyO3 FFI; HTTP/WebSocket transport (stdio-only); @playwright/mcp and self-healing decisions (M-006); macOS process-kill equivalent (Q-05 parity deferred to GĐ4 supervisor); any UI surface; schema authoring by the dev seat (`contracts/` outside its write boundary).
## Actors & Flows
Actors: MCP client (Python orchestrator / desktop shell — caller); the two server processes; QA operator running the gate commands. Single local user, no auth (Q-04).
F-016 (library/contract, no runtime flow): schema → tool-name constants → dual-side assertions (Rust `tools_contract` ×2 + Python `test_ipc_contract.py`); value → JSON text → value; bytes → SHA-256 digest; McpRequest ⇄ McpResponse.
F-017: initialize → tools/list → tools/call run_tests{command, args, cwd, timeout_sec} → exit_code, stdout_tail, stderr_tail, duration_ms, evidence_dir, counts; timeout → Windows `taskkill /PID <pid> /T /F`, no orphan; collect_evidence{run_id} → artifact paths.
F-018: tools/list → list_files/read_file/preview_diff (containment gate) → apply_patch{path, patch, expected_sha256} → checksum gate → apply or refuse. Error: unknown method → -32601; invalid params → -32602; traversal/symlink escape refused; checksum mismatch refuses the write; malformed JSON/patch → error, server stays alive.
## Acceptance Slices (checkable criteria per slice; ids map 1:1 to the feature briefs)
### F-016 — qa-core-py lib + shared contract (AC-1..AC-8)
- SC-1 (AC-1): Given the 3-crate workspace (resolver 2, edition 2021), when `cargo check --workspace --all-targets` runs, then exit 0 and no `Cargo.toml` declares an external dependency — every crate is std-only.
- SC-2 (AC-2, AC-3): Given JSON strings containing `"` `\` `\n` `\t` and non-ASCII text, when serialized then parsed back, then the result equals the original and the text carries the escaped forms; malformed input (unterminated, trailing garbage, bad escape) yields an error result, never a panic or partial value. Oracle: `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip`.
- SC-3 (AC-4, AC-5): Given inputs `""` and `"abc"`, when hashed, then digests equal exactly `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` and `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`; the 56-byte two-block NIST input yields `248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1`. Oracle: `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test sha256_vectors`.
- SC-4 (AC-6): Given a JSON-RPC 2.0 message, when parsed and serialized, then `McpRequest` fields (jsonrpc "2.0", id, method, params) survive exactly and `McpResponse` carries the matching id with result xor error; jsonrpc ≠ "2.0" or missing id/method yields a parse error, never a panic.
- SC-5 (AC-7): Given `ipc.schema.json`, then the qa-core-py tool-name constants equal the schema's 6 tools exactly — `run_tests`, `collect_evidence`, `list_files`, `read_file`, `preview_diff`, `apply_patch` — each declaring its required params.
### F-017 — qa-runner-mcp (AC-9..AC-16)
- SC-6 (AC-9): Given `initialize` over stdio, when processed, then a JSON-RPC 2.0 response with the matching id and valid `serverInfo`; `tools/list` returns exactly the 2 tools (`run_tests`, `collect_evidence`) with descriptions matching `ipc.schema.json`. Oracle: `cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract`.
- SC-7 (AC-10, AC-11): Given an unknown tool/method or a `run_tests` call with missing `command` / non-integer `timeout_sec`, when processed, then the standard JSON-RPC errors -32601 / -32602 are returned and the server stays alive for the next request.
- SC-8 (AC-12, AC-16): Given a command that exits (e.g. code 1) with output containing "3 passed, 1 failed", when `run_tests` runs with command/args/cwd/timeout_sec, then the response carries `exit_code` equal to the command's, `stdout_tail`/`stderr_tail` with the tails, `duration_ms ≥ 0`, `evidence_dir` created under the Q-07 evidence root, and counts passed=3 failed=1; a non-spawnable command yields a nonzero/failed outcome, no panic.
- SC-9 (AC-13): Given a command that spawns a child process and blocks beyond `timeout_sec`, when the timeout elapses, then the whole process tree is terminated via Windows `taskkill /PID <pid> /T /F` with 0 orphans, and the response reports the timeout with `duration_ms ≥ timeout_sec × 1000`.
- SC-10 (AC-14, AC-15): Given evidence artifacts under a run's `evidence_dir` inside the Q-07 root, when `collect_evidence{run_id}` runs, then the artifact paths are returned (unknown `run_id` → error, never a crash); output without "N passed, M failed" yields absent rather than fabricated counts.
### F-018 — qa-workspace-mcp (AC-17..AC-23)
- SC-11 (AC-17): Given a relative path inside the workspace root, when `list_files`/`read_file` runs, then entries/content are returned; a nonexistent path returns an error result, never a panic.
- SC-12 (AC-18): Given a path containing `..`, an absolute path outside the root, or a symlink whose resolved target escapes the root, when any tool processes it, then the operation is refused with an error and no read or write occurs outside the root.
- SC-13 (AC-19, AC-22): Given `preview_diff` and `tools/list`, when called, then a unified diff is returned with the file bytes unchanged, and `tools/list` lists exactly the 4 tools (`list_files`, `read_file`, `preview_diff`, `apply_patch`) with descriptions matching `ipc.schema.json`. Oracle: `cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract`.
- SC-14 (AC-20, AC-21, AC-23): Given `apply_patch`, when `expected_sha256` equals the sha256 of the file's current bytes, then the patch applies and a subsequent `read_file` shows the new content; on mismatch the write is refused, the error names the checksum mismatch, and the bytes are unchanged; a malformed patch errors with the file unchanged and the server alive.
### Shared contract slice — 6-tool ipc.schema.json, asserted from both sides
- SC-15 (AC-7, AC-8, AC-9, AC-22): Given `crates/qa-core-py/contracts/ipc.schema.json` as the single source, then the 6-tool set with required params is asserted from Rust (tool-name constants AC-7; both servers' `tools/list` descriptions AC-9/AC-22) and from Python (AC-8: `python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q` exits 0 asserting tool names + required fields). Any tool name/description/param change lands in the schema first (BR-1) and is caught by these tests before it ships.
## Cross-feature Business Rules & NFRs
BR-1: `ipc.schema.json` is the single source of truth for tool names, descriptions and required params; both servers' `tools_contract` tests and the Python test assert against it (§13; task brief 5).
BR-2: zero external dependencies across the Rust workspace — std only (task brief 1).
BR-3: every qa-workspace-mcp file op is confined to the workspace root after canonicalization + symlink resolution; apply_patch never writes unless `expected_sha256` matches current bytes (§10.2; task brief 4).
BR-4: evidence artifacts live under the Q-07 evidence root `<evidence_root>/<project_id>/<run_id>/<case_id>/`; `evidence_dir` points inside it (§13 Q-07; AGENTS.md D-12).
NFR-1 Security (containment/integrity): 100% of traversal, absolute-outside-root and symlink-escape attempts refused with no read/write outside the root; 100% of apply_patch writes gated by `expected_sha256` (§10.2, task brief 4).
NFR-2 Reliability (resource utilization): 0 orphan processes after a `run_tests` timeout (§12 "không sót tiến trình con"; verified by AC-13).
## Constraints & Boundaries
- Frozen: zero external deps, resolver 2, edition 2021, cargo 1.96.0 (task brief 1); D-10 — no code copied from `knowledges/`.
- `crates/qa-core-py/contracts/` sits outside the dev seat's write boundary; schema changes are contract authoring.
- The only new file under `services/` is `tests/test_ipc_contract.py`; the `check_layers.py` tier boundary stays clean (triage seam anchors).
- Gate commands (exact-file, from the triage record): `cargo check --workspace --all-targets` · `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip` · `--test sha256_vectors` · `cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract` · `cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract` · `python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q`.
- Dependencies: F-017 and F-018 declare `depends_on: [F-016]` in their frontmatter.
## Open Decisions
- Default evidence-root path: Q-07 names `<app_data_dir>/evidence/…`, AGENTS.md D-12 names `~/.ai-qa-test-studio/evidence/` — pin the Rust servers' default to one. Owner: engineering-solution-designer.
- macOS process-tree kill equivalent (Q-05 cross-platform): out of M-005 scope; must be designed before the GĐ4 supervisor consumes the servers. Owner: engineering-solution-designer.
