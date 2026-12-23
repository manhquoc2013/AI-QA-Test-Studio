---
feature-id: M-032
feature-name: Test Suite & Assertion Library
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-002
  - M-011
  - M-020
blocked-by: []
created: 2026-12-22T08:58:41Z
last-updated: 2026-12-23T10:44:50Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:41Z
  engineering-solution-designer: 2026-12-23T03:13:20Z
  engineering-qa-engineer-wave-1: 2026-12-23T03:13:20Z
  utility-security-auditor-design: 2026-12-23T03:25:43Z
  engineering-backend-developer-wave-1: 2026-12-23T04:30:41Z
  engineering-qa-engineer-wave-2: 2026-12-23T09:33:26Z
  utility-security-auditor-review: 2026-12-23T10:05:37Z
  engineering-code-reviewer: 2026-12-23T10:05:37Z
  utility-evidence-auditor: 2026-12-23T10:41:54Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-032-test-suite-assertion
intel-path: docs/intel
stages-queue:
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T08:58:41Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:42:47Z
    handoff-checkpoint: msg_2a0fe1dad001zud5o5kbXZYOsa
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:24:45Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:30:32Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T04:51:00Z
    handoff-checkpoint: msg_2a13cf5bd001ZclYRkeerLdACd
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/dev/05-dev-w1-test-suite-assertion.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T07:20:58Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T10:32:54Z
    validation-receipt:
      candidate:
        revision: 541e2e9397e6ac1dd79293e93bd67c5b31f03320
        tree: e48eb0f0e4a59894ec187bda237396c02a8249d14c177ffd1258ca03bd9bdbfb
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: cab1fe1d69b52f154f1377660586e58473d4a878a4cf76249c7f0d437f16c7ca
        inputs: 239071d8c5331937a98ae17ed2c4331a92c5888d53f8c187b13f5247cc88e264
        lane: M-032
      stage: engineering-qa-engineer-wave-2
      session: ses_a587f76b98a59d8a53764e69e82a6ee53714469721d2990f88d49c26647caf66
      seat: qa-engineer
      artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T10:07:14Z
    validation-receipt:
      candidate:
        revision: 830a25c0daf2f25bdaa85b467a0cb711ba2129c4
        tree: bf255f60dd162909e58b9744b1caa1a2bf0638707d5beb6bf870be8f2a2cc941
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 5ba99d2612303163f14650d37b2bcea6e140d6f96e56e09a09990ce0468fcaba
        inputs: f0c2e6b6053ddf0747b7e973346ef1f03f329ab3c62fdb0691f8320e5fdf0f2a
        lane: M-032
      stage: utility-security-auditor-review
      session: ses_7d4ddfc83157517f220c338527c011308cb746f53206afc739b5f0634efcd02c
      seat: security-auditor
      artifact: docs/modules/M-032-test-suite-assertion/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T10:14:53Z
    validation-receipt:
      candidate:
        revision: 6d1d5a782eda58cab6b7050daf15483dafa47765
        tree: bf255f60dd162909e58b9744b1caa1a2bf0638707d5beb6bf870be8f2a2cc941
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 5ba99d2612303163f14650d37b2bcea6e140d6f96e56e09a09990ce0468fcaba
        inputs: f0c2e6b6053ddf0747b7e973346ef1f03f329ab3c62fdb0691f8320e5fdf0f2a
        lane: M-032
      stage: engineering-code-reviewer
      session: ses_ddd9156696d28cba79fb510bdc81ec04ea4977329e4a11eb7b65abc4eb43a45e
      seat: code-reviewer
      artifact: docs/modules/M-032-test-suite-assertion/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-032-test-suite-assertion/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T10:44:39Z
    rework-receipt:
      checkpoint: msg_2a280c7d7001NifrXAe63TyHXj
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 11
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
        revision: 84e9bb3fdb97166b3ea7e5302592eb3e29e9620c
        tree: e48eb0f0e4a59894ec187bda237396c02a8249d14c177ffd1258ca03bd9bdbfb
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 02c8a45e3c0f9159fce0989dcc80d6302a787cb9e3cba9ff30b358a57c5ec483
        inputs: dc60d90b2e946b2658e26554c90d763b824a0016caf17b6d4c1f9e32f13fa8da
        lane: M-032
      stage: utility-evidence-auditor
      session: ses_fdbd770930f920c90e2c9ea92b3243fa54a5fd89947736710cee5c6225baae38
      seat: evidence-auditor
      artifact: docs/modules/M-032-test-suite-assertion/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 132331543
  cycle-time-start: 2026-12-22T08:58:41Z
  tokens-by-stage:
    engineering-business-analyst: 4307108
    engineering-solution-designer: 2340978
    utility-security-auditor-design: 767939
    engineering-qa-engineer-wave-1: 492812
    engineering-backend-developer-wave-1: 358765
    engineering-code-reviewer: 107134
    utility-security-auditor-review: 285117
    engineering-qa-engineer-wave-2: 145850
    utility-evidence-auditor: 836826
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 1
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0993
    engineering-solution-designer: 0.0554
    utility-security-auditor-design: 0.0199
    engineering-qa-engineer-wave-1: 0.0144
    engineering-backend-developer-wave-1: 0.0084
    engineering-code-reviewer: 0.0034
    utility-security-auditor-review: 0.0111
    engineering-qa-engineer-wave-2: 0.0037
    utility-evidence-auditor: 0.0213
  cost-usd: 3.235599999999999
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 2
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 1
    utility-evidence-auditor: 1
  first-code-at: 2026-12-23T03:24:24.409Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  utility-security-auditor-review: 3
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 3
  utility-evidence-auditor: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-032-test-suite-assertion/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 7
  engineering-backend-developer-wave-1: 2
  engineering-code-reviewer: 8
  engineering-qa-engineer-wave-2: 6
  utility-evidence-auditor: 11
