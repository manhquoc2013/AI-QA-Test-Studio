---
feature-id: M-035
feature-name: Self-Learning Harness
pipeline-type: sdlc
status: done
depends-on:
  - M-011
  - M-013
  - M-030
blocked-by: []
created: 2026-12-22T08:58:53Z
last-updated: 2026-12-23T08:26:07Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:53Z
  engineering-solution-designer: 2026-12-23T01:52:22Z
  engineering-qa-engineer-wave-1: 2026-12-23T01:52:22Z
  engineering-backend-developer-wave-1: 2026-12-23T05:08:52Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:19:26Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-035-self-learning
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T08:58:53Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T01:52:22Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:29:37Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:02:09Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/dev/05-dev-w1-m035-core-gap.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:07:19Z
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:25:34Z
    validation-receipt:
      candidate:
        revision: 5d83030ee2bee74c837350bdc3ee2ef88faa09ae
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: e824005e14606f4dbae23a8495254ce53cca50ec4ed90f711cfdafcabf240c03
        inputs: 88e022264ab547737798c62214c023c786bd1e2ca61a11b6135575c51cf0840a
        lane: M-035
      stage: engineering-code-reviewer
      session: ses_74d142973d50547521bfbaf0282baf4c9435a8f07a4e62c226cbf4d61ac4c922
      seat: code-reviewer
      artifact: docs/modules/M-035-self-learning/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-035-self-learning/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T08:25:56Z
    validation-receipt:
      candidate:
        revision: 5d83030ee2bee74c837350bdc3ee2ef88faa09ae
        tree: 54d2793680a90c41bfd45fe8d365948c7d3505fd18206a0029074f9e50aeb43f
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 97c3956bdadadde776f6caf536066ae15bc9187287d3e2ad2ba53d07a34b3cb1
        inputs: 8d74320b3ab294be835567bd326f79f9a6a08ce0a18f5f277bdf696be70a8b8e
        lane: M-035
      stage: engineering-qa-engineer-wave-2
      session: ses_df624a7b94ea346c8f1f6df2d4c50a9de7af7895317f694cd26d863498bf5eeb
      seat: qa-engineer
      artifact: docs/modules/M-035-self-learning/qa/07-qa-report-w2.md
kpi:
  tokens-total: 63544973
  cycle-time-start: 2026-12-22T08:58:53Z
  tokens-by-stage:
    engineering-business-analyst: 3357226
    engineering-solution-designer: 2766606
    engineering-qa-engineer-wave-1: 7202670
    engineering-backend-developer-wave-1: 1433997
    engineering-qa-engineer-wave-2: 935422
    engineering-code-reviewer: 1357846
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 4
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0939
    engineering-solution-designer: 0.0692
    engineering-qa-engineer-wave-1: 0.1665
    engineering-backend-developer-wave-1: 0.0357
    engineering-qa-engineer-wave-2: 0.0314
    engineering-code-reviewer: 0.0373
  cost-usd: 1.6576
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 2
    engineering-code-reviewer: 2
  first-code-at: 2026-12-23T02:52:15.999Z
  first-code-latency-ms: 64402999
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/learning_oracle_support.py
  first-code-advisory-shown: true
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-backend-developer-wave-1: 3
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-035-self-learning/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-backend-developer-wave-1: 2026-12-23T05:08:52.882Z
  engineering-qa-engineer-wave-2: 2026-12-23T08:19:26.308Z
  engineering-code-reviewer: 2026-12-23T08:19:26.308Z
review-rounds:
  engineering-qa-engineer-wave-2: 8
  engineering-code-reviewer: 6
