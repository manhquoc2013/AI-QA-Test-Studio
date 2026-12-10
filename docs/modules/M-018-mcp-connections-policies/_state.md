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
last-updated: 2026-12-10T13:24:54Z
current-stage: utility-evidence-auditor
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
  utility-evidence-auditor: 2026-12-10T12:59:15Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-018-mcp-connections-policies
intel-path: docs/intel
stages-queue:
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
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:48:00Z
    validation-receipt:
      candidate:
        revision: 437101fdc7df7af1cc9d4d692318b3f5a3b754b2
        tree: 218d5366740748bd3f050db5f24488e1e639280291b536542080aede16e875df
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 197ce88d5e36d08af2b2d48f7373f1cc3040d63070cea7856159682c5483caf3
        inputs: 87bd49c96616a4833a8ac236cb02365a8c5dc31d121ad24eb6263584019d25c0
        lane: M-018
      stage: engineering-code-reviewer
      session: ses_6afed6b2b9580cafea726dca0e2284c9a06e9b266a8d06a9a58f01d2fc725ab8
      seat: code-reviewer
      artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:48:04Z
    validation-receipt:
      candidate:
        revision: 437101fdc7df7af1cc9d4d692318b3f5a3b754b2
        tree: 218d5366740748bd3f050db5f24488e1e639280291b536542080aede16e875df
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 197ce88d5e36d08af2b2d48f7373f1cc3040d63070cea7856159682c5483caf3
        inputs: 87bd49c96616a4833a8ac236cb02365a8c5dc31d121ad24eb6263584019d25c0
        lane: M-018
      stage: utility-security-auditor-review
      session: ses_7e8187a8d6129bbe25a022f45f89c84f19b58391994b34c77c296c3a785c37c7
      seat: security-auditor
      artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:59:15Z
    validation-receipt:
      candidate:
        revision: 437101fdc7df7af1cc9d4d692318b3f5a3b754b2
        tree: 218d5366740748bd3f050db5f24488e1e639280291b536542080aede16e875df
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 197ce88d5e36d08af2b2d48f7373f1cc3040d63070cea7856159682c5483caf3
        inputs: 87bd49c96616a4833a8ac236cb02365a8c5dc31d121ad24eb6263584019d25c0
        lane: M-018
      stage: engineering-qa-engineer-wave-2
      session: ses_b35c5d58dd727aead478bcab800a54bde6eee49653a2296f2ce1db7446c367b4
      seat: qa-engineer
      artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-018-mcp-connections-policies/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: NEED_WRITE_GRANT
        description: "The four F-064-AC-7 receipts cannot be applied by this seat: `write_artifact` on `docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json` is refused by the dispatch deny rule `*evidence-audit/acceptance-receipts.json`. The verified JSON array is staged at `docs/intel/_work/evidence-auditor/m018-f064-ac7-acceptance-receipts.md`; append it verbatim."
        task_id: ses_961f7fd244c640b7b49f27f4bd5406684bc70559ef15346b06aa7e15475855bb
    completed-at: 2026-12-10T13:24:49Z
    rework-receipt:
      checkpoint: msg_26020c1bb001kGyPJbu1DjTayk
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 4
      upstream:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 85633601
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
    utility-evidence-auditor: 5140422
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
    utility-evidence-auditor: 0.1003
  cost-usd: 1.7771000000000001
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
    utility-evidence-auditor: 1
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
  engineering-code-reviewer: 2
  utility-security-auditor-review: 2
  engineering-qa-engineer-wave-2: 1
  utility-evidence-auditor: 4
deferred-defects: []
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
- engineering-code-reviewer: Pass (2026-12-10)
- utility-security-auditor-review: Pass (2026-12-10)
- engineering-qa-engineer-wave-2: Pass (2026-12-10)
- utility-evidence-auditor: Changes-requested (2026-12-10)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-018-mcp-connections-policies/module-brief.md`.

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
