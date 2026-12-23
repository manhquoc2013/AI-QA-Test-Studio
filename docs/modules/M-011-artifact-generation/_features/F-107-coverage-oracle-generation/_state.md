---
feature-id: F-107
feature-name: Coverage Oracle Constrained Generation
module-id: M-011
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-12-22T09:01:27Z
last-updated: 2026-12-23T06:04:44Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T09:01:27Z
  engineering-solution-designer: 2026-12-23T04:06:27Z
  engineering-qa-engineer-wave-1: 2026-12-23T04:06:27Z
  engineering-backend-developer-wave-1: 2026-12-23T05:27:48Z
  engineering-qa-engineer-wave-2: 2026-12-23T05:46:56Z
  engineering-code-reviewer: 2026-12-23T05:46:56Z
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
    completed-at: 2026-12-23T06:04:43Z
    handoff-checkpoint: msg_2a18076ef001xNNSjuqNW5Pjrb
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: B1
        description: "Happy flow scenario (and exception anchor) reuses all `probe.edges`, including edges whose trigger element is absent, emitting steps bound to a non-existent element (AC-9/AC-37 violation). Filter to trigger-resolvable edges; add a regression test with an orphan edge. Next action: developer rework."
        request_ref: AC-37
        check: python C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\0eea9a579500ba36ae08c346e0508c42abb9f540ae49ee01a2e942f135704f91\repro_f107.py
        task_id: ses_2a4598a76c7b3c33f08806734df2bb260c26145e6b957bbf9ff337f03f72e4ae
      - code: B2
        description: "MISSING edge entries get `no_case` from `_probe_for` (no edge branch) and `export_gaps` dedupe suppresses the matrix's `element_missing` / `dangling_scenario_ref` reason. Probe edge evidence or prefer the specific matrix reason; add a gap-reason assertion. Next action: developer rework."
        request_ref: AC-35
        check: python C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\0eea9a579500ba36ae08c346e0508c42abb9f540ae49ee01a2e942f135704f91\repro_f107.py
        task_id: ses_2a4598a76c7b3c33f08806734df2bb260c26145e6b957bbf9ff337f03f72e4ae
      - code: B3
        description: "`_default_doc` swallows bare `Exception` (including typed `OrphanStepError`), silently dropping all default edge cases for that flow. Catch only the typed error and surface a reason, or propagate. Next action: developer rework."
        request_ref: AC-37
        check: python C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\0eea9a579500ba36ae08c346e0508c42abb9f540ae49ee01a2e942f135704f91\repro_f107.py
        task_id: ses_2a4598a76c7b3c33f08806734df2bb260c26145e6b957bbf9ff337f03f72e4ae
    completed-at: 2026-12-23T06:01:34Z
    rework-receipt:
      checkpoint: msg_2a17d9f50001qa6A2fuwFKLaaV
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-22T09:01:27Z
  tokens-by-stage: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 7
  lane-class: C3
escalated-from-class: ""
rework-count: {}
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
  engineering-code-reviewer: 1
---
# Pipeline State: Coverage Oracle Constrained Generation

## Business Goal

[CẦN BỔ SUNG: 1-2 câu mô tả mục tiêu nghiệp vụ của feature]

## Stage Progress

- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)
- engineering-qa-engineer-wave-2: running (started 2026-12-23 05:46Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1263 min against a triage budget of 44 min (its share of 306 min shared by 7 modules) (28.9x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
