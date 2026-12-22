---
feature-id: M-022
feature-name: Desktop App Target
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-021
  - M-006
  - M-013
  - M-015
blocked-by: []
created: 2026-12-22T03:10:42Z
last-updated: 2026-12-22T03:33:25Z
current-stage: engineering-qa-engineer-wave-1
stage-starts:
  engineering-business-analyst: 2026-12-22T03:10:42Z
  engineering-solution-designer: 2026-12-22T03:29:05Z
  engineering-qa-engineer-wave-1: 2026-12-22T03:29:05Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-022-desktop-target
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-1
  - engineering-backend-developer-wave-1
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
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
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-22T03:10:42Z
  tokens-by-stage: {}
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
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
---
# Pipeline State: Desktop App Target

## Business Goal

Kiểm thử ứng dụng desktop (Windows/macOS/Linux) qua Accessibility Tree bằng agent-desktop CLI/MCP với cùng hợp đồng target-snapshot/1 của M-021: DesktopTargetAdapter đọc snapshot/act headless, ref snapshot-qualified, pass-through mã lỗi typed STALE_REF/AMBIGUOUS_TARGET (3 window → AMBIGUOUS_TARGET kèm candidate ids), evidence profile desktop (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không tự viết UI Automation bằng Rust, không vision, không đổi IPC Rust; adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-22)
- engineering-solution-designer: Pass (2026-12-22)
- engineering-qa-engineer-wave-1: running (started 2026-12-22 03:29Z)
- engineering-backend-developer-wave-1: queued
- engineering-qa-engineer-wave-2: queued
- engineering-code-reviewer: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-1** — Ready to start. Input: `docs/modules/M-022-desktop-target/module-brief.md`.

## Next Action

Next stage `engineering-qa-engineer-wave-1` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
