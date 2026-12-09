---
feature-id: M-012
feature-name: Account &amp; Test Data
pipeline-type: sdlc
status: done
depends-on:
  - M-011
blocked-by: []
created: 2026-12-08T12:05:05Z
last-updated: 2026-12-09T09:10:34Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-08T12:05:05Z
  engineering-solution-designer: 2026-12-09T07:49:51Z
  engineering-qa-engineer-wave-1: 2026-12-09T07:49:51Z
  utility-security-auditor-design: 2026-12-09T08:20:22Z
  engineering-backend-developer-wave-1: 2026-12-09T08:22:41Z
  utility-security-auditor-review: 2026-12-09T09:07:44Z
  engineering-code-reviewer: 2026-12-09T09:08:28Z
  engineering-qa-engineer-wave-2: 2026-12-09T09:08:28Z
  utility-evidence-auditor: 2026-12-09T09:09:40Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-012-account-test-data
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:05:05Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T07:49:51Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:02:19Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:20:22Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:22:41Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/dev/05-dev-w1-account-test-data.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:50:40Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T09:08:27Z
    validation-receipt:
      candidate:
        revision: 428532f80db92eaf845de20e0e9165894aa81bb8
        tree: cd829b8e9da325f94915cb9390d0912feafdf6e9d419b9e13e1c8faced0b0521
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: b5e306bd8db3dc0cdbe2061049012580e4fc542d436505c80f0d35d2346913f1
        inputs: bc3e58d19220e4bbd51e35a5a4cfa87aa4cb4c397af42e4585b551d089291ae5
        lane: M-012
      stage: utility-security-auditor-review
      session: ses_b48e2fc60b761c8934b403b15806c4b30d3d7c7fa1768aec85ce3d3862da7b87
      seat: security-auditor
      artifact: docs/modules/M-012-account-test-data/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T09:09:22Z
    validation-receipt:
      candidate:
        revision: 428532f80db92eaf845de20e0e9165894aa81bb8
        tree: cd829b8e9da325f94915cb9390d0912feafdf6e9d419b9e13e1c8faced0b0521
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: b5e306bd8db3dc0cdbe2061049012580e4fc542d436505c80f0d35d2346913f1
        inputs: bc3e58d19220e4bbd51e35a5a4cfa87aa4cb4c397af42e4585b551d089291ae5
        lane: M-012
      stage: engineering-code-reviewer
      session: ses_a13bd21aa46f450678caf3d683b4311155e77ef47dfa43d44bb7be87261abc50
      seat: code-reviewer
      artifact: docs/modules/M-012-account-test-data/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T09:09:40Z
    validation-receipt:
      candidate:
        revision: 428532f80db92eaf845de20e0e9165894aa81bb8
        tree: cd829b8e9da325f94915cb9390d0912feafdf6e9d419b9e13e1c8faced0b0521
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: b5e306bd8db3dc0cdbe2061049012580e4fc542d436505c80f0d35d2346913f1
        inputs: bc3e58d19220e4bbd51e35a5a4cfa87aa4cb4c397af42e4585b551d089291ae5
        lane: M-012
      stage: engineering-qa-engineer-wave-2
      session: ses_089db7adb56a3168c2540ea2030fdb0588dc5443607e8bb6491c77a8508df196
      seat: qa-engineer
      artifact: docs/modules/M-012-account-test-data/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T09:10:30Z
    validation-receipt:
      candidate:
        revision: 428532f80db92eaf845de20e0e9165894aa81bb8
        tree: cd829b8e9da325f94915cb9390d0912feafdf6e9d419b9e13e1c8faced0b0521
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: b5e306bd8db3dc0cdbe2061049012580e4fc542d436505c80f0d35d2346913f1
        inputs: bc3e58d19220e4bbd51e35a5a4cfa87aa4cb4c397af42e4585b551d089291ae5
        lane: M-012
      stage: utility-evidence-auditor
      session: ses_c3cac655419110891e58a48446a4f025863ec32be7643f2e697f7374b76ca68d
      seat: evidence-auditor
      artifact: docs/modules/M-012-account-test-data/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 105139780
  cycle-time-start: 2026-12-08T12:05:05Z
  tokens-by-stage:
    engineering-business-analyst: 1284557
    engineering-qa-engineer-wave-1: 3016191
    engineering-solution-designer: 2919408
    utility-security-auditor-design: 836006
    engineering-backend-developer-wave-1: 14707555
    engineering-qa-engineer-wave-2: 8971383
    utility-security-auditor-review: 1518642
    engineering-code-reviewer: 4137766
    utility-evidence-auditor: 2975776
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0398
    engineering-qa-engineer-wave-1: 0.0889
    engineering-solution-designer: 0.0713
    utility-security-auditor-design: 0.0294
    engineering-backend-developer-wave-1: 0.1846
    engineering-qa-engineer-wave-2: 0.1483
    utility-security-auditor-review: 0.0555
    engineering-code-reviewer: 0.0961
    utility-evidence-auditor: 0.0658
  cost-usd: 1.8523000000000003
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 1
    utility-security-auditor-review: 2
    engineering-code-reviewer: 2
    utility-evidence-auditor: 1
  first-code-at: 2026-12-09T07:54:30.259Z
  first-code-latency-ms: 71365259
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_data_contract.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 2
  utility-security-auditor-review: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-012-account-test-data/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Registered proposed from LANE-1796731181134-eda8 (P3). current-stage=engineering-business-analyst and stage-starts are ai-kit-scaffold's entry-stage stamp, not a stage that ran: no BA brief, no verdict, no claim. Feature briefs still carry scaffold placeholders until the BA stage runs."
