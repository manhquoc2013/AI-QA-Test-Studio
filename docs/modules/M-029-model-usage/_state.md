---
feature-id: M-029
feature-name: Model Usage & Cost Control
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-004
  - M-009
  - M-015
  - M-016
  - M-017
blocked-by: []
created: 2026-12-19T02:56:17Z
last-updated: 2026-12-21T06:21:39Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:17Z
  engineering-solution-designer: 2026-12-21T05:28:55Z
  engineering-qa-engineer-wave-1: 2026-12-21T05:28:55Z
  utility-security-auditor-design: 2026-12-21T05:42:12Z
  engineering-backend-developer-wave-1: 2026-12-21T05:46:56Z
  engineering-qa-engineer-wave-2: 2026-12-21T06:07:17Z
  utility-security-auditor-review: 2026-12-21T06:07:17Z
  engineering-code-reviewer: 2026-12-21T06:07:17Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-029-model-usage
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:56:17Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:28:55Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:42:11Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:05:53Z
    handoff-checkpoint: msg_29734ca6f001edj89CGwHrtZ0Q
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:46:55Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/dev/05-dev-w1-model-usage.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:21:38Z
    handoff-checkpoint: msg_297432b25001ayg3aAwAklojs8
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-029-model-usage/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SEC_M029_C1_BUDGET_GATE_TOOL_ROUNDS
        description: "Run-level `usage.budget.*` cap is not enforced before tool-round adapter calls: `_check_usage_budget` has one call site (`app/agents/runtime.py:1107`); `_complete_with_tools` rounds 2+/final chat (`runtime.py:764,809`) only call `_charge_tool_round` (`runtime.py:814-836`), which checks only profile `self._budget`, and round 1's tool_defs charge (`runtime.py:750-753`) bypasses the gate. Fix: call `_check_usage_budget` before every `reply_with` in `_complete_with_tools` with that round's charge (tool defs + pending messages, and max_tokens ceiling for the final chat), raising `BudgetExceeded` with 0 provider requests and 0 new `llm_usage` rows; then QA wave 2 re-runs the 5 oracle files (expect 78/78)."
        request_ref: F-097-AC-9 (and F-097-AC-10)
        check: 'python -m pytest tests/test/test_budget_guard.py -k sec_m029_c1 -q (cwd services/agent-orchestrator; receipt run_call_00_Ng5SCsPh5JHZYCI5k91i6350: 2 failed, "DID NOT RAISE BudgetExceeded")'
        task_id: ses_39a6a0ae5b64478aad23eb4d6448cd03486a4004bd6dbae3d5f06c45fb775715
    completed-at: 2026-12-21T06:16:07Z
    rework-receipt:
      checkpoint: msg_2973e3a0a001X7tppOL2lXXOLP
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 178505199
  cycle-time-start: 2026-12-19T02:56:17Z
  tokens-by-stage:
    engineering-business-analyst: 3693593
    engineering-solution-designer: 3728856
    engineering-qa-engineer-wave-1: 16664707
    utility-security-auditor-design: 662826
    engineering-backend-developer-wave-1: 34309822
    engineering-qa-engineer-wave-2: 6412177
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0984
    engineering-solution-designer: 0.0967
    engineering-qa-engineer-wave-1: 0.2932
    utility-security-auditor-design: 0.0267
    engineering-backend-developer-wave-1: 0.3957
    engineering-qa-engineer-wave-2: 0.1097
  cost-usd: 2.6215
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-21T05:35:55.352Z
  first-code-latency-ms: 182378352
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/usage_oracle_support.py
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
  file:docs/modules/M-029-model-usage/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-backend-developer-wave-1: 1
  engineering-qa-engineer-wave-2: 1
---
# Pipeline State: Model Usage & Cost Control

## Business Goal

Sử dụng model & tài nguyên LLM: adapter đọc usage của provider hoặc đánh dấu ước lượng, đo latency và fallback; runtime ghi ledger llm_usage mỗi call (không lưu prompt/response); catalog giá token + capability và trần ngân sách token/cost mỗi run (mặc định null = không giới hạn); cooldown/circuit breaker cho provider sau 429/402/timeout/5xx với clock injectable. Một bước migration v7→v8 duy nhất do F-096 land; các module khác không chạm migrations.py.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-21)
- utility-security-auditor-review: running (started 2026-12-21 06:07Z)
- engineering-code-reviewer: running (started 2026-12-21 06:07Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-029-model-usage/module-brief.md`.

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
| First-code latency | 182378352 ms (3040 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-21T05:35:55.352Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/usage_oracle_support.py |
