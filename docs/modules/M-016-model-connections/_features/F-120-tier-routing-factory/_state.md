---
feature-id: F-120
feature-name: Tier Routing in LLM Factory
module-id: M-016
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-12-22T09:02:02Z
last-updated: 2026-12-23T11:52:16Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-22T09:02:02Z
  engineering-solution-designer: 2026-12-23T01:53:52Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:53:52Z
  engineering-backend-developer-wave-1: 2026-12-23T02:48:56Z
  engineering-code-reviewer: 2026-12-23T11:52:16Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - engineering-qa-engineer-wave-2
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
  engineering-code-reviewer: 3
  engineering-qa-engineer-wave-2: 3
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
  engineering-code-reviewer: 8
  engineering-qa-engineer-wave-2: 5
requeued-at:
  engineering-code-reviewer: 2026-12-23T11:52:16.196Z
  engineering-qa-engineer-wave-2: 2026-12-23T11:52:16.196Z
deferred-defects:
  - stage: engineering-code-reviewer
    code: SEAT_MUTATION_SHADOW
    description: "[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`), and no other writer can be attributed, so the change is charged to this seat (mode=shadow). Charged file: docs/intel/_run-claim.json (shared claim ledger rewritten by other live sessions' heartbeats; engine bookkeeping, not F-120 content; committed at 5d83030ee). The report holds Pass on the merits at candidate 5d83030ee2bee74c837350bdc3ee2ef88faa09ae and there is no product defect — harness shared-tree refusal only. task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5. Next action: project manager defers this known defect and proceeds to release."
    check: seat-mutation emission gate (SEAT_MUTATION_SHADOW) on docs/intel/_run-claim.json
    task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5
    deferred_by: ses_10e0a8cc240b6e1c92d138a3d8b5df28ffab489513f5f5d7cfbfce0fd4be5f3b
    at: 2026-12-23T08:24:46Z
  - stage: engineering-qa-engineer-wave-2
    code: SEAT_MUTATION_SHARED_TREE
    description: "[seat-mutation] Pass not accepted: 3 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`apps/desktop-ui/src/components/settings/ModelRecommendations.tsx`, `apps/desktop-ui/src/components/workbench/SuiteTree.tsx`, `docs/intel/_run-claim.json`), and no other writer can be attributed, so the change is charged to this seat (mode=shadow). The report holds verdict Pass on the merits at revision a8d344f7d7e2c01037fe37ddc5caa359732457dc (F-120 app/tests tree identical to 0b62bb130; battery 70/70, ledger 21/21, ruff exit 0, check_layers exit 0) with no product defect. task_id ses_9c59a7bf7133eadb4034bbaf690b65c63dabfb34717dfb9564c66dac7600901d. Next action: project manager defers this known seat-mutation defect and continues the M-016/F-120 lane to release."
    check: seat-mutation shared-tree emission gate — Pass emission refused on task ses_9c59a7bf7133eadb4034bbaf690b65c63dabfb34717dfb9564c66dac7600901d; no red test on revision a8d344f7 (F-120 battery 70/70, ledger 21/21)
    task_id: ses_079e0db69ec972836a4340fec9c195179edcf1c7a7edda1153e00a2b08e6a709
    deferred_by: ses_10e0a8cc240b6e1c92d138a3d8b5df28ffab489513f5f5d7cfbfce0fd4be5f3b
    at: 2026-12-23T11:51:58Z
reopened-at: 2026-12-23T11:52:16Z
reopened-reason: stage_rollback via update_state
---
# Pipeline State: Tier Routing in LLM Factory

## Business Goal

[CẦN BỔ SUNG: 1-2 câu mô tả mục tiêu nghiệp vụ của feature]

## Stage Progress

- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: running (started 2026-12-23 11:52Z)
- engineering-qa-engineer-wave-2: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1610 min against a triage budget of 28 min (its share of 306 min shared by 11 modules) (57.9x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
