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
last-updated: 2026-12-23T08:13:51Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:53Z
  engineering-solution-designer: 2026-12-23T01:52:22Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:52:22Z
  engineering-backend-developer-wave-1: 2026-12-23T05:08:52Z
  engineering-qa-engineer-wave-2: 2026-12-23T05:34:27Z
  engineering-code-reviewer: 2026-12-23T05:34:27Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-035-self-learning
intel-path: docs/intel
stages-queue:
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
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:02:09Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/dev/05-dev-w1-m035-core-gap.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:07:19Z
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-035-self-learning/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:13:36Z
    rework-receipt:
      checkpoint: msg_2a1f67b45001fns7eE1uZA8RuV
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
        revision: e0ffe48ebf9bb915cb6a58179fdc5fcc687bb270
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-035
      stage: engineering-qa-engineer-wave-2
      session: ses_63b1256074f71927ff5db3b8071c0da21bfa218aaa7804308813e074f4858e28
      seat: qa-engineer
      artifact: docs/modules/M-035-self-learning/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-035-self-learning/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:13:48Z
    rework-receipt:
      checkpoint: msg_2a1f67b45001fns7eE1uZA8RuV
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 4
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: e0ffe48ebf9bb915cb6a58179fdc5fcc687bb270
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-035
      stage: engineering-code-reviewer
      session: ses_1974aa722bbb0a29938f5016ccc304a614ae310901ad18dbd867f5e1d01dab0b
      seat: code-reviewer
      artifact: docs/modules/M-035-self-learning/reviewer/08-review-report.md
kpi:
  tokens-total: 52083600
  cycle-time-start: 2026-12-22T08:58:53Z
  tokens-by-stage:
    engineering-business-analyst: 3357226
    engineering-solution-designer: 2766606
    engineering-qa-engineer-wave-1: 7202670
    engineering-backend-developer-wave-1: 1433997
    engineering-qa-engineer-wave-2: 1137964
    engineering-code-reviewer: 2795346
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 4
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0939
    engineering-solution-designer: 0.0692
    engineering-qa-engineer-wave-1: 0.1665
    engineering-backend-developer-wave-1: 0.0357
    engineering-qa-engineer-wave-2: 0.0256
    engineering-code-reviewer: 0.0743
  cost-usd: 1.3383000000000003
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 1
    engineering-code-reviewer: 1
  first-code-at: 2026-12-23T02:52:15.999Z
  first-code-latency-ms: 64402999
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/learning_oracle_support.py
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-backend-developer-wave-1: 3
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
requeued-at:
  engineering-backend-developer-wave-1: 2026-12-23T05:08:52.882Z
review-rounds:
  engineering-qa-engineer-wave-2: 6
  engineering-code-reviewer: 4
---
# Pipeline State: Self-Learning Harness

## Business Goal

Harness tự học/tự tối ưu: đóng vòng coverage MISSING → tự sinh case bù; phát hiện hiểu sai vấn đề bằng Evaluator dùng model khác model sinh; tối ưu lỗi lặp (locator/logic/data) — đóng khoảng trống mục tiêu 6.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-035-self-learning/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1395 min against a triage budget of 77 min (its share of 306 min shared by 4 modules) (18.2x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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

| Metric | Value |
|---|---|
| First-code latency | 64402999 ms (1073 min) |
| Class target | 45 min (C3) |
| Verdict | EXCEEDS target |
| First-code at | 2026-12-23T02:52:15.999Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/learning_oracle_support.py |