deferred-defects:
  - stage: engineering-qa-engineer-wave-2
    code: SEAT_MUTATION_SHADOW
    description: "\"[seat-mutation] Pass not accepted: 1 tracked file(s) that this seat's `edit` permission denies changed while its own shell commands ran (`docs/intel/_run-claim.json`) ... no writer could be attributed ... charged to this seat and a verifier cannot certify a tree it may have altered itself; this result does not count as a Pass\" plus a shadow charge on M-032 F-108/F-109 _evidence.json. Machine/harness refusal in the shared worktree; no product or oracle defect (report holds Pass on the merits: 38/38 on 1159ff4fd, ruff exit 0, check_layers OK). Next action: lane/tooling owner to attribute the docs/intel metadata writer or isolate the shared tree so QA wave-2 Pass can be re-certified without re-running the battery."
    check: "engineering-qa-engineer-wave-2 Pass emission gate (seat-mutation check on docs/intel/_run-claim.json during shell commands) refused; product checks all green on 1159ff4fd: six-file pytest 38/38, ruff exit 0, check_layers OK"
    task_id: ses_63b1256074f71927ff5db3b8071c0da21bfa218aaa7804308813e074f4858e28
    deferred_by: ses_074d95c40ffb52fa5eeff521377ce64de6b3c0cbbd4c06e79c71100bd1aab044
    at: 2026-12-23T08:17:52Z
  - stage: engineering-code-reviewer
    code: SEAT_MUTATION_SHADOW
    description: "[seat-mutation] Pass not accepted: 3 tracked file(s) in the SHARED tree changed while this seat's command ran inside its isolated view (`docs/intel/_run-claim.json`, M-032 reviewer/security reports) ... charged to this seat (mode=shadow). Harness-level shared-tree refusal with no attributable product writer; no product defect. Report carries Pass on the merits at revision 1159ff4fd. Next action: defer as a known harness defect (software-project-manager) and proceed to release with the Pass-on-the-merits review report and QA wave-2 Pass."
    task_id: ses_1974aa722bbb0a29938f5016ccc304a614ae310901ad18dbd867f5e1d01dab0b
    deferred_by: ses_074d95c40ffb52fa5eeff521377ce64de6b3c0cbbd4c06e79c71100bd1aab044
    at: 2026-12-23T08:18:33Z
reopened-at: 2026-12-23T08:19:26Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-23T08:19:26Z
  closed-at: 2026-12-23T08:25:56Z
  re-recorded:
    - "engineering-code-reviewer: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
release-revision: c90af6b57e1d31de1bc92a982bff4a4fdd60163e
release-close-records:
  docs/intel/knowledge/lesson/m-035-rework.md:
    sha256: 7bc05b2a371311e39a68c7a03b6eae4035e8df61f0d9206f61553893978d6949
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: f7b65ce093f7d6723e2cb472e4d33425daff37bfc22f9eaf095dd546fbddc3a5
    shared: false
  docs/intel/knowledge/sdlc-run/m-032--0e7979.md:
    sha256: e43f3df527b91714d4f376f3c6c9e83cd15b4acf9df2aebffaad89cb8e55ae7e
    shared: false
  docs/intel/knowledge/sdlc-run/m-016--4671c2.md:
    sha256: 3756dc1db6cf1962c748417316a2464c10812d14f1741383ef464c19d8cc8c3b
    shared: false
  docs/intel/knowledge/sdlc-run/m-011--790d31.md:
    sha256: ac60f36476f6f4afa633262c6875e4b1cf997446eee4b02b16d9b3fb12977607
    shared: false
  docs/intel/knowledge/sdlc-run/m-035--f20f2e.md:
    sha256: 794b5d8f743295b78fa450796d458f7dfd1bc4b63df7cd0a5ae0f204986f88d8
    shared: false
  docs/modules/M-035-self-learning/release/10-release-note.md:
    sha256: bd939653e6591638cf61f226cf79932ed302b4d7bf4f804455e64ab761448a8f
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_f114_coverage_gap_synthesis.py services/agent-orchestrator/tests/test/test_f115_misunderstanding_detector.py services/agent-orchestrator/tests/test/test_f116_recurrent_failure_optimizer.py services/agent-orchestrator/tests/test/test_learning_core_slice.py services/agent-orchestrator/tests/test/test_learning_misunderstanding_slice.py services/agent-orchestrator/tests/test/test_learning_recurrent_slice.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-035: 1 accepted / 8 cancelled / 0 failed of 14 work item(s), plus 4 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_2cc75c0c-2e98-495e-b6c5-7614d74e4cd7) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Self-Learning Harness

## Business Goal

Harness tự học/tự tối ưu: đóng vòng coverage MISSING → tự sinh case bù; phát hiện hiểu sai vấn đề bằng Evaluator dùng model khác model sinh; tối ưu lỗi lặp (locator/logic/data) — đóng khoảng trống mục tiêu 6.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Pass (2026-12-23)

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

| Metric | Value |
|---|---|
| First-code latency | 64402999 ms (1073 min) |
| Class target | 45 min (C3) |
| Verdict | EXCEEDS target |
| First-code at | 2026-12-23T02:52:15.999Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/learning_oracle_support.py |
