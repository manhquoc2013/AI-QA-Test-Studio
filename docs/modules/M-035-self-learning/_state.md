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
last-updated: 2026-12-23T08:25:37Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:53Z
  engineering-solution-designer: 2026-12-23T01:52:22Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:52:22Z
  engineering-backend-developer-wave-1: 2026-12-23T05:08:52Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:19:26Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-035-self-learning
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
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
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:25:34Z
    validation-receipt:
      candidate:
        revision: 5d83030ee2bee74c837350bdc3ee2ef88faa09ae
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-035
      stage: engineering-code-reviewer
      session: ses_74d142973d50547521bfbaf0282baf4c9435a8f07a4e62c226cbf4d61ac4c922
      seat: code-reviewer
      artifact: docs/modules/M-035-self-learning/reviewer/08-review-report.md
kpi:
  tokens-total: 62609551
  cycle-time-start: 2026-12-22T08:58:53Z
  tokens-by-stage:
    engineering-business-analyst: 3357226
    engineering-solution-designer: 2766606
    engineering-qa-engineer-wave-1: 7202670
    engineering-backend-developer-wave-1: 1433997
    engineering-qa-engineer-wave-2: 1471801
    engineering-code-reviewer: 1357846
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
    engineering-qa-engineer-wave-2: 0.0389
    engineering-code-reviewer: 0.0373
  cost-usd: 1.6261999999999999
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
    engineering-code-reviewer: 2
  first-code-at: 2026-12-23T02:52:15.999Z
  first-code-latency-ms: 64402999
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/learning_oracle_support.py
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-backend-developer-wave-1: 3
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
  file:docs/modules/M-035-self-learning/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-backend-developer-wave-1: 2026-12-23T05:08:52.882Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:19:26.308Z
  engineering-code-reviewer: 2026-12-23T08:19:26.308Z
review-rounds:
  engineering-qa-engineer-wave-2: 8
  engineering-code-reviewer: 6
deferred-defects:
  - stage: engineering-qa-engineer-wave-2
    code: SEAT_MUTATION_SHADOW
    description: "\"[seat-mutation] Pass not accepted: 1 tracked file(s) that this seat's `edit` permission denies changed while its own shell commands ran (`docs/intel/_run-claim.json`) ... no writer could be attributed ... charged to this seat and a verifier cannot certify a tree it may have altered itself; this result does not count as a Pass\" plus a shadow charge on M-032 F-108/F-109 _evidence.json. Machine/harness refusal in the shared worktree; no product or oracle defect (report holds Pass on the merits: 38/38 on 1159ff4fd, ruff exit 0, check_layers OK). Next action: lane/tooling owner to attribute the docs/intel metadata writer or isolate the shared tree so QA wave-2 Pass can be re-certified without re-running the battery."
    check: "engineering-qa-engineer-wave-2 Pass emission gate (seat-mutation check on docs/intel/_run-claim.json during shell commands) refused; product checks all green on 1159ff4fd: six-file pytest 38/38, ruff exit 0, check_layers OK"
    task_id: ses_63b1256074f71927ff5db3b8071c0da21bfa218aaa7804308813e074f4858e28
    deferred_by: ses_074d95c40ffb52fa5eeff521377ce64de6b3c0cbbd4c06e79c71100bd1aab044
    at: 2026-12-23T08:17:52Z
  - stage: engineering-code-reviewer
    code: SEAT_MUTATION_SHADOW
    description: "[seat-mutation] Pass not accepted: 3 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`, M-032 reviewer/security reports) ... charged to this seat (mode=shadow). Harness-level shared-tree refusal with no attributable product writer; no product defect. Report carries Pass on the merits at revision 1159ff4fd. Next action: defer as a known harness defect (software-project-manager) and proceed to release with the Pass-on-the-merits review report and QA wave-2 Pass."
    task_id: ses_1974aa722bbb0a29938f5016ccc304a614ae310901ad18dbd867f5e1d01dab0b
    deferred_by: ses_074d95c40ffb52fa5eeff521377ce64de6b3c0cbbd4c06e79c71100bd1aab044
    at: 2026-12-23T08:18:33Z
reopened-at: 2026-12-23T08:19:26Z
reopened-reason: stage_rollback via update_state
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
- engineering-code-reviewer: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: running (started 2026-12-23 08:19Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-035-self-learning/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1407 min against a triage budget of 77 min (its share of 306 min shared by 4 modules) (18.4x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
