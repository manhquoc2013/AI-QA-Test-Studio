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
last-updated: 2026-12-23T08:50:16Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  engineering-code-reviewer: 2026-12-14T01:22:48Z
  utility-security-auditor-review: 2026-12-14T01:31:17Z
  engineering-qa-engineer-wave-2: 2026-12-14T01:31:17Z
  utility-evidence-auditor: 2026-12-14T01:43:25Z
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
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-14T01:43:25Z
    validation-receipt:
      candidate:
        revision: dbb75a547ff5f20a48af78f0f90e1165d81464f0
        tree: edc5dc9c39e530c562bef64f4cdcf7d1742b0db6476b3690e815309bcf4d9183
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: d2558cf195313a2f0e61b078872a8e64d31c68350e36a1f5e69d74ca404b7abd
        inputs: da393ed434bc092ddb7621aafcc86ee424d8eee020b95b0c247cb0765f009814
        lane: M-020
      stage: engineering-qa-engineer-wave-2
      session: ses_3787ba4fdf6295952850e9744c8ade831d4979eadaab3d06ddaaae5c7f81702e
      seat: qa-engineer
      artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-14T01:47:27Z
    validation-receipt:
      candidate:
        revision: dbb75a547ff5f20a48af78f0f90e1165d81464f0
        tree: edc5dc9c39e530c562bef64f4cdcf7d1742b0db6476b3690e815309bcf4d9183
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: d2558cf195313a2f0e61b078872a8e64d31c68350e36a1f5e69d74ca404b7abd
        inputs: da393ed434bc092ddb7621aafcc86ee424d8eee020b95b0c247cb0765f009814
        lane: M-020
      stage: utility-security-auditor-review
      session: ses_32312b4ef57353449822adbc09f329a4506e4d63de1d7fff8069d7d045a297dc
      seat: security-auditor
      artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-14T01:47:30Z
    validation-receipt:
      candidate:
        revision: dbb75a547ff5f20a48af78f0f90e1165d81464f0
        tree: edc5dc9c39e530c562bef64f4cdcf7d1742b0db6476b3690e815309bcf4d9183
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: d2558cf195313a2f0e61b078872a8e64d31c68350e36a1f5e69d74ca404b7abd
        inputs: da393ed434bc092ddb7621aafcc86ee424d8eee020b95b0c247cb0765f009814
        lane: M-020
      stage: engineering-code-reviewer
      session: ses_796d58db844349e53f86910a6e53f223629f01d08a8fa1ab148cdec66cca6bb9
      seat: code-reviewer
      artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-14T01:54:09Z
    validation-receipt:
      candidate:
        revision: dbb75a547ff5f20a48af78f0f90e1165d81464f0
        tree: edc5dc9c39e530c562bef64f4cdcf7d1742b0db6476b3690e815309bcf4d9183
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: d2558cf195313a2f0e61b078872a8e64d31c68350e36a1f5e69d74ca404b7abd
        inputs: da393ed434bc092ddb7621aafcc86ee424d8eee020b95b0c247cb0765f009814
        lane: M-020
      stage: utility-evidence-auditor
      session: ses_2628a991cd44ad01623961b4e632bd80e5108605c92a32f9b902066f13e6f42c
      seat: evidence-auditor
      artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 131489773
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 3710572
    engineering-qa-engineer-wave-1: 4514888
    engineering-solution-designer: 1368560
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 13487106
    utility-security-auditor-review: 663988
    engineering-code-reviewer: 3657009
    engineering-qa-engineer-wave-2: 2581551
    utility-evidence-auditor: 1234457
    engineering-backend-developer-wave-1: 1931640
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0812
    engineering-qa-engineer-wave-1: 0.1227
    engineering-solution-designer: 0.0378
    utility-security-auditor-design: 0.0452
    engineering-frontend-developer-wave-1: 0.1608
    utility-security-auditor-review: 0.0265
    engineering-code-reviewer: 0.0791
    engineering-qa-engineer-wave-2: 0.0584
    utility-evidence-auditor: 0.0311
    engineering-backend-developer-wave-1: 0.0418
  cost-usd: 2.5989999999999998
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
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-frontend-developer-wave-1: 2
    utility-security-auditor-review: 3
    engineering-code-reviewer: 1
    engineering-qa-engineer-wave-2: 1
    utility-evidence-auditor: 2
    engineering-backend-developer-wave-1: 1
  first-code-at: 2026-12-11T12:48:58.894Z
  first-code-seat: qa-engineer
  first-code-path: apps/desktop-ui/tests/design_tokens_contract.test.ts
  first-code-latency-ms: 114167182
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
  utility-security-auditor-review: 2
  engineering-code-reviewer: 3
  utility-evidence-auditor: 1
