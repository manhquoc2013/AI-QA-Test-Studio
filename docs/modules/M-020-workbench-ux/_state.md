---
feature-id: M-020
feature-name: Workbench UX & Configuration Center
pipeline-type: sdlc
status: done
depends-on:
  - M-007
  - M-015
  - M-016
  - M-017
  - M-018
  - M-019
blocked-by: []
created: 2026-12-10T05:48:21Z
last-updated: 2026-12-12T06:29:15Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  engineering-code-reviewer: 2026-12-12T06:03:28Z
  utility-security-auditor-review: 2026-12-12T06:17:28Z
  engineering-qa-engineer-wave-2: 2026-12-12T06:17:28Z
  utility-evidence-auditor: 2026-12-12T06:24:27Z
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
    completed-at: 2026-12-12T06:17:27Z
    validation-receipt:
      candidate:
        revision: 8466d55328bca03fdddf5fe310f097534c529d4c
        tree: cbe5226052a3d338cc31c2b0793e6fad90b3c800f3e43d4f1c9af4c64dce47a8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 72b8e069521f7b37aef705b0c9f0e84b49b55cca3d8825f9c0251eba8f015d73
        inputs: fdf5cdadd033fa2c5514421e339408c5d8b966ec0ce23d0e2e5695c4a5e08120
        lane: M-020
      stage: engineering-code-reviewer
      session: ses_56d13ce76245fd3d0a114ca21e42e41a6e6872d2e0e8a8642dd923ffa9fa69e8
      seat: code-reviewer
      artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-12T06:17:31Z
    validation-receipt:
      candidate:
        revision: 8466d55328bca03fdddf5fe310f097534c529d4c
        tree: cbe5226052a3d338cc31c2b0793e6fad90b3c800f3e43d4f1c9af4c64dce47a8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 72b8e069521f7b37aef705b0c9f0e84b49b55cca3d8825f9c0251eba8f015d73
        inputs: fdf5cdadd033fa2c5514421e339408c5d8b966ec0ce23d0e2e5695c4a5e08120
        lane: M-020
      stage: utility-security-auditor-review
      session: ses_27655f00122ba16da1c5a1a8f228dcda845fb40cf89cc25c67dc0e20e7a2d7a2
      seat: security-auditor
      artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-12T06:24:27Z
    validation-receipt:
      candidate:
        revision: 8466d55328bca03fdddf5fe310f097534c529d4c
        tree: cbe5226052a3d338cc31c2b0793e6fad90b3c800f3e43d4f1c9af4c64dce47a8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 72b8e069521f7b37aef705b0c9f0e84b49b55cca3d8825f9c0251eba8f015d73
        inputs: fdf5cdadd033fa2c5514421e339408c5d8b966ec0ce23d0e2e5695c4a5e08120
        lane: M-020
      stage: engineering-qa-engineer-wave-2
      session: ses_762ffef5de6b4edb614db16a682332cc01f1d79aafb1670ab0c1c8bd0e4749ec
      seat: qa-engineer
      artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-12T06:29:02Z
    validation-receipt:
      candidate:
        revision: 8466d55328bca03fdddf5fe310f097534c529d4c
        tree: cbe5226052a3d338cc31c2b0793e6fad90b3c800f3e43d4f1c9af4c64dce47a8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 72b8e069521f7b37aef705b0c9f0e84b49b55cca3d8825f9c0251eba8f015d73
        inputs: fdf5cdadd033fa2c5514421e339408c5d8b966ec0ce23d0e2e5695c4a5e08120
        lane: M-020
      stage: utility-evidence-auditor
      session: ses_8c017d25a8183eb79baa50d7579ac5b2323a814c472c8044a5a0d9fd5846033f
      seat: evidence-auditor
      artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 97287080
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 1639086
    engineering-qa-engineer-wave-1: 2840907
    engineering-solution-designer: 1945702
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 13487106
    utility-security-auditor-review: 1029985
    engineering-code-reviewer: 2605379
    engineering-qa-engineer-wave-2: 10106639
    utility-evidence-auditor: 2574295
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
    utility-security-auditor-review: 0.0333
    engineering-code-reviewer: 0.0542
    engineering-qa-engineer-wave-2: 0.1225
    utility-evidence-auditor: 0.0639
  cost-usd: 1.7262000000000002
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
    engineering-qa-engineer-wave-2: 3
    utility-evidence-auditor: 1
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
  engineering-code-reviewer: 1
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
  engineering-qa-engineer-wave-2: 5
  utility-evidence-auditor: 1
