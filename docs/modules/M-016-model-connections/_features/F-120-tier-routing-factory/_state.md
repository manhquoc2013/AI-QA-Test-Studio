---
feature-id: F-120
feature-name: Tier Routing in LLM Factory
module-id: M-016
pipeline-type: sdlc
status: done
depends-on: []
blocked-by: []
created: 2026-12-22T09:02:02Z
last-updated: 2026-12-23T12:00:27Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-22T09:02:02Z
  engineering-solution-designer: 2026-12-23T01:53:52Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:53:52Z
  engineering-backend-developer-wave-1: 2026-12-23T02:48:56Z
  engineering-code-reviewer: 2026-12-23T11:57:41Z
  engineering-qa-engineer-wave-2: 2026-12-23T11:58:36Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory
intel-path: docs/intel
stages-queue: []
completed-stages:
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T01:53:52Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:31:12Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:48:55Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/dev/05-dev-w1-f-120-tier-routing-factory.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T07:52:49Z
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T11:58:32Z
    validation-receipt:
      candidate:
        revision: 1626faf24ea339523c4bef4b65507bb32ffd1cdd
        tree: 93adfc71f545fd0972449739714ec1de1158b7dd2e9095ea31c41631e53c90ba
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 4bc1e154ec811671bccffc1d5f1f526961bc6dcc6247c9b9853bfd1f7c2abe98
        inputs: b18c355c7efa9fe06689cd72ad2f242528b2ac2aaf8c3d6467a29b98985c6c14
        lane: M-016/F-120
      stage: engineering-code-reviewer
      session: ses_33408e21792b6610e6968560e1a8bfb2a5db381e84cd1582bf217ad5b791b389
      seat: code-reviewer
      artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SEAT_MUTATION_SHARED_TREE
        description: "[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`) ... charged to this seat (mode=shadow). The report qa/07-qa-report-w2.md holds Pass on the merits at revision 1626faf24ea339523c4bef4b65507bb32ffd1cdd with no product defect (battery 70/70, ledger 21/21, ruff exit 0, check_layers exit 0, 23/23 acceptance-map rows; F-120 app/tests tree byte-identical to 0b62bb130). Next action: the project manager defers this known seat-mutation defect and continues the M-016/F-120 lane to release."
        check: seat-mutation shared-tree emission gate — Pass emission refused on this seat for docs/intel/_run-claim.json; no failing test or check on revision 1626faf24
        task_id: ses_079e0db69ec972836a4340fec9c195179edcf1c7a7edda1153e00a2b08e6a709
    completed-at: 2026-12-23T12:00:09Z
    rework-receipt:
      checkpoint: msg_2a2c5e979001f0ZKU6CHFa3b0E
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 9
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 1626faf24ea339523c4bef4b65507bb32ffd1cdd
        tree: 93adfc71f545fd0972449739714ec1de1158b7dd2e9095ea31c41631e53c90ba
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 4bc1e154ec811671bccffc1d5f1f526961bc6dcc6247c9b9853bfd1f7c2abe98
        inputs: b18c355c7efa9fe06689cd72ad2f242528b2ac2aaf8c3d6467a29b98985c6c14
        lane: M-016/F-120
      stage: engineering-qa-engineer-wave-2
      session: ses_079e0db69ec972836a4340fec9c195179edcf1c7a7edda1153e00a2b08e6a709
      seat: qa-engineer
      artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md
    deferred: true
kpi:
  tokens-total: 0
  cycle-time-start: 2026-12-22T09:02:02Z
  tokens-by-stage: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 11
  lane-class: C3
escalated-from-class: ""
rework-count:
  engineering-code-reviewer: 4
  engineering-qa-engineer-wave-2: 3
locked-fields: []
version: 1
partial-redo: []
agent-flags: {}
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/feature-brief.md
  canonical-fallback:docs/modules/M-016-model-connections/module-brief.md
  scope-modules: ["M-016"]
  scope-features: ["F-120"]
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-code-reviewer: 8
  engineering-qa-engineer-wave-2: 9
