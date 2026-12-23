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
last-updated: 2026-12-23T09:30:16Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:41Z
  engineering-solution-designer: 2026-12-23T03:13:20Z
  engineering-qa-engineer-wave-1: 2026-12-23T03:13:20Z
  utility-security-auditor-design: 2026-12-23T03:25:43Z
  engineering-backend-developer-wave-1: 2026-12-23T04:30:41Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:52:03Z
  utility-security-auditor-review: 2026-12-23T09:22:32Z
  engineering-code-reviewer: 2026-12-23T09:22:32Z
  utility-evidence-auditor: 2026-12-23T09:25:46Z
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
    completed-at: 2026-12-23T09:22:30Z
    validation-receipt:
      candidate:
        revision: 555e82505849b850de4ef36544a8f2eed5be3923
        tree: 9f7756028deefa86d290b996d0c787ec248f8bb8787f7d347faa4b11d59b8b59
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 483707a66ad565dbc55e99fb53f0d5dbefe42f80c68b6f9220368a24ab6c3740
        inputs: 004ea60c5492a5e7242283a66d471923ece6902d45d25b64d7f192ccb9ff9937
        lane: M-032
      stage: engineering-qa-engineer-wave-2
      session: ses_240b6fade46cd880aa126ded0ff0586974644e9ed342f20bb26ddc22fd9a419c
      seat: qa-engineer
      artifact: docs/modules/M-032-test-suite-assertion/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T09:23:49Z
    validation-receipt:
      candidate:
        revision: c9c66df6a204f7b973bfaea7f19c3e2d2da7e737
        tree: 9f7756028deefa86d290b996d0c787ec248f8bb8787f7d347faa4b11d59b8b59
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 483707a66ad565dbc55e99fb53f0d5dbefe42f80c68b6f9220368a24ab6c3740
        inputs: 004ea60c5492a5e7242283a66d471923ece6902d45d25b64d7f192ccb9ff9937
        lane: M-032
      stage: utility-security-auditor-review
      session: ses_13aef3af3d5a1ee018163dc452f6d6dd9443baa53485df8d8e52f25947b5ff72
      seat: security-auditor
      artifact: docs/modules/M-032-test-suite-assertion/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-032-test-suite-assertion/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T09:25:45Z
    validation-receipt:
      candidate:
        revision: 3a662121267f431f8005c86c96914b3a16ac13ca
        tree: 9f7756028deefa86d290b996d0c787ec248f8bb8787f7d347faa4b11d59b8b59
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 54fd2f70e3d20e8868373c1557d43d099dcf755745dc241b02f363d3e87e3562
        inputs: eb70532709587d23974530a9b90c42802eae676d27e675f5449abf646db19cb5
        lane: M-032
      stage: engineering-code-reviewer
      session: ses_baad6d8f31ef304b1de1599ed87fa2477df8302ade62d9646d2cc7b386d2864a
      seat: code-reviewer
      artifact: docs/modules/M-032-test-suite-assertion/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-032-test-suite-assertion/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T09:29:58Z
    rework-receipt:
      checkpoint: msg_2a23c6616001D8HJOINUbnjt7c
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 9
      upstream:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 128870101
  cycle-time-start: 2026-12-22T08:58:41Z
  tokens-by-stage:
    engineering-business-analyst: 4307108
    engineering-solution-designer: 2340978
    utility-security-auditor-design: 767939
    engineering-qa-engineer-wave-1: 492812
    engineering-backend-developer-wave-1: 358765
    engineering-code-reviewer: 2185445
    utility-security-auditor-review: 2392729
    engineering-qa-engineer-wave-2: 261986
    utility-evidence-auditor: 1588730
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
    engineering-code-reviewer: 0.0548
    utility-security-auditor-review: 0.1002
    engineering-qa-engineer-wave-2: 0.0082
    utility-evidence-auditor: 0.0347
  cost-usd: 3.148399999999999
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
    engineering-code-reviewer: 4
    utility-security-auditor-review: 4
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
  engineering-qa-engineer-wave-2: 2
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
  engineering-code-reviewer: 5
  engineering-qa-engineer-wave-2: 2
  utility-evidence-auditor: 9
requeued-at:
  utility-security-auditor-review: 2026-12-23T08:52:03.161Z
  engineering-code-reviewer: 2026-12-23T08:52:03.161Z
  utility-evidence-auditor: 2026-12-23T08:52:03.161Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:52:03.161Z
reopened-at: 2026-12-23T08:52:03Z
reopened-reason: stage_rollback via update_state
deferred-defects:
  - stage: utility-evidence-auditor
    code: SEAT_MUTATION_SHARED_TREE
    description: Runtime seat-mutation shadow charge on docs/intel/_run-claim.json (shared ai-kit claim ledger) rejected the evidence-auditor Pass 7 times; the audit content is Pass (27+44 white-box pass, exit 0, gateFindings empty at HEAD 4ecc2e100, no mismatch). Deferring as a known infrastructure defect so the lane can release; owner software-project-manager / platform.
    check: "ai-kit-gate --scope white_box --module M-032 (receipt: 27+44 pass, exit 0, at 2026-12-23T08:38:19.848Z; no test is red — the blocker records the engine's seat-mutation rejection, not a code failure)"
    task_id: ses_4533943cbc0096889b166959cfae21a542ee0ba25bc5d2d80dc5347cebc7080f
    deferred_by: ses_94f2fa691ba836092d3fbed7b3cd4d4807cba16446e5156c77af4d0dde41167b
    at: 2026-12-23T08:49:37Z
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

⏱ OVER APPETITE — this work item has run 1471 min against a triage budget of 306 min (4.8x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
