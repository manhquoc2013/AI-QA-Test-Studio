---
module: M-007
stage: engineering-designer
features: F-023, F-024, F-025
basis: re-plan ring round 3 (QA wave-2 Changes-requested, zero blocker codes) — plan recorded post-delivery, no revision
---
# Design Plan — M-007 Tauri Desktop UI & Supervisor
## Decision record
D-1 — **No plan revision (re-plan ring round 3).** Context: QA wave-2 round 3 refused with ZERO blocker codes — a certification-level shadow-mutation charge (its isolated verifier snapshot froze; sibling lanes M-002/M-006 wrote ~30 files mid-run), not a product defect. Forces: briefs make `tsc --noEmit` the UI done-signal, defer src-tauri, exclude runtime-browser verification. This seat re-inspected the delivered tree (`apps/desktop-ui`, `crates/qa-supervisor`) against `ba/00-lean-spec.md` + F-023/F-024/F-025 briefs: every design element is present and matching (seams/contracts + acceptance mapping below); the QA report's own §5/§6 fresh sessions re-stamped Pass on the settled tree (6/6 cargo tests, cargo check exit 0, tsc exit 0, `ai-kit verify --as-gate` would_pass: true). Chosen: record the plan as delivered; no revision. Reversal trigger: a blocker naming a product defect, or an AC whose design element is absent/mismatched. Method: none (verification of an unchanged plan).
D-2 — Supervisor = single lifecycle owner, std-only (F-024-BR-4): mandatory `Timeout` type (no None form, AC-11); drain-based idempotence (AC-12/AC-13). Rejected: `windows`/`nix` crates (BR-4 frozen); Job Objects (recorded `SIMPLIFICATION:` + upgrade path). Method: Windows `taskkill /PID <pid> /T /F` + `TerminateProcess` fallback; Unix `process_group(0)` + `killpg` SIGTERM→SIGKILL — resolves the BA open decision (child in its own group so killpg is effective); exercised by the 6-test integration suite (receipts in dev/QA artifacts).
D-3 — Tree-kill proof at OS level: `sup_helper` bin + pidfile grandchild + `pid_alive` probes. Method: existing `qa-core-py` workspace-contract test pattern (named in `supervisor_lifecycle.rs`).
D-4 — UI verification = typecheck-only (no dev server/bundler/test-runner/runtime browser — briefs' frozen rule). Rendered-view claims AC-1/AC-6/AC-7 → release via acceptance map `due_stage`. Method: `tsc --noEmit` via node-direct form `node apps/desktop-ui/node_modules/typescript/bin/tsc --noEmit -p apps/desktop-ui` (owner-sanctioned equivalent; sandbox `npx tsc` resolves a deprecated stub).
D-5 — WS boundary = closed typed 7-event set: `src/types/sop.ts` matches §10.1 at its definition site (`docs/MASTER_SPECIFICATION.md` §10.1 lines 502–507: names + payloads 1:1); `parseWsEvent` → null for unknown/malformed (AC-20); backoff `500·2^n` ms cap 15 s (AC-17); send-on-closed no-op (AC-18). Orchestrator WS bridge = external producer, out of this module.
## Quality-attribute scenarios
QAS-1 (NFR-1): child with grandchild; timeout/stop/stop_all/Drop fires → 0 orphans survive at OS level. Target 0 (§7.2). Oracle: `timeout_kills_tree_including_grandchild`, `drop_leaves_no_orphan_process`, `stop_all_is_idempotent`.
QAS-2 (NFR-2): orchestrator dead/restarted → close → increasing-backoff reconnect; send/dispatch on closed never throws (AC-17/AC-18). Oracle: `use_web_socket.test.ts` backoff + closed-send cases.
QAS-3 (NFR-3): 100% of the UI data model typed to SOP/Heal + §10.1 (AC-15/AC-19). Oracle: tsc exit 0 + `sop_types.test.ts`.
## Seams and contracts
Container view (boundaries this module adds):
```mermaid
flowchart LR
  UI[App.tsx shell] -->|imports| C[6 components]
  UI -->|parseWsEvent| WS[useWebSocket] --> T[sop.ts 7-event union]
  FUT[src-tauri, deferred] -.->|future| SUP[qa-supervisor spawn/stop/stop_all/Drop]
```
C-1 (verified): root `Cargo.toml` lists 4 members; `crates/qa-supervisor/Cargo.toml` has zero `[dependencies]` (triage one-way-door package-boundary seam — additive line only).
C-2 (NEW): supervisor API — `spawn(CommandSpec, Timeout)->io::Result<u32>`; `healthcheck(u32)->Health{Running,Exited,Unknown}`; `stop(u32)->io::Result<StopOutcome>`; `stop_all()->io::Result<()>`; `wait_timeout(u32, Timeout)->io::Result<WaitOutcome>`; `Drop` kills all tracked.
C-3 (verified): WS contract — exactly the 7 §10.1 events; `WS_EVENT_NAMES` + `WsEvent` union in `src/types/sop.ts`; consumer `App.tsx` subscribe switch. Extensionless `../types/sop` import is bundler-resolved (tsc gate), not Node-ESM — recorded quirk, not a defect.
C-4 (NEW): `package.json` script `typecheck` = `tsc --noEmit` (BR-4 done-signal); `tsconfig.json` strict/react-jsx/bundler.
C-5 (NEW): six components at `src/components/{explorer/TestTree, workspace/{IsoCaseForm,ScriptDiffViewer,EvidenceTab}, agents/{AgentStreamPanel,QuickChatBox}}.tsx`, all imported by `App.tsx`.
## Compatibility and rollback
Additive only: new crate + new package; no persisted data, no schema, no other module's public API touched (QA report: no delivered source/test of another module modified). Rollback per step = remove the member line / delete the new trees. No expand→migrate→contract needed.
## Work orders
| WO | Owner | Files | Contract | AC | Verify | Done when |
|---|---|---|---|---|---|---|
| WO-supervisor-rs | engineering-backend-developer-wave-1 | `crates/qa-supervisor/**` (NEW), `Cargo.toml` member line | C-1, C-2 | AC-8..AC-14 | `cargo test --manifest-path crates/qa-supervisor/Cargo.toml --test supervisor_lifecycle` 6 passed exit 0; `cargo check --workspace --all-targets` exit 0 | AC-8..AC-14 green incl. workspace-contract + suite-coverage tests |
| WO-three-pane-layout | engineering-frontend-developer-wave-1 | `apps/desktop-ui/{package.json,tsconfig.json,index.html,src/main.tsx,src/App.tsx}` (NEW) | C-4, C-5 | AC-1..AC-7 | node-direct `tsc --noEmit -p apps/desktop-ui` exit 0; `node --test tests/app_shell.test.ts` (8 cases) | shell files exist, script exact, 100vh 3-col tabbed shell compiles + tests green |
| WO-components-hooks | engineering-frontend-developer-wave-1 | `apps/desktop-ui/src/{types/sop.ts,hooks/useWebSocket.ts,components/**}` (NEW) | C-3, C-5 | AC-15..AC-20 | node-direct tsc exit 0; `node --test tests/sop_types.test.ts tests/use_web_socket.test.ts` | 7-event typed dispatch, backoff, no-throw implemented + tests green |
## Acceptance mapping (AC → design element → oracle)
| AC | Design element | Oracle |
|---|---|---|
| AC-1..AC-4, AC-6, AC-7 | `App.tsx` 100vh 3-col grid + tablist; `main.tsx` mount | `app_shell.test.ts` cases; rendered-view claim (AC-1/6/7) → release per acceptance map |
| AC-5 | shell files + `typecheck` script | `shell_files_exist_and_typecheck_script_is_tsc_no_emit` + tsc exit 0 |
| AC-8 | workspace member, std-only, API surface | `supervisor_is_workspace_member_std_only_with_full_api` + `cargo check --workspace --all-targets` |
| AC-9..AC-12 | `healthcheck`/`stop`/mandatory `Timeout`/`stop_all` | `spawn_then_stop_kills_and_untracks_child`, `timeout_kills_tree_including_grandchild`, `stop_all_is_idempotent` |
| AC-13, AC-14 | `Drop` guard + suite coverage | `drop_leaves_no_orphan_process`, `lifecycle_suite_covers_spawn_stop_timeout_stop_all_drop` + suite exit 0 |
| AC-15 | `src/types/sop.ts` §4.2 + Run/Heal types | `sop_types.test.ts` + tsc exit 0 |
| AC-16, AC-20 | `parseWsEvent` closed 7-event dispatch | `use_web_socket.test.ts` recognize-exactly-7 + unknown-ignored |
| AC-17, AC-18 | backoff + no-throw send/close | `use_web_socket.test.ts` backoff + closed-send |
| AC-19 | six components compile | `six_components_exist_and_typecheck_gate_covers_them` + tsc exit 0 |
## Risks and open decisions
R-1: taskkill "already gone" detection is English-substring based; non-English locale degrades the clean no-op to the direct-kill fallback. Owner: reviewer / future `windows`-crate migration.
R-2: taskkill-failure fallback covers only the direct child; Job Objects close the gap structurally. Owner: future maintainer (upgrade path recorded in `lib.rs`).
R-3: hardcoded color literals (no design-contract token layer in this environment). Owner: ui-ux design seat.
R-4: rendered-view claims AC-1/AC-6/AC-7 deferred to release (briefs exclude runtime-browser verification). Owner: release QA.
