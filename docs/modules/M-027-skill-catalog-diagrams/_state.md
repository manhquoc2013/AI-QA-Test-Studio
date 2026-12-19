---
feature-id: M-027
feature-name: "Skill Catalog & Evidence Diagrams"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-019","M-014","M-015","M-003"]
blocked-by: []
created: "2026-12-19T02:49:35Z"
last-updated: "2026-12-19T02:49:35Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:49:35Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-027-skill-catalog-diagrams
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","engineering-backend-developer-wave-1","engineering-code-reviewer"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:49:35Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:49:35Z"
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
  file:docs/modules/M-027-skill-catalog-diagrams/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Skill Catalog & Evidence Diagrams

## Business Goal

Skill catalog progressive disclosure (metadata ~30 token/skill trước, chỉ skill được chọn mới nạp full body, pack builtin + mappings/*.json, từ chối field thực thi theo D-05) và sơ đồ báo cáo SVG inline tự chứa (chỉ svg/rect/path/text, escape XML, CSP default-src 'none', golden). Không marketplace, không Mermaid/CDN, không script/href ngoài.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:49:35Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 4 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-027-skill-catalog-diagrams/module-brief.md`.

## Next Action

Run: `/resume-module M-027` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
