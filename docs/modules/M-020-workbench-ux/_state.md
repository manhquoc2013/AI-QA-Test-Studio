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
last-updated: 2026-12-11T13:14:31Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:21Z
  engineering-ui-ux-designer: 2026-12-11T12:41:06Z
  engineering-solution-designer: 2026-12-11T12:41:06Z
  engineering-qa-engineer-wave-1: 2026-12-11T12:41:06Z
  utility-security-auditor-design: 2026-12-11T12:52:38Z
  engineering-frontend-developer-wave-1: 2026-12-11T12:55:47Z
  engineering-qa-engineer-wave-2: 2026-12-11T13:05:59Z
  utility-security-auditor-review: 2026-12-11T13:05:59Z
  engineering-code-reviewer: 2026-12-11T13:05:59Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-020-workbench-ux
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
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
    completed-at: 2026-12-11T13:14:30Z
  utility-security-auditor-review:
    verdict: Changes-requested
    artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SEC-R1
        description: "TB-3 write door: `PUT /settings/{key}` for `models.providers` reaches `store.put` with only `validate_value`, so a provider record bypassing `HEADER_ALLOWLIST`, `kind`, `base_url` (userinfo/query/scheme), `secret_ref` namespace and numeric bounds is persisted and later honoured by the M-016 factory; the delivered UI now offers this as a prefilled editor. Route A (owner `backend-developer`): dispatch per-key validators inside `services/agent-orchestrator/app/settings/store.py:176`, or refuse a domain-registered key on the generic door. Route B (owner `frontend-developer`, M-020-scoped): render keys whose owner declares a validator read-only, linking to the M-016 route. Closure oracle in the report (`Must-fix items`, SEC-R1)."
        request_ref: The deeper half — SettingsStore.put skipping providers.validate_provider (services/agent-orchestrator/app/settings/store.py:173-177) — is a service-side residual; state whether it is closed, compensated, or still open and name the owner.
        check: python -m pytest services/agent-orchestrator/tests/test/test_model_providers.py -q -k settings_put
        task_id: ses_8adedd8ed524400f99fe773ffa59969a2d4383c4dc9b6bae5f1a80708a03c86e
    completed-at: 2026-12-11T13:09:32Z
    rework-receipt:
      checkpoint: msg_265391dbe001GZBgO4i3kIYVdU
      targets:
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 4f4b9e0328577fbd77e2285799e9f39f7f699686
        tree: 6ae4cb258d7b79c006e1d9e5d92e756863d7ca539203706af7c6d430fb72e01a
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-020
      stage: utility-security-auditor-review
      session: ses_8adedd8ed524400f99fe773ffa59969a2d4383c4dc9b6bae5f1a80708a03c86e
      seat: security-auditor
      artifact: docs/modules/M-020-workbench-ux/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: WO_FILE_NOT_DELIVERED
        description: "`ProjectSwitcher.tsx:108-119` and `CommandPalette.tsx:112` are named by WO-F073-1 and by the design's StateView adoption map (rows 3-4) but absent from the candidate diff: hand-written `ui-note` loading/error/empty blocks remain, the switcher's error offers no retry (BR-13), and the palette still puts a status paragraph inside `role=\"listbox\"`. Next action: adopt `StateView` in both and lift the palette's empty status out of the listbox."
        request_ref: AC-19
        check: git show --stat 4f4b9e032 -- apps/desktop-ui/src/shell/ProjectSwitcher.tsx apps/desktop-ui/src/shell/CommandPalette.tsx (empty; no test is red — workbench_states.test.ts AC-19 covers only App.tsx and SettingsDialog.tsx)
        task_id: ses_44e5fd273417e382b980804cc8c32427ce7064a9e15705e867b5f85badc3f539
      - code: RESPONSIVE_FALLBACK_REGRESSION
        description: "`App.tsx:324-331` renders the empty pane as `className=\"app-fallback\"` with inline `gridColumn:\"2 / -1\"`. No rule defines `.app-fallback`, and the inline value outranks the `≤760px` rule `tokens.css:470-472`; with the explorer hidden and a single-track shell the section is pushed into an implicit column 2, producing a blank first column and horizontal overflow at 390×760 (AC-23). Next action: keep `className=\"app-empty\"` as the design's adoption map states, drop the inline style, and remove or reuse the now-dead `.app-empty*` rules."
        request_ref: AC-23
        check: git diff 4f4b9e032^ 4f4b9e032 -- apps/desktop-ui/src/App.tsx apps/desktop-ui/src/styles/tokens.css (no `.app-fallback` rule; `.app-empty` override at tokens.css:470 unreachable — no automated check is red, the oracle does not exercise cascade)
        task_id: ses_44e5fd273417e382b980804cc8c32427ce7064a9e15705e867b5f85badc3f539
    completed-at: 2026-12-11T13:09:34Z
    rework-receipt:
      checkpoint: msg_265391dbe001GZBgO4i3kIYVdU
      targets:
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 4f4b9e0328577fbd77e2285799e9f39f7f699686
        tree: 6ae4cb258d7b79c006e1d9e5d92e756863d7ca539203706af7c6d430fb72e01a
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-020
      stage: engineering-code-reviewer
      session: ses_44e5fd273417e382b980804cc8c32427ce7064a9e15705e867b5f85badc3f539
      seat: code-reviewer
      artifact: docs/modules/M-020-workbench-ux/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC_NOT_MET
        description: 'AC-16 (Must, flagged red in wave 1 and still red): the theme preference is not written through the settings store. `SettingsDialog.tsx:84` `readTheme(window.localStorage)` and `:137` `writeTheme(window.localStorage, choice)`, plus `src/main.tsx:10`, keep the browser key `aiqa.theme` as the only store; `themeStore.ts:28-41` reads a schema default but no call site ever PUTs `ui.theme`. The `configuration_center` AC-16 test is green only because the literal was moved out of `theme.ts` into its callers. Next action: route `changeTheme` through `putSetting({key: "ui.theme", value, scope, ifRevision})` behind the existing `readTheme`/`writeTheme` seam, and resolve the `ui.theme` registration dependency (OD-1) with business-analyst before the criterion can be observed end-to-end.'
        request_ref: "AC-16 (Must): Given lựa chọn giao diện, when người dùng đổi theme, then giá trị được ghi qua settings store (key `ui.theme`, một trong `system|light|dark`) thay cho `localStorage`, và `src/shell/theme.ts` đọc/ghi qua store với API `readTheme`/`writeTheme` giữ nguyên"
        check: grep -n "window.localStorage" apps/desktop-ui/src/components/settings/SettingsDialog.tsx → matches at lines 84 and 137 on revision 4f4b9e0
        task_id: ses_49c8374847501fdb6db0f3e45eccbce42897ff97d7395c97145e2f4de3289499
    completed-at: 2026-12-11T13:09:37Z
    rework-receipt:
      checkpoint: msg_265391dbe001GZBgO4i3kIYVdU
      targets:
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 4f4b9e0328577fbd77e2285799e9f39f7f699686
        tree: 6ae4cb258d7b79c006e1d9e5d92e756863d7ca539203706af7c6d430fb72e01a
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-020
      stage: engineering-qa-engineer-wave-2
      session: ses_49c8374847501fdb6db0f3e45eccbce42897ff97d7395c97145e2f4de3289499
      seat: qa-engineer
      artifact: docs/modules/M-020-workbench-ux/qa/07-qa-report-w2.md