requeued-at:
  utility-security-auditor-review: 2026-12-23T09:33:26.350Z
  engineering-code-reviewer: 2026-12-23T09:33:26.350Z
  utility-evidence-auditor: 2026-12-23T10:41:54.124Z
  engineering-qa-engineer-wave-2: 2026-12-23T09:33:26.350Z
reopened-at: 2026-12-23T09:33:26Z
reopened-reason: stage_rollback via update_state
deferred-defects:
  - stage: utility-evidence-auditor
    code: SEAT_MUTATION_SHARED_TREE
    description: Runtime seat-mutation shadow charge on other lanes' shared files (docs/modules/M-013-execution-healing/_features/F-118-video-evidence-capture/qa/07-qa-report-w2.md, docs/JOURNAL.md, earlier docs/intel/_run-claim.json) rejected the evidence-auditor Pass 9 times; the audit content is Pass (27+44 white-box pass, gate exit 0 at HEAD 9926a6087, no mismatch). Deferring as a known infrastructure defect so the lane can release; owner software-project-manager / platform.
    check: ai-kit-gate --scope white_box --module M-032
    task_id: ses_49e1cbedc3b77d7d15152359d12bc4c57cbcbfc1cfa569bfd3562757a91c42f1
    deferred_by: ses_94f2fa691ba836092d3fbed7b3cd4d4807cba16446e5156c77af4d0dde41167b
    at: 2026-12-23T09:32:07Z
  - stage: engineering-qa-engineer-wave-2
    code: SEAT_MUTATION_SHARED_TREE
    description: Runtime seat-mutation shadow charge on docs/intel/_run-claim.json (shared ai-kit claim ledger mutated by bookkeeping in the shared worktree) rejected the qa-engineer wave-2 Pass 5 times; the QA content is Pass per the qa-engineer wave-2 receipts (27 passed, ruff exit 0, check_layers OK 235 files, 12/12 AC, report committed), not re-run in this deferral round. Deferring as a known infrastructure defect so the lane can release; owner software-project-manager / platform.
    check: pytest tests/test/test_suites_api.py tests/test/test_assertion_library.py tests/test/test_m032_suite_entity_api.py tests/test/test_m032_assertion_library.py -q
    task_id: ses_91c3f58552f252b6914006cff17c55e3136a3687b801381427dd2ec598b2db3d
    deferred_by: ses_94f2fa691ba836092d3fbed7b3cd4d4807cba16446e5156c77af4d0dde41167b
    at: 2026-12-23T10:05:37Z
  - stage: engineering-code-reviewer
    code: SEAT_MUTATION_SHARED_TREE
    description: Runtime seat-mutation shadow charge on other lanes' shared files and docs/intel/_run-claim.json (shared ai-kit claim ledger mutated by bookkeeping in the shared worktree) rejected the code-reviewer Pass 7 times; the review content is Pass (four prior blockers closed, M-032 bytes unchanged since 27d8c999e, QA receipts 27 passed / ruff exit 0 / check_layers OK / 12/12 AC, report committed). Deferring as a known infrastructure defect so the lane can release; owner software-project-manager / platform.
    check: python -m ruff check app tests
    task_id: ses_92195c7621d15614e7977ba451c13318818a14bc8dca3eb6246fa9e3740bcc9e
    deferred_by: ses_94f2fa691ba836092d3fbed7b3cd4d4807cba16446e5156c77af4d0dde41167b
    at: 2026-12-23T10:11:32Z
---
# Pipeline State: Test Suite & Assertion Library

## Business Goal

Thực thể TestSuite hạng nhất (bảng test_suites + suite_cases, CRUD, chạy suite thành campaign) và thư viện assertion tái dùng (mở rộng Assertion/AssertionKind trong schemas/test_artifact.py và generator case/script/api_test) — đóng khoảng trống mục tiêu 1 trong báo cáo rà soát 2026-12-22.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- utility-security-auditor-design: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Pass (2026-12-23)
- utility-security-auditor-review: Pass (2026-12-23)
- engineering-code-reviewer: Pass (2026-12-23)
- utility-evidence-auditor: Changes-requested (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-032-test-suite-assertion/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1546 min against a triage budget of 306 min (5.1x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
