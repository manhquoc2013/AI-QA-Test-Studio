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
last-updated: 2026-12-21T06:39:07Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:17Z
  engineering-solution-designer: 2026-12-21T05:28:55Z
  engineering-qa-engineer-wave-1: 2026-12-21T05:28:55Z
  utility-security-auditor-design: 2026-12-21T05:42:12Z
  engineering-backend-developer-wave-1: 2026-12-21T05:46:56Z
  engineering-qa-engineer-wave-2: 2026-12-21T06:33:44Z
  engineering-code-reviewer: 2026-12-21T06:35:23Z
  utility-security-auditor-review: 2026-12-21T06:35:23Z
  utility-evidence-auditor: 2026-12-21T06:36:03Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-029-model-usage
intel-path: docs/intel
stages-queue:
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
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:35:22Z
    validation-receipt:
      candidate:
        revision: cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2
        tree: 60cf97e7a57afbb2a8b606072573cc022aaa39c01f93bf3e040e4ef74ec44ee2
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: engineering-qa-engineer-wave-2
      session: ses_39a6a0ae5b64478aad23eb4d6448cd03486a4004bd6dbae3d5f06c45fb775715
      seat: qa-engineer
      artifact: docs/modules/M-029-model-usage/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:35:52Z
    validation-receipt:
      candidate:
        revision: cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2
        tree: 60cf97e7a57afbb2a8b606072573cc022aaa39c01f93bf3e040e4ef74ec44ee2
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: utility-security-auditor-review
      session: ses_2ebaee280c72958dd83f3f7d8938b5c012e395f2231a5fd4a10f47328bc92809
      seat: security-auditor
      artifact: docs/modules/M-029-model-usage/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:36:03Z
    validation-receipt:
      candidate:
        revision: cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2
        tree: 60cf97e7a57afbb2a8b606072573cc022aaa39c01f93bf3e040e4ef74ec44ee2
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: engineering-code-reviewer
      session: ses_96ba1ae592fb6b12c7505c3802b42b5a79080f65085d38f0b80d1190665f771d
      seat: code-reviewer
      artifact: docs/modules/M-029-model-usage/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-029-model-usage/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: UNSUPPORTED_EVIDENCE
        description: "SEC-M029-C2 closure (\"aggregate overflow — PASS, two INT64_MAX rows\") has no committed or gate-manifest oracle: QA's `test_w2_repro.py` is in session scratch. QA must commit the test into tests/test/test_usage_ledger.py and re-run `pytest services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_usage_ledger.py` in cwd services/agent-orchestrator."
        check: test_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks (absent from repository)
        task_id: ses_e12b516e787f2c85cf1f072d5c81543301877f054ee72b3c976ae49ffa54263c
      - code: UNSUPPORTED_EVIDENCE
        description: B1/SEC-M029-C3 closure ("project-scope budget cap enforced by runtime") has no committed or gate-manifest oracle; the AC-11 oracle pins only the settings store ladder. QA must commit the runtime-scope enforcement test into tests/test/test_budget_guard.py and re-run `pytest services/agent-orchestrator/tests/test/test_pricing_catalog.py services/agent-orchestrator/tests/test/test_budget_guard.py`.
        request_ref: AC-11
        check: test_b1_project_scope_cap_is_enforced_by_runtime (absent from repository)
        task_id: ses_e12b516e787f2c85cf1f072d5c81543301877f054ee72b3c976ae49ffa54263c
      - code: UNSUPPORTED_EVIDENCE
        description: B3/B4 closure (mixed priced/unpriced spent sums priced rows; /usage/budget without run_id returns spent/remaining null) has no committed or gate-manifest oracle; test_ac11 lines 473-476 cover only a nonexistent run_id. QA must commit both tests into tests/test/test_usage_ledger.py / tests/test/test_budget_guard.py and re-run the declared M-029 white-box commands.
        request_ref: AC-12
        check: test_b3_priced_rows_sum_when_unpriced_row_also_present, test_b4_budget_route_contract_without_run_and_unpriced_cost (absent from repository)
        task_id: ses_e12b516e787f2c85cf1f072d5c81543301877f054ee72b3c976ae49ffa54263c
    completed-at: 2026-12-21T06:39:06Z
    rework-receipt:
      checkpoint: msg_29753435d001za0vhMdVwe1wJN
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 1
      upstream:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2
        tree: 60cf97e7a57afbb2a8b606072573cc022aaa39c01f93bf3e040e4ef74ec44ee2
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: utility-evidence-auditor
      session: ses_e12b516e787f2c85cf1f072d5c81543301877f054ee72b3c976ae49ffa54263c
      seat: evidence-auditor
      artifact: docs/modules/M-029-model-usage/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 203430556
  cycle-time-start: 2026-12-19T02:56:17Z
  tokens-by-stage:
    engineering-business-analyst: 3693593
    engineering-solution-designer: 3728856
    engineering-qa-engineer-wave-1: 16664707
    utility-security-auditor-design: 662826
    engineering-backend-developer-wave-1: 34309822
    engineering-qa-engineer-wave-2: 10404724
    engineering-code-reviewer: 5289223
    utility-security-auditor-review: 2968151
    utility-evidence-auditor: 1592042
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
    engineering-qa-engineer-wave-2: 0.1478
    engineering-code-reviewer: 0.1056
    utility-security-auditor-review: 0.0772
    utility-evidence-auditor: 0.0379
  cost-usd: 3.0842
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 3
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    utility-evidence-auditor: 1
  first-code-at: 2026-12-21T05:35:55.352Z
  first-code-latency-ms: 182378352
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/usage_oracle_support.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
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
  utility-evidence-auditor: 1
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-21T06:33:44.866Z
  engineering-code-reviewer: 2026-12-21T06:33:44.866Z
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
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
- utility-evidence-auditor: Changes-requested (2026-12-21)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-029-model-usage/module-brief.md`.

## Next Action

Next stage `utility-evidence-auditor` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
