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
last-updated: 2026-12-23T03:13:21Z
current-stage: engineering-solution-designer
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:41Z
  engineering-solution-designer: 2026-12-23T03:13:20Z
  engineering-qa-engineer-wave-1: 2026-12-23T03:13:20Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-032-test-suite-assertion
intel-path: docs/intel
stages-queue:
  - engineering-solution-designer
  - utility-security-auditor-design
  - engineering-qa-engineer-wave-1
  - engineering-backend-developer-wave-1
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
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
    completed-at: 2026-12-23T03:13:19Z
kpi:
  tokens-total: 3296470
  cycle-time-start: 2026-12-22T08:58:41Z
  tokens-by-stage:
    engineering-business-analyst: 3296470
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 1
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0768
  cost-usd: 0.0768
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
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
  file:docs/modules/M-032-test-suite-assertion/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---
# Pipeline State: Test Suite & Assertion Library

## Business Goal

Thực thể TestSuite hạng nhất (bảng test_suites + suite_cases, CRUD, chạy suite thành campaign) và thư viện assertion tái dùng (mở rộng Assertion/AssertionKind trong schemas/test_artifact.py và generator case/script/api_test) — đóng khoảng trống mục tiêu 1 trong báo cáo rà soát 2026-12-22.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: running (started 2026-12-23 03:13Z)
- utility-security-auditor-design: queued
- engineering-qa-engineer-wave-1: running (started 2026-12-23 03:13Z)
- engineering-backend-developer-wave-1: queued
- engineering-qa-engineer-wave-2: queued
- utility-security-auditor-review: queued
- engineering-code-reviewer: queued
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-solution-designer** — Ready to start. Input: `docs/modules/M-032-test-suite-assertion/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1095 min against a triage budget of 306 min (3.6x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

Next stage `engineering-solution-designer` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
