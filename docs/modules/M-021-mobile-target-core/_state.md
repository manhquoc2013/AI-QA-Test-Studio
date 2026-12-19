---
feature-id: M-021
feature-name: Mobile & Target Core
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-006
  - M-005
  - M-010
  - M-013
  - M-015
blocked-by: []
created: 2026-12-19T02:48:07Z
last-updated: 2026-12-19T05:41:33Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-19T02:48:07Z
  engineering-solution-designer: 2026-12-19T04:21:52Z
  engineering-qa-engineer-wave-1: 2026-12-19T05:16:21Z
  engineering-backend-developer-wave-1: 2026-12-19T05:27:56Z
  engineering-qa-engineer-wave-2: 2026-12-19T05:31:13Z
  utility-security-auditor-review: 2026-12-19T05:31:13Z
  engineering-code-reviewer: 2026-12-19T05:31:13Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-021-mobile-target-core
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:48:07Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:58:39Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:43:05Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T05:27:55Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T05:20:49Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/dev/05-dev-w1-mobile-target-core.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T05:41:33Z
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-021-mobile-target-core/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: LEGACY_TEST_V7_REGRESSION
        description: "`services/agent-orchestrator/tests/test/test_settings_registry.py:465-468` (`test_schema_v6_is_one_additive_step_with_the_documented_table_shape`) is red on `ca1f6998a`: it computes its pre-step target as `head - 1`; with `SCHEMA_VERSION = 7` at `services/agent-orchestrator/app/storage/migrations.py:36`, `head - 1 == 6` and `app_settings` already exists, so `assert \"app_settings\" not in before` fails. The test is unchanged from `ca1f6998a~1` (passed there with head-1=5) and belongs to M-015's white-box scope (`docs/intel/_gates.json:51`), so this candidate also turns M-015's gate red. Fix is test-only: pin the v6 step's predecessor explicitly (`previous = 5`, as `test_ext_migration_v4.py:67-69` does with `previous = 4`) instead of `head - 1`; do not weaken any M-021 oracle. All M-021 AC receipts are otherwise green; re-run the sweep and this node after the bump."
        check: pytest tests/test/test_settings_registry.py::test_schema_v6_is_one_additive_step_with_the_documented_table_shape -q
        task_id: ses_4e0dcc0bcda43cfac7e5c857278e13aa36183d36395889728834b80aa994cddd
    completed-at: 2026-12-19T05:38:34Z
    rework-receipt:
      checkpoint: msg_28ccf1e6f001T41tMbPeyRPXKv
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 131275637
  cycle-time-start: 2026-12-19T02:48:07Z
  tokens-by-stage:
    engineering-business-analyst: 5607304
    engineering-solution-designer: 4515058
    engineering-qa-engineer-wave-1: 29419375
    utility-security-auditor-design: 2089928
    engineering-backend-developer-wave-1: 12509666
    engineering-qa-engineer-wave-2: 2365219
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1512
    engineering-solution-designer: 0.0881
    engineering-qa-engineer-wave-1: 0.3848
    utility-security-auditor-design: 0.079
    engineering-backend-developer-wave-1: 0.2434
    engineering-qa-engineer-wave-2: 0.0646
  cost-usd: 2.3672999999999997
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 1
  first-code-at: 2026-12-19T04:38:41.415Z
  first-code-latency-ms: 6634415
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_target_adapter_core.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-1: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-021-mobile-target-core/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 3
  engineering-qa-engineer-wave-2: 1
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-19T05:16:21.762Z
  utility-security-auditor-design: 2026-12-19T05:16:21.762Z
---
# Pipeline State: Mobile & Target Core

## Business Goal

Kiểm thử app di động thật qua Accessibility Tree: port TargetAdapter trong app/targets/ với envelope target-snapshot/1, ref @<sid>:eN và lỗi typed (INVALID_ARGS/STALE_REF/AMBIGUOUS_TARGET), adapter Android (adb + uiautomator dump) và iOS Simulator (axe/simctl, fail typed khi thiếu UDID/macOS), cộng evidence profile mobile (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không đổi IPC Rust, không vision, không Appium runtime; mọi adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-19)
- engineering-solution-designer: Pass (2026-12-19)
- engineering-qa-engineer-wave-1: Pass (2026-12-19)
- utility-security-auditor-design: Pass (2026-12-19)
- engineering-backend-developer-wave-1: Pass (2026-12-19)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-19)
- utility-security-auditor-review: running (started 2026-12-19 05:31Z)
- engineering-code-reviewer: running (started 2026-12-19 05:31Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-021-mobile-target-core/module-brief.md`.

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

| Metric | Value |
|---|---|
| First-code latency | 6634415 ms (111 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-19T04:38:41.415Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_target_adapter_core.py |