requeued-at:
  engineering-code-reviewer: 2026-12-23T11:57:41.408Z
  engineering-qa-engineer-wave-2: 2026-12-23T11:57:41.408Z
deferred-defects:
  - stage: engineering-code-reviewer
    code: SEAT_MUTATION_SHADOW
    description: "[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`), and no other writer can be attributed, so the change is charged to this seat (mode=shadow). Charged file: docs/intel/_run-claim.json (shared claim ledger rewritten by other live sessions' heartbeats; engine bookkeeping, not F-120 content; committed at 5d83030ee). The report holds Pass on the merits at candidate 5d83030ee2bee74c837350bdc3ee2ef88faa09ae and there is no product defect — harness shared-tree refusal only. task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5. Next action: project manager defers this known defect and proceeds to release."
    check: seat-mutation emission gate (SEAT_MUTATION_SHADOW) on docs/intel/_run-claim.json
    task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5
    deferred_by: ses_10e0a8cc240b6e1c92d138a3d8b5df28ffab489513f5f5d7cfbfce0fd4be5f3b
    at: 2026-12-23T08:24:46Z
  - stage: engineering-qa-engineer-wave-2
    code: SEAT_MUTATION_SHARED_TREE
    description: "[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`) ... charged to this seat (mode=shadow). The report qa/07-qa-report-w2.md holds Pass on the merits at revision 1626faf24ea339523c4bef4b65507bb32ffd1cdd with no product defect (battery 70/70, ledger 21/21, ruff exit 0, check_layers exit 0, 23/23 acceptance-map rows; F-120 app/tests tree byte-identical to 0b62bb130). Next action: the project manager defers this known seat-mutation defect and continues the M-016/F-120 lane to release."
    check: seat-mutation shared-tree emission gate — Pass emission refused on this seat for docs/intel/_run-claim.json; no failing test or check on revision 1626faf24
    task_id: ses_079e0db69ec972836a4340fec9c195179edcf1c7a7edda1153e00a2b08e6a709
    deferred_by: ses_10e0a8cc240b6e1c92d138a3d8b5df28ffab489513f5f5d7cfbfce0fd4be5f3b
    at: 2026-12-23T12:00:17Z
reopened-at: 2026-12-23T11:57:41Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-23T11:57:41Z
  closed-at: 2026-12-23T12:00:17Z
  re-recorded:
    - "engineering-code-reviewer: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Changes-requested (dispatched)"
release-revision: 1626faf24ea339523c4bef4b65507bb32ffd1cdd
release-close-records:
  docs/intel/knowledge/lesson/f-120-rework.md:
    sha256: 25d06ce4296a2d107a57a26c7905262de46db5330c12e829fb6302909397cc97
    shared: false
  docs/intel/knowledge/sdlc-run/m-002--407bf4.md:
    sha256: 60fb8c2e9860a8e17a96561759d0fd4cb129fb95769eaba190e2e6e7fc7ddcc1
    shared: false
  docs/intel/knowledge/sdlc-run/m-016--4671c2.md:
    sha256: 8cf0b9caa2309adaf971c2a96e8720b654350080378d0fa0b0fb90f59ada2aaf
    shared: false
  docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/release/10-release-note.md:
    sha256: f25239c7750c8861f1a2d058e423719b166e045ca8b7845d2c77c4721deb8f59
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_llm_tier_routing.py services/agent-orchestrator/tests/test/test_llm_factory.py services/agent-orchestrator/tests/test/test_model_bindings.py
        ok: true
        exit_code: 0
---
# Pipeline State: Tier Routing in LLM Factory

## Business Goal

[CẦN BỔ SUNG: 1-2 câu mô tả mục tiêu nghiệp vụ của feature]

## Stage Progress

- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**closed** — Pipeline complete.

## Next Action

Released — mechanical release evidence recorded (`released: true`).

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
