---
id: F-017
name: qa-runner-mcp (Test Execution & Evidence)
slug: qa-runner-mcp
module-id: M-005
status: implemented
classification: local
priority: high
created: 2026-11-30T03:10:45Z
last-updated: 2026-12-07T03:15:33Z
locked-fields: []
version: 1
consumed_by_modules: []
depends_on:
  - F-016
source-paths:
  - crates/qa-runner-mcp/src/main.rs
  - crates/qa-runner-mcp/tests/tools_contract.rs
  - crates/qa-runner-mcp/test/tools_contract.rs
---
# Feature: qa-runner-mcp (Test Execution & Evidence)

## Description

`crates/qa-runner-mcp` is a Rust MCP server speaking JSON-RPC 2.0 over stdio (`initialize`,
`tools/list`, `tools/call`; unknown methods get the standard JSON-RPC error). It exposes the two
tools declared in the shared contract: `run_tests` — spawn a test command (`command`/`args`/`cwd`/
`timeout_sec`), parse its output for `N passed, M failed`, and return `exit_code`, `stdout_tail`,
`stderr_tail`, `duration_ms` and `evidence_dir`; on timeout it kills the whole process tree on
Windows via `taskkill /PID <pid> /T /F` so no orphan survives — and `collect_evidence`, which
gathers screenshot/snapshot/log artifacts for a `run_id` from the Q-07 evidence root (§10.2, §12).

## Business Intent

The GĐ2 exit criterion requires running at least one test case through qa-runner-mcp (§11), so a
caller (the Python orchestrator later, any MCP client now) needs test execution as a protocol call
with machine-readable results and evidence, not a shell hack. The timeout tree-kill delivers the
§12 checklist item "không sót tiến trình con" at the runner level: a hung test suite can never
leave orphan processes behind.

## Flow Summary

Main: client → `initialize` → `tools/list` → `tools/call run_tests{command, args, cwd,
timeout_sec}` → spawn, capture tails, parse "N passed, M failed", create `evidence_dir` under the
Q-07 evidence root, respond with `exit_code`/`stdout_tail`/`stderr_tail`/`duration_ms`/
`evidence_dir` + counts. Alternate: timeout elapsed → Windows `taskkill /PID <pid> /T /F` kills
the whole tree, response reports the timeout with `duration_ms ≥ timeout_sec × 1000`;
`tools/call collect_evidence{run_id}` → artifact paths under the evidence root. Error: unknown
method → JSON-RPC error -32601; invalid params → -32602; spawn failure → structured failure
outcome; the server stays alive after every error.

## Acceptance Criteria

