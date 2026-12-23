---
feature-id: F-120
feature-name: Tier Routing in LLM Factory
module-id: M-016
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-12-22T09:02:02Z
last-updated: 2026-12-23T08:12:30Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-22T09:02:02Z
  engineering-solution-designer: 2026-12-23T01:53:52Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:53:52Z
  engineering-backend-developer-wave-1: 2026-12-23T02:48:56Z
  engineering-qa-engineer-wave-2: 2026-12-23T04:32:23Z
  engineering-code-reviewer: 2026-12-23T04:32:23Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
completed-stages:
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T01:53:52Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:31:12Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:48:55Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/dev/05-dev-w1-f-120-tier-routing-factory.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T07:52:49Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:05:35Z
    rework-receipt:
      checkpoint: msg_2a1ef2804001mZbOpc8bI8LFw2
      targets:
        - engineering-backend-developer-wave-1
      invalidated:
        - engineering-qa-engineer-wave-2
      round: 3
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:12:29Z
    validation-receipt:
      candidate:
        revision: 722fbdc87661da06d87499f7736a382c43f9b7c0
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-016/F-120
      stage: engineering-qa-engineer-wave-2
      session: ses_a0d06e665da9cf3911f1e772a56f9d33de4728c81cb413354b3717073bd82ab0
      seat: qa-engineer
      artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-22T09:02:02Z
  tokens-by-stage: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 11
  lane-class: C3
escalated-from-class: ""
rework-count:
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 1
partial-redo: []
agent-flags: {}
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/feature-brief.md
  canonical-fallback:docs/modules/M-016-model-connections/module-brief.md
  scope-modules: ["M-016"]
  scope-features: ["F-120"]
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-code-reviewer: 3
requeued-at:
  engineering-code-reviewer: 2026-12-23T07:52:52.345Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:05:35.365Z
---
# Pipeline State: Tier Routing in LLM Factory

## Business Goal

[CẦN BỔ SUNG: 1-2 câu mô tả mục tiêu nghiệp vụ của feature]

## Stage Progress

- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)
- engineering-qa-engineer-wave-2: Pass (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1390 min against a triage budget of 28 min (its share of 306 min shared by 11 modules) (50.0x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

Next stage `engineering-code-reviewer` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
