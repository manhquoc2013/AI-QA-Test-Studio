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
last-updated: 2026-12-21T04:58:14Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:05Z
  engineering-solution-designer: 2026-12-21T03:31:17Z
  engineering-qa-engineer-wave-1: 2026-12-21T03:31:17Z
  engineering-backend-developer-wave-1: 2026-12-21T03:55:38Z
  engineering-qa-engineer-wave-2: 2026-12-21T04:05:48Z
  engineering-code-reviewer: 2026-12-21T04:05:48Z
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
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-028-agent-profiles/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T04:33:00Z
    validation-receipt:
      candidate:
        revision: 671cf17d40d825bff1143255b7950563b542bb80
        tree: bc7afdaad28ba8663fd721c72f76ecc9547c38b1282fa7265ce45ecbd8f06c04
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 722a1447d6de385277646bc555ca610cfeac2009e96d1fe4ab113d8a35b077b5
        inputs: 32bd10d1fbf231081cde85cf09b0856e407d5c0c9519997e34dedf68fafa98d8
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
    completed-at: 2026-12-21T04:58:08Z
    validation-receipt:
      candidate:
        revision: 05053ae38a772f5e11aa5923305374baec3c103d
        tree: bc7afdaad28ba8663fd721c72f76ecc9547c38b1282fa7265ce45ecbd8f06c04
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a98fcc7a469c0bf63c6c731b69407ee5be4c323eae3fc0928d0a417dcf57a138
        inputs: cbe1a30d3c47009260fabc7511b04f16721c5ac5d4283c605227feb666df4532
        lane: M-028
      stage: engineering-qa-engineer-wave-2
      session: ses_acff0f9085e09e5b2f55ab0b544d43dc04366bf0677358f878b09d0b52b6124e
      seat: qa-engineer
      artifact: docs/modules/M-028-agent-profiles/qa/07-qa-report-w2.md
kpi:
  tokens-total: 114099757
  cycle-time-start: 2026-12-19T02:56:05Z
  tokens-by-stage:
    engineering-business-analyst: 3905096
    engineering-solution-designer: 5067342
    engineering-qa-engineer-wave-1: 12256347
    engineering-backend-developer-wave-1: 26099941
    engineering-code-reviewer: 4866905
    engineering-qa-engineer-wave-2: 8394473
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1209
    engineering-solution-designer: 0.1286
    engineering-qa-engineer-wave-1: 0.2213
    engineering-backend-developer-wave-1: 0.2981
    engineering-code-reviewer: 0.1126
    engineering-qa-engineer-wave-2: 0.1242
  cost-usd: 1.8225000000000002
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-code-reviewer: 2
    engineering-qa-engineer-wave-2: 2
  first-code-at: 2026-12-21T03:38:50.776Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/agent_profile_oracle_support.py
  first-code-latency-ms: 177435732
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-backend-developer-wave-1: 1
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
review-rounds:
  engineering-backend-developer-wave-1: 1
release-revision: 05053ae38a772f5e11aa5923305374baec3c103d
release-close-records:
  docs/intel/knowledge/lesson/m-028-rework.md:
    sha256: 2d1e9c7436f05f2898e3e46d30ea3b95deaf2a1137dba83885641f89dc91aee5
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: e69d78cdc48d49563efc6beff4f009ebccf4f32734d53aa6fa7c6593ba4e4a2b
    shared: false
  docs/intel/knowledge/sdlc-run/m-028--8b80c9.md:
    sha256: da934c12141d9e85098d78f07fe3f3ba2ac0bcf6df06a1bc2a6689e8fa30eef7
    shared: false
  docs/modules/M-028-agent-profiles/release/10-release-note.md:
    sha256: 34a9a186b3fa9750f6f9567f58e66ddd7a5adf5be3e28426e8117ba9083052a7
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
contract-closure: "ticket closure for M-028: 0 accepted / 0 cancelled / 0 failed of 7 work item(s), plus 6 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_9a413c87-2bdc-4649-89d3-3b7ed9c67ed2) — they settle when that run ends and are certified by this release record on the next closure"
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
- engineering-code-reviewer: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)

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
