---
feature-id: M-022
feature-name: Desktop App Target
pipeline-type: sdlc
status: done
depends-on:
  - M-021
  - M-006
  - M-013
  - M-015
blocked-by: []
created: 2026-12-22T03:10:42Z
last-updated: 2026-12-23T04:59:54Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-22T03:10:42Z
  engineering-solution-designer: 2026-12-22T03:29:05Z
  engineering-qa-engineer-wave-1: 2026-12-22T03:29:05Z
  engineering-backend-developer-wave-1: 2026-12-22T03:43:37Z
  engineering-qa-engineer-wave-2: 2026-12-22T03:48:58Z
  engineering-code-reviewer: 2026-12-22T03:51:11Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-022-desktop-target
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T03:10:42Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-022-desktop-target/ba/00-lean-spec.md
    completed-at: 2026-12-22T03:29:00Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-022-desktop-target/design/00-design-plan.md
    completed-at: 2026-12-22T03:32:30Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-022-desktop-target/qa/07-qa-report-w1.md
    completed-at: 2026-12-22T03:43:37Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-022-desktop-target/dev/05-dev-w1-desktop-target.md
    completed-at: 2026-12-22T03:43:43Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-022-desktop-target/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-22T03:51:10Z
    validation-receipt:
      candidate:
        revision: 1e1a2917fed424f893a1c83bf022d0be1c45357d
        tree: 0c90f00e71ceddc840ee2399e073a184d24fd633bd4cce8bc5c8c29c55e07d1e
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: f16a0dbec21da8e1c7ee6d3f839115f2a3113ab1856111e4651a7442e185107f
        inputs: 0adb8892f41ba2db49a77e2652039f85cae263740a1340a30a008f1bff32d09e
        lane: M-022
      stage: engineering-qa-engineer-wave-2
      session: ses_5f62289bcf4b2972c1ff9401ba390182b6afef336e94f7633a8d8eebf4117659
      seat: qa-engineer
      artifact: docs/modules/M-022-desktop-target/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-022-desktop-target/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-22T03:52:15Z
    validation-receipt:
      candidate:
        revision: 1e1a2917fed424f893a1c83bf022d0be1c45357d
        tree: 0c90f00e71ceddc840ee2399e073a184d24fd633bd4cce8bc5c8c29c55e07d1e
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: f16a0dbec21da8e1c7ee6d3f839115f2a3113ab1856111e4651a7442e185107f
        inputs: 0adb8892f41ba2db49a77e2652039f85cae263740a1340a30a008f1bff32d09e
        lane: M-022
      stage: engineering-code-reviewer
      session: ses_30d8154904f40956586f205f859bb8714ddb71eb2620601847ab3a54d252da74
      seat: code-reviewer
      artifact: docs/modules/M-022-desktop-target/reviewer/08-review-report.md
kpi:
  tokens-total: 36928103
  cycle-time-start: 2026-12-22T03:10:42Z
  tokens-by-stage:
    engineering-qa-engineer-wave-1: 1282056
    engineering-qa-engineer-wave-2: 304414
    engineering-code-reviewer: 1881031
    engineering-business-analyst: 3056196
    engineering-solution-designer: 1606314
    engineering-backend-developer-wave-1: 2523428
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-qa-engineer-wave-1: 0.0311
    engineering-qa-engineer-wave-2: 0.0075
    engineering-code-reviewer: 0.0501
    engineering-business-analyst: 0.0747
    engineering-solution-designer: 0.0476
    engineering-backend-developer-wave-1: 0.0721
  cost-usd: 0.9205000000000001
  model-by-stage:
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    engineering-qa-engineer-wave-1: 1
    engineering-qa-engineer-wave-2: 1
    engineering-code-reviewer: 1
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-backend-developer-wave-1: 1
  first-code-at: 2026-12-22T03:42:11.642Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_target_desktop.py
  first-code-latency-ms: 83384923
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-022-desktop-target/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-22T03:48:58.439Z
release-revision: 1e1a2917fed424f893a1c83bf022d0be1c45357d
release-close-records:
  docs/intel/knowledge/lesson/m-022-rework.md:
    sha256: 5676c76271da335c254a161c4cc4d7a6b8fc9b5dcd4c7486ee1a583f4b92aa38
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 7be44a65731b551ccb18028334223abe984811ed58d2fa58fc63d50d9bfc4a87
    shared: false
  docs/intel/knowledge/sdlc-run/m-022--3e32ad.md:
    sha256: c11d0a02aa92297357d4de7b86e560b0469e2162dcee8f3fb0579f872016b3f1
    shared: false
  docs/modules/M-022-desktop-target/release/10-release-note.md:
    sha256: 829d4a6edbb9608ed558afa329cf74ab382511a39509ebe1f50f4ad94dbd0fd8
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_target_desktop.py services/agent-orchestrator/tests/test/test_target_desktop_evidence.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-022: 0 accepted / 3 cancelled / 0 failed of 8 work item(s), plus 4 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_274ea77d-fe91-4e99-9e79-17912bb1582d) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Desktop App Target

## Business Goal

Kiểm thử ứng dụng desktop (Windows/macOS/Linux) qua Accessibility Tree bằng agent-desktop CLI/MCP với cùng hợp đồng target-snapshot/1 của M-021: DesktopTargetAdapter đọc snapshot/act headless, ref snapshot-qualified, pass-through mã lỗi typed STALE_REF/AMBIGUOUS_TARGET (3 window → AMBIGUOUS_TARGET kèm candidate ids), evidence profile desktop (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không tự viết UI Automation bằng Rust, không vision, không đổi IPC Rust; adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-22)
- engineering-solution-designer: Pass (2026-12-22)
- engineering-qa-engineer-wave-1: Pass (2026-12-22)
- engineering-backend-developer-wave-1: Pass (2026-12-22)
- engineering-qa-engineer-wave-2: Pass (2026-12-22)
- engineering-code-reviewer: Pass (2026-12-22)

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
