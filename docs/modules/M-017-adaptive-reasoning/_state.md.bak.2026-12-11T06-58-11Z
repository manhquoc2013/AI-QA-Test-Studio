---
feature-id: M-017
feature-name: Adaptive Reasoning
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-016
  - M-004
blocked-by: []
created: 2026-12-10T05:48:08Z
last-updated: 2026-12-11T05:51:52Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:08Z
  engineering-solution-designer: 2026-12-11T03:02:21Z
  engineering-qa-engineer-wave-1: 2026-12-11T03:02:21Z
  utility-security-auditor-design: 2026-12-11T03:08:11Z
  engineering-backend-developer-wave-1: 2026-12-11T03:11:38Z
  engineering-qa-engineer-wave-2: 2026-12-11T03:54:43Z
  utility-security-auditor-review: 2026-12-11T03:54:43Z
  engineering-code-reviewer: 2026-12-11T03:54:43Z
  utility-evidence-auditor: 2026-12-11T05:10:14Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-017-adaptive-reasoning
intel-path: docs/intel
stages-queue:
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:08Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:02:21Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:08:10Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:10:15Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T04:36:35Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/dev/05-dev-w1-adaptive-reasoning.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:54:42Z
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC_NOT_MET
        description: "F-062-AC-5 second clause is not observable on this revision: with a project-scoped reasoning.override of high, the Settings line renders the automatic copy because SettingsDialog.tsx line 40 queries scope global with an empty scope_id. Fix: resolve the row at the session's active scope — active_scope_ids already exists in app/agents/reasoning_settings.py line 148 and is used by reasoning_router.py line 65 and runtime.py lines 190-197 — or add a small read-only status route (needs solution-designer sign-off; BR-7 forbids widening /reasoning/preview). The proving case must exercise a project row end to end, not just describeReasoning. No production or test edits were made by me."
        request_ref: F-062-AC-5
        check: "probe step desktop_dialog_query_sees_project_override (cwd services/agent-orchestrator): after PUT /settings/reasoning.override with scope project, scope_id P1, value high returning 200, GET /settings with key reasoning.override, scope global and empty scope_id returns is_set false, source none — expected is_set true with source.scope project. The four-file pytest battery is green (51 passed), so only this extra check is red."
        task_id: ses_ffde1b943583def98c2568f938530fe3e6ec29679773a27d21f694c03def76a5
    completed-at: 2026-12-11T05:51:51Z
    rework-receipt:
      checkpoint: msg_2639f6a82001eEjlvUni6Qpe20
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 6
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T05:10:04Z
    validation-receipt:
      candidate:
        revision: 1fcf35bda0add8470c790e929be9ca171afe33d0
        tree: 1b057345336f3c0b8ab6c4375e2cce417f5bba24b3c3ecead32e5416621f57c8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-017
      stage: utility-security-auditor-review
      session: ses_b242e0d5e5b10ce9594ebb04739b05f5c45b5beae7cba3c2e94b7266fb2728d1
      seat: security-auditor
      artifact: docs/modules/M-017-adaptive-reasoning/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T05:10:13Z
    validation-receipt:
      candidate:
        revision: 1fcf35bda0add8470c790e929be9ca171afe33d0
        tree: 1b057345336f3c0b8ab6c4375e2cce417f5bba24b3c3ecead32e5416621f57c8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-017
      stage: engineering-code-reviewer
      session: ses_4064d50d95442a4bff1c8839a7321fa117668302f8adb356ded2c37247a35c6e
      seat: code-reviewer
      artifact: docs/modules/M-017-adaptive-reasoning/reviewer/08-review-report.md
kpi:
  tokens-total: 95417467
  cycle-time-start: 2026-12-10T05:48:08Z
  tokens-by-stage:
    engineering-business-analyst: 3674766
    engineering-solution-designer: 2900555
    utility-security-auditor-design: 642408
    engineering-qa-engineer-wave-1: 3908697
    engineering-backend-developer-wave-1: 13868649
    engineering-code-reviewer: 3982082
    utility-security-auditor-review: 2043252
    engineering-qa-engineer-wave-2: 3571647
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0733
    engineering-solution-designer: 0.0837
    utility-security-auditor-design: 0.0232
    engineering-qa-engineer-wave-1: 0.0654
    engineering-backend-developer-wave-1: 0.1627
    engineering-code-reviewer: 0.0916
    utility-security-auditor-review: 0.0598
    engineering-qa-engineer-wave-2: 0.0729
  cost-usd: 1.6674
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 1
  first-code-at: 2026-12-11T03:06:12.612Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_reasoning_signals.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 1
  utility-security-auditor-review: 1
locked-fields: []
version: 2
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-017-adaptive-reasoning/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: M. Deps M-016, M-004. Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  engineering-backend-developer-wave-1: 1
  engineering-qa-engineer-wave-2: 6
requeued-at:
  engineering-code-reviewer: 2026-12-11T04:36:51.875Z
  utility-security-auditor-review: 2026-12-11T04:36:51.875Z
deferred-defects:
  - stage: engineering-qa-engineer-wave-2
    code: AC_NOT_MET
    description: "F-062-AC-5 second clause is not observable on this revision: with a project-scoped reasoning.override of high, the Settings line renders the automatic copy because SettingsDialog.tsx line 40 queries scope global with an empty scope_id. Fix: resolve the row at the session's active scope — active_scope_ids already exists in app/agents/reasoning_settings.py line 148 and is used by reasoning_router.py line 65 and runtime.py lines 190-197 — or add a small read-only status route (needs solution-designer sign-off; BR-7 forbids widening /reasoning/preview). The proving case must exercise a project row end to end, not just describeReasoning. No production or test edits were made by me."
    request_ref: F-062-AC-5
    check: "probe step desktop_dialog_query_sees_project_override (cwd services/agent-orchestrator): after PUT /settings/reasoning.override with scope project, scope_id P1, value high returning 200, GET /settings with key reasoning.override, scope global and empty scope_id returns is_set false, source none — expected is_set true with source.scope project. The four-file pytest battery is green (51 passed), so only this extra check is red."
    task_id: ses_ffde1b943583def98c2568f938530fe3e6ec29679773a27d21f694c03def76a5
    deferred_by: ses_38016873b84a8b890fd0d82400ff2c48e1f72521f637c7595d1c1e69b5d25073
    at: 2026-12-11T04:57:49Z
---
# Pipeline State: Adaptive Reasoning

## Business Goal

Hệ thống tự tính độ phức tạp của task (7 tín hiệu tất định, không gọi model) rồi tự chọn reasoning_effort và trần token — không có lựa chọn người dùng; mọi quyết định ghi theo từng step với lý do, escalate tối đa một lần và không vượt trần chi phí.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-11)
- engineering-solution-designer: Pass (2026-12-11)
- utility-security-auditor-design: Pass (2026-12-11)
- engineering-qa-engineer-wave-1: Pass (2026-12-11)
- engineering-backend-developer-wave-1: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-11)
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- utility-evidence-auditor: running (started 2026-12-11 05:10Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-017-adaptive-reasoning/module-brief.md`.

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
