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
last-updated: 2026-12-11T14:52:45Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  utility-security-auditor-review: 2026-12-11T13:36:43Z
  engineering-qa-engineer-wave-2: 2026-12-11T13:39:21Z
  utility-evidence-auditor: 2026-12-11T14:52:37Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-020-workbench-ux
intel-path: docs/intel
stages-queue: []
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
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T14:52:37Z
    validation-receipt:
      candidate:
        revision: 1591140c48ac79f49bc62b15ab1362ec2fa3e657
        tree: 2755776812bf588549cb50e048ed8928f683e326a94e619b43725e3a7bee587e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 72b8e069521f7b37aef705b0c9f0e84b49b55cca3d8825f9c0251eba8f015d73
        inputs: fdf5cdadd033fa2c5514421e339408c5d8b966ec0ce23d0e2e5695c4a5e08120
        lane: M-020
      stage: engineering-qa-engineer-wave-2
      session: ses_c71af71d607b11b1c6d0e480df2d1fd749b4fa5757df7d2048de158d03ccea84
      seat: qa-engineer
      artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T14:52:42Z
    validation-receipt:
      candidate:
        revision: 1591140c48ac79f49bc62b15ab1362ec2fa3e657
        tree: 2755776812bf588549cb50e048ed8928f683e326a94e619b43725e3a7bee587e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 72b8e069521f7b37aef705b0c9f0e84b49b55cca3d8825f9c0251eba8f015d73
        inputs: fdf5cdadd033fa2c5514421e339408c5d8b966ec0ce23d0e2e5695c4a5e08120
        lane: M-020
      stage: utility-evidence-auditor
      session: ses_54fc4e5e940d224c27653111122b55032cd1124b92ee775302f3252a6869b9a9
      seat: evidence-auditor
      artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 72048275
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 1639086
    engineering-qa-engineer-wave-1: 2840907
    engineering-solution-designer: 1945702
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 13487106
    utility-security-auditor-review: 2265469
    engineering-code-reviewer: 2807145
    engineering-qa-engineer-wave-2: 635115
    utility-evidence-auditor: 4005922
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
    engineering-qa-engineer-wave-2: 0.0158
    utility-evidence-auditor: 0.0694
  cost-usd: 1.3094999999999999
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
    engineering-qa-engineer-wave-2: 1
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
reopen-resolution:
  reopened-at: 2026-12-11T13:36:43Z
  closed-at: 2026-12-11T14:52:42Z
  re-recorded:
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-blocked:
  gate: acceptance_oracle
  code: MCP_E_VERIFICATION_FAILED
  fingerprint: state-released:acceptance_oracle:verification-failed
  message: 'Cannot release "M-020": 5 acceptance-oracle finding(s) — the release would record that acceptance was met while nothing proves it (5 acceptance_criterion_deferred).'
  named-exit: "Do NOT clear this by deleting the criterion or by relaxing the map. Pick the matching exit: (1) acceptance_map_missing — the QA seat authors qa/acceptance-map.json (one entry per criterion, each naming the test that proves it); (2) acceptance_map_malformed — rewrite qa/acceptance-map.json as a TOP-LEVEL ARRAY `[{ac_id, file, test_name}, ...]`; a wrapper object is read only when its single array holds the entry objects, and this one has none or several, so no entry set can be chosen. The wrapper shape belongs to the ATDD collection map under test/acceptance/<slug>/, a different file; (3) acceptance_case_unproven — fill that entry's `file` + `test_name` with the executable test, or drop the entry if the criterion was withdrawn (and say so in the QA report); (3b) acceptance_case_file_missing / acceptance_case_test_missing — the QA seat that authored the map writes that test now, in that file, under that exact name (it holds the acceptance-test write grant; red before development is fine),"
  owner: software-project-manager
  at: 2026-12-12T02:46:24Z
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
- engineering-qa-engineer-wave-2: Pass (2026-12-11)
- utility-evidence-auditor: Pass (2026-12-11)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**closed** — Pipeline complete.

## Next Action

Release blocked by gate `acceptance_oracle` (MCP_E_VERIFICATION_FAILED). Resolve the gate finding per its own fix hint — do NOT retry the release unchanged — then re-run `ai-kit-state-recover op=released kind=module id=M-020`. Named exit: Do NOT clear this by deleting the criterion or by relaxing the map. Pick the matching exit: (1) acceptance_map_missing — the QA seat authors qa/acceptance-map.json (one entry per criterion, each naming the test that proves it); (2) acceptance_map_malformed — rewrite qa/acceptance-map.json as a TOP-LEVEL ARRAY `[{ac_id, file, test_name}, ...]`; a wrapper object is read only when its single array holds the entry objects, and this one has none or several, so no entry set can be chosen. The wrapper shape belongs to the ATDD collection map under test/acceptance/<slug>/, a different file; (3) acceptance_case_unproven — fill that entry's `file` + `test_name` with the executable test, or drop the entry if the criterion was withdrawn (and say so in the QA report); (3b) acceptance_case_file_missing / acceptance_case_test_missing — the QA seat that authored the map writes that test now, in that file, under that exact name (it holds the acceptance-test write grant; red before development is fine), Owner: `software-project-manager`.

## Active Blockers

⛔ Release blocked — gate: acceptance_oracle, code: MCP_E_VERIFICATION_FAILED, since: 2026-12-12T02:46:24Z. Cannot release "M-020": 5 acceptance-oracle finding(s) — the release would record that acceptance was met while nothing proves it (5 acceptance_criterion_deferred). Named exit: Do NOT clear this by deleting the criterion or by relaxing the map. Pick the matching exit: (1) acceptance_map_missing — the QA seat authors qa/acceptance-map.json (one entry per criterion, each naming the test that proves it); (2) acceptance_map_malformed — rewrite qa/acceptance-map.json as a TOP-LEVEL ARRAY `[{ac_id, file, test_name}, ...]`; a wrapper object is read only when its single array holds the entry objects, and this one has none or several, so no entry set can be chosen. The wrapper shape belongs to the ATDD collection map under test/acceptance/<slug>/, a different file; (3) acceptance_case_unproven — fill that entry's `file` + `test_name` with the executable test, or drop the entry if the criterion was withdrawn (and say so in the QA report); (3b) acceptance_case_file_missing / acceptance_case_test_missing — the QA seat that authored the map writes that test now, in that file, under that exact name (it holds the acceptance-test write grant; red before development is fine), Owner: software-project-manager.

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
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-11T12:48:58.894Z |
| First-code seat | qa-engineer |
| First-code path | apps/desktop-ui/tests/design_tokens_contract.test.ts |
