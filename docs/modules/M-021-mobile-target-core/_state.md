---
feature-id: M-021
feature-name: Mobile & Target Core
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-006
  - M-005
  - M-010
  - M-013
  - M-015
blocked-by: []
created: 2026-12-19T02:48:07Z
last-updated: 2026-12-19T06:00:55Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-19T02:48:07Z
  engineering-solution-designer: 2026-12-19T04:21:52Z
  engineering-qa-engineer-wave-1: 2026-12-19T05:16:21Z
  engineering-backend-developer-wave-1: 2026-12-19T05:27:56Z
  engineering-qa-engineer-wave-2: 2026-12-19T05:31:13Z
  utility-security-auditor-review: 2026-12-19T05:31:13Z
  engineering-code-reviewer: 2026-12-19T05:31:13Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-021-mobile-target-core
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - engineering-qa-engineer-wave-2
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:48:07Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:58:39Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:43:05Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T05:27:55Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T05:20:49Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/dev/05-dev-w1-mobile-target-core.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T06:00:54Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-021-mobile-target-core/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T05:49:10Z
    validation-receipt:
      candidate:
        revision: 2a1d43239724b30a5bf35dd25f265d3235e4cfcf
        tree: 2223ea6d2d7d7f9697e4c0c0a148c0faf7d5161c1e289051d7e320b5b1af7f15
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 2cda6477e2d51ded75870a7bf358c52f4b77f301832015698088bfdb1fe8dcc1
        inputs: 676328fd69ce6bd3981cde8f299e53380c8a68e6529d7eddddb15188b06a1147
        lane: M-021
      stage: utility-security-auditor-review
      session: ses_3e880727de5203b42b02b72312c8f1fea610cffc7f49bddd26a72f1873659f11
      seat: security-auditor
      artifact: docs/modules/M-021-mobile-target-core/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-021-mobile-target-core/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: STREAMING_TIMEOUT_DEADLOCK
        description: "Both `_run_allowlisted` implementations block in `stream.read(65536)` before the `proc.wait(timeout=15)` timeout is reached, so a hung adb/axe child never returns and a child writing >64 KiB stderr deadlocks because stdout is read to EOF first; the async `/targets/*` routes invoke this synchronously, freezing the orchestrator event loop. Correction: enforce a single monotonic deadline across the streaming reads (selector/reader threads + kill on expiry), drain stdout and stderr concurrently, add hung-child and stderr-flood tests."
        request_ref: AC-12
        check: "python C:\\Users\\quoctm\\AppData\\Local\\Temp\\ai-studio\\sessions\\f7580be3db350a949597fe82e071e08b7186aac1471d1b38de8c498145cd955b\\repro_stream_hang.py → HUNG_CHILD: alive_after_18s=True; STDERR_FLOOD: alive_after_8s=True"
        task_id: ses_f0498ef50b314b7c5159390549ae1a9c4b152fd87f0c68f6bad1cd7bdad160a8
      - code: PASS_GATE_RUN_ID_INFERENCE
        description: "`_gate_pass` (app/campaigns/service.py:364-367) now derives `run_id` from `evidence_dir`'s parent directory name, so a PASS accepts any `<root>/<project>/<anything>/<case>` bundle without an explicit `run_id` and records the row with `run_id=NULL`, weakening the SEC-M13-02 fail-closed evidence/verdict gate. The change is outside F-077 scope and exists only because `tests/test/test_target_mobile_evidence.py:137-153` (`_record`) omits `run_id`. Correction: revert service.py:364-367 (missing run_id → UNKNOWN) and have qa-engineer pass `run_id=RUN_ID` in `_record`."
        request_ref: AC-21
        check: git diff 9db9adf34 2a1d43239 -- services/agent-orchestrator/app/campaigns/service.py (adds _gate_pass run_id inference at 364-367); tests/test/test_target_mobile_evidence.py:137-153 omits run_id
        task_id: ses_f0498ef50b314b7c5159390549ae1a9c4b152fd87f0c68f6bad1cd7bdad160a8
      - code: ERROR_BODY_MISSING_DETAILS
        description: '`_error` (app/api/targets_router.py:31-35) emits only `{"code","message"}`; `TargetError.details` (e.g. masked stderr, ambiguity counts) is dropped from every `/targets/*` error response, violating the D-3/AC-7 contract `{"detail":{"code","message","details"}}`. Correction: add `"details": exc.details` to `_error` and assert the key in the AC-7 oracle.'
        request_ref: AC-7
        check: services/agent-orchestrator/app/api/targets_router.py:31-35 (content has only code and message; no test asserts detail.details)
        task_id: ses_f0498ef50b314b7c5159390549ae1a9c4b152fd87f0c68f6bad1cd7bdad160a8
    completed-at: 2026-12-19T05:52:20Z
    rework-receipt:
      checkpoint: msg_28cdbb948001X9udffdPpSRqbl
      targets:
        - engineering-backend-developer-wave-1
      invalidated:
        - engineering-qa-engineer-wave-2
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 2a1d43239724b30a5bf35dd25f265d3235e4cfcf
        tree: 2223ea6d2d7d7f9697e4c0c0a148c0faf7d5161c1e289051d7e320b5b1af7f15
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 2cda6477e2d51ded75870a7bf358c52f4b77f301832015698088bfdb1fe8dcc1
        inputs: 676328fd69ce6bd3981cde8f299e53380c8a68e6529d7eddddb15188b06a1147
        lane: M-021
      stage: engineering-code-reviewer
      session: ses_f0498ef50b314b7c5159390549ae1a9c4b152fd87f0c68f6bad1cd7bdad160a8
      seat: code-reviewer
      artifact: docs/modules/M-021-mobile-target-core/reviewer/08-review-report.md
