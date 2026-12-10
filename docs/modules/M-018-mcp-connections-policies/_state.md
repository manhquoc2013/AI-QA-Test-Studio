---
feature-id: M-018
feature-name: MCP Connections & Policies
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-015
  - M-014
blocked-by: []
created: 2026-12-10T05:48:12Z
last-updated: 2026-12-10T13:35:46Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:12Z
  engineering-solution-designer: 2026-12-10T11:04:49Z
  engineering-qa-engineer-wave-1: 2026-12-10T11:04:49Z
  utility-security-auditor-design: 2026-12-10T11:10:41Z
  engineering-backend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-frontend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-code-reviewer: 2026-12-10T13:35:46Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-018-mcp-connections-policies
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - utility-security-auditor-review
  - engineering-qa-engineer-wave-2
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:12Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:04:49Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:15:10Z
    handoff-checkpoint: msg_25fa9dd830011OXinN83jRtcMd
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:16:27Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:15:17Z
    handoff-checkpoint: msg_25faa244c001eMIVPv4rl3HM9d
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/dev/05-dev-w1-spine.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:15:35Z
  engineering-frontend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/dev/05-fe-dev-w1-ui.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:06:14Z
kpi:
  tokens-total: 86423640
  cycle-time-start: 2026-12-10T05:48:12Z
  tokens-by-stage:
    engineering-business-analyst: 3001099
    engineering-solution-designer: 3732394
    utility-security-auditor-design: 1711096
    engineering-qa-engineer-wave-1: 4844255
    engineering-backend-developer-wave-1: 3223574
    engineering-frontend-developer-wave-1: 3688053
    engineering-code-reviewer: 2501349
    utility-security-auditor-review: 1683950
    engineering-qa-engineer-wave-2: 2432014
    utility-evidence-auditor: 790039
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0697
    engineering-solution-designer: 0.0943
    utility-security-auditor-design: 0.0509
    engineering-qa-engineer-wave-1: 0.0843
    engineering-backend-developer-wave-1: 0.0497
    engineering-frontend-developer-wave-1: 0.0637
    engineering-code-reviewer: 0.0521
    utility-security-auditor-review: 0.0539
    engineering-qa-engineer-wave-2: 0.0545
    utility-evidence-auditor: 0.0183
  cost-usd: 1.7954
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-frontend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-frontend-developer-wave-1: 1
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 1
    utility-evidence-auditor: 2
  first-code-at: 2026-12-10T11:09:05.035Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_mcp_policy.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 1
locked-fields: []
version: 2
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: TRI-1796900252206-32dd
feature-req: |
  file:docs/modules/M-018-mcp-connections-policies/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: L. Deps per dispatch brief and MODULE_PLAN §1.2: M-015, M-014 (the P6 appendix also lists M-009 — unresolved, recorded in the lane verdict). Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  utility-security-auditor-design: 1
  engineering-backend-developer-wave-1: 1
  engineering-code-reviewer: 2
  utility-security-auditor-review: 2
  engineering-qa-engineer-wave-2: 1
  utility-evidence-auditor: 4
deferred-defects: []
requeued-at:
  engineering-code-reviewer: 2026-12-10T13:35:46.241Z
  utility-security-auditor-review: 2026-12-10T13:35:46.241Z
  engineering-qa-engineer-wave-2: 2026-12-10T13:35:46.241Z
  utility-evidence-auditor: 2026-12-10T13:35:46.241Z
reopened-at: 2026-12-10T13:35:46Z
reopened-reason: stage_rollback via update_state
---
# Pipeline State: MCP Connections & Policies

## Business Goal

Quản lý kết nối MCP custom (manifest 3 cấp, opt-in rõ ràng, start/stop/restart có kiểm soát crash-loop và kill cả cây tiến trình) và điều kiện sử dụng tool (rule when/then, deny-wins, lọc list_tools, max_calls, simulate) để agent chỉ dùng những tool đã được phép và giải thích được lý do bị chặn.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-10)
- engineering-solution-designer: Pass (2026-12-10)
- utility-security-auditor-design: Pass (2026-12-10)
- engineering-qa-engineer-wave-1: Pass (2026-12-10)
- engineering-backend-developer-wave-1: Pass (2026-12-10)
- engineering-frontend-developer-wave-1: Pass (2026-12-10)
- engineering-code-reviewer: running (started 2026-12-10 13:35Z)
- utility-security-auditor-review: queued
- engineering-qa-engineer-wave-2: queued
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-018-mcp-connections-policies/module-brief.md`.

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
