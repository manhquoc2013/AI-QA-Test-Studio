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
last-updated: 2026-12-10T12:06:15Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:12Z
  engineering-solution-designer: 2026-12-10T11:04:49Z
  engineering-qa-engineer-wave-1: 2026-12-10T11:04:49Z
  utility-security-auditor-design: 2026-12-10T11:10:41Z
  engineering-backend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-frontend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-qa-engineer-wave-2: 2026-12-10T12:06:15Z
  utility-security-auditor-review: 2026-12-10T12:06:15Z
  engineering-code-reviewer: 2026-12-10T12:06:15Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-018-mcp-connections-policies
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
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
    completed-at: 2026-12-10T12:00:24Z
  engineering-frontend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/dev/05-fe-dev-w1-ui.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:06:14Z
kpi:
  tokens-total: 42401843
  cycle-time-start: 2026-12-10T05:48:12Z
  tokens-by-stage:
    engineering-business-analyst: 3001099
    engineering-solution-designer: 3732394
    utility-security-auditor-design: 1711096
    engineering-qa-engineer-wave-1: 4844255
    engineering-backend-developer-wave-1: 3223574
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
  cost-usd: 0.8126
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
  first-code-at: 2026-12-10T11:09:05.035Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_mcp_policy.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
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
- engineering-qa-engineer-wave-2: running (started 2026-12-10 12:06Z)
- utility-security-auditor-review: running (started 2026-12-10 12:06Z)
- engineering-code-reviewer: running (started 2026-12-10 12:06Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-018-mcp-connections-policies/module-brief.md`.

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
