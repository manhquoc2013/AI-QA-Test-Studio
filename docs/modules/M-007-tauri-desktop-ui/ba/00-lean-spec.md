---
module: M-007
stage: engineering-business-analyst
output: lean
source: docs/MASTER_SPECIFICATION.md §4.2/§7.2/§8/§9/§10.1/§13 Q-05, docs/modules/M-007-tauri-desktop-ui/module-brief.md, TRI-1796619900068-cdf9
features: F-023, F-024, F-025
---
# Lean Spec — M-007 Tauri Desktop UI & Supervisor

## Scope & Non-Goals
Scope: Tauri v2 3-pane desktop shell (React/TS, 100vh — Test Explorer / Workspace+Diff+Evidence / Agent Stream+Quick Chat, §8) with `typecheck` = `tsc --noEmit` as done-signal (no dev server); new std-only Rust crate `crates/qa-supervisor` (workspace member) owning sidecar/MCP child lifecycle — `spawn`/`healthcheck`/`stop`/`stop_all`, cross-platform whole-tree kill (`taskkill /PID <pid> /T /F` Windows, `killpg` Unix), mandatory timeout, Drop guard (§7.2, §9, §13 Q-05); `types/sop.ts` + `useWebSocket.ts` parsing exactly the 7 §10.1 events with reconnect backoff and no-throw-on-closed.
Non-goals: `src-tauri` Tauri v2 Rust shell (calls qa-supervisor) — explicit stretch goal, deferred/optional, never a blocking AC; dev server / bundling / packaging / runtime-browser verification; PyO3 FFI; a live Python orchestrator for acceptance (hook verified by typecheck + unit behavior).

## Actors & Flows
Actors: End user (QA operator) — single local user, no auth (§13 Q-04); the desktop shell (`App.tsx`) as surface; the supervisor crate (executor of child processes); the `useWebSocket` hook (adapter to orchestrator events). The Python orchestrator is an external event producer, not part of this module.
F-023 (layout): `main.tsx` → `App.tsx` → 100vh 3 columns (TestTree / tabbed Workspace / AgentStream+QuickChat); tab click switches the middle pane; empty explorer renders an empty state; broken import → `tsc` exit non-zero.
F-024 (supervisor): `spawn` (process group) → `healthcheck` (running/exited) → `stop` (tree kill) / `stop_all` (drain, idempotent); timeout → tree kill; `Drop` → kill all, no orphan.
F-025 (types+hook): `useWebSocket` connect → parse event name → dispatch to one of the 7 typed §10.1 handlers; unknown event ignored; disconnect → reconnect with backoff; closed socket → no throw.

## Acceptance Index (ids only — criterion text lives in the feature briefs)
### F-023 — 3-Pane Desktop Layout
- AC-1..AC-5 Must; AC-6..AC-7 Should. Unhappy-path edge: AC-7 (data-empty).
### F-024 — supervisor.rs (Process Lifecycle, No Orphans)
- AC-8..AC-14 Must. Unhappy-path edge: AC-11 (time/timeout), AC-12 (repetition/idempotent), AC-13 (lifecycle/drop).
### F-025 — React Components & WebSocket Hooks
- AC-15..AC-19 Must; AC-20 Should. Unhappy-path edge: AC-18 (closed socket), AC-20 (unknown event).

## Verification (module done-oracle — exact gate commands)
1. `npm install --prefix apps/desktop-ui` (once)
2. `npx tsc --noEmit -p apps/desktop-ui` — exit 0 (F-023/F-025 done-signal)
3. `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle` (F-024)
4. `cargo check --workspace --all-targets`
5. Regression: `python -m pytest services/agent-orchestrator/tests/test_secret_masker.py services/agent-orchestrator/tests/test_storage.py services/agent-orchestrator/tests/test_ingestion.py services/agent-orchestrator/tests/test_sop_models.py -q` (103 passed)
6. Regression: `python -m pytest services/agent-orchestrator/tests/test_a11y_snapshot.py services/agent-orchestrator/tests/test_pom_codegen.py services/agent-orchestrator/tests/test_self_healing.py services/agent-orchestrator/tests/test_evidence_store.py -q` (40 passed)
7. Regression: `python -m pytest services/agent-orchestrator/tests/test_ipc_contract.py -q` (1 passed)
8. Regression: `python scripts/check_layers.py` (exit 0)

## Cross-feature Business Rules & NFRs
BR-1: Window height locked to 100vh, exactly 3 columns, no nested mixed scroll (§8).
BR-2: Every supervised command carries a mandatory timeout; on expiry or app exit the whole process tree is killed — `taskkill /PID <pid> /T /F` (Windows) / `killpg` (Unix) — no orphan survives (§7.2, §13 Q-05).
BR-3: `useWebSocket` recognizes exactly the 7 §10.1 events and dispatches them typed; anything else is ignored (§10.1).
BR-4: The supervisor crate is std-only; `package.json` script `typecheck` is exactly `tsc --noEmit`.
NFR-1 Reliability (resource utilization): 0 orphan child processes after timeout, stop, stop_all or Drop (§7.2; AC-11, AC-13, AC-14).
NFR-2 Reliability (availability): UI survives a dead/restarted orchestrator — reconnect backoff + no-throw-on-closed (task brief; AC-17, AC-18).
NFR-3 Maintainability (type safety): 100% of the UI data model typed to the SOP/Heal contract (§4.2, §10.1; AC-15, AC-19).

## Constraints & Boundaries
- Frozen: no code copied from `knowledges/` (Q-09); supervisor crate std-only; `src-tauri` deferred/optional, never a blocking AC.
- Write boundary: `apps/desktop-ui/**` (F-023/F-025) and `crates/qa-supervisor/**` + root `Cargo.toml` member line (F-024); `docs/intel/_intake/**` read-only.
- Triage seam anchor: root `Cargo.toml` lists 3 members (qa-core-py, qa-runner-mcp, qa-workspace-mcp) — adding qa-supervisor is the one-way-door package-boundary change (triage `risk_facts: package_boundary`).

## Open Decisions
- macOS `killpg` correctness depends on the child being spawned into its own process group (e.g. `setsid` / `CREATE_NEW_PROCESS_GROUP`); the backend developer must establish the group so tree-kill is effective. Owner: engineering-backend-developer-wave-1.
- F-023 and F-025 are co-implemented by the frontend wave (`App.tsx` imports the six components F-025 owns); no `depends_on` needed — both ship in frontend-dev-w1, F-024 ships independently in backend-dev-w1.
