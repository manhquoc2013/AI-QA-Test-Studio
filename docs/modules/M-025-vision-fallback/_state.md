---
feature-id: M-025
feature-name: "Vision Locator Fallback"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-006","M-003","M-004","M-013","M-015"]
blocked-by: []
created: "2026-12-19T02:49:27Z"
last-updated: "2026-12-19T02:49:27Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:49:27Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-025-vision-fallback
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","engineering-code-reviewer"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:49:27Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:49:27Z"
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
  file:docs/modules/M-025-vision-fallback/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Vision Locator Fallback

## Business Goal

Fallback định vị phần tử bằng thị giác: policy + kill switch + trần gọi (vision.enabled=false mặc định, max_calls_per_run/step), chụp ảnh đã redact + adapter multimodal (content-list [text,image_url], downscale/bytes cap), guard bbox → hit-test → element → selector qua selector_matches; sai kỳ vọng REJECTED, không tạo healing_patches từ ảnh. Không thay a11y, không persist diff từ ảnh; ngoại lệ ADR-003 có kiểm soát.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:49:27Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 4 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 5 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 6 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-025-vision-fallback/module-brief.md`.

## Next Action

Run: `/resume-module M-025` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
