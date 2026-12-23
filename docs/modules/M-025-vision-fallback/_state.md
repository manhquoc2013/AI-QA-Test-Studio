---
feature-id: M-025
feature-name: Vision Locator Fallback
pipeline-type: sdlc
status: done
depends-on:
  - M-006
  - M-003
  - M-004
  - M-013
  - M-015
blocked-by: []
created: 2026-12-19T02:49:27Z
last-updated: 2026-12-23T10:02:03Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:27Z
  engineering-solution-designer: 2026-12-21T02:15:53Z
  engineering-qa-engineer-wave-1: 2026-12-21T02:36:58Z
  engineering-backend-developer-wave-1: 2026-12-21T02:37:36Z
  engineering-qa-engineer-wave-2: 2026-12-21T02:52:19Z
  engineering-code-reviewer: 2026-12-21T02:54:39Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-025-vision-fallback
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:27Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:15:51Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:22:25Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:37:35Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/dev/05-dev-w1-vision-fallback.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:37:59Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:54:38Z
    validation-receipt:
      candidate:
        revision: 09ba795411f6176d3e96e450abd5589e99fc598c
        tree: 72cefdffae0e8aabcbd08a4f868ca3a45f5cc6d201c77c3dc75cd6fa267308a2
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 722a1447d6de385277646bc555ca610cfeac2009e96d1fe4ab113d8a35b077b5
        inputs: cc61fc7d1d5752482501e4d40e8438e7e9916e98935a868dac867c27d9c2c5ad
        lane: M-025
      stage: engineering-qa-engineer-wave-2
      session: ses_2eb7df13fd90f1268b8d17ef83070ad0e9b0083a72937ff76886941f553ef67e
      seat: qa-engineer
      artifact: docs/modules/M-025-vision-fallback/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-025-vision-fallback/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:55:22Z
    validation-receipt:
      candidate:
        revision: 09ba795411f6176d3e96e450abd5589e99fc598c
        tree: 72cefdffae0e8aabcbd08a4f868ca3a45f5cc6d201c77c3dc75cd6fa267308a2
        locks: 5a1e944c26cf0b2f001f716374155e5d318e0d1caede9be030d8255f5ef572c7
        gates: 722a1447d6de385277646bc555ca610cfeac2009e96d1fe4ab113d8a35b077b5
        inputs: cc61fc7d1d5752482501e4d40e8438e7e9916e98935a868dac867c27d9c2c5ad
        lane: M-025
      stage: engineering-code-reviewer
      session: ses_b2b11c98ac92aaed4b471d6a6cc204f8e0197adfd617e7f0ea70faeded30b076
      seat: code-reviewer
      artifact: docs/modules/M-025-vision-fallback/reviewer/08-review-report.md
kpi:
  tokens-total: 158843826
  cycle-time-start: 2026-12-19T02:49:27Z
  tokens-by-stage:
    engineering-business-analyst: 3439864
    engineering-solution-designer: 1618616
    engineering-qa-engineer-wave-1: 3364960
    engineering-backend-developer-wave-1: 14184947
    engineering-qa-engineer-wave-2: 1201797
    engineering-code-reviewer: 3984283
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0838
    engineering-solution-designer: 0.0551
    engineering-qa-engineer-wave-1: 0.1134
    engineering-backend-developer-wave-1: 0.2555
    engineering-qa-engineer-wave-2: 0.0288
    engineering-code-reviewer: 0.0838
  cost-usd: 3.1915999999999998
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
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 1
    engineering-code-reviewer: 1
  first-code-at: 2026-12-21T02:22:32.840Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/vision_oracle_support.py
  first-code-latency-ms: 348473176
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-1: 1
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
  file:docs/modules/M-025-vision-fallback/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-21T02:36:58.352Z
  engineering-qa-engineer-wave-2: 2026-12-21T02:52:19.769Z
release-revision: 09ba795411f6176d3e96e450abd5589e99fc598c
release-close-records:
  docs/intel/knowledge/lesson/m-025-rework.md:
    sha256: 7899fbe91c8d1ef6ce32c28e7932074d4bb1691b77a07826a027132bd8b8d4d1
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 1d37928e04b51e3c3296c728cfa322d452efc154474e4cc9351a5b8e9a61275b
    shared: false
  docs/intel/knowledge/sdlc-run/m-025--c1fece.md:
    sha256: 8d5e67b20b3484574ae7787cc0d9d1d34b9609feccf9d3e06b1369e5e2facdf4
    shared: false
  docs/modules/M-025-vision-fallback/release/10-release-note.md:
    sha256: ab60170481bd6b5a2cc814954263506b5e652385a6c08912a916585af0ce58da
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_vision_policy_budget.py services/agent-orchestrator/tests/test/test_vision_redacted_capture.py services/agent-orchestrator/tests/test/test_vision_zero_leak.py services/agent-orchestrator/tests/test/test_vision_grounding_guard.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_compression_zero_leak.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_resolve.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test_self_healing.py services/agent-orchestrator/tests/test_healing_patch_persistence.py services/agent-orchestrator/tests/test/test_f045_runner_healer.py services/agent-orchestrator/tests/test/test_llm_factory.py services/agent-orchestrator/tests/test/test_mcp_tool_calling.py services/agent-orchestrator/tests/test/test_tool_call_wiring.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_runner_healer_vision_hook.py services/agent-orchestrator/tests/test/test_f045_runner_healer.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-025: 0 accepted / 2 cancelled / 1 failed of 9 work item(s), plus 5 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_d1db1e33-d704-47d7-8f8a-7dacbe85d45c) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Vision Locator Fallback

## Business Goal

Fallback định vị phần tử bằng thị giác: policy + kill switch + trần gọi (vision.enabled=false mặc định, max_calls_per_run/step), chụp ảnh đã redact + adapter multimodal (content-list [text,image_url], downscale/bytes cap), guard bbox → hit-test → element → selector qua selector_matches; sai kỳ vọng REJECTED, không tạo healing_patches từ ảnh. Không thay a11y, không persist diff từ ảnh; ngoại lệ ADR-003 có kiểm soát.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)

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
