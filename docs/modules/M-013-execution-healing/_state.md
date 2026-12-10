---
feature-id: M-013
feature-name: Execution &amp; Healing
pipeline-type: sdlc
status: done
depends-on:
  - M-012
blocked-by: []
created: 2026-12-08T12:05:18Z
last-updated: 2026-12-09T11:44:37Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-08T12:05:18Z
  engineering-solution-designer: 2026-12-09T09:17:31Z
  engineering-qa-engineer-wave-1: 2026-12-09T10:03:55Z
  utility-security-auditor-design: 2026-12-09T10:11:15Z
  engineering-backend-developer-wave-1: 2026-12-09T10:14:14Z
  utility-security-auditor-review: 2026-12-09T11:36:54Z
  engineering-code-reviewer: 2026-12-09T11:40:56Z
  engineering-qa-engineer-wave-2: 2026-12-09T11:40:56Z
  utility-evidence-auditor: 2026-12-09T11:41:43Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-013-execution-healing
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:05:18Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T09:17:30Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T10:33:14Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T10:19:50Z
    handoff-checkpoint: msg_25a50fc6b001iFqIu6ZRv2NvBQ
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T10:14:13Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/dev/05-dev-w1-execution-healing.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T10:21:09Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T11:40:55Z
    validation-receipt:
      candidate:
        revision: b00b5f6fa6a712597f986880065ba03535f326ec
        tree: e2e75a80bdaf3a45943abc7a2d3d50a97425556c38760a1933cdc249a4995e57
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 54882a88a46b87e28951e37106d9b0f6adbba66d6ed7e62030585916d734f76e
        inputs: f48983522f88aa6c53c08e1b0bb6c4ce65fc9ff0303667f19ac085411c13d9ad
        lane: M-013
      stage: utility-security-auditor-review
      session: ses_645f4bf822c2883bc6aec76e7154ce9724378c164c78d89c6d8921f3ee65df18
      seat: security-auditor
      artifact: docs/modules/M-013-execution-healing/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T11:41:01Z
    validation-receipt:
      candidate:
        revision: b00b5f6fa6a712597f986880065ba03535f326ec
        tree: e2e75a80bdaf3a45943abc7a2d3d50a97425556c38760a1933cdc249a4995e57
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 54882a88a46b87e28951e37106d9b0f6adbba66d6ed7e62030585916d734f76e
        inputs: f48983522f88aa6c53c08e1b0bb6c4ce65fc9ff0303667f19ac085411c13d9ad
        lane: M-013
      stage: engineering-code-reviewer
      session: ses_8edf9af3b34b914850f53d063e2a810de11362894e0aa3031edcc9d20a5a31e5
      seat: code-reviewer
      artifact: docs/modules/M-013-execution-healing/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T11:41:42Z
    validation-receipt:
      candidate:
        revision: b00b5f6fa6a712597f986880065ba03535f326ec
        tree: e2e75a80bdaf3a45943abc7a2d3d50a97425556c38760a1933cdc249a4995e57
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 54882a88a46b87e28951e37106d9b0f6adbba66d6ed7e62030585916d734f76e
        inputs: f48983522f88aa6c53c08e1b0bb6c4ce65fc9ff0303667f19ac085411c13d9ad
        lane: M-013
      stage: engineering-qa-engineer-wave-2
      session: ses_92dc34960519e6da0f55a9c794e73cc464f2299223329b701ed2d6df4e969fd7
      seat: qa-engineer
      artifact: docs/modules/M-013-execution-healing/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-013-execution-healing/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T11:44:29Z
    validation-receipt:
      candidate:
        revision: b00b5f6fa6a712597f986880065ba03535f326ec
        tree: e2e75a80bdaf3a45943abc7a2d3d50a97425556c38760a1933cdc249a4995e57
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 54882a88a46b87e28951e37106d9b0f6adbba66d6ed7e62030585916d734f76e
        inputs: f48983522f88aa6c53c08e1b0bb6c4ce65fc9ff0303667f19ac085411c13d9ad
        lane: M-013
      stage: utility-evidence-auditor
      session: ses_258317cd7c2aa67d9ca63a59a90ff13a570487df7e21961e6916105b4292ba12
      seat: evidence-auditor
      artifact: docs/modules/M-013-execution-healing/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 163274028
  cycle-time-start: 2026-12-08T12:05:18Z
  tokens-by-stage:
    engineering-business-analyst: 3540825
    engineering-solution-designer: 5110806
    engineering-qa-engineer-wave-1: 12154590
    utility-security-auditor-design: 3748383
    engineering-backend-developer-wave-1: 19988631
    engineering-qa-engineer-wave-2: 2183531
    utility-security-auditor-review: 1051707
    engineering-code-reviewer: 7165200
    utility-evidence-auditor: 1202572
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0691
    engineering-solution-designer: 0.1221
    engineering-qa-engineer-wave-1: 0.1784
    utility-security-auditor-design: 0.0899
    engineering-backend-developer-wave-1: 0.267
    engineering-qa-engineer-wave-2: 0.0453
    utility-security-auditor-review: 0.0365
    engineering-code-reviewer: 0.128
    utility-evidence-auditor: 0.0323
  cost-usd: 3.0313000000000008
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 3
    utility-security-auditor-review: 3
    engineering-code-reviewer: 3
    utility-evidence-auditor: 3
  first-code-at: 2026-12-09T09:21:00.344Z
  first-code-latency-ms: 76542344
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_f053_verdict_rules.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-1: 1
  engineering-qa-engineer-wave-2: 1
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
  file:docs/modules/M-013-execution-healing/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Campaign & Verdict (M-008 cũ) đã gộp vào M-013 thành F-052/F-053. Nguồn nội dung: nhánh ai-studio/session/ses_dab92c942ffe0LsEeSV1agQ3QF/session (commit 2924a5a08, tip 4a4885640), docs/modules/M-008-campaign-verdict/module-brief.md (BR-1..BR-11, AC-29..AC-41), _features/F-024-campaign-lifecycle/feature-brief.md (AC-29..AC-35), _features/F-025-verdict-and-machine-checks/feature-brief.md (AC-36..AC-41), code services/agent-orchestrator/app/campaigns/{__init__,service,verdict}.py. Brief F-052/F-053 đã scaffold nhưng còn placeholder [CẦN BỔ SUNG] (seat PM không có quyền ghi *-brief.md) — stage BA của M-013 phải điền Description/Acceptance Criteria/Testing Strategy từ nguồn trên. Không chạy stage nào, không claim, không đổi current-stage/stages-queue."
