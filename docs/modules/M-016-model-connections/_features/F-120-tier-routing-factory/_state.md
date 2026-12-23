---
feature-id: F-120
feature-name: Tier Routing in LLM Factory
module-id: M-016
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-12-22T09:02:02Z
last-updated: 2026-12-23T08:30:56Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-22T09:02:02Z
  engineering-solution-designer: 2026-12-23T01:53:52Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:53:52Z
  engineering-backend-developer-wave-1: 2026-12-23T02:48:56Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:28:43Z
  engineering-code-reviewer: 2026-12-23T04:32:23Z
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
    verdict: Changes-requested
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SEAT_MUTATION_SHADOW
        description: "[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`), and no other writer can be attributed, so the change is charged to this seat (mode=shadow). Charged file: docs/intel/_run-claim.json (shared claim ledger rewritten by other live sessions' heartbeats; engine bookkeeping, not F-120 content; committed at 5d83030ee). The report holds Pass on the merits at candidate 5d83030ee2bee74c837350bdc3ee2ef88faa09ae and there is no product defect — harness shared-tree refusal only. task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5. Next action: project manager defers this known defect and proceeds to release."
        check: seat-mutation emission gate (SEAT_MUTATION_SHADOW) on docs/intel/_run-claim.json
        task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5
    completed-at: 2026-12-23T08:24:37Z
    rework-receipt:
      checkpoint: msg_2a200878e00124GDNETXLkHqr5
      targets:
        - engineering-backend-developer-wave-1
      invalidated:
        - engineering-qa-engineer-wave-2
      round: 6
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    deferred: true
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:30:55Z
    validation-receipt:
      candidate:
        revision: d6c892f9aee7315640636a206f8c4cf16a2dfc6b
        tree: a30ddfc4e74ebc0b6a412663b813f97d6f12ab860080743960d9adb99a5a371c
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 97c3956bdadadde776f6caf536066ae15bc9187287d3e2ad2ba53d07a34b3cb1
        inputs: 8d74320b3ab294be835567bd326f79f9a6a08ce0a18f5f277bdf696be70a8b8e
        lane: M-016/F-120
      stage: engineering-qa-engineer-wave-2
      session: ses_a0d06e665da9cf3911f1e772a56f9d33de4728c81cb413354b3717073bd82ab0
      seat: qa-engineer
      artifact: docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/07-qa-report-w2.md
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
  engineering-code-reviewer: 1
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
  engineering-code-reviewer: 6
requeued-at:
  engineering-code-reviewer: 2026-12-23T07:52:52.345Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:28:43.370Z
deferred-defects:
  - stage: engineering-code-reviewer
    code: SEAT_MUTATION_SHADOW
    description: "[seat-mutation] Pass not accepted: 1 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`), and no other writer can be attributed, so the change is charged to this seat (mode=shadow). Charged file: docs/intel/_run-claim.json (shared claim ledger rewritten by other live sessions' heartbeats; engine bookkeeping, not F-120 content; committed at 5d83030ee). The report holds Pass on the merits at candidate 5d83030ee2bee74c837350bdc3ee2ef88faa09ae and there is no product defect — harness shared-tree refusal only. task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5. Next action: project manager defers this known defect and proceeds to release."
    check: seat-mutation emission gate (SEAT_MUTATION_SHADOW) on docs/intel/_run-claim.json
    task_id: ses_1362150ccea25c52ebb1e6be7749dcfff6c25c502a35f532bb48617d763177c5
    deferred_by: ses_10e0a8cc240b6e1c92d138a3d8b5df28ffab489513f5f5d7cfbfce0fd4be5f3b
    at: 2026-12-23T08:24:46Z
release-blocked:
  gate: release_revision
  code: MCP_E_VERIFICATION_FAILED
  fingerprint: state-released:release_revision:engineering-code-reviewer
  message: "Validation for engineering-code-reviewer cannot certify this release: the owning seat has no settled Pass for this stage."
  named-exit: Only code-reviewer's own settled Pass, recorded through sdlc_stage_done in its own session, certifies engineering-code-reviewer; an owner-override row or a Pass another seat recorded does not. software-project-manager dispatches code-reviewer for engineering-code-reviewer against the current commit (when engineering-code-reviewer already holds a row that does not qualify, requeue it first with ai-kit-state-recover op=stage_rollback target_stage=engineering-code-reviewer).
  owner: software-project-manager
  at: 2026-12-23T08:31:20Z
---
# Pipeline State: Tier Routing in LLM Factory

## Business Goal

[CẦN BỔ SUNG: 1-2 câu mô tả mục tiêu nghiệp vụ của feature]

## Stage Progress

- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)
- engineering-qa-engineer-wave-2: Pass (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**closed** — Pipeline complete.

## Next Action

Release blocked by gate `release_revision` (MCP_E_VERIFICATION_FAILED). Resolve the gate finding per its own fix hint — do NOT retry the release unchanged — then re-run `ai-kit-state-recover op=released kind=module id=F-120`. Named exit: Only code-reviewer's own settled Pass, recorded through sdlc_stage_done in its own session, certifies engineering-code-reviewer; an owner-override row or a Pass another seat recorded does not. software-project-manager dispatches code-reviewer for engineering-code-reviewer against the current commit (when engineering-code-reviewer already holds a row that does not qualify, requeue it first with ai-kit-state-recover op=stage_rollback target_stage=engineering-code-reviewer). Owner: `software-project-manager`.

## Active Blockers

⛔ Release blocked — gate: release_revision, code: MCP_E_VERIFICATION_FAILED, since: 2026-12-23T08:31:20Z. Validation for engineering-code-reviewer cannot certify this release: the owning seat has no settled Pass for this stage. Named exit: Only code-reviewer's own settled Pass, recorded through sdlc_stage_done in its own session, certifies engineering-code-reviewer; an owner-override row or a Pass another seat recorded does not. software-project-manager dispatches code-reviewer for engineering-code-reviewer against the current commit (when engineering-code-reviewer already holds a row that does not qualify, requeue it first with ai-kit-state-recover op=stage_rollback target_stage=engineering-code-reviewer). Owner: software-project-manager.

## Wave Tracker

| Wave | Tasks | Dev Status | QA Status |
|---|---|---|---|

## Escalation Log

| Date | Item | Decision |
|---|---|---|

## Delivery Metrics

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
