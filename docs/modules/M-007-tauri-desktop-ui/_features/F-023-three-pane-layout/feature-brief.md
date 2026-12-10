---
id: F-023
name: 3-Pane Desktop Layout (Tauri v2 + React/TS)
slug: three-pane-layout
module-id: M-007
status: implemented
classification: local
priority: medium
created: 2026-11-30T03:11:23Z
last-updated: 2026-12-07T05:39:18Z
locked-fields: []
version: 1
consumed_by_modules: []
source-paths:
  - apps/desktop-ui/src/App.tsx
  - apps/desktop-ui/src/main.tsx
  - apps/desktop-ui/test/App.test.tsx
---
# Feature: 3-Pane Desktop Layout (Tauri v2 + React/TS)

## Description

The desktop shell is the app's single 3-column surface (§8): a left **Test Explorer** (project toolbar plus a hierarchical Story → Scenario → TestCase tree with `binding_status` / `last_run_status` badges and quick filters), a middle **Workspace** holding three tabs — Test Case (ISO 29119) form (`IsoCaseForm`), Automation & Diff side-by-side viewer (`ScriptDiffViewer`), and Evidence (`EvidenceTab`) — and a right column with the multi-agent progress stream (`AgentStreamPanel`) and the free-chat input (`QuickChatBox`). The shell renders inside a container locked to `100vh` with no nested mixed-scroll regions; each column scrolls independently. `App.tsx` is mounted by `src/main.tsx` onto the `index.html` root, and the shell files are `package.json` (script `typecheck` = `tsc --noEmit`), `tsconfig.json`, `index.html`, `src/main.tsx`.

## Business Intent

Gives the local QA operator one window to import a spec, review and edit ISO 29119 cases, approve/reject healing diffs, watch evidence, and drive the agents — without a terminal. The 100vh 3-pane layout is the §8 rule; the typecheck gate is the only done-signal for this feature (no dev server, no runtime browser required in this environment).

## Flow Summary

Boot: `src/main.tsx` renders `App.tsx` into the `index.html` root. `App.tsx` lays out three columns at 100vh: left `TestTree` (Test Explorer), middle tabbed Workspace (`IsoCaseForm` / `ScriptDiffViewer` / `EvidenceTab`), right `AgentStreamPanel` + `QuickChatBox`. A user clicks a tab to switch the middle pane; each pane scrolls independently. Error/empty: with no project or stories yet, `TestTree` renders an empty state rather than crashing; a broken import or type error fails `tsc --noEmit` with a non-zero exit so the defect is caught before runtime.

## Acceptance Criteria

- AC-1 (Must, amended 2026-12-10 by ADR-014): Given `src/main.tsx` mounting `App.tsx`, when the app renders, then the window shows a 56px navigation rail and a 48px topbar above exactly three panes in a container locked to 100vh: left Test Explorer (`TestTree`), middle Workspace, right Agent Stream + Quick Chat; Settings opens as a modal popup, never a fourth column. Source: §8 (amended), ADR-014.
- AC-2 (Must): Given the layout, when the left column renders, then it hosts the `TestTree` component at `src/components/explorer/TestTree.tsx`. Source: §8, §9 folder map, task brief.
- AC-3 (Must): Given the layout, when the middle column renders, then it is a tabbed Workspace whose tabs are exactly `IsoCaseForm`, `ScriptDiffViewer`, `EvidenceTab` (from `src/components/workspace/*`). Source: §8, task brief.
- AC-4 (Must): Given the layout, when the right column renders, then it hosts `AgentStreamPanel` and `QuickChatBox` (from `src/components/agents/*`). Source: §8, task brief.
- AC-5 (Must): Given the app shell files `apps/desktop-ui/{package.json, tsconfig.json, index.html, src/main.tsx}`, when inspected, then they exist and `package.json` defines script `typecheck` = `tsc --noEmit`; running `npx tsc --noEmit -p apps/desktop-ui` exits 0 with no dev server required. Source: task brief (typecheck exit 0 is the done-signal).
- AC-6 (Should): Given the 100vh container, when rendered, then each of the three columns scrolls independently and no nested mixed-scroll region is introduced (§8 "không lồng nhiều vùng cuộn hỗn loạn"). Source: §8.
- AC-7 (Should): Given an empty project state (no Story/Scenario/Case), when the left `TestTree` renders, then an empty state is shown and the app does not crash. Source: §8 [derived: data-empty edge].

## In Scope

- `apps/desktop-ui/src/App.tsx` 3-pane 100vh shell + `src/main.tsx` mount + `index.html` root.
- Shell files `package.json` (script `typecheck` = `tsc --noEmit`) and `tsconfig.json`.
- Column composition and middle-pane tab navigation wiring (imports of the six components).
- Typecheck gate `npx tsc --noEmit -p apps/desktop-ui`.

## Out of Scope

- Component internals (`TestTree`, `IsoCaseForm`, `ScriptDiffViewer`, `EvidenceTab`, `AgentStreamPanel`, `QuickChatBox`) — F-025.
- WebSocket hook `useWebSocket.ts` and `types/sop.ts` — F-025.
- `src-tauri` (Tauri v2 Rust shell calling qa-supervisor) — explicit stretch goal, deferred/optional, never a blocking AC.
- `crates/qa-supervisor` — F-024.
- Dev server, bundling, packaging, runtime browser verification.

## Roles + Permissions

| Role | Level | Notes |
|---|---|---|
| End user (QA operator) | single-local | Views the three panes and switches workspace tabs; single local user, no auth/RBAC in MVP (§13 Q-04) |
| Desktop shell (`App.tsx`) | surface | Owns the 100vh 3-column layout and tab navigation (§8) |

## Entities

- UI shell regions: Test Explorer column, Workspace tab container, Agent Stream + Quick Chat column.
- No persistent database entity in this feature.

## Business Rules

| ID | Rule | Applies-to | Source |
|---|---|---|---|
| F-023-BR-1 | Window height is locked to 100vh with exactly 3 columns and no nested mixed-scroll regions | App shell layout | §8 |
| F-023-BR-2 | The middle Workspace is a tabbed surface with tabs IsoCaseForm / ScriptDiffViewer / EvidenceTab | Workspace column | §8 |
| F-023-BR-3 | `package.json` script `typecheck` is exactly `tsc --noEmit`; typecheck exit 0 is the feature's done-signal (no dev server) | app shell | task brief |

## Testing Strategy

(populated by qa stage)
