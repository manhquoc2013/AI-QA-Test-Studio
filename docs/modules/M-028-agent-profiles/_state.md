---
feature-id: M-028
feature-name: Agent Profiles & Role Catalog
pipeline-type: sdlc
status: done
depends-on:
  - M-004
  - M-014
  - M-015
  - M-016
  - M-018
blocked-by: []
created: 2026-12-19T02:56:05Z
last-updated: 2026-12-23T09:51:17Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:05Z
  engineering-solution-designer: 2026-12-21T03:31:17Z
  engineering-qa-engineer-wave-1: 2026-12-21T03:31:17Z
  engineering-backend-developer-wave-1: 2026-12-21T03:55:38Z
  engineering-code-reviewer: 2026-12-21T04:59:57Z
  utility-security-auditor-review: 2026-12-21T05:02:30Z
  engineering-qa-engineer-wave-2: 2026-12-21T05:02:30Z
  utility-evidence-auditor: 2026-12-21T05:12:13Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-028-agent-profiles
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:56:05Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T03:31:16Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T03:41:54Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T04:05:13Z
    handoff-checkpoint: msg_296c654a3001dWTz4EyyMGuGp9
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/dev/05-dev-w1-agent-profiles.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T04:05:47Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:02:29Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:05:32Z
    validation-receipt:
      candidate:
        revision: 097f40fb81a19820639639a3acddfe23a9d0ad62
        tree: c05a41ff764f5acd0a0c1db5e3321a9d224d4b81e069527625b90a1cfc6f3833
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a98fcc7a469c0bf63c6c731b69407ee5be4c323eae3fc0928d0a417dcf57a138
        inputs: cbe1a30d3c47009260fabc7511b04f16721c5ac5d4283c605227feb666df4532
        lane: M-028
      stage: utility-security-auditor-review
      session: ses_eca7b9f00fc42114a3722f37a1ddb6a20338da6c1c9eab2e3868b595b780d9d9
      seat: security-auditor
      artifact: docs/modules/M-028-agent-profiles/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:11:31Z
    validation-receipt:
      candidate:
        revision: 097f40fb81a19820639639a3acddfe23a9d0ad62
        tree: c05a41ff764f5acd0a0c1db5e3321a9d224d4b81e069527625b90a1cfc6f3833
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a98fcc7a469c0bf63c6c731b69407ee5be4c323eae3fc0928d0a417dcf57a138
        inputs: cbe1a30d3c47009260fabc7511b04f16721c5ac5d4283c605227feb666df4532
        lane: M-028
      stage: engineering-code-reviewer
      session: ses_3649466906aba4a36d499b6c276539fe4189928b37dff2fba2f81c78c4c04124
      seat: code-reviewer
      artifact: docs/modules/M-028-agent-profiles/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:12:13Z
    validation-receipt:
      candidate:
        revision: 097f40fb81a19820639639a3acddfe23a9d0ad62
        tree: c05a41ff764f5acd0a0c1db5e3321a9d224d4b81e069527625b90a1cfc6f3833
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a98fcc7a469c0bf63c6c731b69407ee5be4c323eae3fc0928d0a417dcf57a138
        inputs: cbe1a30d3c47009260fabc7511b04f16721c5ac5d4283c605227feb666df4532
        lane: M-028
      stage: engineering-qa-engineer-wave-2
      session: ses_acff0f9085e09e5b2f55ab0b544d43dc04366bf0677358f878b09d0b52b6124e
      seat: qa-engineer
      artifact: docs/modules/M-028-agent-profiles/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T05:18:50Z
    validation-receipt:
      candidate:
        revision: 097f40fb81a19820639639a3acddfe23a9d0ad62
        tree: c05a41ff764f5acd0a0c1db5e3321a9d224d4b81e069527625b90a1cfc6f3833
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a98fcc7a469c0bf63c6c731b69407ee5be4c323eae3fc0928d0a417dcf57a138
        inputs: cbe1a30d3c47009260fabc7511b04f16721c5ac5d4283c605227feb666df4532
        lane: M-028
      stage: utility-evidence-auditor
      session: ses_d60cf79ce6c822e2cd0a3e71ecf1ae1dae00771bd0679d62f766e838447eaf8f
      seat: evidence-auditor
      artifact: docs/modules/M-028-agent-profiles/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 182997499
  cycle-time-start: 2026-12-19T02:56:05Z
  tokens-by-stage:
    engineering-business-analyst: 6484133
    engineering-solution-designer: 1286505
    engineering-qa-engineer-wave-1: 692520
    engineering-backend-developer-wave-1: 2320381
    engineering-code-reviewer: 2055486
    engineering-qa-engineer-wave-2: 612766
    utility-security-auditor-design: 1323525
    utility-security-auditor-review: 2408784
    utility-evidence-auditor: 2701386
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1301
    engineering-solution-designer: 0.0401
    engineering-qa-engineer-wave-1: 0.0192
    engineering-backend-developer-wave-1: 0.0496
    engineering-code-reviewer: 0.0616
    engineering-qa-engineer-wave-2: 0.016
    utility-security-auditor-design: 0.043
    utility-security-auditor-review: 0.0671
    utility-evidence-auditor: 0.0682
  cost-usd: 3.3750999999999998
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 1
    engineering-qa-engineer-wave-2: 1
    utility-security-auditor-design: 1
    utility-security-auditor-review: 2
    utility-evidence-auditor: 1
  first-code-at: 2026-12-21T03:38:50.776Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/agent_profile_oracle_support.py
  first-code-latency-ms: 177435732
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-backend-developer-wave-1: 1
  engineering-code-reviewer: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-028-agent-profiles/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-backend-developer-wave-1: 2026-12-21T03:55:38.263Z
  engineering-code-reviewer: 2026-12-21T04:59:57.759Z
  engineering-qa-engineer-wave-2: 2026-12-21T04:59:57.759Z