locked-fields: []
version: 8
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
owner-hold-before: utility-evidence-auditor
owner-hold: approved
owner-hold-reason: "Owner-approval checkpoint for the 2026-12-14 reopen cycle of M-020 (reopened solely to replace this stale reason text; no product behaviour, source or specification change). This text supersedes the 2026-12-11 reason, whose two cited gaps are both closed and verified on disk: (1) ENVIRONMENT closed — `docs/intel/_gates.json:75` declares `node --test apps/desktop-ui/tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` (the M-020 white_box_scopes block now carries three `node --test` commands and no `tsc --noEmit` row), so the white-box half runs the declared suites instead of failing to spawn the toolchain; (2) PERMISSION closed — all five entries in `evidence-audit/acceptance-receipts.json` read `\"status\": \"closed\"`, and the unbacked capture id `net_32bc6a2d` was dropped from the AC-16 row of `qa/07-qa-report-release-uat.md`, so no receipt is owed from a seat without a browser. Cleared by `op=owner_resume` on the owner's 2026-12-14 approval."
owner-hold-at: 2026-12-14T01:02:33Z
owner-hold-by: tab-11df8be1b4c08512
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-14T01:22:48.354Z
  utility-security-auditor-review: 2026-12-14T01:43:28.237Z
  engineering-code-reviewer: 2026-12-14T01:43:28.237Z
  utility-evidence-auditor: 2026-12-14T01:22:48.354Z
reopened-at: 2026-12-14T01:22:48Z
reopened-reason: Validators engineering-qa-engineer-wave-2, engineering-code-reviewer and utility-security-auditor-review certified revision 8466d553; apps/desktop-ui drifted afterwards (13 files, 772+/7-), so their receipts cannot certify the current candidate d21ecafd. Re-running the three validators plus the evidence audit to re-certify the 2026-12-14 reopen candidate.
contract-closure: "ticket closure for M-020: 9 accepted / 8 cancelled / 1 failed of 22 work item(s), plus 4 certified by this release record"
owner-hold-approval-ref: owner-approval-2026-12-14
owner-hold-approved-at: 2026-12-14T01:02:35Z
review-rounds:
  engineering-code-reviewer: 2
  utility-security-auditor-review: 1
reopen-resolution:
  reopened-at: 2026-12-14T01:22:48Z
  closed-at: 2026-12-14T01:54:09Z
  re-recorded:
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: dbb75a547ff5f20a48af78f0f90e1165d81464f0
release-close-records:
  docs/intel/knowledge/lesson/m-020-rework.md:
    sha256: bf858379494c7a15235f5ad074e207a755101c8ca2dc97a44beeecc0d0750233
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 5b6e9fb038691eca4623bdefdf6ac24f803c7d39bc062ca34ab66ffde8c8b3c6
    shared: false
  docs/intel/knowledge/sdlc-run/m-020--578e51.md:
    sha256: 3bf8cf460bb8099d1b1ca081af53c28e6af80730bf01b03b0f7512061c325d6d
    shared: false
  docs/intel/knowledge/decision/uat-app-startup--66c6ad.md:
    sha256: 67f44bca1d9b1b89c1a32921a56d7d17fad74480b967751e0bd71b383ad83897
    shared: false
  docs/intel/knowledge/gotcha/http-tool-put-body-headers-rejected--82934f.md:
    sha256: 8266d267017b7f0a5e800f611d43c0586de857e066b9ed2484457cb7836c18f9
    shared: false
  docs/intel/knowledge/pattern/settings-write-via-ui-editor--fc52a4.md:
    sha256: 44ad11340a0ed57cab3a2885588a51ed99a27894c627255075e54ac216d26ef6
    shared: false
  docs/modules/M-020-workbench-ux/release/10-release-note.md:
    sha256: 91209ed02a60a28768a4279b4e33606f7cf0b2474ea2e19b953897bd65911b84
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
      - command: node --test apps/desktop-ui/tests/acceptance/workbench-ux/ac13_secret_negative.test.ts
        ok: true
        exit_code: 0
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
- engineering-qa-engineer-wave-2: Pass (2026-12-14)
- utility-security-auditor-review: Pass (2026-12-14)
- engineering-code-reviewer: Pass (2026-12-14)
- utility-evidence-auditor: Pass (2026-12-14)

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
