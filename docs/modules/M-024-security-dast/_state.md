---
feature-id: M-024
feature-name: Web Security Testing (DAST)
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-010
  - M-013
  - M-015
  - M-009
  - M-003
blocked-by: []
created: 2026-12-19T02:49:19Z
last-updated: 2026-12-21T01:56:54Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:19Z
  engineering-solution-designer: 2026-12-21T01:16:47Z
  engineering-qa-engineer-wave-1: 2026-12-21T01:39:56Z
  utility-security-auditor-design: 2026-12-21T01:21:15Z
  engineering-backend-developer-wave-1: 2026-12-21T01:41:44Z
  engineering-qa-engineer-wave-2: 2026-12-21T01:44:27Z
  utility-security-auditor-review: 2026-12-21T01:44:27Z
  engineering-code-reviewer: 2026-12-21T01:44:27Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-024-security-dast
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:19Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:16:47Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:21:15Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:22:52Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:41:44Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/dev/05-dev-w1-security-dast.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:56:53Z
kpi:
  tokens-total: 36937019
  cycle-time-start: 2026-12-19T02:49:19Z
  tokens-by-stage:
    engineering-business-analyst: 3008282
    engineering-solution-designer: 2005556
    utility-security-auditor-design: 355217
    engineering-qa-engineer-wave-1: 8634397
    engineering-backend-developer-wave-1: 8634401
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1028
    engineering-solution-designer: 0.0763
    utility-security-auditor-design: 0.0231
    engineering-qa-engineer-wave-1: 0.1855
    engineering-backend-developer-wave-1: 0.1644
  cost-usd: 0.8647
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 3
    utility-security-auditor-design: 3
    engineering-qa-engineer-wave-1: 4
    engineering-backend-developer-wave-1: 1
  first-code-at: 2026-12-21T01:20:14.847Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-1: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-024-security-dast/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-21T01:39:56.165Z
---
# Pipeline State: Web Security Testing (DAST)

## Business Goal

Kiểm thử bảo mật web (DAST) thụ động trước: scan scopes include/exclude + opt-in, engine finding thụ động trên api_ops/network (severity × confidence, dedupe), cổng verdict theo fail_on + evidence scan_report, adapter active opt-in kép khoá tới P7.4. Không nhúng proxy MITM/engine, không copy Open Suite (AGPL — chỉ học mẫu D-10); mặc định security.scan.enabled=false, security.scan.active_enabled=false.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: running (started 2026-12-21 01:44Z)
- utility-security-auditor-review: running (started 2026-12-21 01:44Z)
- engineering-code-reviewer: running (started 2026-12-21 01:44Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-024-security-dast/module-brief.md`.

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
