---
id: F-025
name: React Components & WebSocket Hooks
slug: react-components-hooks
module-id: M-007
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:11:31Z
last-updated: 2026-12-07T05:39:19Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/hooks/useWebSocket.ts
  - apps/desktop-ui/src/types/sop.ts
  - apps/desktop-ui/test/useWebSocket.test.ts
---
# Feature: React Components & WebSocket Hooks

## Description

`src/types/sop.ts` defines TypeScript types that mirror the SOP artifact exchanged between agents (§4.2): `sop_version`, `project_id`, and nested `Story → Scenario → TestCase` with `case_id`, `title`, `objective`, `test_type`, `priority`, `binding_status` (`UNBOUND`/`BOUND`), `review_flag` (`VERIFIED`/`ASSUMPTION_NEEDS_REVIEW`), `preconditions`, `test_data`, `steps`, `postconditions` — plus the Run/Heal model: run statuses `PENDING`/`PASSED`/`FAILED`/`HEALED`/`SKIPPED` and `HealingPatch {case_id, file_path, confidence, unified_diff}`. `src/hooks/useWebSocket.ts` connects to the Python orchestrator's WebSocket bridge and parses/dispatches exactly the 7 events of §10.1 — `session.started`, `agent.status`, `sop.updated`, `test.progress`, `healing.diff_ready`, `session.completed`, `session.error` — with reconnect backoff and no throw on a closed socket.

## Business Intent

Types keep the UI's data model in lockstep with the SOP/Heal contract, and the WebSocket hook is the single translation point from orchestrator events to UI state — so the desktop shell reacts to live agent progress, healing diffs and session errors without any component hand-parsing JSON. The 7-event contract (§10.1) is the API boundary; reconnect backoff and no-throw-on-closed keep the UI alive across a restarted or dead orchestrator.

## Flow Summary

Main: a component calls `useWebSocket(url)` → the hook connects → on each inbound message it parses the event name and dispatches to the matching typed handler (the 7 §10.1 events); unknown events are ignored. On disconnect/close the hook schedules a reconnect with increasing backoff and re-attaches; sending/dispatching on a closed socket does not throw. Error: malformed/unknown payload → ignored, no throw, UI state unchanged; the six components (`TestTree`, `IsoCaseForm`, `ScriptDiffViewer`, `EvidenceTab`, `AgentStreamPanel`, `QuickChatBox`) compile against these types and pass the typecheck gate.

## Acceptance Criteria

- AC-15 (Must): Given `src/types/sop.ts`, when inspected, then it exports TypeScript types matching the §4.2 SOP artifact (sop_version, project_id, stories→scenarios→test_cases with case_id/title/objective/test_type/priority/binding_status/review_flag/preconditions/test_data/steps/postconditions) and the Run/Heal model (statuses PENDING/PASSED/FAILED/HEALED/SKIPPED; HealingPatch with case_id/file_path/confidence/unified_diff). Source: §4.2, §10.1.
- AC-16 (Must): Given an inbound WebSocket message, when `useWebSocket` parses it, then exactly the 7 events of §10.1 — `session.started`, `agent.status`, `sop.updated`, `test.progress`, `healing.diff_ready`, `session.completed`, `session.error` — are recognized and dispatched to their typed handlers. Source: §10.1, task brief.
- AC-17 (Must): Given the socket disconnects or fails to open, when the hook handles it, then it reconnects with increasing backoff (the delay grows between attempts). Source: task brief.
- AC-18 (Must): Given a closed socket, when the hook sends or dispatches, then no exception is thrown (the failure is handled/ignored) and the app does not crash. Source: task brief.
- AC-19 (Must): Given the six components — `TestTree.tsx`, `IsoCaseForm.tsx`, `ScriptDiffViewer.tsx`, `EvidenceTab.tsx`, `AgentStreamPanel.tsx`, `QuickChatBox.tsx` — when the typecheck gate runs, then they all compile with exit 0. Source: task brief; §9 folder map.
- AC-20 (Should): Given an inbound message with an unknown or malformed event name, when `useWebSocket` parses it, then it is ignored (not dispatched to any handler) and no throw occurs. Source: §10.1 [derived: failure-side of AC-16].

## In Scope

- `src/types/sop.ts` — SOP artifact types + Run/Heal model types (§4.2, §10.1).
- `src/hooks/useWebSocket.ts` — connect, parse/dispatch the 7 §10.1 events, reconnect backoff, no-throw-on-closed.
- The six components: `TestTree`, `IsoCaseForm`, `ScriptDiffViewer`, `EvidenceTab`, `AgentStreamPanel`, `QuickChatBox` (as typed, compilable components).
- Typecheck gate (shared with F-023's `package.json`).

## Out of Scope

- `App.tsx` 3-pane layout, tab navigation, and shell files — F-023.
- `crates/qa-supervisor` — F-024.
- `src-tauri` Tauri v2 Rust shell — deferred/optional stretch goal.
- A live Python orchestrator for acceptance: the hook is verified by typecheck + its unit behavior, not an end-to-end WS session in this environment.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| End user (QA operator) | single-local | Reads agent stream, sends quick chat; single local user, no auth (§13 Q-04) |
| useWebSocket hook | adapter | Single translation point: WS events → typed dispatch (§10.1) |
| Frontend developer | author | Implements types, hook, and the six components |

## Entities

- `SopArtifact`, `Story`, `Scenario`, `TestCase` (with `binding_status`, `review_flag`) — mirror §4.2.
- `RunStatus` (`PENDING`/`PASSED`/`FAILED`/`HEALED`/`SKIPPED`), `HealingPatch {case_id, file_path, confidence, unified_diff}`.
- WebSocket event union of the 7 §10.1 event types.
- No persistent database entity in this feature.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-025-BR-1 | `useWebSocket` recognizes exactly the 7 §10.1 events; anything else is ignored, never dispatched | useWebSocket | §10.1 |
| F-025-BR-2 | Reconnect uses increasing backoff; sending/dispatching on a closed socket never throws | useWebSocket | task brief |
| F-025-BR-3 | UI types stay in lockstep with the SOP/Heal contract, not free-form JSON | types/sop.ts | §4.2, §10.1 |

## Testing Strategy

(populated by qa stage)
