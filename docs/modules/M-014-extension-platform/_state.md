---
feature-id: M-014
feature-name: Extension Platform
pipeline-type: sdlc
status: done
depends-on:
  - M-011
  - M-013
blocked-by: []
created: 2026-12-08T12:05:32Z
last-updated: 2026-12-09T13:12:15Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-08T12:05:32Z
  engineering-solution-designer: 2026-12-09T11:50:35Z
  engineering-qa-engineer-wave-1: 2026-12-09T11:50:35Z
  utility-security-auditor-design: 2026-12-09T12:11:46Z
  engineering-backend-developer-wave-1: 2026-12-09T12:20:25Z
  engineering-qa-engineer-wave-2: 2026-12-09T12:27:25Z
  utility-security-auditor-review: 2026-12-09T12:27:25Z
  engineering-code-reviewer: 2026-12-09T12:27:25Z
  utility-evidence-auditor: 2026-12-09T13:08:26Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-014-extension-platform
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:05:32Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T12:00:59Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T12:11:49Z
    handoff-checkpoint: msg_25ab763a90010R7Iv0ogGFzqsh
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T12:13:52Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T12:20:25Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/dev/05-dev-w1-extension-platform.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T13:02:35Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T13:06:03Z
    validation-receipt:
      candidate:
        revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
        tree: 1e1a14c1a6e9fa96e286334958645bb812a5161d0b3f0eef2a54a31626b356d4
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a620d5bccdf88c6672a5d00a7d96baacf5c134ace051ae14451b47aabe1ce681
        inputs: 6844d34bc69a74bfa304b55510f863aa294ced63528cc154c4cbe0f1151514f5
        lane: M-014
      stage: engineering-qa-engineer-wave-2
      session: ses_490b405bc169cc95dde7a9043870bfac1bbccf51beec1af970c9aaf0ca9c87d5
      seat: qa-engineer
      artifact: docs/modules/M-014-extension-platform/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T13:08:23Z
    validation-receipt:
      candidate:
        revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
        tree: 1e1a14c1a6e9fa96e286334958645bb812a5161d0b3f0eef2a54a31626b356d4
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a620d5bccdf88c6672a5d00a7d96baacf5c134ace051ae14451b47aabe1ce681
        inputs: 6844d34bc69a74bfa304b55510f863aa294ced63528cc154c4cbe0f1151514f5
        lane: M-014
      stage: utility-security-auditor-review
      session: ses_3daa2e7146062c06c4643f50deba68f13b10a9dc5f71a516284a384c22197731
      seat: security-auditor
      artifact: docs/modules/M-014-extension-platform/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T13:08:26Z
    validation-receipt:
      candidate:
        revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
        tree: 1e1a14c1a6e9fa96e286334958645bb812a5161d0b3f0eef2a54a31626b356d4
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a620d5bccdf88c6672a5d00a7d96baacf5c134ace051ae14451b47aabe1ce681
        inputs: 6844d34bc69a74bfa304b55510f863aa294ced63528cc154c4cbe0f1151514f5
        lane: M-014
      stage: engineering-code-reviewer
      session: ses_fae1d9a22f9bb2eaab5c20e47889d1bac3abbebe0c96d748f37e7fd52655e9a1
      seat: code-reviewer
      artifact: docs/modules/M-014-extension-platform/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-014-extension-platform/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T13:11:40Z
    validation-receipt:
      candidate:
        revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
        tree: 1e1a14c1a6e9fa96e286334958645bb812a5161d0b3f0eef2a54a31626b356d4
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a620d5bccdf88c6672a5d00a7d96baacf5c134ace051ae14451b47aabe1ce681
        inputs: 6844d34bc69a74bfa304b55510f863aa294ced63528cc154c4cbe0f1151514f5
        lane: M-014
      stage: utility-evidence-auditor
      session: ses_899dedab9022709e7de084fe1b06631955ae4e5efe898b2a80be6f2911d24637
      seat: evidence-auditor
      artifact: docs/modules/M-014-extension-platform/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 39757934
  cycle-time-start: 2026-12-08T12:05:32Z
  tokens-by-stage:
    engineering-business-analyst: 2451225
    engineering-solution-designer: 4534582
    utility-security-auditor-design: 1865337
    engineering-qa-engineer-wave-1: 3550013
    engineering-backend-developer-wave-1: 344360
    engineering-qa-engineer-wave-2: 1332712
    utility-security-auditor-review: 679504
    engineering-code-reviewer: 1066996
    utility-evidence-auditor: 1471675
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0559
    engineering-solution-designer: 0.0997
    utility-security-auditor-design: 0.0654
    engineering-qa-engineer-wave-1: 0.0954
    engineering-backend-developer-wave-1: 0.0071
    engineering-qa-engineer-wave-2: 0.0296
    utility-security-auditor-review: 0.0185
    engineering-code-reviewer: 0.0264
    utility-evidence-auditor: 0.0388
  cost-usd: 0.9967000000000001
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 6
    engineering-qa-engineer-wave-2: 4
    utility-security-auditor-review: 5
    engineering-code-reviewer: 5
    utility-evidence-auditor: 3
  first-code-at: 2026-12-09T12:16:30.473Z
  first-code-latency-ms: 87058473
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_ext_manifest.py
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
  file:docs/modules/M-014-extension-platform/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Registered proposed from LANE-1796731181134-eda8 (P5). current-stage=engineering-business-analyst and stage-starts are ai-kit-scaffold's entry-stage stamp, not a stage that ran: no BA brief, no verdict, no claim. Feature briefs still carry scaffold placeholders until the BA stage runs."
