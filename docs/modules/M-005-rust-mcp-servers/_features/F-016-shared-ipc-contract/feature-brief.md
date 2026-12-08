---
id: F-016
name: Shared IPC Contract (Rust ↔ Python)
slug: shared-ipc-contract
module-id: M-005
status: implemented
classification: local
priority: high
created: 2026-11-30T03:10:40Z
last-updated: 2026-12-07T03:15:32Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - crates/qa-core-py/src/lib.rs
  - crates/qa-core-py/src/json.rs
  - crates/qa-core-py/src/sha256.rs
  - crates/qa-core-py/tests/contract_shape.rs
  - services/agent-orchestrator/tests/test_ipc_contract.py
  - crates/qa-core-py/test/contract_shape.rs
---
# Feature: Shared IPC Contract (Rust ↔ Python)

## Description

`crates/qa-core-py` is the shared library both MCP servers are built on and the home of the
single-source IPC contract between Rust and Python. With zero external dependencies (std only) it
provides: a hand-written JSON parser/serializer (escaping `"` `\` `\n` `\t` and `\uXXXX` unicode),
a hand-written SHA-256, JSON-RPC 2.0 message types (`McpRequest`/`McpResponse`), the shared
`ToolDescriptor`/`ToolResult` types and the tool-name constants. `crates/qa-core-py/contracts/ipc.schema.json`
declares the 6-tool contract; the Rust tests of both servers and the Python test
`services/agent-orchestrator/tests/test_ipc_contract.py` assert against this one file, so tool
names, descriptions and required params can never drift between the Rust and Python sides (§13:
one IPC contract source with contract tests in CI). The feature also defines the workspace root
`Cargo.toml` (members = the 3 crates, resolver 2, edition 2021).

## Business Intent

Both MCP servers and the Python orchestrator must agree on tool names and parameters without
restating them anywhere; the schema is that single source (§13, MODULE_PLAN §4). Hand-written
std-only primitives keep the workspace buildable offline with cargo 1.96.0 in this sandbox and
remove every external-dependency supply-chain surface (triage done_oracle: zero-dependency
workspace; `cargo check --workspace --all-targets` exits 0).

## Flow Summary

Contract: `ipc.schema.json` (6 tools, required params) → qa-core-py tool-name constants mirror it
→ F-017/F-018 servers register tools from the constants → both servers' `tools_contract` tests and
the Python `test_ipc_contract.py` assert against the same schema. Library: JSON value → serialize
(escape `"` `\` `\n` `\t`, unicode) → text → parse → equal value (round-trip); byte input →
SHA-256 → digest (pinned vectors). JSON-RPC: message → `McpRequest` parse (jsonrpc "2.0", id,
method, params) → `McpResponse` with matching id and result xor error. Error: malformed JSON or a
message with jsonrpc ≠ "2.0" / missing id or method yields a parse error, never a panic.

## Acceptance Criteria

- AC-1 (Must): Given the workspace root `Cargo.toml` declaring members = the 3 crates with resolver "2" and edition 2021, when `cargo check --workspace --all-targets` runs, then it exits 0 and no `Cargo.toml` in the workspace declares any external dependency — every crate is std-only. Source: task brief hard requirement 1; triage done_oracle.
- AC-2 (Must): Given a JSON value whose strings contain a double quote, a backslash, a newline, a tab and a non-ASCII character, when it is serialized to text and that text is parsed back, then the result equals the original value and the serialized text carries the escaped forms `\"` `\\` `\n` `\t` with unicode preserved or `\uXXXX`-escaped so the round-trip holds. Source: task brief hard requirement 2; oracle `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test json_roundtrip`.
- AC-3 (Must): Given malformed JSON input — unterminated string, trailing garbage after a complete value, an invalid escape, or `\u` followed by non-hex digits — when parsed, then the parser returns an error result and never panics or yields a partial value. Source: task brief hard requirement 2 [derived: failure-side of the round-trip rule; both servers parse untrusted client input over stdio].
- AC-4 (Must): Given the byte inputs `""` and `"abc"`, when hashed with the hand-written SHA-256, then the digests equal exactly `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` and `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. Source: task brief hard requirement 2; oracle `cargo test --manifest-path crates/qa-core-py/Cargo.toml --test sha256_vectors`.
- AC-5 (Should): Given the 56-byte two-block NIST FIPS 180-2 test input `abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq`, when hashed, then the digest equals `248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1`. Source: NIST FIPS 180-2 test vector [derived: the two pinned vectors are single-block inputs; padding and block chaining are otherwise untested].
- AC-6 (Must): Given a `McpRequest` with jsonrpc "2.0", id, method and params, when it is serialized and parsed back, then all fields survive exactly; and given a message with jsonrpc ≠ "2.0" or a request missing id or method, when parsed, then it yields a parse error, never a panic; a `McpResponse` carries the request's id and exactly one of result or error. Source: task brief hard requirement 2 [derived: the stdio transport of F-017/F-018 is built on these types].
- AC-7 (Must): Given `crates/qa-core-py/contracts/ipc.schema.json` as the single contract home, when the qa-core-py tool-name constants are compared with it, then the constant set equals the schema's tool set exactly: `run_tests`, `collect_evidence`, `list_files`, `read_file`, `preview_diff`, `apply_patch` — 6 tools, each declaring its required params. Source: task brief hard requirement 5.
- AC-8 (Must): Given the same `ipc.schema.json` read from the Python side, when `python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q` runs, then it exits 0 having asserted the tool-name set and required params against the schema. Source: task brief hard requirement 5; triage done_oracle.

## In Scope

- Workspace definition (root `Cargo.toml`: members, resolver 2, edition 2021) and `crates/qa-core-py/Cargo.toml` — std-only.
- Source-path plan (9 of the 15 triage edit-target files): root `Cargo.toml`; `crates/qa-core-py/{Cargo.toml, contracts/ipc.schema.json, src/json.rs, src/lib.rs, src/sha256.rs, tests/json_roundtrip.rs, tests/sha256_vectors.rs}`; `services/agent-orchestrator/tests/test_ipc_contract.py` (the only new file under `services/`).
- `ToolDescriptor`, `ToolResult`, `McpRequest`, `McpResponse`, tool-name constants; JSON round-trip and SHA-256 integration tests.

## Out of Scope

- The two server binaries and their `tools_contract` tests — F-017, F-018.
- Any external crate (serde/tokio/rmcp/anyhow/…) — zero-dependency is frozen (BR-2).
- PyO3 FFI binding despite the crate name; HTTP/WebSocket transport (stdio-only JSON-RPC).
- Schema edits by the dev seat: `crates/qa-core-py/contracts/` sits outside the dev seat's write boundary — schema changes are contract authoring, not implementation.
- macOS process-kill equivalent (Q-05 cross-platform parity is deferred to the GĐ4 supervisor scope).

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| MCP client (Python orchestrator, desktop shell) | caller | Consumes `McpRequest`/`McpResponse` and the schema as the contract reference (§13) |
| qa-runner-mcp / qa-workspace-mcp | consumer | Register tools from qa-core-py constants (§10.2) |
| QA / CI | verifier | Runs `tools_contract` and `test_ipc_contract.py` against the schema |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- `ToolDescriptor {name, description, input_schema}` — shared with F-017/F-018.
- `ToolResult {content, is_error}` — shared with F-017/F-018.
- `McpRequest {jsonrpc, id, method, params}` / `McpResponse {jsonrpc, id, result|error}`.
- Contract tool entries: `run_tests`, `collect_evidence`, `list_files`, `read_file`, `preview_diff`, `apply_patch` (schema).

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-016-BR-1 | `ipc.schema.json` is the single source of truth for tool names, descriptions and required params; no tool set is stated anywhere else | IPC contract | §13; task brief hard requirement 5 |
| F-016-BR-2 | Zero external dependencies across the Rust workspace (std only) | Cargo workspace | task brief hard requirement 1 |
| F-016-BR-3 | Tool-name constants in qa-core-py are the only Rust-side names; servers reference the constants, never string literals | lib + servers | task brief hard requirement 2 [derived: purpose of constants is to prevent name drift] |

## Testing Strategy

(populated by qa stage)
