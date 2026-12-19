---
feature-id: M-029
feature-name: "Model Usage & Cost Control"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-004","M-009","M-015","M-016","M-017"]
blocked-by: []
created: "2026-12-19T02:56:17Z"
last-updated: "2026-12-19T02:56:17Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:56:17Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-029-model-usage
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","utility-security-auditor-design","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","utility-security-auditor-review","engineering-code-reviewer","utility-evidence-auditor"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:56:17Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:56:17Z"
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
  file:docs/modules/M-029-model-usage/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Model Usage & Cost Control

## Business Goal

Sử dụng model & tài nguyên LLM: adapter đọc usage của provider hoặc đánh dấu ước lượng, đo latency và fallback; runtime ghi ledger llm_usage mỗi call (không lưu prompt/response); catalog giá token + capability và trần ngân sách token/cost mỗi run (mặc định null = không giới hạn); cooldown/circuit breaker cho provider sau 429/402/timeout/5xx với clock injectable. Một bước migration v7→v8 duy nhất do F-096 land; các module khác không chạm migrations.py.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:56:17Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | utility-security-auditor-design | utility-security-auditor-design | — | — | — |
| 4 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 5 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 6 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 7 | utility-security-auditor-review | utility-security-auditor-review | — | — | — |
| 8 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |
| 9 | utility-evidence-auditor | utility-evidence-auditor | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-029-model-usage/module-brief.md`.

## Next Action

Run: `/resume-module M-029` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