kpi:
  tokens-total: 184105436
  cycle-time-start: 2026-12-19T02:48:07Z
  tokens-by-stage:
    engineering-business-analyst: 5607304
    engineering-solution-designer: 4515058
    engineering-qa-engineer-wave-1: 29419375
    utility-security-auditor-design: 2089928
    engineering-backend-developer-wave-1: 15346596
    engineering-qa-engineer-wave-2: 3245105
    utility-security-auditor-review: 533725
    engineering-code-reviewer: 3276714
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.1512
    engineering-solution-designer: 0.0881
    engineering-qa-engineer-wave-1: 0.3848
    utility-security-auditor-design: 0.079
    engineering-backend-developer-wave-1: 0.2681
    engineering-qa-engineer-wave-2: 0.0801
    utility-security-auditor-review: 0.0255
    engineering-code-reviewer: 0.0858
  cost-usd: 3.3993999999999995
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 1
    utility-security-auditor-review: 2
    engineering-code-reviewer: 2
  first-code-at: 2026-12-19T04:38:41.415Z
  first-code-latency-ms: 6634415
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_target_adapter_core.py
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
  file:docs/modules/M-021-mobile-target-core/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 3
  engineering-qa-engineer-wave-2: 2
  engineering-code-reviewer: 1
requeued-at:
  engineering-qa-engineer-wave-1: 2026-12-19T05:16:21.762Z
  utility-security-auditor-design: 2026-12-19T05:16:21.762Z
  engineering-qa-engineer-wave-2: 2026-12-19T05:52:20.249Z
---
# Pipeline State: Mobile & Target Core

## Business Goal

Kiểm thử app di động thật qua Accessibility Tree: port TargetAdapter trong app/targets/ với envelope target-snapshot/1, ref @<sid>:eN và lỗi typed (INVALID_ARGS/STALE_REF/AMBIGUOUS_TARGET), adapter Android (adb + uiautomator dump) và iOS Simulator (axe/simctl, fail typed khi thiếu UDID/macOS), cộng evidence profile mobile (screenshot/log/ui_tree) và machine check UI (ui_contains/ui_not_contains/role_state/app_running). Không đổi IPC Rust, không vision, không Appium runtime; mọi adapter ngoài opt-in mặc định tắt (targets.enabled=false).

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-19)
- engineering-solution-designer: Pass (2026-12-19)
- engineering-qa-engineer-wave-1: Pass (2026-12-19)
- utility-security-auditor-design: Pass (2026-12-19)
- engineering-backend-developer-wave-1: Pass (2026-12-19)
- utility-security-auditor-review: Pass (2026-12-19)
- engineering-code-reviewer: Changes-requested (2026-12-19)
- engineering-qa-engineer-wave-2: running (started 2026-12-19 05:31Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-021-mobile-target-core/module-brief.md`.

## Next Action

Next stage `engineering-code-reviewer` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
| First-code latency | 6634415 ms (111 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-19T04:38:41.415Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_target_adapter_core.py |
