---
feature-id: F-107
feature-name: Coverage Oracle Constrained Generation
module-id: M-011
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-12-22T09:01:27Z
last-updated: 2026-12-23T06:47:00Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T09:01:27Z
  engineering-solution-designer: 2026-12-23T04:06:27Z
  engineering-qa-engineer-wave-1: 2026-12-23T04:06:27Z
  engineering-backend-developer-wave-1: 2026-12-23T05:27:48Z
  engineering-qa-engineer-wave-2: 2026-12-23T06:06:40Z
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
    completed-at: 2026-12-23T06:46:59Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC-33-REQUIRED-SAMPLE-EMPTY-EQUALS
        description: '`app/generator/oracle_gen.py:261-273` emits `Then` `expected="equals:" + probe.invalid_sample`, which for a `required` field rule (`coverage.py:456` invalid sample `""`) is the bare hint `"equals:"`; on the current main revision `app/generator/case.py:104-109` constructs `Assertion(expected="")` and `app/schemas/test_artifact.py:51-56` raises `ValidationError: expected must not be empty`, so `generate_constrained` crashes for every SiteModel with a `required` field rule (10-flow fixture and required-only fixture) and AC-32/AC-33/AC-35/AC-37 oracle nodes fail (4 failed, 3 passed). Required correction: in `_field_group_scenarios` do not emit an empty `equals:` payload for an empty invalid sample — leave `expected=""` so legacy `text` classification applies (or use a non-empty reserved hint) — then re-run the oracle node.'
        request_ref: AC-33
        check: python -m pytest -q tests/test/test_generator_oracle_quota.py (cwd services/agent-orchestrator; 4 failed, 3 passed)
        task_id: ses_0ee1d5863b4fe0d1958c0609f8a4529012c99a47a4b910cd69e18d3101075ce4
    completed-at: 2026-12-23T06:39:03Z
    rework-receipt:
      checkpoint: msg_2a19fecfe001u9eor10P5XUn41
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 3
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
rework-count:
  engineering-qa-engineer-wave-2: 1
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
  engineering-code-reviewer: 3
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-23T06:06:40.637Z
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
- engineering-qa-engineer-wave-2: running (started 2026-12-23 06:06Z)
- engineering-code-reviewer: running (started 2026-12-23 06:47Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1306 min against a triage budget of 44 min (its share of 306 min shared by 7 modules) (29.9x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