review-rounds:
  engineering-solution-designer: 2
  utility-security-auditor-design: 1
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-09T13:02:37.916Z
release-revision: 1d9a6dd2073c2a3c3fe5883fdc7109a86cafa66a
release-close-records:
  docs/intel/knowledge/lesson/m-014-rework.md:
    sha256: a2d4256ab1ad45e70b7337867f02e52fe18395b74b7da2aef3b6fdd1402e0ebe
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 199e20d9c17bee563182566a04d16503e7002a31e29e36eff3e551e7728821aa
    shared: false
  docs/intel/knowledge/sdlc-run/m-014--3b2485.md:
    sha256: 5afd3d04cfabebf00626a6154fe8ec258f8c820e67b24093d209b0549b78bb1a
    shared: false
  docs/modules/M-014-extension-platform/release/10-release-note.md:
    sha256: fa420d26654056e4ff6de79113ee832822d1096bedfd6821600e223bf773835d
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_ext_manifest.py services/agent-orchestrator/tests/test/test_ext_loader.py services/agent-orchestrator/tests/test/test_ext_permissions.py services/agent-orchestrator/tests/test/test_ext_audit.py services/agent-orchestrator/tests/test/test_ext_migration_v4.py services/agent-orchestrator/tests/test/test_ext_rule_engine.py services/agent-orchestrator/tests/test/test_ext_skill_registry.py services/agent-orchestrator/tests/test/test_ext_mcp_registry.py services/agent-orchestrator/tests/test/test_ext_hooks.py services/agent-orchestrator/tests/test/test_ext_builtin_samples.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-014: 3 accepted / 2 cancelled / 2 failed of 14 work item(s), plus 6 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_2a5397a9-9827-4db8-aa75-2bf9a72be8d4) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Extension Platform

## Business Goal

Mở rộng sản phẩm bằng .qa/extensions/ (rules, skills, MCP registry) với thứ tự nạp builtin &lt; workspace &lt; project, permission fs/network và audit append-only; plugin sai schema bị từ chối trước khi vào pipeline.

## Stage Progress

- Intake: Ready for BA (2026-12-08)
- engineering-business-analyst: Pass (2026-12-09)
- engineering-solution-designer: Pass (2026-12-09)
- utility-security-auditor-design: Pass (2026-12-09)
- engineering-qa-engineer-wave-1: Pass (2026-12-09)
- engineering-backend-developer-wave-1: Pass (2026-12-09)
- engineering-qa-engineer-wave-2: Pass (2026-12-09)
- utility-security-auditor-review: Pass (2026-12-09)
- engineering-code-reviewer: Pass (2026-12-09)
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
| First-code latency | 87058473 ms (1451 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-09T12:16:30.473Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_ext_manifest.py |
