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
last-updated: 2026-12-11T13:29:23Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  engineering-qa-engineer-wave-2: 2026-12-11T13:21:44Z
  utility-security-auditor-review: 2026-12-11T13:05:59Z
  engineering-code-reviewer: 2026-12-11T13:05:59Z
  utility-evidence-auditor: 2026-12-11T13:26:39Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-020-workbench-ux
intel-path: docs/intel
stages-queue:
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
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:16:00Z
    handoff-checkpoint: msg_2653f0534001EHLx9zP1n8dq2o
    validation-receipt:
      candidate:
        revision: 68d3b252fa9c2a5bffcff4848bf247b870b8475a
        tree: 783b72481ae0648d561fec587c2d3ada18d06d5ed621c090250c5d09665a1353
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-020
      stage: utility-security-auditor-review
      session: ses_8adedd8ed524400f99fe773ffa59969a2d4383c4dc9b6bae5f1a80708a03c86e
      seat: security-auditor
      artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:17:04Z
    validation-receipt:
      candidate:
        revision: 68d3b252fa9c2a5bffcff4848bf247b870b8475a
        tree: 783b72481ae0648d561fec587c2d3ada18d06d5ed621c090250c5d09665a1353
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-020
      stage: engineering-code-reviewer
      session: ses_44e5fd273417e382b980804cc8c32427ce7064a9e15705e867b5f85badc3f539
      seat: code-reviewer
      artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T13:26:39Z
    validation-receipt:
      candidate:
        revision: ea87349156665dcfaeeaab0196fef9b7ed804ecb
        tree: 783b72481ae0648d561fec587c2d3ada18d06d5ed621c090250c5d09665a1353
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: ec5b3699b88b919f36617ad50f68cc04095be17efaffa1d89579d7e55c0dcb15
        inputs: 8d7960d69f150919573dd9e2f881e86db2b3f57e9962d789f3f7002b60f348e7
        lane: M-020
      stage: engineering-qa-engineer-wave-2
      session: ses_3b2786a419185f53e6c322ddb779cd4e4f5c975d8b6e1146b059406a64769b06
      seat: qa-engineer
      artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: UNRECORDED_EVIDENCE
        description: 'AC-13 (and AC-11..AC-25) are graded Pass on the four-file battery, typecheck and check-tokens, none of which the gate manifest declares, so no receipt for them can be reproduced or recorded. Next action: qa-engineer adds `node --test apps/desktop-ui/tests/design_tokens_contract.test.ts apps/desktop-ui/tests/configuration_center.test.ts apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts`, `npm run typecheck --prefix apps/desktop-ui` and `npm run check:tokens --prefix apps/desktop-ui` to `white_box_scopes["M-020"]` in docs/intel/_gates.json, then re-runs `ai-kit-gate --scope white_box --module M-020` and flips the stale `acceptance-map.json` rows.'
        request_ref: AC-13
        check: node --test apps/desktop-ui/tests/design_tokens_contract.test.ts apps/desktop-ui/tests/configuration_center.test.ts apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts
        task_id: ses_54fc4e5e940d224c27653111122b55032cd1124b92ee775302f3252a6869b9a9
      - code: AC_UNMET
        description: "AC-25 requires a before value and an after value for each UX measure; only the after column exists (qa report §2/§3 mark before = U-4/OD-4). Next action: qa-engineer produces the before baseline (or records AC-25 open and removes it from the pass tally) and carries AC-16 to release as an M-015 dependency."
        request_ref: AC-25
        check: AC-25 — no covering test and no artifact with before values (docs/modules/M-020-workbench-ux/qa/ holds only the two reports and acceptance-map.json)
        task_id: ses_54fc4e5e940d224c27653111122b55032cd1124b92ee775302f3252a6869b9a9
      - code: NEED_ENVIRONMENT
        description: "AC-20 and AC-23 cannot be closed in this lane: AC-20's observation is a render assert and AC-23's is a live `focus_walk` on the packaged webview. This seat holds git-read only (no node/DOM/browser runner). Next action: qa-engineer runs the walk (390×760 + 1440×900, light+dark) and the render assert, files receipts in reviewer/acceptance-receipts.json; the DOM-runner decision is the user/tech-lead's (U-3)."
        task_id: ses_54fc4e5e940d224c27653111122b55032cd1124b92ee775302f3252a6869b9a9
    completed-at: 2026-12-11T13:29:20Z
    rework-receipt:
      checkpoint: msg_2654b3f0b0017TWpig2GORJyZD
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 1
      upstream:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: ea87349156665dcfaeeaab0196fef9b7ed804ecb
        tree: 783b72481ae0648d561fec587c2d3ada18d06d5ed621c090250c5d09665a1353
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: ec5b3699b88b919f36617ad50f68cc04095be17efaffa1d89579d7e55c0dcb15
        inputs: 8d7960d69f150919573dd9e2f881e86db2b3f57e9962d789f3f7002b60f348e7
        lane: M-020
      stage: utility-evidence-auditor
      session: ses_54fc4e5e940d224c27653111122b55032cd1124b92ee775302f3252a6869b9a9
      seat: evidence-auditor
      artifact: docs/modules/M-020-workbench-ux/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 57984843
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 1639086
    engineering-qa-engineer-wave-1: 2840907
    engineering-solution-designer: 1945702
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 13487106
    utility-security-auditor-review: 2028557
    engineering-code-reviewer: 2349086
    engineering-qa-engineer-wave-2: 2166487
    utility-evidence-auditor: 1161270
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
    utility-security-auditor-review: 0.05
    engineering-code-reviewer: 0.0579
    engineering-qa-engineer-wave-2: 0.0463
    utility-evidence-auditor: 0.0367
  cost-usd: 0.9949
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
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 4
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
  engineering-qa-engineer-wave-2: 1
  utility-evidence-auditor: 1
owner-hold-before: engineering-ui-ux-designer
owner-hold: approved
owner-hold-reason: "M-020 halts at its first fitted stage engineering-ui-ux-designer: no seat in this crew owns the designer/ folder (three dispatch refusals recorded in docs/modules/M-020-workbench-ux/issues/README.md ISS-003). Owner decision required — either provision a ui-ux-designer seat owning designer/, or clear agent_flags.designer.screen_count and re-derive the lane so the five-screen UI/UX design folds into solution-designer's design/00-design-plan.md. Lane otherwise repaired and ready: BA recorded Pass (ba/00-lean-spec.md, AC-1..25 across F-070..F-073), queue is the full L shape with engineering-frontend-developer-wave-1. Also blocking release later: white_box_scopes.M-020 missing from docs/intel/_gates.json (ISS-001) and foreign-lane tracked dirt in released modules' _evidence.json (ISS-002)."
owner-hold-at: 2026-12-11T12:42:54Z
owner-hold-by: tab-6bf116faba088ad9
owner-hold-approval-ref: "owner decision 2026-12-11: fold the five-screen UI/UX design into solution-designer (design/00-design-plan.md) instead of staffing a designer stage; clear designer.screen_count, refit, raise_risk L, resume to release"
owner-hold-approved-at: 2026-12-11T12:46:07Z
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-11T13:21:44.027Z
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
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Pass (2026-12-11)
- utility-evidence-auditor: Changes-requested (2026-12-11)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-020-workbench-ux/module-brief.md`.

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
