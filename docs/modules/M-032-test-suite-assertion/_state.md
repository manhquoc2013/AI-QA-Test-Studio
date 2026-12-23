---
feature-id: M-032
feature-name: Test Suite & Assertion Library
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-002
  - M-011
  - M-020
blocked-by: []
created: 2026-12-22T08:58:41Z
last-updated: 2026-12-23T08:19:05Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:41Z
  engineering-solution-designer: 2026-12-23T03:13:20Z
  engineering-qa-engineer-wave-1: 2026-12-23T03:13:20Z
  utility-security-auditor-design: 2026-12-23T03:25:43Z
  engineering-backend-developer-wave-1: 2026-12-23T04:30:41Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:12:47Z
  engineering-code-reviewer: 2026-12-23T08:15:18Z
  utility-security-auditor-review: 2026-12-23T08:15:18Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-032-test-suite-assertion
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T08:58:41Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:42:47Z
    handoff-checkpoint: msg_2a0fe1dad001zud5o5kbXZYOsa
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:24:45Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:30:32Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T04:51:00Z
    handoff-checkpoint: msg_2a13cf5bd001ZclYRkeerLdACd
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/dev/05-dev-w1-test-suite-assertion.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T07:20:58Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:15:17Z
    validation-receipt:
      candidate:
        revision: 8161a8907f32c03ba6a58eec2c3ab23f6dfb0819
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-032
      stage: engineering-qa-engineer-wave-2
      session: ses_02eabb7b7b7dc305e05d2178c291b28dac9c24c85d8e2081f4413899515bee47
      seat: qa-engineer
      artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:18:29Z
    validation-receipt:
      candidate:
        revision: 1159ff4fdd1ce4e9ac4498d7e6b2d9b3373b1407
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-032
      stage: utility-security-auditor-review
      session: ses_13aef3af3d5a1ee018163dc452f6d6dd9443baa53485df8d8e52f25947b5ff72
      seat: security-auditor
      artifact: docs/modules/M-032-test-suite-assertion/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-032-test-suite-assertion/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:18:59Z
    rework-receipt:
      checkpoint: msg_2a1fb6cb0001LA1g943GusmMbM
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 4
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 1159ff4fdd1ce4e9ac4498d7e6b2d9b3373b1407
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-032
      stage: engineering-code-reviewer
      session: ses_baad6d8f31ef304b1de1599ed87fa2477df8302ade62d9646d2cc7b386d2864a
      seat: code-reviewer
      artifact: docs/modules/M-032-test-suite-assertion/reviewer/08-review-report.md
kpi:
  tokens-total: 103626693
  cycle-time-start: 2026-12-22T08:58:41Z
  tokens-by-stage:
    engineering-business-analyst: 4307108
    engineering-solution-designer: 2340978
    utility-security-auditor-design: 767939
    engineering-qa-engineer-wave-1: 492812
    engineering-backend-developer-wave-1: 358765
    engineering-code-reviewer: 1059597
    utility-security-auditor-review: 878719
    engineering-qa-engineer-wave-2: 285045
    utility-evidence-auditor: 2276975
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 1
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0993
    engineering-solution-designer: 0.0554
    utility-security-auditor-design: 0.0199
    engineering-qa-engineer-wave-1: 0.0144
    engineering-backend-developer-wave-1: 0.0084
    engineering-code-reviewer: 0.0244
    utility-security-auditor-review: 0.0268
    engineering-qa-engineer-wave-2: 0.0068
    utility-evidence-auditor: 0.0668
  cost-usd: 2.4369999999999994
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 1
    utility-evidence-auditor: 2
  first-code-at: 2026-12-23T03:24:24.409Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  utility-security-auditor-review: 3
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-032-test-suite-assertion/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 7
  engineering-backend-developer-wave-1: 2
  engineering-code-reviewer: 4
  engineering-qa-engineer-wave-2: 2
  utility-evidence-auditor: 1
requeued-at:
  utility-security-auditor-review: 2026-12-23T08:12:47.170Z
  engineering-code-reviewer: 2026-12-23T08:12:47.170Z
  utility-evidence-auditor: 2026-12-23T08:12:47.170Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:12:47.170Z
reopened-at: 2026-12-23T08:12:47Z
reopened-reason: stage_rollback via update_state
---
# Pipeline State: Test Suite & Assertion Library

## Business Goal

Thực thể TestSuite hạng nhất (bảng test_suites + suite_cases, CRUD, chạy suite thành campaign) và thư viện assertion tái dùng (mở rộng Assertion/AssertionKind trong schemas/test_artifact.py và generator case/script/api_test) — đóng khoảng trống mục tiêu 1 trong báo cáo rà soát 2026-12-22.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- utility-security-auditor-design: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Pass (2026-12-23)
- utility-security-auditor-review: Pass (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-032-test-suite-assertion/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1400 min against a triage budget of 306 min (4.6x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
