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
last-updated: 2026-12-14T01:28:01Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  engineering-code-reviewer: 2026-12-14T01:22:48Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-020-workbench-ux
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - utility-security-auditor-review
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
    verdict: Changes-requested
    artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: CONTRACT_SKILLS_SECTION_UNMOUNTED
        description: '`SettingsDialog.tsx:563` mounts `<SkillsPanel/>` in place of `ConfigurationCenter section="skills"`, so the shipped `skills.limits`/`skills.pins`/`skills.selection` keys render in no popup section (the fallback admits only unclaimed prefixes). Next action: mount `<SkillsPanel />` plus `<ConfigurationCenter section="skills" />`, as the tools tab does at :558-559 — or, if retiring those boxes is the product decision, the AC amendment goes to the plan seat.'
        request_ref: AC-11
        check: rg -n 'ConfigurationCenter section="skills"' apps/desktop-ui/src (no matches); keys shipped at services/agent-orchestrator/app/api/server.py:114
        task_id: ses_7065a75ff39221a41b82e01c9a42a0ce4b901f0f949df2a46fdf3b51766dea71
    completed-at: 2026-12-14T01:28:00Z
    rework-receipt:
      checkpoint: msg_27229edce001enqZkaABEdgAYD
      targets:
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 2
      upstream:
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 101035462
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 1639086
    engineering-qa-engineer-wave-1: 2840907
    engineering-solution-designer: 1945702
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 13487106
    utility-security-auditor-review: 1029985
    engineering-code-reviewer: 1132980
    engineering-qa-engineer-wave-2: 10106639
    utility-evidence-auditor: 1482422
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
    engineering-code-reviewer: 0.0358
    engineering-qa-engineer-wave-2: 0.1225
    utility-evidence-auditor: 0.0448
  cost-usd: 1.8426000000000002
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
    engineering-code-reviewer: 2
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
  engineering-code-reviewer: 2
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
  utility-security-auditor-review: 2026-12-14T01:22:48.354Z
  engineering-code-reviewer: 2026-12-14T01:22:48.354Z
  utility-evidence-auditor: 2026-12-14T01:22:48.354Z
reopened-at: 2026-12-14T01:22:48Z
reopened-reason: Validators engineering-qa-engineer-wave-2, engineering-code-reviewer and utility-security-auditor-review certified revision 8466d553; apps/desktop-ui drifted afterwards (13 files, 772+/7-), so their receipts cannot certify the current candidate d21ecafd. Re-running the three validators plus the evidence audit to re-certify the 2026-12-14 reopen candidate.
contract-closure: "ticket closure for M-020: 0 accepted / 3 cancelled / 1 failed of 13 work item(s), plus 9 certified by this release record"
owner-hold-approval-ref: owner-approval-2026-12-14
owner-hold-approved-at: 2026-12-14T01:02:35Z
review-rounds:
  engineering-code-reviewer: 2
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
- engineering-code-reviewer: Changes-requested (2026-12-14)
- utility-security-auditor-review: queued
- engineering-qa-engineer-wave-2: queued
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-020-workbench-ux/module-brief.md`.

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

| Metric | Value |
|---|---|
| First-code latency | 114167182 ms (1903 min) |
| Class target | 45 min (C3) |
| Verdict | EXCEEDS target |
| First-code at | 2026-12-11T12:48:58.894Z |
| First-code seat | qa-engineer |
| First-code path | apps/desktop-ui/tests/design_tokens_contract.test.ts |
