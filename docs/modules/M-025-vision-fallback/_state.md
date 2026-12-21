---
feature-id: M-025
feature-name: Vision Locator Fallback
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-006
  - M-003
  - M-004
  - M-013
  - M-015
blocked-by: []
created: 2026-12-19T02:49:27Z
last-updated: 2026-12-21T02:38:02Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:27Z
  engineering-solution-designer: 2026-12-21T02:15:53Z
  engineering-qa-engineer-wave-1: 2026-12-21T02:36:58Z
  engineering-backend-developer-wave-1: 2026-12-21T02:37:36Z
  engineering-qa-engineer-wave-2: 2026-12-21T02:38:00Z
  engineering-code-reviewer: 2026-12-21T02:38:00Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-025-vision-fallback
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:27Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:15:51Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:22:25Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:37:35Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/dev/05-dev-w1-vision-fallback.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:37:59Z
kpi:
  tokens-total: 28828530
  cycle-time-start: 2026-12-19T02:49:27Z
  tokens-by-stage:
    engineering-business-analyst: 1883402
    engineering-solution-designer: 3942898
    engineering-qa-engineer-wave-1: 5746708
    engineering-backend-developer-wave-1: 13075127
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0734
    engineering-solution-designer: 0.0965
    engineering-qa-engineer-wave-1: 0.1673
    engineering-backend-developer-wave-1: 0.2281
  cost-usd: 0.7147
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 3
    engineering-qa-engineer-wave-1: 3
    engineering-backend-developer-wave-1: 1
  first-code-at: 2026-12-21T02:22:32.840Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/vision_oracle_support.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-1: 1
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
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-21T02:36:58.352Z
---
# Pipeline State: Vision Locator Fallback

## Business Goal

Fallback định vị phần tử bằng thị giác: policy + kill switch + trần gọi (vision.enabled=false mặc định, max_calls_per_run/step), chụp ảnh đã redact + adapter multimodal (content-list [text,image_url], downscale/bytes cap), guard bbox → hit-test → element → selector qua selector_matches; sai kỳ vọng REJECTED, không tạo healing_patches từ ảnh. Không thay a11y, không persist diff từ ảnh; ngoại lệ ADR-003 có kiểm soát.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: running (started 2026-12-21 02:38Z)
- engineering-code-reviewer: running (started 2026-12-21 02:38Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-025-vision-fallback/module-brief.md`.

## Next Action

Next stage `engineering-qa-engineer-wave-2` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|

## Delivery Metrics

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
