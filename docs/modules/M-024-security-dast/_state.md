---
feature-id: M-024
feature-name: Web Security Testing (DAST)
pipeline-type: sdlc
status: done
depends-on:
  - M-010
  - M-013
  - M-015
  - M-009
  - M-003
blocked-by: []
created: 2026-12-19T02:49:19Z
last-updated: 2026-12-21T02:06:17Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:19Z
  engineering-solution-designer: 2026-12-21T01:16:47Z
  engineering-qa-engineer-wave-1: 2026-12-21T01:39:56Z
  utility-security-auditor-design: 2026-12-21T01:21:15Z
  engineering-backend-developer-wave-1: 2026-12-21T01:41:44Z
  engineering-qa-engineer-wave-2: 2026-12-21T01:44:27Z
  utility-security-auditor-review: 2026-12-21T01:44:27Z
  engineering-code-reviewer: 2026-12-21T01:44:27Z
  utility-evidence-auditor: 2026-12-21T02:00:30Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-024-security-dast
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:19Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:16:47Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:21:15Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:22:52Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:41:44Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/dev/05-dev-w1-security-dast.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T01:56:53Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:00:22Z
    validation-receipt:
      candidate:
        revision: 5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8
        tree: 26c2767d2218b328482b0c18ba62cba6e0381ae907ec4a045dfccca7b6325c36
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: 7c613cc665b22f59c369d178b3e36467222dc30cd88c9918ff618cb17e73eba7
        lane: M-024
      stage: engineering-qa-engineer-wave-2
      session: ses_38560200f8ec77594a4efb4d202cb66acb60d3c2ee6c0f1ac9726f368efca5a4
      seat: qa-engineer
      artifact: docs/modules/M-024-security-dast/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:00:26Z
    validation-receipt:
      candidate:
        revision: 5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8
        tree: 26c2767d2218b328482b0c18ba62cba6e0381ae907ec4a045dfccca7b6325c36
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: 7c613cc665b22f59c369d178b3e36467222dc30cd88c9918ff618cb17e73eba7
        lane: M-024
      stage: engineering-code-reviewer
      session: ses_9095d4acc734fd5f09b2ea9ad8aa9a376b8620bc1d9ad7da73735279ab1e8513
      seat: code-reviewer
      artifact: docs/modules/M-024-security-dast/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:00:30Z
    validation-receipt:
      candidate:
        revision: 5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8
        tree: 26c2767d2218b328482b0c18ba62cba6e0381ae907ec4a045dfccca7b6325c36
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: 7c613cc665b22f59c369d178b3e36467222dc30cd88c9918ff618cb17e73eba7
        lane: M-024
      stage: utility-security-auditor-review
      session: ses_ebda4f0ea12545e99b848c7618a3cc326105ef580b257b0d8601688535b04c74
      seat: security-auditor
      artifact: docs/modules/M-024-security-dast/security/06-security-review.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-024-security-dast/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:05:56Z
    validation-receipt:
      candidate:
        revision: 5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8
        tree: 26c2767d2218b328482b0c18ba62cba6e0381ae907ec4a045dfccca7b6325c36
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: 7c613cc665b22f59c369d178b3e36467222dc30cd88c9918ff618cb17e73eba7
        lane: M-024
      stage: utility-evidence-auditor
      session: ses_ad0f9fcd4345b15587e3978888f1266d9acffca2271d01b5b7b7106ea7a44d67
      seat: evidence-auditor
      artifact: docs/modules/M-024-security-dast/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 50270342
  cycle-time-start: 2026-12-19T02:49:19Z
  tokens-by-stage:
    engineering-business-analyst: 3008282
    engineering-solution-designer: 2005556
    utility-security-auditor-design: 355217
    engineering-qa-engineer-wave-1: 8634397
    engineering-backend-developer-wave-1: 8634401
    engineering-qa-engineer-wave-2: 434151
    engineering-code-reviewer: 954510
    utility-security-auditor-review: 1763601
    utility-evidence-auditor: 1546660
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1028
    engineering-solution-designer: 0.0763
    utility-security-auditor-design: 0.0231
    engineering-qa-engineer-wave-1: 0.1855
    engineering-backend-developer-wave-1: 0.1644
    engineering-qa-engineer-wave-2: 0.0095
    engineering-code-reviewer: 0.0314
    utility-security-auditor-review: 0.0504
    utility-evidence-auditor: 0.0474
  cost-usd: 1.1678000000000002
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
    engineering-solution-designer: 3
    utility-security-auditor-design: 3
    engineering-qa-engineer-wave-1: 4
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 4
    engineering-code-reviewer: 4
    utility-security-auditor-review: 4
    utility-evidence-auditor: 3
  first-code-at: 2026-12-21T01:20:14.847Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py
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
  file:docs/modules/M-024-security-dast/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-21T01:39:56.165Z
release-revision: 0ea35fa684ffe01adabad1f704adbce6fbc482bc
release-close-records:
  docs/intel/knowledge/lesson/m-024-rework.md:
    sha256: fe238d9b39db50d65314728274f58b2d04498ee241f65098eb5d581c1a84818c
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: abbc2fbcab8854fabd2e900c3cc4c75a5ab7bb415817047b400b05d3594f7117
    shared: false
  docs/intel/knowledge/sdlc-run/m-024--fe2ba4.md:
    sha256: c4a3f42021db6dfdd4d49926a2e2c485a44a3367327932efbd270d4f7d846a00
    shared: false
  docs/modules/M-024-security-dast/release/10-release-note.md:
    sha256: 0356617c6f1657dcda834968dafcf34fbce638c2782794fecec55d165d4a8f05
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py services/agent-orchestrator/tests/test/test_passive_finding_engine.py services/agent-orchestrator/tests/test/test_finding_gate_evidence.py services/agent-orchestrator/tests/test/test_active_scan_adapter.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_migration_ladder_projects.py services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py services/agent-orchestrator/tests/test/test_campaign_evidence_root_binding.py services/agent-orchestrator/tests/test/test_f047_evidence_v2.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-024: 2 accepted / 1 cancelled / 1 failed of 11 work item(s), plus 6 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_8fd49dda-1fff-4661-80a1-e85823bf5802) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Web Security Testing (DAST)

## Business Goal

Kiểm thử bảo mật web (DAST) thụ động trước: scan scopes include/exclude + opt-in, engine finding thụ động trên api_ops/network (severity × confidence, dedupe), cổng verdict theo fail_on + evidence scan_report, adapter active opt-in kép khoá tới P7.4. Không nhúng proxy MITM/engine, không copy Open Suite (AGPL — chỉ học mẫu D-10); mặc định security.scan.enabled=false, security.scan.active_enabled=false.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)
- utility-evidence-auditor: Pass (2026-12-21)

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
