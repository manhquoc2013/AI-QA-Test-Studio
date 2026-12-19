---
feature-id: M-030
feature-name: "Work Evaluation & Reasoning Policy"
pipeline-type: sdlc
status: in-progress
depends-on: ["M-004","M-011","M-013","M-015","M-017","M-029"]
blocked-by: []
created: "2026-12-19T02:56:30Z"
last-updated: "2026-12-19T02:56:30Z"
current-stage: engineering-business-analyst
stage-starts:
  engineering-business-analyst: "2026-12-19T02:56:30Z"
output-mode: lean
repo-type: mono
repo-path: "."
project: ""
docs-path: docs/modules/M-030-work-evaluation
intel-path: docs/intel
stages-queue: ["engineering-solution-designer","utility-security-auditor-design","engineering-qa-engineer-wave-1","engineering-backend-developer-wave-1","engineering-qa-engineer-wave-2","utility-security-auditor-review","engineering-code-reviewer","utility-evidence-auditor"]
completed-stages:
  consulting-intelligence-extractor:
    verdict: "Ready for BA"
    completed-at: "2026-12-19T02:56:30Z"
kpi:
  tokens-total: 0
  cycle-time-start: "2026-12-19T02:56:30Z"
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
  file:docs/modules/M-030-work-evaluation/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
---

# Pipeline State: Work Evaluation & Reasoning Policy

## Business Goal

Đánh giá công việc & mức độ suy nghĩ: eval harness offline với fixture suite cho TestArchitect/BrowserCoder/Analyzer + scorecard variant; scorecard chất lượng campaign thuần tất định (verdict, pass_rate, heal, retry, tokens/cost, evidence); reasoning policy v2 nạp đủ 7 tín hiệu (context_items, required_tools, ambiguity_markers, artifact_kind), effort floor/ceiling theo profile, m017.2 tương thích ngược, calibration opt-in tắt mặc định. Không LLM phán verdict, không gọi mạng trong eval.

## Stage Progress

| # | Stage | Agent | Verdict | Artifact | Date |
|---|---|---|---|---|---|
| 1 | Intake | consulting-intelligence-extractor | Ready for BA | docs/intel/_snapshot.md | 2026-12-19T02:56:30Z |
| 2 | engineering-solution-designer | engineering-solution-designer | — | — | — |
| 3 | utility-security-auditor-design | utility-security-auditor-design | — | — | — |
| 4 | engineering-qa-engineer-wave-1 | engineering-qa-engineer-wave-1 | — | — | — |
| 5 | engineering-backend-developer-wave-1 | engineering-backend-developer-wave-1 | — | — | — |
| 6 | engineering-qa-engineer-wave-2 | engineering-qa-engineer-wave-2 | — | — | — |
| 7 | utility-security-auditor-review | utility-security-auditor-review | — | — | — |
| 8 | engineering-code-reviewer | engineering-code-reviewer | — | — | — |
| 9 | utility-evidence-auditor | utility-evidence-auditor | — | — | — |

## Current Stage

**engineering-business-analyst** — Ready to start. Input: `docs/modules/M-030-work-evaluation/module-brief.md`.

## Next Action

Run: `/resume-module M-030` để dispatch BA agent.

## Active Blockers

none

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|
