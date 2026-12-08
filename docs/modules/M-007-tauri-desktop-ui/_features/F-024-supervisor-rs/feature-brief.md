---
id: F-024
name: supervisor.rs (Process Lifecycle, No Orphans)
slug: supervisor-rs
module-id: M-007
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:11:26Z
last-updated: 2026-12-07T05:39:18Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - crates/qa-supervisor/src/lib.rs
  - crates/qa-supervisor/src/bin/sup_helper.rs
  - crates/qa-supervisor/tests/supervisor_lifecycle.rs
  - crates/qa-supervisor/test/supervisor_lifecycle.rs
---
# Feature: supervisor.rs (Process Lifecycle, No Orphans)

## Description

`crates/qa-supervisor` is a new, std-only Rust library crate (no external dependencies), added as a member of the workspace `Cargo.toml`. It owns the lifecycle of the Python sidecar and the MCP server child processes so the desktop app never leaves an orphan behind (§7.2, §9): `spawn` starts a child in its own process group, `healthcheck` reports whether it is still running, `stop` terminates one child and its whole process tree — via Windows `taskkill /PID <pid> /T /F` or Unix `killpg` (cross-platform, §13 Q-05) — and `stop_all` tears down every tracked child. Every command carries a mandatory timeout, and a `Drop` guard kills all children when the app exits or the supervisor is dropped, so a crash or cancel run cannot leak processes.

## Business Intent

Process-tree hygiene is a hard reliability requirement (§7.2 "Treo tiến trình con / Process mồ côi"): a hung Playwright browser or runner must never survive the app. The supervisor is the single place that guarantees no orphan child process on timeout, cancel, crash or normal exit, on both macOS and Windows (Q-05).

## Flow Summary

Main: app starts the supervisor → `spawn(cmd, args, timeout)` puts the child in a process group and registers it → `healthcheck(pid)` reports running/exited → `stop(pid)` kills the whole tree (Windows `taskkill /PID <pid> /T /F`, Unix `killpg`) → `stop_all()` drains the registry. Alternate: a command exceeds its mandatory timeout → the supervisor kills the whole tree and returns a timeout result. Error/exit: on `Drop` (normal exit, cancel, or panic unwind) every tracked child is killed, leaving no orphan; `stop_all` on an empty or already-stopped registry is a no-op (idempotent).

## Acceptance Criteria

- AC-8 (Must): Given the workspace `Cargo.toml`, when inspected, then `crates/qa-supervisor` is listed as a member, its own `Cargo.toml` declares no external dependency (std-only), and `src/lib.rs` exposes `spawn`, `healthcheck`, `stop`, `stop_all`. Oracle: `cargo check --workspace --all-targets` exits 0. Source: task brief.
- AC-9 (Must): Given a spawned child (e.g. a long-running or sleeping process), when `healthcheck` is called, then it reports running while alive and exited/not-running after the process ends. Source: task brief [derived: observable liveness contract].
- AC-10 (Must): Given a running child that has spawned its own sub-processes, when `stop` is called, then the whole process tree is terminated — via `taskkill /PID <pid> /T /F` on Windows and `killpg` on Unix — and no descendant survives. Source: task brief; §13 Q-05 (cross-platform tree kill is mandatory).
- AC-11 (Must): Given a command that runs beyond its mandatory timeout, when the timeout elapses, then the supervisor kills the whole process tree and reports the timeout; no orphan process remains. Source: §7.2 "đặt timeout bắt buộc cho mọi lệnh chạy và kill clean-up".
- AC-12 (Must): Given `stop_all` called twice, or on an empty/already-stopped registry, when called, then the second call is a no-op that neither errors nor panics. Source: task brief [derived: idempotence/repetition edge].
- AC-13 (Must): Given the supervisor is dropped (app exit, cancel run, or panic unwind), when the drop guard runs, then every tracked child is killed and no process leaks. Source: §7.2 "kill clean-up khi app thoát".
- AC-14 (Must): Given `crates/qa-supervisor/tests/supervisor_lifecycle.rs`, when `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle` runs, then the suite passes and covers at least: spawn+stop, timeout kill, `stop_all` idempotent, and no process leak after drop. Source: task brief (exact gate command).

## In Scope

- New std-only crate `crates/qa-supervisor` (`Cargo.toml` + `src/lib.rs`) as a workspace member.
- API `spawn` / `healthcheck` / `stop` / `stop_all`.
- Cross-platform whole-tree kill: Windows `taskkill /PID <pid> /T /F`, Unix `killpg` (§13 Q-05).
- Mandatory timeout on every command; Drop guard for no-orphan teardown (§7.2).
- Integration test `tests/supervisor_lifecycle.rs`.

## Out of Scope

- `src-tauri` Tauri v2 shell that calls the supervisor — deferred/optional stretch goal, never a blocking AC.
- qa-runner-mcp / qa-workspace-mcp internals (their own timeout tree-kill is M-005).
- Windows-only implementation: must be cross-platform (Q-05).
- Network, protocol, IPC, or any MCP surface.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| Supervisor crate | executor | Owns child process groups; enforces timeout + tree-kill + Drop teardown (§7.2) |
| Child processes (Python sidecar, MCP servers) | managed | Spawned in their own process group; killed on stop/timeout/drop |
| End user | none | Single local user, no auth/RBAC in MVP (§13 Q-04) |

## Entities

- `Supervisor` — registry of tracked child processes (pid + process group); owns teardown on Drop.
- `ChildProcess` handle — pid, process-group id, timeout, liveness state (running/exited).
- No persistent database entity in this feature.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-024-BR-1 | Every command carries a mandatory timeout; on expiry the whole process tree is killed | spawn/stop | §7.2 |
| F-024-BR-2 | Tree-kill is cross-platform: `taskkill /PID <pid> /T /F` (Windows) or `killpg` (Unix) | stop/timeout | §13 Q-05; task brief |
| F-024-BR-3 | No orphan process may survive a Drop (normal exit, cancel, panic) | Drop guard | §7.2 |
| F-024-BR-4 | The crate is std-only: no external dependencies | Cargo.toml | task brief |

## Testing Strategy

(populated by qa stage)
