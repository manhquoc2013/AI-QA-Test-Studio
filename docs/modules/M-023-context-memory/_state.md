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
last-updated: 2026-12-21T09:12:51Z
current-stage: utility-security-auditor-review
stage-starts:
  engineering-business-analyst: 2026-12-21T08:38:54Z
  engineering-solution-designer: 2026-12-21T08:46:27Z
  engineering-qa-engineer-wave-1: 2026-12-21T08:46:27Z
  utility-security-auditor-design: 2026-12-21T08:58:32Z
  engineering-backend-developer-wave-1: 2026-12-21T09:00:31Z
  utility-security-auditor-review: 2026-12-21T09:12:51Z
  engineering-qa-engineer-wave-2: 2026-12-21T09:12:51Z
  engineering-code-reviewer: 2026-12-21T09:12:51Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-023-context-memory
intel-path: docs/intel
stages-queue:
  - utility-security-auditor-review
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:14Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T08:46:25Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T08:57:31Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:00:26Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:00:30Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/dev/05-dev-w1-context-memory.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:12:50Z
kpi:
  tokens-total: 19557792
  cycle-time-start: 2026-12-19T02:49:14Z
  tokens-by-stage:
    utility-security-auditor-review: 433745
    engineering-qa-engineer-wave-2: 521368
    engineering-code-reviewer: 545920
    utility-evidence-auditor: 1528161
    engineering-business-analyst: 5103413
    engineering-solution-designer: 4508332
    utility-security-auditor-design: 759492
    engineering-qa-engineer-wave-1: 6157361
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    utility-security-auditor-review: 0.0124
    engineering-qa-engineer-wave-2: 0.0134
    engineering-code-reviewer: 0.0195
    utility-evidence-auditor: 0.0355
    engineering-business-analyst: 0.1235
    engineering-solution-designer: 0.1206
    utility-security-auditor-design: 0.0314
    engineering-qa-engineer-wave-1: 0.1448
  cost-usd: 0.5011
  model-by-stage:
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
    engineering-code-reviewer: 4
    utility-evidence-auditor: 2
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
  first-code-gap-reason: M-023 ledger was restored after its record was lost to a stale v1 registration; the original 2026-12-19 developer-wave child settle summary no longer carries first_source_write_at, so kpi.first-code-at is unrecoverable without fabricating a timestamp.
  first-code-at: 2026-12-21T08:52:10.956Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_project_memory.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
  engineering-business-analyst: 1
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
  engineering-qa-engineer-wave-2: 2026-12-21T08:38:54.439Z
  engineering-business-analyst: 2026-12-21T08:38:54.439Z
  engineering-solution-designer: 2026-12-21T08:38:54.439Z
  utility-security-auditor-design: 2026-12-21T08:38:54.439Z
  engineering-qa-engineer-wave-1: 2026-12-21T08:38:54.439Z
  engineering-backend-developer-wave-1: 2026-12-21T08:38:54.439Z
  utility-security-auditor-review: 2026-12-21T08:38:54.439Z
  engineering-code-reviewer: 2026-12-21T08:38:54.439Z
  utility-evidence-auditor: 2026-12-21T08:38:54.439Z
contract-closure: "ticket closure for M-023: 10 accepted / 4 cancelled / 2 failed of 22 work item(s), plus 6 certified by this release record"
reopened-at: 2026-12-21T08:38:54Z
reopened-reason: reopen via update_state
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
- utility-security-auditor-review: running (started 2026-12-21 09:12Z)
- engineering-qa-engineer-wave-2: running (started 2026-12-21 09:12Z)
- engineering-code-reviewer: running (started 2026-12-21 09:12Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-security-auditor-review** — Ready to start. Input: `docs/modules/M-023-context-memory/module-brief.md`.

## Next Action

Next stage `utility-security-auditor-review` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