contract-closure: "ticket closure for M-028: 1 accepted / 3 cancelled / 0 failed of 10 work item(s), plus 5 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_9a413c87-2bdc-4649-89d3-3b7ed9c67ed2) — they settle when that run ends and are certified by this release record on the next closure"
reopened-at: 2026-12-21T04:59:57Z
reopened-reason: "C3 triage TRI-1797823532662-b57d (one-way door: persistent_schema, public_api; independent_checks includes software.security) owes security scrutiny, but the lane was minted risk_path M (6 stages). Re-entering to raise risk to L and run the owed security-design, security-review and evidence-auditor stages before re-release."
reopen-resolution:
  reopened-at: 2026-12-21T04:59:57Z
  closed-at: 2026-12-21T05:18:50Z
  re-recorded:
    - "engineering-code-reviewer: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
release-revision: 928919f997d680e8a5adde21e10fed236480bcbd
release-close-records:
  docs/intel/knowledge/lesson/m-028-rework.md:
    sha256: 662d8bba7f17be51b0c8f0541f9d06cfba1f075763ae44b67e0508eb07b236e5
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: a104b55fd41e627d8ded645f70a49bda5190ac38cf04bba260f2bf083720e69b
    shared: false
  docs/intel/knowledge/sdlc-run/m-028--8b80c9.md:
    sha256: 77aae99f8ba5e43c55f133a5bb79147e13fcab2bdd4cddda8bb397973c88d226
    shared: false
  docs/modules/M-028-agent-profiles/release/10-release-note.md:
    sha256: 93b05a514868a5cf94c2345cb9fc939dfbd6cb1cfa2e59dcfd65ba2e6a92cf41
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_agent_profiles.py services/agent-orchestrator/tests/test/test_agent_profiles_api.py services/agent-orchestrator/tests/test/test_role_catalog.py services/agent-orchestrator/tests/test/test_role_readiness.py services/agent-orchestrator/tests/test/test_prompt_templates.py services/agent-orchestrator/tests/test/test_model_bindings.py services/agent-orchestrator/tests/test/test_llm_factory.py services/agent-orchestrator/tests/test/test_review_llm_agent_fixes.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_compression_zero_leak.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_resolve.py services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py
        ok: true
        exit_code: 0
---
# Pipeline State: Agent Profiles & Role Catalog

## Business Goal

Cấu hình agent & các tác nhân: profile theo vai trò trong settings có kiểu (prompt_id/version, temperature, max_tokens_cap, effort_min/max, skill_allowlist, mcp_policy_role, budget_tokens) với override theo scope + audit; catalog vai trò một nguồn (uses_llm, mcp policy role, prompt id) khớp 5 key models.bindings hiện có, readiness chỉ đòi vai trò thực sự gọi LLM; prompt template có version, mặc định byte-identical với hằng số hiện tại. Không lưu secret trong profile, không cho chạy mã, không đổi key models.bindings.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- utility-evidence-auditor: Pass (2026-12-21)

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
| First-code latency | 177435732 ms (2957 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-21T03:38:50.776Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/agent_profile_oracle_support.py |
