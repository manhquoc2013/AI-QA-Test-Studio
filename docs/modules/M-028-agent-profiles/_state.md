---
feature-id: M-028
feature-name: "Agent Profiles & Role Catalog"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-004","M-014","M-015","M-016","M-018"]
blocked-by: []
created: "2026-12-19T02:56:05Z"
last-updated: "2026-12-19T02:56:05Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:56:05Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-028-agent-profiles
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","engineering-code-reviewer"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:56:05Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:56:05Z"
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
  file:docs/modules/M-028-agent-profiles/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Agent Profiles & Role Catalog

## Business Goal

Cấu hình agent & các tác nhân: profile theo vai trò trong settings có kiểu (prompt_id/version, temperature, max_tokens_cap, effort_min/max, skill_allowlist, mcp_policy_role, budget_tokens) với override theo scope + audit; catalog vai trò một nguồn (uses_llm, mcp policy role, prompt id) khớp 5 key models.bindings hiện có, readiness chỉ đòi vai trò thực sự gọi LLM; prompt template có version, mặc định byte-identical với hằng số hiện tại. Không lưu secret trong profile, không cho chạy mã, không đổi key models.bindings.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:56:05Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 4 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 5 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 6 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-028-agent-profiles/module-brief.md`.

## Next Action

Run: `/resume-module M-028` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
