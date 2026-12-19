---
feature-id: M-031
feature-name: "System Hardening & Resource Hygiene"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-001","M-009","M-013","M-014"]
blocked-by: []
created: "2026-12-19T02:56:53Z"
last-updated: "2026-12-19T02:56:53Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:56:53Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-031-system-hardening
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","engineering-code-reviewer"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:56:53Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:56:53Z"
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
  file:docs/modules/M-031-system-hardening/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: System Hardening & Resource Hygiene

## Business Goal

Tối ưu hệ thống & tài nguyên: test-all.ps1 thêm cargo fmt --check/clippy/node --test, CI chạy trên pull_request + push nhánh (giữ tag job, cancel PR); retention evidence/DB qua CLI qa-studio maintenance prune --dry-run/--apply (mặc định 0=off, không xoá campaign RUNNING/latest PASS) + index idx_runs_case_created; đóng residual R-1 TOCTOU write_atomic, S-1 sha256 provision, /healthz đúng khi provider xoá/disable, M-019 R-I/R-J. H-10 ngoài scope tới khi người dùng duyệt.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:56:53Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 4 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 5 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 6 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-031-system-hardening/module-brief.md`.

## Next Action

Run: `/resume-module M-031` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
