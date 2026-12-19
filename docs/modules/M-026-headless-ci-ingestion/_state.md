---
feature-id: M-026
feature-name: "Headless CI & Multi-format Ingestion"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-011","M-013","M-003","M-009"]
blocked-by: []
created: "2026-12-19T02:49:31Z"
last-updated: "2026-12-19T02:49:31Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:49:31Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-026-headless-ci-ingestion
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","engineering-code-reviewer"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:49:31Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:49:31Z"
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
  file:docs/modules/M-026-headless-ci-ingestion/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Headless CI & Multi-format Ingestion

## Business Goal

Chạy campaign headless cho CI bằng CLI `qa-studio campaign run --project --campaign --max-parallel --json` (exit 0/1/2, stdout mask secret, gọi RunnerHealer.run_campaign + campaign_report.write) và parse tài liệu đa định dạng docx/pdf/xlsx/csv/html/openapi → {kind, content} + breadcrumb đa cấp, fail-closed, size cap. Không có scheduler L3, không fetch URL, không outbound mạng.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:49:31Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 4 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 5 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 6 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-026-headless-ci-ingestion/module-brief.md`.

## Next Action

Run: `/resume-module M-026` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
