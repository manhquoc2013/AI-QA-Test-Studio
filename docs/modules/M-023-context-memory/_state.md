---
feature-id: M-023
feature-name: "Context Compression & Project Memory"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-002","M-003","M-004","M-015"]
blocked-by: []
created: "2026-12-19T02:49:14Z"
last-updated: "2026-12-19T02:49:14Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:49:14Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-023-context-memory
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","utility-security-auditor-design","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","utility-security-auditor-review","engineering-code-reviewer","utility-evidence-auditor"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:49:14Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:49:14Z"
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
  file:docs/modules/M-023-context-memory/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Context Compression & Project Memory

## Business Goal

Nén context trước mỗi lượt gọi LLM (lossless sau SecretMasker, mode off|lossless, metrics tokens_before/after/saved, không sửa placeholder [REDACTED_*]) và bộ nhớ dự án bền trong SQLite+FTS5 (kind fact/convention/flaky/timing/selector/decision, dedupe sha256 active unique, TTL, supersede, provenance, recall có trần token, API CRUD). Không dùng ML/vector DB, không đổi M-017; opt-in memory.enabled=false và context_compression.mode=off mặc định.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:49:14Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | utility-security-auditor-design | utility-security-auditor-design | — | — | — |
| 4 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 5 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 6 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 7 | utility-security-auditor-review | utility-security-auditor-review | — | — | — |
| 8 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |
| 9 | utility-evidence-auditor | utility-evidence-auditor | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-023-context-memory/module-brief.md`.

## Next Action

Run: `/resume-module M-023` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
