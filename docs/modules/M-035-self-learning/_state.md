---
feature-id: M-035
feature-name: Self-Learning Harness
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-011
  - M-013
  - M-030
blocked-by: []
created: 2026-12-22T08:58:53Z
last-updated: 2026-12-23T02:29:39Z
current-stage: engineering-qa-engineer-wave-1
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:53Z
  engineering-solution-designer: 2026-12-23T01:52:22Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:52:22Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-035-self-learning
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-1
  - engineering-backend-developer-wave-1
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T08:58:53Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T01:52:22Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:29:37Z
kpi:
  tokens-total: 6123832
  cycle-time-start: 2026-12-22T08:58:53Z
  tokens-by-stage:
    engineering-business-analyst: 3357226
    engineering-solution-designer: 2766606
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 4
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0939
    engineering-solution-designer: 0.0692
  cost-usd: 0.1631
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 1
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
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-035-self-learning/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---
# Pipeline State: Self-Learning Harness

## Business Goal

Harness tự học/tự tối ưu: đóng vòng coverage MISSING → tự sinh case bù; phát hiện hiểu sai vấn đề bằng Evaluator dùng model khác model sinh; tối ưu lỗi lặp (locator/logic/data) — đóng khoảng trống mục tiêu 6.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: running (started 2026-12-23 01:52Z)
- engineering-backend-developer-wave-1: queued
- engineering-qa-engineer-wave-2: queued
- engineering-code-reviewer: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-1** — Ready to start. Input: `docs/modules/M-035-self-learning/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1051 min against a triage budget of 77 min (its share of 306 min shared by 4 modules) (13.7x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

Next stage `engineering-qa-engineer-wave-1` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
