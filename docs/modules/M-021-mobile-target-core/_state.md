---
feature-id: M-021
feature-name: "Mobile & Target Core"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-006","M-005","M-010","M-013","M-015"]
blocked-by: []
created: "2026-12-19T02:48:07Z"
last-updated: "2026-12-19T02:48:07Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:48:07Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-021-mobile-target-core
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","utility-security-auditor-design","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","utility-security-auditor-review","engineering-code-reviewer","utility-evidence-auditor"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:48:07Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:48:07Z"
  tokens-by-stage: {}
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-021-mobile-target-core/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Mobile & Target Core

## Business Goal

Kiểm thử app di động thật qua Accessibility Tree: port TargetAdapter trong app/targets/ với envelope target-snapshot/1, ref @<sid>:eN và lỗi typed (INVALID_ARGS/STALE_REF/AMBIGUOUS_TARGET), adapter Android (adb + uiautomator dump) và iOS Simulator (axe/simctl, fail typed khi thiếu UDID/macOS), cộng evidence profile mobile (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không đổi IPC Rust, không vision, không Appium runtime; mọi adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:48:07Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | utility-security-auditor-design | utility-security-auditor-design | — | — | — |
| 4 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 5 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 6 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 7 | utility-security-auditor-review | utility-security-auditor-review | — | — | — |
| 8 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |
| 9 | utility-evidence-auditor | utility-evidence-auditor | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-021-mobile-target-core/module-brief.md`.

## Next Action

Run: `/resume-module M-021` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
