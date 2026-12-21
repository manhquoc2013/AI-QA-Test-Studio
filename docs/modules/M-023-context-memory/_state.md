---
feature-id: M-023
feature-name: Context Compression & Project Memory
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-002
  - M-003
  - M-004
  - M-015
blocked-by: []
created: 2026-12-19T02:49:14Z
last-updated: 2026-12-21T02:14:19Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:14Z
  engineering-solution-designer: 2026-12-21T02:12:14Z
  engineering-qa-engineer-wave-1: 2026-12-21T02:12:14Z
  utility-security-auditor-design: 2026-12-21T02:12:36Z
  engineering-backend-developer-wave-1: 2026-12-21T02:12:59Z
  engineering-qa-engineer-wave-2: 2026-12-21T02:14:19Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-023-context-memory
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:14Z
  engineering-business-analyst:
    verdict: Pass
    artifact: ba/00-lean-spec.md
    completed-at: 2026-12-21T02:12:14Z
  engineering-solution-designer:
    verdict: Pass
    artifact: design/00-design-plan.md
    completed-at: 2026-12-21T02:12:24Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: security/03-threat-model.md
    completed-at: 2026-12-21T02:12:51Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: qa/07-qa-report-w1.md
    completed-at: 2026-12-21T02:12:58Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: dev/05-dev-w1-context-memory.md
    completed-at: 2026-12-21T02:13:07Z
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-19T02:49:14Z
  tokens-by-stage: {}
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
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
  file:docs/modules/M-023-context-memory/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-21T02:14:19.050Z
---
# Pipeline State: Context Compression & Project Memory

## Business Goal

Nén context trước mỗi lượt gọi LLM (lossless sau SecretMasker, mode off|lossless, metrics tokens_before/after/saved, không sửa placeholder [REDACTED_*]) và bộ nhớ dự án bền trong SQLite+FTS5 (kind fact/convention/flaky/timing/selector/decision, dedupe sha256 active unique, TTL, supersede, provenance, recall có trần token, API CRUD). Không dùng ML/vector DB, không đổi M-017; opt-in memory.enabled=false và context_compression.mode=off mặc định.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: running (started 2026-12-21 02:14Z)
- utility-security-auditor-review: queued
- engineering-code-reviewer: queued
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-023-context-memory/module-brief.md`.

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
