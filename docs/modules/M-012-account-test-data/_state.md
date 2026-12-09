---
feature-id: M-012
feature-name: Account &amp; Test Data
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-011
blocked-by: []
created: 2026-12-08T12:05:05Z
last-updated: 2026-12-09T08:29:55Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-08T12:05:05Z
  engineering-solution-designer: 2026-12-09T07:49:51Z
  engineering-qa-engineer-wave-1: 2026-12-09T07:49:51Z
  utility-security-auditor-design: 2026-12-09T08:20:22Z
  engineering-backend-developer-wave-1: 2026-12-09T08:22:41Z
  engineering-qa-engineer-wave-2: 2026-12-09T08:29:55Z
  utility-security-auditor-review: 2026-12-09T08:29:55Z
  engineering-code-reviewer: 2026-12-09T08:29:55Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-012-account-test-data
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:05:05Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T07:49:51Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:02:19Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:20:22Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:22:41Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/dev/05-dev-w1-account-test-data.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:29:55Z
kpi:
  tokens-total: 8056162
  cycle-time-start: 2026-12-08T12:05:05Z
  tokens-by-stage:
    engineering-business-analyst: 1284557
    engineering-qa-engineer-wave-1: 3016191
    engineering-solution-designer: 2919408
    utility-security-auditor-design: 836006
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0398
    engineering-qa-engineer-wave-1: 0.0889
    engineering-solution-designer: 0.0713
    utility-security-auditor-design: 0.0294
  cost-usd: 0.22940000000000002
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
  first-code-at: 2026-12-09T07:54:30.259Z
  first-code-latency-ms: 71365259
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_data_contract.py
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
triage-id: ""
feature-req: |
  file:docs/modules/M-012-account-test-data/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Registered proposed from LANE-1796731181134-eda8 (P3). current-stage=engineering-business-analyst and stage-starts are ai-kit-scaffold's entry-stage stamp, not a stage that ran: no BA brief, no verdict, no claim. Feature briefs still carry scaffold placeholders until the BA stage runs."
---
# Pipeline State: Account &amp; Test Data

## Business Goal

Tách dữ liệu khỏi kịch bản: persona/account/lease và 4 provider dữ liệu chuẩn hoá, kèm secret-ref để DB và evidence không bao giờ chứa bí mật thô; 20 worker song song không cấp trùng lease.

## Stage Progress

- Intake: Ready for BA (2026-12-08)
- engineering-business-analyst: Pass (2026-12-09)
- engineering-qa-engineer-wave-1: Pass (2026-12-09)
- engineering-solution-designer: Pass (2026-12-09)
- utility-security-auditor-design: Pass (2026-12-09)
- engineering-backend-developer-wave-1: Pass (2026-12-09)
- engineering-qa-engineer-wave-2: running (started 2026-12-09 08:29Z)
- utility-security-auditor-review: running (started 2026-12-09 08:29Z)
- engineering-code-reviewer: running (started 2026-12-09 08:29Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-012-account-test-data/module-brief.md`.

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

| Metric | Value |
|---|---|
| First-code latency | 71365259 ms (1189 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-09T07:54:30.259Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_data_contract.py |
