---
feature-id: M-028
feature-name: Agent Profiles & Role Catalog
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-004
  - M-014
  - M-015
  - M-016
  - M-018
blocked-by: []
created: 2026-12-19T02:56:05Z
last-updated: 2026-12-21T04:33:06Z
current-stage: engineering-qa-engineer-wave-2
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
stages-queue:
  - engineering-qa-engineer-wave-2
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
kpi:
  tokens-total: 105705284
  cycle-time-start: 2026-12-19T02:56:05Z
  tokens-by-stage:
    engineering-business-analyst: 3905096
    engineering-solution-designer: 5067342
    engineering-qa-engineer-wave-1: 12256347
    engineering-backend-developer-wave-1: 26099941
    engineering-code-reviewer: 4866905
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
  cost-usd: 1.6983000000000001
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-code-reviewer: 2
  first-code-at: 2026-12-21T03:38:50.776Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/agent_profile_oracle_support.py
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
- engineering-qa-engineer-wave-2: running (started 2026-12-21 04:05Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-028-agent-profiles/module-brief.md`.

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
