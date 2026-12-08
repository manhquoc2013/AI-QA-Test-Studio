---
id: F-018
name: qa-workspace-mcp (Safe Filesystem & Diff)
slug: qa-workspace-mcp
module-id: M-005
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:10:49Z
last-updated: 2026-12-07T03:15:33Z
locked-fields: []
version: 1
consumed_by_modules: []
depends_on:
  - F-016
source-paths:
  - crates/qa-workspace-mcp/src/main.rs
  - crates/qa-workspace-mcp/tests/tools_contract.rs
  - crates/qa-workspace-mcp/test/tools_contract.rs
---
# Feature: qa-workspace-mcp (Safe Filesystem & Diff)

## Description

`crates/qa-workspace-mcp` is a Rust MCP server speaking JSON-RPC 2.0 over stdio, giving the
orchestrator safe workspace access: `list_files` and `read_file` for relative paths inside the
workspace root, `preview_diff` for unified diffs without side effects, and `apply_patch` which
verifies the file's `expected_sha256` against the current bytes before writing and refuses on
mismatch (§10.2). Every path is confined to the workspace root: `..` traversal, absolute paths
outside the root, and symlinks that resolve outside the root are all refused (§10.2). Tool
descriptions match the shared `ipc.schema.json` contract (F-016).

## Business Intent

The GĐ2/GĐ3 healing flow needs a program to propose and apply locator patches to test/POM files
without clobbering a file the user edited by hand — the checksum gate is the §10.2 rule "tránh ghi
đè khi file đã bị sửa tay" — and without any read or write escaping the project workspace. The
path-confinement guarantees the safety of every file operation an MCP client can request.

## Flow Summary

Main: client → `initialize` → `tools/list` → `list_files`/`read_file` (containment check:
canonicalize + symlink resolution must stay inside the root, else refuse) → `preview_diff` (diff
only, file bytes untouched) → `apply_patch{path, patch, expected_sha256}` → recompute sha256 of
the file's current bytes → match: write and respond success; mismatch: refuse and the error names
the checksum mismatch, bytes unchanged. Error: path traversal / outside-root / symlink escape →
refusal; malformed patch → error, file unchanged; unknown method → JSON-RPC error -32601; the
server stays alive after every error.

## Acceptance Criteria

- AC-17 (Must): Given a relative path inside the workspace root, when `list_files` or `read_file` is called, then the directory entries or file content are returned; a `read_file` on a nonexistent path returns an error result, never a panic. Source: §10.2.
- AC-18 (Must): Given a path containing `..`, an absolute path outside the workspace root, or a symlink whose resolved target escapes the root, when any tool processes it, then the operation is refused with an error and no read or write occurs outside the root. Source: §10.2, task brief hard requirement 4.
- AC-19 (Must): Given a file and a proposed change, when `preview_diff` is called, then the response is a unified diff of the change and the file's bytes are unchanged afterward. Source: §10.2.
- AC-20 (Must): Given `apply_patch` with an `expected_sha256` equal to the sha256 of the file's current bytes, when called, then the patch is applied, the response reports success, and a subsequent `read_file` shows the new content. Source: §10.2, task brief hard requirement 4.
- AC-21 (Must): Given `apply_patch` with an `expected_sha256` that differs from the sha256 of the file's current bytes, when called, then the write is refused, the response error names the checksum mismatch, and the file's bytes are unchanged. Source: §10.2, task brief hard requirement 4.
- AC-22 (Must): Given `tools/list` after `initialize`, when called, then the response lists exactly the 4 tools (`list_files`, `read_file`, `preview_diff`, `apply_patch`) with descriptions matching `crates/qa-core-py/contracts/ipc.schema.json`. Source: task brief hard requirement 5; oracle `cargo test --manifest-path crates/qa-workspace-mcp/Cargo.toml --test tools_contract`.
- AC-23 (Must): Given a malformed patch (truncated hunk, invalid header), when `apply_patch` is called, then the server returns an error result, the file is unchanged, and the server remains alive. Source: task brief hard requirement 4 [derived: failure-side of AC-20].

## In Scope

- Source-path plan (3 of the 15 triage edit-target files): `crates/qa-workspace-mcp/{Cargo.toml, src/main.rs, tests/tools_contract.rs}`.
- Tools `list_files`, `read_file`, `preview_diff`, `apply_patch` over JSON-RPC 2.0 stdio.
- Path confinement: `..` traversal, absolute paths outside the root, symlinks escaping the root.
- `apply_patch` gated by `expected_sha256` verification against current bytes before writing (§10.2).

## Out of Scope

- `run_tests`/`collect_evidence` — F-017.
- Contract authoring (`ipc.schema.json`, qa-core-py) — F-016.
- Git operations: `apply_patch` writes files only; no commit/stage/branch handling.
- Self-healing decision logic (thresholds 0.65/0.85, `healing_patches` storage) — M-006.
- Network or database access — filesystem-only tools.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| MCP client (Python orchestrator, desktop shell) | caller | Requests file reads, diffs and patched writes inside the workspace root (§10.2) |
| qa-workspace-mcp process | executor | Enforces root confinement and the checksum gate on every operation |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- `PatchRequest {path, patch, expected_sha256}` — request payload of `apply_patch` (§10.2).
- Workspace file/dir entries addressed by root-relative paths.
- Shared types `ToolDescriptor`/`ToolResult`/`McpRequest`/`McpResponse` — owned by F-016.
- No persistent database entity in this feature.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-018-BR-1 | Every path is confined to the workspace root after canonicalization and symlink resolution | all tools | §10.2; task brief hard requirement 4 |
| F-018-BR-2 | `apply_patch` never writes unless `expected_sha256` equals the sha256 of the file's current bytes | apply_patch | §10.2; task brief hard requirement 4 |
| F-018-BR-3 | Tool names and descriptions come from qa-core-py constants, never string literals | tools/list | F-016-BR-3 |

## Testing Strategy

(populated by qa stage)