kpi:
  tokens-total: 23305231
  cycle-time-start: 2026-12-10T05:48:21Z
  tokens-by-stage:
    engineering-business-analyst: 1639086
    engineering-qa-engineer-wave-1: 2840907
    engineering-solution-designer: 1945702
    utility-security-auditor-design: 1385582
    engineering-frontend-developer-wave-1: 10292422
    utility-security-auditor-review: 1364217
    engineering-code-reviewer: 1317882
    engineering-qa-engineer-wave-2: 1261740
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
    engineering-frontend-developer-wave-1: 0.1373
    utility-security-auditor-review: 0.0366
    engineering-code-reviewer: 0.0384
    engineering-qa-engineer-wave-2: 0.0363
  cost-usd: 0.4824
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-frontend-developer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-frontend-developer-wave-1: 2
    utility-security-auditor-review: 3
    engineering-code-reviewer: 3
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-11T12:48:58.894Z
  first-code-seat: qa-engineer
  first-code-path: apps/desktop-ui/tests/design_tokens_contract.test.ts
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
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
owner-hold-before: engineering-ui-ux-designer
owner-hold: approved
owner-hold-reason: "M-020 halts at its first fitted stage engineering-ui-ux-designer: no seat in this crew owns the designer/ folder (three dispatch refusals recorded in docs/modules/M-020-workbench-ux/issues/README.md ISS-003). Owner decision required — either provision a ui-ux-designer seat owning designer/, or clear agent_flags.designer.screen_count and re-derive the lane so the five-screen UI/UX design folds into solution-designer's design/00-design-plan.md. Lane otherwise repaired and ready: BA recorded Pass (ba/00-lean-spec.md, AC-1..25 across F-070..F-073), queue is the full L shape with engineering-frontend-developer-wave-1. Also blocking release later: white_box_scopes.M-020 missing from docs/intel/_gates.json (ISS-001) and foreign-lane tracked dirt in released modules' _evidence.json (ISS-002)."
owner-hold-at: 2026-12-11T12:42:54Z
owner-hold-by: tab-6bf116faba088ad9
owner-hold-approval-ref: "owner decision 2026-12-11: fold the five-screen UI/UX design into solution-designer (design/00-design-plan.md) instead of staffing a designer stage; clear designer.screen_count, refit, raise_risk L, resume to release"
owner-hold-approved-at: 2026-12-11T12:46:07Z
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
- utility-security-auditor-review: Changes-requested (2026-12-11)
- engineering-code-reviewer: Changes-requested (2026-12-11)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-11)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-020-workbench-ux/module-brief.md`.

## Next Action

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
