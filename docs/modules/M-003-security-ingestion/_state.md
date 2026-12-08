---
feature-id: M-003
feature-name: Security & Document Ingestion
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-002
blocked-by: []
created: 2026-11-30T03:09:43Z
last-updated: 2026-12-08T04:49:43Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-11-30T03:09:43Z
  engineering-solution-designer: 2026-12-08T01:45:15Z
  engineering-qa-engineer-wave-1: 2026-12-08T02:13:17Z
  utility-security-auditor-design: 2026-12-08T01:53:13Z
  engineering-backend-developer-wave-1: 2026-12-08T02:14:28Z
  engineering-qa-engineer-wave-2: 2026-12-08T02:21:17Z
  utility-security-auditor-review: 2026-12-08T02:21:17Z
  engineering-code-reviewer: 2026-12-08T02:21:17Z
  utility-evidence-auditor: 2026-12-08T04:47:35Z
output-mode: lean
repo-type: mini
repo-path: .
project: ""
docs-path: docs/modules/M-003-security-ingestion
intel-path: docs/intel
stages-queue:
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-11-30T03:09:43Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T01:45:15Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T02:20:39Z
    handoff-checkpoint: msg_253728cd5001IX2vT449ZK1IEs
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T02:01:23Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T02:14:28Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/dev/05-dev-w1-security-ingestion.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T02:21:17Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T04:47:30Z
    validation-receipt:
      candidate:
        revision: a231d87aabed6d60dcc090ddd8da782ab0910867
        tree: 42bc9a297ef4bc8f446988659c1c2fe455b42cfe75ad0644d5b848c4f896951e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 2c58658c72e75f1bcf5c93ba139f15c923d2e4e0d6550ee32b3ad0388365b890
        inputs: eadb0fc19c5efb6a431790f621f1ea826dfb3b42e787b1f784ef7fd7aa90598a
        lane: M-003
      stage: engineering-qa-engineer-wave-2
      session: ses_9a12498feaf3cfec29b7687e04e08acc6a5396c1ef9d207dd1ab89a374d8c74e
      seat: qa-engineer
      artifact: docs/modules/M-003-security-ingestion/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T04:47:32Z
    validation-receipt:
      candidate:
        revision: a231d87aabed6d60dcc090ddd8da782ab0910867
        tree: 42bc9a297ef4bc8f446988659c1c2fe455b42cfe75ad0644d5b848c4f896951e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 2c58658c72e75f1bcf5c93ba139f15c923d2e4e0d6550ee32b3ad0388365b890
        inputs: eadb0fc19c5efb6a431790f621f1ea826dfb3b42e787b1f784ef7fd7aa90598a
        lane: M-003
      stage: engineering-code-reviewer
      session: ses_2b45cac0f333a6b165a4072950576d6b02785328de84e8838478da0a7a3abd65
      seat: code-reviewer
      artifact: docs/modules/M-003-security-ingestion/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-003-security-ingestion/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-08T04:47:35Z
    validation-receipt:
      candidate:
        revision: a231d87aabed6d60dcc090ddd8da782ab0910867
        tree: 42bc9a297ef4bc8f446988659c1c2fe455b42cfe75ad0644d5b848c4f896951e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 2c58658c72e75f1bcf5c93ba139f15c923d2e4e0d6550ee32b3ad0388365b890
        inputs: eadb0fc19c5efb6a431790f621f1ea826dfb3b42e787b1f784ef7fd7aa90598a
        lane: M-003
      stage: utility-security-auditor-review
      session: ses_70bf25724f69818d943440f933e21ad700fd4940e5797cd74a1840fbb108586b
      seat: security-auditor
      artifact: docs/modules/M-003-security-ingestion/security/06-security-review.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-003-security-ingestion/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: ORACLE_RED
        description: "AC-7's oracle cannot pass: `test_test_architect.py:214` and `:215` assert opposite membership of the same placeholder in the same string. Replace `:214` with an assertion that can hold (e.g. benign text left untouched), keep `:215`, and add the retry-suffix case the criterion names; then re-run the whole acceptance map."
        request_ref: 'AC-7: "Given an agent step whose prompt or tool payload contains a secret, when the pre-call hook runs, then the outgoing text carries the standard placeholder and no raw secret value remains, and this holds for retry attempts as well."'
        check: services/agent-orchestrator/tests/test_test_architect.py::test_runtime_pre_call_masks_secrets_before_llm
        task_id: ses_81f138ddb9978aa1cacc39f7ce955fe009b847c10cda0845ab2666f2c167939c
      - code: AC_UNIMPLEMENTED
        description: "AC-19's stop-at-`max_batches` and per-batch progress event do not exist in `app/agents` and its mapped test asserts neither half. Stop deferring this Must to the evidence auditor: re-point `due_stage` to the M-004 wave that implements it, or record it unmet, and add a discriminating oracle (batch count above the cap, and the emitted event)."
        request_ref: 'AC-19: "Given one document whose generated case count exceeds 40, when TestArchitect generates cases, then batches hold 15–25 cases, the loop stops at max_batches, every case keeps a unique code, and a progress event is emitted per batch."'
        check: git grep -n -E "max_batches|progress" -- services/agent-orchestrator/app (0 hits)
        task_id: ses_81f138ddb9978aa1cacc39f7ce955fe009b847c10cda0845ab2666f2c167939c
      - code: AC_UNIMPLEMENTED
        description: "AC-24's first clause is unenforced: no CHECK on `source_documents.source_type` and the repository forwards whatever the caller passes, while the mapped test inserts only a valid value. Either add the constraint (schema CHECK or repository validation) with an oracle that attempts an out-of-set value, or re-point `due_stage` to M-002 F-006."
        request_ref: "AC-24: \"Given a source document of any GĐ1 format, when a storage row is written, then source_type is a value from the closed §4.1 set and the parser's kind remains a parser-level discriminator — a new parser may not introduce a new source_type value on its own.\""
        check: services/agent-orchestrator/tests/test/acceptance/test_f006_sqlite_schema.py::test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero (green; no out-of-set case)
        task_id: ses_81f138ddb9978aa1cacc39f7ce955fe009b847c10cda0845ab2666f2c167939c
    completed-at: 2026-12-08T04:49:42Z
    rework-receipt:
      checkpoint: msg_253fc6fde001pSHm3o7Xqo4vlg
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 1
      upstream:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: a231d87aabed6d60dcc090ddd8da782ab0910867
        tree: 42bc9a297ef4bc8f446988659c1c2fe455b42cfe75ad0644d5b848c4f896951e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 2c58658c72e75f1bcf5c93ba139f15c923d2e4e0d6550ee32b3ad0388365b890
        inputs: eadb0fc19c5efb6a431790f621f1ea826dfb3b42e787b1f784ef7fd7aa90598a
        lane: M-003
      stage: utility-evidence-auditor
      session: ses_81f138ddb9978aa1cacc39f7ce955fe009b847c10cda0845ab2666f2c167939c
      seat: evidence-auditor
      artifact: docs/modules/M-003-security-ingestion/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 45167872
  cycle-time-start: 2026-11-30T03:09:43Z
  tokens-by-stage:
    engineering-business-analyst: 3518145
    engineering-solution-designer: 3811832
    utility-security-auditor-design: 657518
    engineering-qa-engineer-wave-1: 8890949
    engineering-backend-developer-wave-1: 2958126
    engineering-qa-engineer-wave-2: 5291462
    engineering-code-reviewer: 3204575
    utility-security-auditor-review: 464990
    utility-evidence-auditor: 1033195
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0664
    engineering-solution-designer: 0.0895
    utility-security-auditor-design: 0.0249
    engineering-qa-engineer-wave-1: 0.1421
    engineering-backend-developer-wave-1: 0.0466
    engineering-qa-engineer-wave-2: 0.086
    engineering-code-reviewer: 0.0731
    utility-security-auditor-review: 0.0198
    utility-evidence-auditor: 0.0356
  cost-usd: 0.896
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 3
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    utility-evidence-auditor: 2
  first-code-at: 2026-12-08T01:59:44.453Z
  first-code-latency-ms: 687001453
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test_secret_masker.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-1: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-003-security-ingestion/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-08T02:13:17.686Z
review-rounds:
  engineering-backend-developer-wave-1: 1
  utility-evidence-auditor: 1
---
# Pipeline State: Security & Document Ingestion

## Business Goal

Zero-leak outbound security (SecretMasker §7.1) và pipeline tiếp nhận đầu vào đa nguồn: IntentRouter 4 mode (Q-01), Chunker + Auto-Continuation 15–25 cases/batch, và các parser tài liệu (.md/.docx/.pdf/.xlsx/.csv/OpenAPI/code/image).

## Stage Progress

- Intake: Ready for BA (2026-11-30)
- engineering-business-analyst: Pass (2026-12-08)
- engineering-solution-designer: Pass (2026-12-08)
- utility-security-auditor-design: Pass (2026-12-08)
- engineering-qa-engineer-wave-1: Pass (2026-12-08)
- engineering-backend-developer-wave-1: Pass (2026-12-08)
- engineering-qa-engineer-wave-2: Pass (2026-12-08)
- engineering-code-reviewer: Pass (2026-12-08)
- utility-security-auditor-review: Pass (2026-12-08)
- utility-evidence-auditor: Changes-requested (2026-12-08)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-003-security-ingestion/module-brief.md`.

## Next Action

Next stage `utility-evidence-auditor` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
| First-code latency | 687001453 ms (11450 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-08T01:59:44.453Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test_secret_masker.py |