review-rounds:
  utility-security-auditor-design: 2
  engineering-backend-developer-wave-1: 1
  engineering-qa-engineer-wave-2: 1
  utility-security-auditor-review: 2
  engineering-code-reviewer: 1
  utility-evidence-auditor: 1
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-09T10:03:55.170Z
  utility-security-auditor-design: 2026-12-09T10:03:55.170Z
  engineering-backend-developer-wave-1: 2026-12-09T10:03:55.170Z
  engineering-qa-engineer-wave-2: 2026-12-09T11:36:54.865Z
  utility-security-auditor-review: 2026-12-09T11:36:54.865Z
  engineering-code-reviewer: 2026-12-09T11:36:54.865Z
  utility-evidence-auditor: 2026-12-09T11:36:54.865Z
reopened-at: 2026-12-09T11:36:54Z
reopened-reason: stage_rollback via update_state
reopen-resolution:
  reopened-at: 2026-12-09T11:36:54Z
  closed-at: 2026-12-09T11:44:29Z
  re-recorded:
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: b00b5f6fa6a712597f986880065ba03535f326ec
release-close-records:
  docs/intel/knowledge/lesson/m-013-rework.md:
    sha256: 05dc4539d49bae9bb01852eedd37017a128a9f61d4ad4ee4bafcb2f949ad6138
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: a28ef6540cb49a7d067d8bbc0e32c12a9b571207dd05b8a803a34a012613b239
    shared: false
  docs/intel/knowledge/sdlc-run/m-013--230dbb.md:
    sha256: 7a0412703ae0df52d71750b1f871ca3b30c1ade75eef8e84d5a9aa620826bbd0
    shared: false
  docs/modules/M-013-execution-healing/release/10-release-note.md:
    sha256: 9346f88d0716bd687ad3e1e477a70edaf21c462df23dda18e82e159d0659fda1
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: cargo check --workspace --all-targets
        ok: true
        exit_code: 0
      - command: cargo test -p qa-supervisor --test supervisor_lifecycle
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py services/agent-orchestrator/tests/test/acceptance/test_f006_sqlite_schema.py services/agent-orchestrator/tests/test/acceptance/test_f007_repository_sop.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_secret_masker.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test_test_architect.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test_browser_coder.py services/agent-orchestrator/tests/test_evidence_store.py services/agent-orchestrator/tests/test_a11y_snapshot.py services/agent-orchestrator/tests/test_ipc_contract.py services/agent-orchestrator/tests/test_pom_codegen.py services/agent-orchestrator/tests/test_healing_patch_persistence.py services/agent-orchestrator/tests/test_self_healing.py services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_mcp_binding.py services/agent-orchestrator/tests/test/test_explorer_crawler.py services/agent-orchestrator/tests/test/test_explorer_element_model.py services/agent-orchestrator/tests/test/test_explorer_api_capture.py services/agent-orchestrator/tests/test/test_explorer_flow_graph.py services/agent-orchestrator/tests/test/test_explorer_site_model_store.py services/agent-orchestrator/tests/browser/test_mcp_binding_adapter.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_storage.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/acceptance/test_f027_project_lifecycle.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/explorer/test_api_capture_har.py services/agent-orchestrator/tests/explorer/test_crawler_fixture.py services/agent-orchestrator/tests/explorer/test_element_form_fixture.py services/agent-orchestrator/tests/explorer/test_flow_graph_samples.py services/agent-orchestrator/tests/explorer/test_site_model_store.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_f045_runner_healer.py services/agent-orchestrator/tests/test/test_f046_analyzer.py services/agent-orchestrator/tests/test/test_f047_optimizer.py services/agent-orchestrator/tests/test/test_f047_evidence_v2.py services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py services/agent-orchestrator/tests/test/test_f053_verdict_rules.py services/agent-orchestrator/tests/test/test_f053_frozen_oracle.py
        ok: true
        exit_code: 0
      - command: cargo test -p qa-runner-mcp --test checks_http_response
        ok: true
        exit_code: 0
      - command: cargo test -p qa-runner-mcp --test tools_contract
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-013: 0 accepted / 3 cancelled / 0 failed of 13 work item(s), plus 9 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_dc88504a-37dc-4e8e-a63a-19665bec407a) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Execution &amp; Healing

## Business Goal

Nối vòng chạy thật: RunnerHealer chạy suite và chỉ đề xuất patch sau approval, Analyzer tách lỗi sản phẩm khỏi lỗi locator kèm bằng chứng, evidence bundle v2 có trace/video/screenshot và báo cáo HTML tự chứa.

## Stage Progress

- Intake: Ready for BA (2026-12-08)
- engineering-business-analyst: Pass (2026-12-09)
- engineering-solution-designer: Pass (2026-12-09)
- engineering-qa-engineer-wave-1: Pass (2026-12-09)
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
| First-code latency | 76542344 ms (1276 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-09T09:21:00.344Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_f053_verdict_rules.py |
