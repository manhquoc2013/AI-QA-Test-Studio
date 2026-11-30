---
feature-id: M-006
feature-name: "Browser Automation & Self-Healing"
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: "2026-11-30T03:10:55Z"
last-updated: "2026-11-30T03:10:55Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-11-30T03:10:55Z"
output-mode: lean
repo-type: mini
repo-path: "."
project: ""
docs-path: docs/modules/M-006-browser-self-healing
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-code-reviewer"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-11-30T03:10:55Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-11-30T03:10:55Z"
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
  file:docs/modules/M-006-browser-self-healing/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Browser Automation & Self-Healing

## Business Goal

Tự động hoá trình duyệt qua @playwright/mcp với Accessibility Tree rút gọn (max_nodes ≤ 150), BrowserCoderAgent ánh xạ UNBOUND→BOUND + sinh POM, Dual-Loop Self-Healing (0.65/0.85) và evidence store (§6).

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-11-30T03:10:55Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 4 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 5 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-006-browser-self-healing/module-brief.md`.

## Next Action

Run: `/resume-module M-006` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
