---
feature-id: M-020
feature-name: Workbench UX & Configuration Center
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-007
  - M-015
  - M-016
  - M-017
  - M-018
  - M-019
blocked-by: []
created: 2026-12-10T05:48:21Z
last-updated: 2026-12-11T13:40:07Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  utility-security-auditor-review: 2026-12-11T13:36:43Z
  engineering-qa-engineer-wave-2: 2026-12-11T13:39:21Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-020-workbench-ux
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:21Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T12:52:01Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T12:52:37Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T12:55:46Z
  engineering-frontend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/dev/05-fe-dev-w1-workbench-ux.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:14:42Z
    handoff-checkpoint: msg_2653d6f4900176A1P7LI429hol
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:39:20Z
    validation-receipt:
      candidate:
        revision: bf1a4170b0f55e685993ef69c59ddce0e1a4c193
        tree: 2755776812bf588549cb50e048ed8928f683e326a94e619b43725e3a7bee587e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f50226aebf3d53ce6ef5c6c7c31aacb978ed81e472c7bb687de08b1292ea50bb
        inputs: 487662e161824e46b906f37c9f0eab3db8d88f34cd70cf8476c8c94740236f64
        lane: M-020
      stage: engineering-code-reviewer
      session: ses_44e5fd273417e382b980804cc8c32427ce7064a9e15705e867b5f85badc3f539
      seat: code-reviewer
      artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:39:26Z
    validation-receipt:
      candidate:
        revision: bf1a4170b0f55e685993ef69c59ddce0e1a4c193
        tree: 2755776812bf588549cb50e048ed8928f683e326a94e619b43725e3a7bee587e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f50226aebf3d53ce6ef5c6c7c31aacb978ed81e472c7bb687de08b1292ea50bb
        inputs: 487662e161824e46b906f37c9f0eab3db8d88f34cd70cf8476c8c94740236f64
        lane: M-020
      stage: utility-security-auditor-review
      session: ses_8adedd8ed524400f99fe773ffa59969a2d4383c4dc9b6bae5f1a80708a03c86e
      seat: security-auditor
      artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:40:05Z
    rework-receipt:
      checkpoint: msg_2655516ec001QFNNXaTKWzNj7g
      targets:
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 3
      upstream:
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: bf1a4170b0f55e685993ef69c59ddce0e1a4c193
        tree: 2755776812bf588549cb50e048ed8928f683e326a94e619b43725e3a7bee587e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f50226aebf3d53ce6ef5c6c7c31aacb978ed81e472c7bb687de08b1292ea50bb
        inputs: 487662e161824e46b906f37c9f0eab3db8d88f34cd70cf8476c8c94740236f64
        lane: M-020
      stage: engineering-qa-engineer-wave-2
      session: ses_17ccb55ec76223e0516ddff1c6bc6c1772ca2ded2a46a8685ab42dfabdb4f07f
      seat: qa-engineer
      artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
kpi:
  tokens-total: 67407238
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 1639086
    engineering-qa-engineer-wave-1: 2840907
    engineering-solution-designer: 1945702
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 13487106
    utility-security-auditor-review: 2265469
    engineering-code-reviewer: 2807145
    engineering-qa-engineer-wave-2: 1407154
    utility-evidence-auditor: 1862462
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0403
    engineering-qa-engineer-wave-1: 0.0648
    engineering-solution-designer: 0.0473
    utility-security-auditor-design: 0.0452
    engineering-frontend-developer-wave-1: 0.1608
    utility-security-auditor-review: 0.0598
    engineering-code-reviewer: 0.0661
    engineering-qa-engineer-wave-2: 0.0288
    utility-evidence-auditor: 0.0496
  cost-usd: 1.2243
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-frontend-developer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-frontend-developer-wave-1: 2
    utility-security-auditor-review: 3
    engineering-code-reviewer: 3
    engineering-qa-engineer-wave-2: 2
    utility-evidence-auditor: 2
  first-code-at: 2026-12-11T12:48:58.894Z
  first-code-seat: qa-engineer
  first-code-path: apps/desktop-ui/tests/design_tokens_contract.test.ts
  first-code-latency-ms: 114167182
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
  utility-security-auditor-review: 1
