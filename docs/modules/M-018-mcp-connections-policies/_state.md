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
last-updated: 2026-12-11T01:36:21Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:12Z
  engineering-solution-designer: 2026-12-10T11:04:49Z
  engineering-qa-engineer-wave-1: 2026-12-10T11:04:49Z
  utility-security-auditor-design: 2026-12-10T11:10:41Z
  engineering-backend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-frontend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-code-reviewer: 2026-12-10T13:35:46Z
  utility-security-auditor-review: 2026-12-10T13:41:12Z
  engineering-qa-engineer-wave-2: 2026-12-11T01:16:57Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-018-mcp-connections-policies
intel-path: docs/intel
stages-queue:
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
    completed-at: 2026-12-11T01:36:20Z
  engineering-frontend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/dev/05-fe-dev-w1-ui.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:06:14Z
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T13:41:11Z
    validation-receipt:
      candidate:
        revision: 6b1f1218ed35f01f2448df61f959ea0e6a5027b5
        tree: 2d7bbf5ac116449ee453ef37b1f3fd916a9907198c438486b9fe7b8625308737
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: engineering-code-reviewer
      session: ses_5db57cfcbe71a2aa127eb578fcd573fd5801a40405c02e837a8df70410461986
      seat: code-reviewer
      artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T13:41:16Z
    validation-receipt:
      candidate:
        revision: 6b1f1218ed35f01f2448df61f959ea0e6a5027b5
        tree: 2d7bbf5ac116449ee453ef37b1f3fd916a9907198c438486b9fe7b8625308737
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: utility-security-auditor-review
      session: ses_ce4f5e5b46bd398eeb3c26001760e99321d75c2a8fd2d69c9001b2e0896fd148
      seat: security-auditor
      artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC_ORACLE_RED
        description: "F-064-AC-5's `duplicate_id` half is not implemented for the spec list the criterion names. `McpRegistry.start([spec, spec], enabled={...})` spawns two children for one id, tracks only one (process leak on stop), and returns `rejected == []`. Fix at `app/extensions/mcp/registry.py:161-171`: compare against the ids already accepted in the current call, and drop a refused id from the `unknown_server` sweep. Then re-run `cd services/agent-orchestrator && python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q`; red on 5f5714266 at the oracle named in `check`, which stays in the tree until it passes."
        request_ref: F-064-AC-5
        check: services/agent-orchestrator/tests/test/test_mcp_connections.py::test_duplicate_id_is_refused_at_the_registry
        task_id: ses_748e71e7ed7f311934460abdcadf1ee45a20e9532627adfe5514bd67b096c70d
    completed-at: 2026-12-11T01:28:41Z
    rework-receipt:
      checkpoint: msg_262b77884001KsZRYV8M8j3L42
      targets:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 2
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 100931266
  cycle-time-start: 2026-12-10T05:48:12Z
  tokens-by-stage:
    engineering-business-analyst: 3001099
    engineering-solution-designer: 3732394
    utility-security-auditor-design: 1711096
    engineering-qa-engineer-wave-1: 4844255
    engineering-backend-developer-wave-1: 3223574
    engineering-frontend-developer-wave-1: 3688053
    engineering-code-reviewer: 3928777
    utility-security-auditor-review: 2335714
    engineering-qa-engineer-wave-2: 3513598
    utility-evidence-auditor: 2843616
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
    engineering-code-reviewer: 0.0772
    utility-security-auditor-review: 0.0572
    engineering-qa-engineer-wave-2: 0.0674
    utility-evidence-auditor: 0.066
  cost-usd: 2.103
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
    engineering-code-reviewer: 4
    utility-security-auditor-review: 4
    engineering-qa-engineer-wave-2: 2
    utility-evidence-auditor: 1
  first-code-at: 2026-12-10T11:09:05.035Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_mcp_policy.py
  first-code-latency-ms: 70228565
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 1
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
  engineering-qa-engineer-wave-2: 2
  utility-evidence-auditor: 4
deferred-defects: []
requeued-at:
  engineering-code-reviewer: 2026-12-10T13:35:46.241Z
  utility-security-auditor-review: 2026-12-10T13:35:46.241Z
  engineering-qa-engineer-wave-2: 2026-12-11T01:16:57.571Z
  utility-evidence-auditor: 2026-12-11T01:16:57.571Z
reopened-at: 2026-12-11T01:16:57Z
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
- engineering-backend-developer-wave-1: Pass (2026-12-11)
- engineering-frontend-developer-wave-1: Pass (2026-12-10)
- engineering-code-reviewer: Pass (2026-12-10)
- utility-security-auditor-review: Pass (2026-12-10)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-11)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-018-mcp-connections-policies/module-brief.md`.

## Next Action

⏱ FIRST-CODE OVER TARGET — intake → first source-file write took 1170 min against a C3 target of 45 min (first source write by `qa-engineer`). The SLA ADVISES; it never stops a lane. What is true: first code is late for this class. What to do now: if the lane shape was wrong for this work, the orchestrator (`software-project-manager`) can re-derive it — `ai-kit-state-recover op=refit_lane kind=module id=M-018` — the lane lever, not a faster stage. What NOT to do: do NOT halt the lane, do NOT discard completed work, and do NOT re-dispatch a stage that has already passed. Keep working.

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
| First-code latency | 70228565 ms (1170 min) |
| Class target | 45 min (C3) |
| Verdict | EXCEEDS target |
| First-code at | 2026-12-10T11:09:05.035Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_mcp_policy.py |