owner-hold-before: utility-evidence-auditor
owner-hold: approved
owner-hold-reason: "M-020 is Pass on every stage through code-reviewer, security-reviewer and QA wave 2 (committed 0db62e3cb), and halts only at utility-evidence-auditor on two environment/ownership gaps outside this lane's grant. (1) ENVIRONMENT: the white-box gate cannot spawn `tsc` for the declared M-020 typecheck (\"runner not found on PATH: tsc\"), so white_box records false even though both declared node suites pass 17/17 and 25/25; my typed repair to an absolute runner path (`node apps/desktop-ui/node_modules/typescript/bin/tsc --noEmit -p apps/desktop-ui/tsconfig.json`) was refused by the declaration validator (MCP_E_INVALID_INPUT). Fix: put the desktop-ui TypeScript bin on the ai-kit process PATH, or extend the validator to accept the absolute runner form. (2) PERMISSION: AC-20's rendered assert and AC-23's live focus walk need receipts written under docs/intel/_captures/ and reviewer/acceptance-receipts.json, which no seat in this roster can write and no seat here has a browser. AC-16 and AC-25 are deferred to release with owners (OD-1 M-015, OD-4 user + qa-engineer)."
owner-hold-at: 2026-12-11T13:32:34Z
owner-hold-by: tab-6bf116faba088ad9
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-12T06:03:28.741Z
  utility-security-auditor-review: 2026-12-12T06:03:28.741Z
  engineering-code-reviewer: 2026-12-12T06:03:28.741Z
  utility-evidence-auditor: 2026-12-12T06:03:28.741Z
owner-hold-approval-ref: "person's decision 2026-12-11: release M-020 with AC-16, AC-25, AC-20 and AC-23 recorded as deferrals with owners and due_stage \"release\" (pattern used by M-017 and M-019); the tsc row is removed from white_box_scopes.M-020 by the root session (commit 836e4f228) and the remaining gate fault is an environment fault with no code change owed"
owner-hold-approved-at: 2026-12-11T13:34:37Z
reopened-at: 2026-12-12T06:03:28Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-12T06:03:28Z
  closed-at: 2026-12-12T06:29:02Z
  re-recorded:
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: 8466d55328bca03fdddf5fe310f097534c529d4c
release-close-records:
  docs/intel/knowledge/lesson/m-020-rework.md:
    sha256: 2324f33096962468f6770755411d20d4bddea0a34167cb8e5e84f0a515defb7b
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 5b6e9fb038691eca4623bdefdf6ac24f803c7d39bc062ca34ab66ffde8c8b3c6
    shared: false
  docs/intel/knowledge/sdlc-run/m-020--578e51.md:
    sha256: 3fae1b67808f091aae1636994cfd55e0c956f655beab9663f212d23e6e92e7f0
    shared: false
  docs/modules/M-020-workbench-ux/release/10-release-note.md:
    sha256: 9057632ea12aa500146d712f8c0b8af7d3dd86ad38e11e52871de4e5a6c16bed
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: node --test apps/desktop-ui/tests/app_shell.test.ts apps/desktop-ui/tests/f070_f071_contract.test.ts
        ok: true
        exit_code: 0
      - command: node --test apps/desktop-ui/tests/design_tokens_contract.test.ts apps/desktop-ui/tests/configuration_center.test.ts apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-020: 0 accepted / 3 cancelled / 1 failed of 13 work item(s), plus 9 certified by this release record"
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
- engineering-code-reviewer: Pass (2026-12-12)
- utility-security-auditor-review: Pass (2026-12-12)
- engineering-qa-engineer-wave-2: Pass (2026-12-12)
- utility-evidence-auditor: Pass (2026-12-12)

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
| First-code latency | 114167182 ms (1903 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-11T12:48:58.894Z |
| First-code seat | qa-engineer |
| First-code path | apps/desktop-ui/tests/design_tokens_contract.test.ts |