locked-fields: []
version: 6
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags:
  designer: {}
triage-id: TRI-1796992569240-47ee
feature-req: |
  file:docs/modules/M-020-workbench-ux/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: L with designer.screen_count=5 (UI/UX designer stage precedes solution design). Deps M-007, M-015..M-019. Code work is gated on the §8/F-023 shell contract + app_shell.test.ts rewrite. Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  engineering-business-analyst: 1
  utility-security-auditor-review: 1
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 3
  utility-evidence-auditor: 1
owner-hold-before: utility-evidence-auditor
owner-hold: approved
owner-hold-reason: "M-020 is Pass on every stage through code-reviewer, security-reviewer and QA wave 2 (committed 0db62e3cb), and halts only at utility-evidence-auditor on two environment/ownership gaps outside this lane's grant. (1) ENVIRONMENT: the white-box gate cannot spawn `tsc` for the declared M-020 typecheck (\"runner not found on PATH: tsc\"), so white_box records false even though both declared node suites pass 17/17 and 25/25; my typed repair to an absolute runner path (`node apps/desktop-ui/node_modules/typescript/bin/tsc --noEmit -p apps/desktop-ui/tsconfig.json`) was refused by the declaration validator (MCP_E_INVALID_INPUT). Fix: put the desktop-ui TypeScript bin on the ai-kit process PATH, or extend the validator to accept the absolute runner form. (2) PERMISSION: AC-20's rendered assert and AC-23's live focus walk need receipts written under docs/intel/_captures/ and reviewer/acceptance-receipts.json, which no seat in this roster can write and no seat here has a browser. AC-16 and AC-25 are deferred to release with owners (OD-1 M-015, OD-4 user + qa-engineer)."
owner-hold-at: 2026-12-11T13:32:34Z
owner-hold-by: tab-6bf116faba088ad9
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-11T13:36:43.090Z
  utility-security-auditor-review: 2026-12-11T13:36:43.090Z
  engineering-code-reviewer: 2026-12-11T13:36:43.090Z
  utility-evidence-auditor: 2026-12-11T13:36:43.090Z
owner-hold-approval-ref: "person's decision 2026-12-11: release M-020 with AC-16, AC-25, AC-20 and AC-23 recorded as deferrals with owners and due_stage \"release\" (pattern used by M-017 and M-019); the tsc row is removed from white_box_scopes.M-020 by the root session (commit 836e4f228) and the remaining gate fault is an environment fault with no code change owed"
owner-hold-approved-at: 2026-12-11T13:34:37Z
reopened-at: 2026-12-11T13:36:43Z
reopened-reason: stage_rollback via update_state
---
# Pipeline State: Workbench UX & Configuration Center

## Business Goal

Workbench dùng được thực sự: bộ design token + primitive, shell rail 56px + topbar 48px + 3 pane, Configuration Center 5 mục sinh từ /settings/schema (kèm hidden key + secret ref, không render plaintext), popup settings, và trạng thái loading/empty/error + a11y + số đo UX đo được trước–sau.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-11)
- engineering-qa-engineer-wave-1: Pass (2026-12-11)
- engineering-solution-designer: Pass (2026-12-11)
- utility-security-auditor-design: Pass (2026-12-11)
- engineering-frontend-developer-wave-1: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-11)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-020-workbench-ux/module-brief.md`.

## Next Action

⏱ FIRST-CODE OVER TARGET — intake → first source-file write took 1903 min against a C3 target of 45 min (first source write by `qa-engineer`). The SLA ADVISES; it never stops a lane. What is true: first code is late for this class. What to do now: if the lane shape was wrong for this work, the orchestrator (`software-project-manager`) can re-derive it — `ai-kit-state-recover op=refit_lane kind=module id=M-020` — the lane lever, not a faster stage. What NOT to do: do NOT halt the lane, do NOT discard completed work, and do NOT re-dispatch a stage that has already passed. Keep working.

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
| First-code latency | 114167182 ms (1903 min) |
| Class target | 45 min (C3) |
| Verdict | EXCEEDS target |
| First-code at | 2026-12-11T12:48:58.894Z |
| First-code seat | qa-engineer |
| First-code path | apps/desktop-ui/tests/design_tokens_contract.test.ts |
