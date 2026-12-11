---
feature-id: M-018
feature-name: MCP Connections & Policies
pipeline-type: sdlc
status: done
depends-on:
  - M-015
  - M-014
blocked-by: []
created: 2026-12-10T05:48:12Z
last-updated: 2026-12-11T02:24:47Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:12Z
  engineering-solution-designer: 2026-12-10T11:04:49Z
  engineering-qa-engineer-wave-1: 2026-12-10T11:04:49Z
  utility-security-auditor-design: 2026-12-10T11:10:41Z
  engineering-backend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-frontend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-qa-engineer-wave-2: 2026-12-11T01:55:09Z
  engineering-code-reviewer: 2026-12-11T02:11:46Z
  utility-evidence-auditor: 2026-12-11T02:16:14Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-018-mcp-connections-policies
intel-path: docs/intel
stages-queue: []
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
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T02:11:45Z
    validation-receipt:
      candidate:
        revision: 7caab3035be7d894d5442b2193dfb26e1d10ba45
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: utility-security-auditor-review
      session: ses_9f9426f4d2322640ecfd91cc788aafc41608f9fd44cc620204677f1c7b39cfd6
      seat: security-auditor
      artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T02:14:12Z
    validation-receipt:
      candidate:
        revision: 7caab3035be7d894d5442b2193dfb26e1d10ba45
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: engineering-qa-engineer-wave-2
      session: ses_94814a681413d52a9ad98e8118e04d2c87a9848c83693f24ce9a7da9e6510e5d
      seat: qa-engineer
      artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T02:16:13Z
    validation-receipt:
      candidate:
        revision: 7caab3035be7d894d5442b2193dfb26e1d10ba45
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: engineering-code-reviewer
      session: ses_95866e38bfc46349f119ef4ac0a03a0c858880e1f9ba4976ce610ccfae64e170
      seat: code-reviewer
      artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T02:24:31Z
    validation-receipt:
      candidate:
        revision: 7caab3035be7d894d5442b2193dfb26e1d10ba45
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: utility-evidence-auditor
      session: ses_bf93b53a55e2ac3e64b14dff66887836ea2efa252e4febab1f16682e9fa56e48
      seat: evidence-auditor
      artifact: docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 116279409
  cycle-time-start: 2026-12-10T05:48:12Z
  tokens-by-stage:
    engineering-business-analyst: 3001099
    engineering-solution-designer: 3732394
    utility-security-auditor-design: 1711096
    engineering-qa-engineer-wave-1: 4844255
    engineering-backend-developer-wave-1: 1726934
    engineering-frontend-developer-wave-1: 3688053
    engineering-code-reviewer: 752440
    utility-security-auditor-review: 1494786
    engineering-qa-engineer-wave-2: 1921822
    utility-evidence-auditor: 2892483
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
    engineering-backend-developer-wave-1: 0.0362
    engineering-frontend-developer-wave-1: 0.0637
    engineering-code-reviewer: 0.0162
    utility-security-auditor-review: 0.0513
    engineering-qa-engineer-wave-2: 0.0482
    utility-evidence-auditor: 0.0557
  cost-usd: 2.478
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
    engineering-code-reviewer: 1
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
    utility-evidence-auditor: 2
  first-code-at: 2026-12-10T11:09:05.035Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_mcp_policy.py
  first-code-latency-ms: 70228565
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 2
  engineering-qa-engineer-wave-2: 2
  utility-security-auditor-review: 1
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
  engineering-code-reviewer: 2026-12-11T01:55:09.948Z
  utility-security-auditor-review: 2026-12-11T01:55:09.948Z
  engineering-qa-engineer-wave-2: 2026-12-11T01:55:09.948Z
  utility-evidence-auditor: 2026-12-11T01:55:09.948Z
reopened-at: 2026-12-11T01:55:09Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-11T01:55:09Z
  closed-at: 2026-12-11T02:24:31Z
  re-recorded:
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: 7caab3035be7d894d5442b2193dfb26e1d10ba45
release-close-records:
  docs/intel/knowledge/lesson/m-018-rework.md:
    sha256: 7c04c8fb786f80542ca575a628ad441c962fea93896a7732ec196e736fffb143
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 743d7e681b31ff25b7de7dbec62c5a7991229a3e155e44ecdac51b5cc47e9f31
    shared: false
  docs/intel/knowledge/sdlc-run/m-018--e77327.md:
    sha256: e69967e7be94840f03b30539c114b756cb9006657b7f605f056968f5ea5fb2da
    shared: false
  docs/modules/M-018-mcp-connections-policies/release/10-release-note.md:
    sha256: d5e84323e3eb084eb89210c76cb87eb190407c4dfd3da34469fcc4c296d94184
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_mcp_lifecycle.py services/agent-orchestrator/tests/test/test_mcp_policy.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_mcp_connections.py
        ok: true
        exit_code: 0
      - command: node --test apps/desktop-ui/tests/mcp_connections.test.ts
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-018: 0 accepted / 11 cancelled / 0 failed of 21 work item(s), plus 9 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_cffed864-4410-44a9-8c44-1756f82b0193) — they settle when that run ends and are certified by this release record on the next closure"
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
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- utility-evidence-auditor: Pass (2026-12-11)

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
| First-code latency | 70228565 ms (1170 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-10T11:09:05.035Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_mcp_policy.py |
