---
feature-id: M-030
feature-name: Work Evaluation & Reasoning Policy
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-004
  - M-011
  - M-013
  - M-015
  - M-017
  - M-029
blocked-by: []
created: 2026-12-19T02:56:30Z
last-updated: 2026-12-21T07:23:58Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:30Z
  engineering-solution-designer: 2026-12-21T06:52:07Z
  engineering-qa-engineer-wave-1: 2026-12-21T06:52:07Z
  utility-security-auditor-design: 2026-12-21T07:02:13Z
  engineering-backend-developer-wave-1: 2026-12-21T07:04:32Z
  engineering-qa-engineer-wave-2: 2026-12-21T07:17:57Z
  utility-security-auditor-review: 2026-12-21T07:17:57Z
  engineering-code-reviewer: 2026-12-21T07:17:57Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-030-work-evaluation
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:56:30Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:52:06Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:02:12Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:02:15Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:04:32Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/dev/05-dev-w1-work-evaluation.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:17:57Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:23:52Z
    validation-receipt:
      candidate:
        revision: ec6de17a7b1e2f82b678ec6647019c4640625bb2
        tree: 2836b44ed1ae56866c407107ac8f194308875b1474d19090864778924a3fee4e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: engineering-qa-engineer-wave-2
      session: ses_46c323e76a38e82d7890816eceaa9a6147378fe9498e34dba234dee2923e7b66
      seat: qa-engineer
      artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:23:56Z
    validation-receipt:
      candidate:
        revision: ec6de17a7b1e2f82b678ec6647019c4640625bb2
        tree: 2836b44ed1ae56866c407107ac8f194308875b1474d19090864778924a3fee4e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: utility-security-auditor-review
      session: ses_15e180ef5015a10468ae3c885bd21cc4317c0883f509a845b62613857cd0e038
      seat: security-auditor
      artifact: docs/modules/M-030-work-evaluation/security/06-security-review.md
kpi:
  tokens-total: 38965438
  cycle-time-start: 2026-12-19T02:56:30Z
  tokens-by-stage:
    engineering-business-analyst: 3829317
    engineering-solution-designer: 5658806
    engineering-qa-engineer-wave-1: 10911903
    utility-security-auditor-design: 849563
    engineering-backend-developer-wave-1: 12409581
    engineering-qa-engineer-wave-2: 3402575
    utility-security-auditor-review: 1903693
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0849
    engineering-solution-designer: 0.164
    engineering-qa-engineer-wave-1: 0.1982
    utility-security-auditor-design: 0.0352
    engineering-backend-developer-wave-1: 0.2151
    engineering-qa-engineer-wave-2: 0.0911
    utility-security-auditor-review: 0.0476
  cost-usd: 0.8361
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 3
    engineering-qa-engineer-wave-1: 3
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 3
    utility-security-auditor-review: 3
  first-code-at: 2026-12-21T06:57:54.210Z
  first-code-latency-ms: 187284210
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py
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
  file:docs/modules/M-030-work-evaluation/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---
# Pipeline State: Work Evaluation & Reasoning Policy

## Business Goal

Đánh giá công việc & mức độ suy nghĩ: eval harness offline với fixture suite cho TestArchitect/BrowserCoder/Analyzer + scorecard variant; scorecard chất lượng campaign thuần tất định (verdict, pass_rate, heal, retry, tokens/cost, evidence); reasoning policy v2 nạp đủ 7 tín hiệu (context_items, required_tools, ambiguity_markers, artifact_kind), effort floor/ceiling theo profile, m017.2 tương thích ngược, calibration opt-in tắt mặc định. Không LLM phán verdict, không gọi mạng trong eval.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)
- engineering-code-reviewer: running (started 2026-12-21 07:17Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-030-work-evaluation/module-brief.md`.

## Next Action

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

| Metric | Value |
|---|---|
| First-code latency | 187284210 ms (3121 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-21T06:57:54.210Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py |
