---
feature-id: F-107
feature-name: Coverage Oracle Constrained Generation
module-id: M-011
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-12-22T09:01:27Z
last-updated: 2026-12-23T08:01:53Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T09:01:27Z
  engineering-solution-designer: 2026-12-23T04:06:27Z
  engineering-qa-engineer-wave-1: 2026-12-23T04:06:27Z
  engineering-backend-developer-wave-1: 2026-12-23T05:27:48Z
  engineering-qa-engineer-wave-2: 2026-12-23T07:00:56Z
  engineering-code-reviewer: 2026-12-23T06:47:00Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
completed-stages:
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T04:38:48Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T04:14:47Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T05:27:47Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/dev/05-dev-w1-F-107-coverage-oracle-generation.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T07:09:00Z
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:01:52Z
    rework-receipt:
      checkpoint: msg_2a1ebbf44001TJQOrAOYwTd8pQ
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 5
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 4370f99ecfa2ecfb0159feb27a179fe70824d4ca
        tree: 4daeb1b1ac3d07b628747048f47590409d8028ea2b7d729982599f6c4a7f4f47
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-011/F-107
      stage: engineering-qa-engineer-wave-2
      session: ses_f30be23592ed08e23f5cd6b3701fe254bc259c721bf53e80bf137f26acc45890
      seat: qa-engineer
      artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T07:57:44Z
    rework-receipt:
      checkpoint: msg_2a1e7f0c9001Zcelq6ffSt4o1Y
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 6
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: c9a5cc9256c0fb7a43cfc7af9a1b8e5bd7a27c1f
        tree: 4daeb1b1ac3d07b628747048f47590409d8028ea2b7d729982599f6c4a7f4f47
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-011/F-107
      stage: engineering-code-reviewer
      session: ses_9e50ffbf44024d5092aae6f58b8f3275c728568e0378f7da19d8c27694c10f8d
      seat: code-reviewer
      artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/reviewer/08-review-report.md
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-22T09:01:27Z
  tokens-by-stage: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 7
  lane-class: C3
escalated-from-class: ""
rework-count:
  engineering-qa-engineer-wave-2: 2
  engineering-code-reviewer: 1
locked-fields: []
version: 1
partial-redo: []
agent-flags: {}
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/feature-brief.md
  canonical-fallback:docs/modules/M-011-artifact-generation/module-brief.md
  scope-modules: ["M-011"]
  scope-features: ["F-107"]
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 5
  engineering-code-reviewer: 6
  engineering-qa-engineer-wave-2: 5
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-23T07:00:56.725Z
  engineering-code-reviewer: 2026-12-23T07:04:24.920Z
---
# Pipeline State: Coverage Oracle Constrained Generation

## Business Goal

[CẦN BỔ SUNG: 1-2 câu mô tả mục tiêu nghiệp vụ của feature]

## Stage Progress

- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1380 min against a triage budget of 44 min (its share of 306 min shared by 7 modules) (31.6x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
