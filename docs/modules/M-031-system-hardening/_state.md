---
feature-id: M-031
feature-name: System Hardening & Resource Hygiene
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-001
  - M-009
  - M-013
  - M-014
blocked-by: []
created: 2026-12-19T02:56:53Z
last-updated: 2026-12-21T08:11:00Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:53Z
  engineering-solution-designer: 2026-12-21T07:45:40Z
  engineering-qa-engineer-wave-1: 2026-12-21T07:45:40Z
  engineering-backend-developer-wave-1: 2026-12-21T07:55:37Z
  engineering-qa-engineer-wave-2: 2026-12-21T08:05:23Z
  engineering-code-reviewer: 2026-12-21T08:05:23Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-031-system-hardening
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - engineering-qa-engineer-wave-2
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:56:53Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-031-system-hardening/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:45:40Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-031-system-hardening/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:55:33Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-031-system-hardening/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:55:37Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-031-system-hardening/dev/05-dev-w1-system-hardening.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T08:10:57Z
    handoff-checkpoint: msg_297a73ff7001Y13OI8sADH5VzG
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-031-system-hardening/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: RUNNING_CAMPAIGN_GUARD_FAILS_OPEN
        description: 'services/agent-orchestrator/app/evidence/store.py:483 — `_running_campaign_ids()` swallows every exception (not just a lazy/absent `campaigns` table) and returns an empty set, so a campaigns read error (e.g. `no such column: status`, malformed image, I/O error) disables the `running_campaign` protection and `maintenance prune --apply` irreversibly deletes evidence of a running campaign. Fix: catch `sqlite3.OperationalError` only, return `set()` solely when `"no such table"` is in the message and re-raise otherwise (matching `app/api/skills_router.py:150-156`) so `maintenance_run._run` emits typed `maintenance_error` exit 2 before any deletion; add an oracle case for an unreadable `campaigns` definition.'
        request_ref: AC-6
        check: "python C:\\Users\\quoctm\\AppData\\Local\\Temp\\ai-studio\\sessions\\dcfd0c490813639b016f8a350614913b17a69440b33e61b73d4e1e3bc814ddce\\repro_running_campaign_guard.py (cwd services/agent-orchestrator) — returns candidates=[{'project_id':'PROJ-1','run_id':'RUN-1','bytes':15}], skipped=[] when the campaigns SELECT raises sqlite3.OperationalError('no such column: status')"
        task_id: ses_0f9b58fca47fe3a9813e0a95494a988b554ece47c692cb5707aee36cd6ff1af9
    completed-at: 2026-12-21T08:09:24Z
    rework-receipt:
      checkpoint: msg_297a5ee32001AVwrWlmfOD9aTy
      targets:
        - engineering-backend-developer-wave-1
      invalidated:
        - engineering-qa-engineer-wave-2
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: ebff1cd37896e80a58f2e1247ddb281e50a84c06
        tree: beccb6ce0a9346b1a0e8bbba7d66dc03647dd3c8f2350d668355424810441167
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 375817d37cf5f51588901bf847014fa36964e0a584ae6585dea812807816a8b1
        inputs: 572fdc773052a94cf73d1b8252517e5ca281eaebcc7bdd3389ee0f65521ebe80
        lane: M-031
      stage: engineering-code-reviewer
      session: ses_0f9b58fca47fe3a9813e0a95494a988b554ece47c692cb5707aee36cd6ff1af9
      seat: code-reviewer
      artifact: docs/modules/M-031-system-hardening/reviewer/08-review-report.md
kpi:
  tokens-total: 45644707
  cycle-time-start: 2026-12-19T02:56:53Z
  tokens-by-stage:
    engineering-business-analyst: 4200975
    engineering-solution-designer: 4034826
    engineering-qa-engineer-wave-1: 7972547
    engineering-backend-developer-wave-1: 8931626
    engineering-qa-engineer-wave-2: 1634103
    engineering-code-reviewer: 2362769
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1121
    engineering-solution-designer: 0.0915
    engineering-qa-engineer-wave-1: 0.1657
    engineering-backend-developer-wave-1: 0.1494
    engineering-qa-engineer-wave-2: 0.0412
    engineering-code-reviewer: 0.0645
  cost-usd: 0.9112999999999999
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 3
    engineering-qa-engineer-wave-1: 3
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 2
    engineering-code-reviewer: 2
  first-code-at: 2026-12-21T07:50:20.074Z
  first-code-latency-ms: 190407074
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_gate_parity.py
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
  file:docs/modules/M-031-system-hardening/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-code-reviewer: 1
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-21T08:09:24.170Z
---
# Pipeline State: System Hardening & Resource Hygiene

## Business Goal

Tối ưu hệ thống & tài nguyên: test-all.ps1 thêm cargo fmt --check/clippy/node --test, CI chạy trên pull_request + push nhánh (giữ tag job, cancel PR); retention evidence/DB qua CLI qa-studio maintenance prune --dry-run/--apply (mặc định 0=off, không xoá campaign RUNNING/latest PASS) + index idx_runs_case_created; đóng residual R-1 TOCTOU write_atomic, S-1 sha256 provision, /healthz đúng khi provider xoá/disable, M-019 R-I/R-J. H-10 ngoài scope tới khi người dùng duyệt.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-code-reviewer: Changes-requested (2026-12-21)
- engineering-qa-engineer-wave-2: running (started 2026-12-21 08:05Z)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-031-system-hardening/module-brief.md`.

## Next Action

Next stage `engineering-code-reviewer` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
| First-code latency | 190407074 ms (3173 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-21T07:50:20.074Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_gate_parity.py |
