---
feature-id: M-029
feature-name: Model Usage & Cost Control
pipeline-type: sdlc
status: done
depends-on:
  - M-004
  - M-009
  - M-015
  - M-016
  - M-017
blocked-by: []
created: 2026-12-19T02:56:17Z
last-updated: 2026-12-23T01:01:52Z
current-stage: closed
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
stages-queue: []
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
    completed-at: 2026-12-21T06:42:20Z
    handoff-checkpoint: msg_297555e8e001IY778C6CUAgTDJ
    validation-receipt:
      candidate:
        revision: 4d927f5480d40ba8a60fb7c63844bdc2121c9df5
        tree: 5bdb95d9013656073592b65d5bcc1477349a0bced1f37e41fdb1c9b86d36e3ba
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: engineering-qa-engineer-wave-2
      session: ses_39a6a0ae5b64478aad23eb4d6448cd03486a4004bd6dbae3d5f06c45fb775715
      seat: qa-engineer
      artifact: docs/modules/M-029-model-usage/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:44:32Z
    handoff-checkpoint: msg_2975829160012BsT1Z7l9Lfs3R
    validation-receipt:
      candidate:
        revision: 4d927f5480d40ba8a60fb7c63844bdc2121c9df5
        tree: 5bdb95d9013656073592b65d5bcc1477349a0bced1f37e41fdb1c9b86d36e3ba
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: utility-evidence-auditor
      session: ses_e12b516e787f2c85cf1f072d5c81543301877f054ee72b3c976ae49ffa54263c
      seat: evidence-auditor
      artifact: docs/modules/M-029-model-usage/evidence-audit/09-evidence-audit-report.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:43:34Z
    validation-receipt:
      candidate:
        revision: 4d927f5480d40ba8a60fb7c63844bdc2121c9df5
        tree: 5bdb95d9013656073592b65d5bcc1477349a0bced1f37e41fdb1c9b86d36e3ba
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: engineering-code-reviewer
      session: ses_96ba1ae592fb6b12c7505c3802b42b5a79080f65085d38f0b80d1190665f771d
      seat: code-reviewer
      artifact: docs/modules/M-029-model-usage/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-029-model-usage/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:43:39Z
    validation-receipt:
      candidate:
        revision: 4d927f5480d40ba8a60fb7c63844bdc2121c9df5
        tree: 5bdb95d9013656073592b65d5bcc1477349a0bced1f37e41fdb1c9b86d36e3ba
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: abf6a552e25c706f76269f1516c2382ed62ec5128c3086531590fdf2456caf92
        inputs: 8c02f937f52f9ac2d4d0660921572eaf84250d63cf7c9ebb7c0596a659318278
        lane: M-029
      stage: utility-security-auditor-review
      session: ses_2ebaee280c72958dd83f3f7d8938b5c012e395f2231a5fd4a10f47328bc92809
      seat: security-auditor
      artifact: docs/modules/M-029-model-usage/security/06-security-review.md
kpi:
  tokens-total: 254395492
  cycle-time-start: 2026-12-19T02:56:17Z
  tokens-by-stage:
    engineering-business-analyst: 3450733
    engineering-solution-designer: 2134068
    engineering-qa-engineer-wave-1: 1204126
    utility-security-auditor-design: 662826
    engineering-backend-developer-wave-1: 2156178
    engineering-qa-engineer-wave-2: 12516785
    engineering-code-reviewer: 5795972
    utility-security-auditor-review: 3386144
    utility-evidence-auditor: 2420435
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0987
    engineering-solution-designer: 0.0609
    engineering-qa-engineer-wave-1: 0.0403
    utility-security-auditor-design: 0.0267
    engineering-backend-developer-wave-1: 0.0522
    engineering-qa-engineer-wave-2: 0.1654
    engineering-code-reviewer: 0.1101
    utility-security-auditor-review: 0.0959
    utility-evidence-auditor: 0.0511
  cost-usd: 4.1892000000000005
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
    engineering-solution-designer: 1
    engineering-qa-engineer-wave-1: 1
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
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
  engineering-code-reviewer: 1
  utility-security-auditor-review: 1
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
  engineering-code-reviewer: 2026-12-21T06:42:24.102Z
  utility-security-auditor-review: 2026-12-21T06:42:24.102Z
release-revision: 4d927f5480d40ba8a60fb7c63844bdc2121c9df5
release-close-records:
  docs/intel/knowledge/lesson/m-029-rework.md:
    sha256: 854387e93bc463fedfd05050dbf59287d142b7a37301c88697b729d9f08d7fa0
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: de26d2d22e8b44639cbedacdd8cb279bb32fb7849d8607f2843ea94d4df5dd25
    shared: false
  docs/intel/knowledge/sdlc-run/m-029--6dc824.md:
    sha256: dcec7e158ad0f07cbbf5f6f81bf77c5264c3c1b64153038f14c27af983614f2c
    shared: false
  docs/modules/M-029-model-usage/release/10-release-note.md:
    sha256: e271ab5f3e753f04c290b1590d88d165b16b46edf139e40d3347fb118de21907
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_usage_ledger.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_pricing_catalog.py services/agent-orchestrator/tests/test/test_budget_guard.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_provider_circuit.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_resolve.py services/agent-orchestrator/tests/test/test_llm_factory.py services/agent-orchestrator/tests/test/test_agent_profiles.py services/agent-orchestrator/tests/test/test_migration_ladder_projects.py services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_prompt_templates.py services/agent-orchestrator/tests/test/test_mcp_policy.py services/agent-orchestrator/tests/test/test_active_scan_adapter.py services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py services/agent-orchestrator/tests/test/test_vision_grounding_guard.py services/agent-orchestrator/tests/test/test_vision_policy_budget.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-029: 0 accepted / 0 cancelled / 1 failed of 10 work item(s), plus 8 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_a50690fe-0e84-4a3d-80b0-29ce400aa0d0) — they settle when that run ends and are certified by this release record on the next closure"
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
- utility-evidence-auditor: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**closed** — Pipeline complete.

## Next Action

Released — mechanical release evidence recorded (`released: true`).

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