review-rounds:
  utility-security-auditor-review: 1
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 1
  utility-evidence-auditor: 1
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-09T09:07:44.909Z
  utility-evidence-auditor: 2026-12-09T09:07:44.909Z
  utility-security-auditor-review: 2026-12-09T09:07:44.909Z
  engineering-code-reviewer: 2026-12-09T09:07:44.909Z
reopened-at: 2026-12-09T09:07:44Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-09T09:07:44Z
  closed-at: 2026-12-09T09:10:30Z
  re-recorded:
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: 428532f80db92eaf845de20e0e9165894aa81bb8
release-close-records:
  docs/intel/knowledge/lesson/m-012-rework.md:
    sha256: 07045498679ec3d3d26af986c9308432efabdb7e5b1d0ee81cdca84f38b2f8d1
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 4e0ec3d30ea4dfda23d960ce0ac52228bcdbda357b82fec82a499a8a7f330da2
    shared: false
  docs/intel/knowledge/sdlc-run/m-009--9f0529.md:
    sha256: 8e732c0f9bf79ddb095dcc9069270e8043bfda7474d0147c0a9d38982ef5ab75
    shared: false
  docs/intel/knowledge/sdlc-run/m-012--faa7eb.md:
    sha256: c0efd64997c83ccef7dc54593748e84b51ac16e87a6d1e913720935ff0aa6f0c
    shared: false
  docs/modules/M-012-account-test-data/release/10-release-note.md:
    sha256: df1d44aaef29318e703bf5ea4844ee0c6e287f9f7771f7dd835d3b7c726ef027
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_data_contract.py services/agent-orchestrator/tests/test/test_data_providers.py services/agent-orchestrator/tests/test/test_account_lease.py services/agent-orchestrator/tests/test/test_secret_ref_scan.py services/agent-orchestrator/tests/test/test_account_revoke.py services/agent-orchestrator/tests/test_evidence_store.py services/agent-orchestrator/tests/test/test_scan_chunks.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-012: 0 accepted / 1 cancelled / 0 failed of 11 work item(s), plus 9 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_063eb621-98df-4ac6-a07b-2253c22e75ae) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Account &amp; Test Data

## Business Goal

Tách dữ liệu khỏi kịch bản: persona/account/lease và 4 provider dữ liệu chuẩn hoá, kèm secret-ref để DB và evidence không bao giờ chứa bí mật thô; 20 worker song song không cấp trùng lease.

## Stage Progress

- Intake: Ready for BA (2026-12-08)
- engineering-business-analyst: Pass (2026-12-09)
- engineering-qa-engineer-wave-1: Pass (2026-12-09)
- engineering-solution-designer: Pass (2026-12-09)
- utility-security-auditor-design: Pass (2026-12-09)
- engineering-backend-developer-wave-1: Pass (2026-12-09)
- utility-security-auditor-review: Pass (2026-12-09)
- engineering-code-reviewer: Pass (2026-12-09)
- engineering-qa-engineer-wave-2: Pass (2026-12-09)
- utility-evidence-auditor: Pass (2026-12-09)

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
| First-code latency | 71365259 ms (1189 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-09T07:54:30.259Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_data_contract.py |
