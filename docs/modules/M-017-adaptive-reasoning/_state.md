---
feature-id: M-017
feature-name: Adaptive Reasoning
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-016
  - M-004
blocked-by: []
created: 2026-12-10T05:48:08Z
last-updated: 2026-12-11T03:54:46Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:08Z
  engineering-solution-designer: 2026-12-11T03:02:21Z
  engineering-qa-engineer-wave-1: 2026-12-11T03:02:21Z
  utility-security-auditor-design: 2026-12-11T03:08:11Z
  engineering-backend-developer-wave-1: 2026-12-11T03:11:38Z
  engineering-qa-engineer-wave-2: 2026-12-11T03:54:43Z
  utility-security-auditor-review: 2026-12-11T03:54:43Z
  engineering-code-reviewer: 2026-12-11T03:54:43Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-017-adaptive-reasoning
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:08Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:02:21Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:08:10Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:10:15Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:11:37Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/dev/05-dev-w1-adaptive-reasoning.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:54:42Z
kpi:
  tokens-total: 38069574
  cycle-time-start: 2026-12-10T05:48:08Z
  tokens-by-stage:
    engineering-business-analyst: 3674766
    engineering-solution-designer: 2900555
    utility-security-auditor-design: 642408
    engineering-qa-engineer-wave-1: 7518227
    engineering-backend-developer-wave-1: 13868649
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0733
    engineering-solution-designer: 0.0837
    utility-security-auditor-design: 0.0232
    engineering-qa-engineer-wave-1: 0.1125
    engineering-backend-developer-wave-1: 0.1627
  cost-usd: 0.5804
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 2
  first-code-at: 2026-12-11T03:06:12.612Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_reasoning_signals.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
locked-fields: []
version: 2
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-017-adaptive-reasoning/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: M. Deps M-016, M-004. Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  engineering-backend-developer-wave-1: 1
---
# Pipeline State: Adaptive Reasoning

## Business Goal

Hệ thống tự tính độ phức tạp của task (7 tín hiệu tất định, không gọi model) rồi tự chọn reasoning_effort và trần token — không có lựa chọn người dùng; mọi quyết định ghi theo từng step với lý do, escalate tối đa một lần và không vượt trần chi phí.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-11)
- engineering-solution-designer: Pass (2026-12-11)
- utility-security-auditor-design: Pass (2026-12-11)
- engineering-qa-engineer-wave-1: Pass (2026-12-11)
- engineering-backend-developer-wave-1: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: running (started 2026-12-11 03:54Z)
- utility-security-auditor-review: running (started 2026-12-11 03:54Z)
- engineering-code-reviewer: running (started 2026-12-11 03:54Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-017-adaptive-reasoning/module-brief.md`.

## Next Action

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
