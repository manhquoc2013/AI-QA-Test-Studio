---
feature-id: M-016
feature-name: Model Connections
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-015
  - M-004
blocked-by: []
created: 2026-12-10T05:48:03Z
last-updated: 2026-12-10T05:51:54Z
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:03Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-016-model-connections
intel-path: docs/intel
stages-queue:
  - engineering-solution-designer
  - utility-security-auditor-design
  - engineering-qa-engineer-wave-1
  - engineering-backend-developer-wave-1
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:03Z
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-10T05:48:03Z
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
version: 2
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-016-model-connections/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: L (security design + review, evidence audit, QA wave 2). Deps M-015, M-004. Roadmap: docs/MODULE_PLAN.md §1.2."
---
# Pipeline State: Model Connections

## Business Goal

Người dùng tự cấu hình nhiều nhà cung cấp model: provider record (kind, base_url, timeout, headers allowlist, enabled) với secret là tham chiếu, test kết nối bounded 5 s không echo key, map 5 role → model/binding có fallback, và LLMFactory nối runtime thật — thiếu cấu hình thì /healthz degraded thay vì crash.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-10T05:48:03Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | utility-security-auditor-design | utility-security-auditor-design | — | — | — |
| 4 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 5 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 6 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 7 | utility-security-auditor-review | utility-security-auditor-review | — | — | — |
| 8 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |
| 9 | utility-evidence-auditor | utility-evidence-auditor | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-016-model-connections/module-brief.md`.

## Next Action

Run: `/resume-module M-016` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
