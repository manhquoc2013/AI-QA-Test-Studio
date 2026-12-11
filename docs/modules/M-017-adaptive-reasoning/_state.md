---
feature-id: M-017
feature-name: Adaptive Reasoning
pipeline-type: sdlc
status: done
depends-on:
  - M-016
  - M-004
blocked-by: []
created: 2026-12-10T05:48:08Z
last-updated: 2026-12-11T08:14:37Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:08Z
  engineering-solution-designer: 2026-12-11T03:02:21Z
  engineering-qa-engineer-wave-1: 2026-12-11T03:02:21Z
  utility-security-auditor-design: 2026-12-11T03:08:11Z
  engineering-backend-developer-wave-1: 2026-12-11T03:11:38Z
  engineering-qa-engineer-wave-2: 2026-12-11T08:07:48Z
  engineering-code-reviewer: 2026-12-11T08:13:01Z
  utility-evidence-auditor: 2026-12-11T08:13:23Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-017-adaptive-reasoning
intel-path: docs/intel
stages-queue: []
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
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:12:59Z
    validation-receipt:
      candidate:
        revision: e5c19ab83c98dde668bb2d5480f0e67533a3fe81
        tree: 836eb3133e01294bcf92449042384103abf0e22bff62032ae2ebbf17faee0ba3
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-017
      stage: utility-security-auditor-review
      session: ses_01d4236e1803093c86dff4d3d0190f179bc611889c583dd7504b893a9a40261e
      seat: security-auditor
      artifact: docs/modules/M-017-adaptive-reasoning/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:13:15Z
    validation-receipt:
      candidate:
        revision: e5c19ab83c98dde668bb2d5480f0e67533a3fe81
        tree: 836eb3133e01294bcf92449042384103abf0e22bff62032ae2ebbf17faee0ba3
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-017
      stage: engineering-qa-engineer-wave-2
      session: ses_d43ccb16c06fe288625a73e3531b805d6d92a7a660b0e2f171a9a8c8431f43b5
      seat: qa-engineer
      artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:13:22Z
    validation-receipt:
      candidate:
        revision: e5c19ab83c98dde668bb2d5480f0e67533a3fe81
        tree: 836eb3133e01294bcf92449042384103abf0e22bff62032ae2ebbf17faee0ba3
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-017
      stage: engineering-code-reviewer
      session: ses_00917f4a1af3e2c70f228901688839eb98fa2a5a0e752d9f0e5cc79107836d5a
      seat: code-reviewer
      artifact: docs/modules/M-017-adaptive-reasoning/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:14:29Z
    validation-receipt:
      candidate:
        revision: e5c19ab83c98dde668bb2d5480f0e67533a3fe81
        tree: 836eb3133e01294bcf92449042384103abf0e22bff62032ae2ebbf17faee0ba3
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-017
      stage: utility-evidence-auditor
      session: ses_6702df0cf20489f513c64d426e1bda235be092c24cf167f106f9085165950445
      seat: evidence-auditor
      artifact: docs/modules/M-017-adaptive-reasoning/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 122453378
  cycle-time-start: 2026-12-10T05:48:08Z
  tokens-by-stage:
    engineering-business-analyst: 3674766
    engineering-solution-designer: 2900555
    utility-security-auditor-design: 642408
    engineering-qa-engineer-wave-1: 3908697
    engineering-backend-developer-wave-1: 13868649
    engineering-code-reviewer: 2355980
    utility-security-auditor-review: 759883
    engineering-qa-engineer-wave-2: 5266324
    utility-evidence-auditor: 3058352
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
    engineering-code-reviewer: 0.0524
    utility-security-auditor-review: 0.027
    engineering-qa-engineer-wave-2: 0.0757
    utility-evidence-auditor: 0.0648
  cost-usd: 2.2082999999999995
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 2
    utility-security-auditor-review: 2
    engineering-qa-engineer-wave-2: 1
    utility-evidence-auditor: 1
  first-code-at: 2026-12-11T03:06:12.612Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_reasoning_signals.py
  first-code-latency-ms: 82383971
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 1
  utility-security-auditor-review: 2
  engineering-qa-engineer-wave-2: 2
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
  engineering-code-reviewer: 2026-12-11T08:07:48.796Z
  utility-security-auditor-review: 2026-12-11T08:07:48.796Z
  engineering-qa-engineer-wave-2: 2026-12-11T08:07:48.796Z
  utility-evidence-auditor: 2026-12-11T08:07:48.796Z
deferred-defects:
  - stage: engineering-qa-engineer-wave-2
    code: AC_NOT_MET
    description: "F-062-AC-5 second clause is not observable on this revision: with a project-scoped reasoning.override of high, the Settings line renders the automatic copy because SettingsDialog.tsx line 40 queries scope global with an empty scope_id. Fix: resolve the row at the session's active scope — active_scope_ids already exists in app/agents/reasoning_settings.py line 148 and is used by reasoning_router.py line 65 and runtime.py lines 190-197 — or add a small read-only status route (needs solution-designer sign-off; BR-7 forbids widening /reasoning/preview). The proving case must exercise a project row end to end, not just describeReasoning. No production or test edits were made by me."
    request_ref: F-062-AC-5
    check: "probe step desktop_dialog_query_sees_project_override (cwd services/agent-orchestrator): after PUT /settings/reasoning.override with scope project, scope_id P1, value high returning 200, GET /settings with key reasoning.override, scope global and empty scope_id returns is_set false, source none — expected is_set true with source.scope project. The four-file pytest battery is green (51 passed), so only this extra check is red."
    task_id: ses_ffde1b943583def98c2568f938530fe3e6ec29679773a27d21f694c03def76a5
    deferred_by: ses_38016873b84a8b890fd0d82400ff2c48e1f72521f637c7595d1c1e69b5d25073
    at: 2026-12-11T04:57:49Z
reopened-at: 2026-12-11T08:07:48Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-11T08:07:48Z
  closed-at: 2026-12-11T08:14:29Z
  re-recorded:
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: e5c19ab83c98dde668bb2d5480f0e67533a3fe81
release-close-records:
  docs/intel/knowledge/lesson/m-017-rework.md:
    sha256: 1a2fdea032b646351b0f1d4a20df85bd5b5a1e159505f02cc9bd83b5a426f7f5
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 570a72f9aabdc992e0ed4e142073930ca5022cec966a22b31a2d03a2471240dc
    shared: false
  docs/intel/knowledge/sdlc-run/m-017--1d57fa.md:
    sha256: 85ae3edbfe352af03a9cb0d5d85c4c961e5b315663d3cb9f5378370ca406d755
    shared: false
  docs/modules/M-017-adaptive-reasoning/release/10-release-note.md:
    sha256: 80d620565d504b486243f85f5be564cb72e0bed871bd9003a5e6e42d9e1622b6
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_reasoning_complexity.py services/agent-orchestrator/tests/test/test_reasoning_signals.py services/agent-orchestrator/tests/test/test_reasoning_policy.py services/agent-orchestrator/tests/test/test_reasoning_runtime.py
        ok: true
        exit_code: 0
      - command: node --test apps/desktop-ui/tests/reasoning_settings.test.ts apps/desktop-ui/tests/reasoning_status.test.ts
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-017: 0 accepted / 1 cancelled / 0 failed of 13 work item(s), plus 11 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_3bb19859-0a42-45d6-8b3a-252a76d5674b) — they settle when that run ends and are certified by this release record on the next closure"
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
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- utility-evidence-auditor: Pass (2026-12-11)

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
| First-code latency | 82383971 ms (1373 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-11T03:06:12.612Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_reasoning_signals.py |