- AC-9 (Must): Given a client sending `initialize` over stdio, when the server processes it, then it returns a JSON-RPC 2.0 response with the matching id and a valid `serverInfo`; a subsequent `tools/list` returns exactly the 2 tools (`run_tests`, `collect_evidence`) with descriptions matching `crates/qa-core-py/contracts/ipc.schema.json`. Source: §10.2, task brief hard requirements 3/5; oracle `cargo test --manifest-path crates/qa-runner-mcp/Cargo.toml --test tools_contract`.
- AC-10 (Must): Given a `tools/call` for an unknown tool name, or an unknown top-level method, when processed, then the server returns the JSON-RPC error -32601 (Method not found) and remains alive to answer a subsequent valid request. Source: task brief hard requirement 3 [derived: failure-side of the dispatch rule].
- AC-11 (Must): Given a `tools/call run_tests` with a missing `command` or a non-integer `timeout_sec`, when processed, then the server returns -32602 (Invalid params) and remains alive. Source: task brief hard requirement 3 [derived: params are required by the schema contract, AC-7].
- AC-12 (Must): Given a test command that exits (with its own exit code, e.g. 1) and whose output contains "3 passed, 1 failed", when `run_tests` is invoked with command, args, cwd and timeout_sec, then the response carries `exit_code` equal to the command's exit code, `stdout_tail`/`stderr_tail` containing the captured tails, `duration_ms ≥ 0`, `evidence_dir` created under the Q-07 evidence root, and parsed counts passed = 3, failed = 1. Source: §10.2, task brief hard requirement 3.
- AC-13 (Must): Given a command that spawns a child process and then blocks beyond `timeout_sec`, when the timeout elapses, then the whole process tree is terminated via Windows `taskkill /PID <pid> /T /F`, no process in that tree survives, and the response reports the timeout with `duration_ms ≥ timeout_sec × 1000`. Source: task brief hard requirement 3; §12.
- AC-14 (Must): Given evidence artifacts produced under a run's `evidence_dir` (inside the Q-07 evidence root), when `collect_evidence` is called with that `run_id`, then the response lists the artifact paths inside the evidence root; a `run_id` with no artifacts returns an error result, never a crash. Source: §10.2, §13 Q-07.
- AC-15 (Should): Given output that contains no "N passed, M failed" pattern (e.g. a runner crash message), when parsed, then the passed/failed counts are absent rather than fabricated and the raw tail is preserved in the response. Source: task brief hard requirement 3 [derived: parse robustness across runner output formats].
- AC-16 (Must): Given a command that cannot be spawned (nonexistent binary), when `run_tests` is invoked, then the response reports the failure as a nonzero/failed outcome (error result or nonzero `exit_code`) and the server remains alive. Source: task brief hard requirement 3 [derived: failure-side of AC-12].

## In Scope

- Source-path plan (3 of the 15 triage edit-target files): `crates/qa-runner-mcp/{Cargo.toml, src/main.rs, tests/tools_contract.rs}`.
- JSON-RPC 2.0 stdio loop: `initialize`, `tools/list`, `tools/call`; standard error for unknown method.
- Tools `run_tests` (command/args/cwd/timeout_sec → exit_code, stdout_tail, stderr_tail, duration_ms, evidence_dir, "N passed, M failed" parse) and `collect_evidence` (run_id).
- Timeout process-tree kill via Windows `taskkill /PID <pid> /T /F`; evidence under the Q-07 root.

## Out of Scope

- Workspace tools `list_files`/`read_file`/`preview_diff`/`apply_patch` — F-018.
- Contract authoring (`ipc.schema.json`, qa-core-py) — F-016.
- macOS process-kill equivalent — deferred to the GĐ4 supervisor scope (Q-05 parity).
- `@playwright/mcp` integration, `RunnerHealerAgent` and self-healing decisions — M-006.
- The test frameworks themselves (pytest/playwright) — the server only spawns commands.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| MCP client (Python orchestrator, desktop shell) | caller | Invokes `run_tests`/`collect_evidence` over stdio (§10.2) |
| qa-runner-mcp process | executor | Spawns and kills test commands; writes evidence under the Q-07 root |
| QA operator | verifier | Checks counts, tails and evidence paths in the response |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- `RunResult {exit_code, stdout_tail, stderr_tail, duration_ms, evidence_dir, passed, failed}` — response payload of `run_tests` (§10.2).
- Evidence artifacts (screenshots, snapshots, sanitized logs) addressed by `run_id` under the Q-07 root (§10.2, §13 Q-07).
- Shared types `ToolDescriptor`/`ToolResult`/`McpRequest`/`McpResponse` — owned by F-016.
- No persistent database entity in this feature.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-017-BR-1 | Every `run_tests` call enforces `timeout_sec`; on timeout the process tree is killed via `taskkill /PID <pid> /T /F` on Windows | run_tests | task brief hard requirement 3 |
| F-017-BR-2 | `evidence_dir` always resolves inside the Q-07 evidence root `<evidence_root>/<project_id>/<run_id>/<case_id>/` | run_tests / collect_evidence | §13 Q-07; AGENTS.md D-12 |
| F-017-BR-3 | Tool names and descriptions come from qa-core-py constants, never string literals | tools/list | F-016-BR-3 |

## Testing Strategy

(populated by qa stage)
