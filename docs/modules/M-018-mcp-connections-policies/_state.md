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
last-updated: 2026-12-11T01:53:23Z
current-stage: closed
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
  utility-evidence-auditor: 2026-12-11T01:43:47Z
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
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T01:43:46Z
    validation-receipt:
      candidate:
        revision: 9efbd860eb3f80a3b5bd2b041b2d843830f7de77
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: engineering-qa-engineer-wave-2
      session: ses_fa50e270747f8a8cb7c8d177b1f221cf466ef82b580f4b1f09b6d945b5f52f89
      seat: qa-engineer
      artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T01:41:42Z
    validation-receipt:
      candidate:
        revision: 9efbd860eb3f80a3b5bd2b041b2d843830f7de77
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: engineering-code-reviewer
      session: ses_1df12ebf5c3447b81d8e7052f9b738c468851b21cb5aec547fbe7a8d7b3d5586
      seat: code-reviewer
      artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T01:41:46Z
    validation-receipt:
      candidate:
        revision: 9efbd860eb3f80a3b5bd2b041b2d843830f7de77
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: utility-security-auditor-review
      session: ses_780d7105a4a8aa2eb5b85063a2040089c4266b8d2bb483d7675cd0e080b07068
      seat: security-auditor
      artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T01:53:20Z
    validation-receipt:
      candidate:
        revision: 9efbd860eb3f80a3b5bd2b041b2d843830f7de77
        tree: 7ab8da0f3e2ffdcb1dc4ccdb945265e4400af1489107ff1f6c38f1fd596ceb72
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-018
      stage: utility-evidence-auditor
      session: ses_035938f9a4d5c7374c67e9fc38311e3bce8fc1666cd740d5e7bc8d0035b65787
      seat: evidence-auditor
      artifact: docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 109217878
  cycle-time-start: 2026-12-10T05:48:12Z
  tokens-by-stage:
    engineering-business-analyst: 3001099
    engineering-solution-designer: 3732394
    utility-security-auditor-design: 1711096
    engineering-qa-engineer-wave-1: 4844255
    engineering-backend-developer-wave-1: 1726934
    engineering-frontend-developer-wave-1: 3688053
    engineering-code-reviewer: 2248615
    utility-security-auditor-review: 1899640
    engineering-qa-engineer-wave-2: 1653412
    utility-evidence-auditor: 758011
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
    engineering-code-reviewer: 0.0436
    utility-security-auditor-review: 0.0531
    engineering-qa-engineer-wave-2: 0.0523
    utility-evidence-auditor: 0.0184
  cost-usd: 2.3066000000000004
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
    engineering-qa-engineer-wave-2: 3
    utility-evidence-auditor: 1
  first-code-at: 2026-12-10T11:09:05.035Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_mcp_policy.py
  first-code-latency-ms: 70228565
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 2
  engineering-qa-engineer-wave-2: 1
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
  engineering-code-reviewer: 2026-12-11T01:36:24.359Z
  utility-security-auditor-review: 2026-12-11T01:36:24.359Z
  engineering-qa-engineer-wave-2: 2026-12-11T01:16:57.571Z
  utility-evidence-auditor: 2026-12-11T01:16:57.571Z
reopened-at: 2026-12-11T01:16:57Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-11T01:16:57Z
  closed-at: 2026-12-11T01:53:20Z
  re-recorded:
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-security-auditor-review: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-blocked:
  gate: acceptance_oracle
  code: MCP_E_VERIFICATION_FAILED
  fingerprint: state-released:acceptance_oracle:verification-failed
  message: 'Cannot release "M-018": 1 acceptance-oracle finding(s) — the release would record that acceptance was met while nothing proves it (1 acceptance_criterion_deferred).'
  named-exit: "Do NOT clear this by deleting the criterion or by relaxing the map. Pick the matching exit: (1) acceptance_map_missing — the QA seat authors qa/acceptance-map.json (one entry per criterion, each naming the test that proves it); (2) acceptance_map_malformed — rewrite qa/acceptance-map.json as a TOP-LEVEL ARRAY `[{ac_id, file, test_name}, ...]`; a wrapper object is read only when its single array holds the entry objects, and this one has none or several, so no entry set can be chosen. The wrapper shape belongs to the ATDD collection map under test/acceptance/<slug>/, a different file; (3) acceptance_case_unproven — fill that entry's `file` + `test_name` with the executable test, or drop the entry if the criterion was withdrawn (and say so in the QA report); (3b) acceptance_case_file_missing / acceptance_case_test_missing — the QA seat that authored the map writes that test now, in that file, under that exact name (it holds the acceptance-test write grant; red before development is fine),"
  owner: software-project-manager
  at: 2026-12-11T01:53:24Z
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
- engineering-qa-engineer-wave-2: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- utility-security-auditor-review: Pass (2026-12-11)
- utility-evidence-auditor: Pass (2026-12-11)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**closed** — Pipeline complete.

## Next Action

Release blocked by gate `acceptance_oracle` (MCP_E_VERIFICATION_FAILED). Resolve the gate finding per its own fix hint — do NOT retry the release unchanged — then re-run `ai-kit-state-recover op=released kind=module id=M-018`. Named exit: Do NOT clear this by deleting the criterion or by relaxing the map. Pick the matching exit: (1) acceptance_map_missing — the QA seat authors qa/acceptance-map.json (one entry per criterion, each naming the test that proves it); (2) acceptance_map_malformed — rewrite qa/acceptance-map.json as a TOP-LEVEL ARRAY `[{ac_id, file, test_name}, ...]`; a wrapper object is read only when its single array holds the entry objects, and this one has none or several, so no entry set can be chosen. The wrapper shape belongs to the ATDD collection map under test/acceptance/<slug>/, a different file; (3) acceptance_case_unproven — fill that entry's `file` + `test_name` with the executable test, or drop the entry if the criterion was withdrawn (and say so in the QA report); (3b) acceptance_case_file_missing / acceptance_case_test_missing — the QA seat that authored the map writes that test now, in that file, under that exact name (it holds the acceptance-test write grant; red before development is fine), Owner: `software-project-manager`.

## Active Blockers

⛔ Release blocked — gate: acceptance_oracle, code: MCP_E_VERIFICATION_FAILED, since: 2026-12-11T01:53:24Z. Cannot release "M-018": 1 acceptance-oracle finding(s) — the release would record that acceptance was met while nothing proves it (1 acceptance_criterion_deferred). Named exit: Do NOT clear this by deleting the criterion or by relaxing the map. Pick the matching exit: (1) acceptance_map_missing — the QA seat authors qa/acceptance-map.json (one entry per criterion, each naming the test that proves it); (2) acceptance_map_malformed — rewrite qa/acceptance-map.json as a TOP-LEVEL ARRAY `[{ac_id, file, test_name}, ...]`; a wrapper object is read only when its single array holds the entry objects, and this one has none or several, so no entry set can be chosen. The wrapper shape belongs to the ATDD collection map under test/acceptance/<slug>/, a different file; (3) acceptance_case_unproven — fill that entry's `file` + `test_name` with the executable test, or drop the entry if the criterion was withdrawn (and say so in the QA report); (3b) acceptance_case_file_missing / acceptance_case_test_missing — the QA seat that authored the map writes that test now, in that file, under that exact name (it holds the acceptance-test write grant; red before development is fine), Owner: software-project-manager.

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
