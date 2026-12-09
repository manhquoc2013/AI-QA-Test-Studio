---
feature-id: M-013
feature-name: Execution &amp; Healing
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-012
blocked-by: []
created: 2026-12-08T12:05:18Z
last-updated: 2026-12-09T00:59:33Z
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: 2026-12-08T12:05:18Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-013-execution-healing
intel-path: docs/intel
stages-queue:
  - engineering-solution-designer
  - engineering-qa-engineer-wave-1
  - engineering-backend-developer-wave-1
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:05:18Z
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-08T12:05:18Z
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
  file:docs/modules/M-013-execution-healing/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Campaign & Verdict (M-008 cũ) đã gộp vào M-013 thành F-052/F-053. Nguồn nội dung: nhánh ai-studio/session/ses_dab92c942ffe0LsEeSV1agQ3QF/session (commit 2924a5a08, tip 4a4885640), docs/modules/M-008-campaign-verdict/module-brief.md (BR-1..BR-11, AC-29..AC-41), _features/F-024-campaign-lifecycle/feature-brief.md (AC-29..AC-35), _features/F-025-verdict-and-machine-checks/feature-brief.md (AC-36..AC-41), code services/agent-orchestrator/app/campaigns/{__init__,service,verdict}.py. Brief F-052/F-053 đã scaffold nhưng còn placeholder [CẦN BỔ SUNG] (seat PM không có quyền ghi *-brief.md) — stage BA của M-013 phải điền Description/Acceptance Criteria/Testing Strategy từ nguồn trên. Không chạy stage nào, không claim, không đổi current-stage/stages-queue."
---
# Pipeline State: Execution &amp; Healing

## Business Goal

Nối vòng chạy thật: RunnerHealer chạy suite và chỉ đề xuất patch sau approval, Analyzer tách lỗi sản phẩm khỏi lỗi locator kèm bằng chứng, evidence bundle v2 có trace/video/screenshot và báo cáo HTML tự chứa.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-08T12:05:18Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 4 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 5 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 6 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-013-execution-healing/module-brief.md`.

## Next Action

Run: `/resume-module M-013` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
