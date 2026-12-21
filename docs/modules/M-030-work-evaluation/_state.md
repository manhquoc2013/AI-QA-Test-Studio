---
feature-id: M-030
feature-name: Work Evaluation & Reasoning Policy
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-004
  - M-011
  - M-013
  - M-015
  - M-017
  - M-029
blocked-by: []
created: 2026-12-19T02:56:30Z
last-updated: 2026-12-21T07:29:40Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-19T02:56:30Z
  engineering-solution-designer: 2026-12-21T06:52:07Z
  engineering-qa-engineer-wave-1: 2026-12-21T06:52:07Z
  utility-security-auditor-design: 2026-12-21T07:02:13Z
  engineering-backend-developer-wave-1: 2026-12-21T07:04:32Z
  engineering-qa-engineer-wave-2: 2026-12-21T07:17:57Z
  utility-security-auditor-review: 2026-12-21T07:17:57Z
  engineering-code-reviewer: 2026-12-21T07:17:57Z
  utility-evidence-auditor: 2026-12-21T07:26:56Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-030-work-evaluation
intel-path: docs/intel
stages-queue:
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:56:30Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T06:52:06Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:02:12Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:02:15Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:04:32Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/dev/05-dev-w1-work-evaluation.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:17:57Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:23:52Z
    validation-receipt:
      candidate:
        revision: ec6de17a7b1e2f82b678ec6647019c4640625bb2
        tree: 2836b44ed1ae56866c407107ac8f194308875b1474d19090864778924a3fee4e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: engineering-qa-engineer-wave-2
      session: ses_46c323e76a38e82d7890816eceaa9a6147378fe9498e34dba234dee2923e7b66
      seat: qa-engineer
      artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w2.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:23:56Z
    validation-receipt:
      candidate:
        revision: ec6de17a7b1e2f82b678ec6647019c4640625bb2
        tree: 2836b44ed1ae56866c407107ac8f194308875b1474d19090864778924a3fee4e
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: utility-security-auditor-review
      session: ses_15e180ef5015a10468ae3c885bd21cc4317c0883f509a845b62613857cd0e038
      seat: security-auditor
      artifact: docs/modules/M-030-work-evaluation/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:26:55Z
    validation-receipt:
      candidate:
        revision: dde0be967e4a01b35b2a011fcdc39385815a7a4a
        tree: fd62cc2f20ea820f34bc3c98e6700fe7d2df855406568ea5ea4526bb15f90bd4
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: engineering-code-reviewer
      session: ses_79c087a2a9908e53ad7ff232f11607442cd8953206f0939f0e4fd64d13f35f44
      seat: code-reviewer
      artifact: docs/modules/M-030-work-evaluation/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-030-work-evaluation/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: UNSUPPORTED_ORACLE
        description: "F-101 AC-13 \"true ⇒ calibration từ dữ liệu eval\" is claimed Pass, but the deciding oracle is non-discriminating: `services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py` seeds `eval_scorecards` with `suite='agent-baseline'` while `CALIBRATION_SUITE='reasoning_policy'` (`services/agent-orchestrator/app/agents/reasoning_calibration.py:19,84`), so calibrated thresholds are never derived or asserted. Fix: seed a `suite='reasoning_policy'` row (e.g. score 0.8, `thresholds_for_score` = (20,46,83)) and assert calibrated thresholds/decision differ from defaults; re-run declared group 3."
        request_ref: F-101 AC-13
        check: "pytest services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py services/agent-orchestrator/tests/test/test_reasoning_compat.py :: test_f101_ac13_calibrated_true_deterministic_offline_and_fallback_without_eval_data"
        task_id: ses_ab23c338796ab275ebd52b3321fa31a050ed8427c4311ce281dc8c8ce63bf110
      - code: UNSUPPORTED_ORACLE
        description: "F-099 AC-2 requires the stored scorecard row to record the full variant, but `services/agent-orchestrator/tests/test/test_eval_harness.py` asserts only `suite`/`variant` plus replay equality; `prompt_version`, `model_key`, `policy_version` values are never asserted (NULL/empty would pass). Fix: assert the stored row's `prompt_version`, `model_key`, `policy_version` (`m017.2`) values; re-run declared group 1."
        request_ref: F-099 AC-2
        check: "pytest services/agent-orchestrator/tests/test/test_eval_harness.py :: test_f099_ac2_replay_byte_identical_and_compare_scorecards_deltas"
        task_id: ses_ab23c338796ab275ebd52b3321fa31a050ed8427c4311ce281dc8c8ce63bf110
    completed-at: 2026-12-21T07:29:39Z
    rework-receipt:
      checkpoint: msg_2978189d2001x28CR4MXNteTZ8
      targets:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
      invalidated: []
      round: 1
      upstream:
        - engineering-qa-engineer-wave-2
        - utility-security-auditor-review
        - engineering-code-reviewer
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: dde0be967e4a01b35b2a011fcdc39385815a7a4a
        tree: fd62cc2f20ea820f34bc3c98e6700fe7d2df855406568ea5ea4526bb15f90bd4
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: utility-evidence-auditor
      session: ses_ab23c338796ab275ebd52b3321fa31a050ed8427c4311ce281dc8c8ce63bf110
      seat: evidence-auditor
      artifact: docs/modules/M-030-work-evaluation/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 46224684
  cycle-time-start: 2026-12-19T02:56:30Z
  tokens-by-stage:
    engineering-business-analyst: 3829317
    engineering-solution-designer: 5658806
    engineering-qa-engineer-wave-1: 10911903
    utility-security-auditor-design: 849563
    engineering-backend-developer-wave-1: 12409581
    engineering-qa-engineer-wave-2: 3402575
    utility-security-auditor-review: 1903693
    engineering-code-reviewer: 5286192
    utility-evidence-auditor: 1973054
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0849
    engineering-solution-designer: 0.164
    engineering-qa-engineer-wave-1: 0.1982
    utility-security-auditor-design: 0.0352
    engineering-backend-developer-wave-1: 0.2151
    engineering-qa-engineer-wave-2: 0.0911
    utility-security-auditor-review: 0.0476
    engineering-code-reviewer: 0.1191
    utility-evidence-auditor: 0.0549
  cost-usd: 1.0101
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
    engineering-solution-designer: 3
    engineering-qa-engineer-wave-1: 3
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 3
    utility-security-auditor-review: 3
    engineering-code-reviewer: 3
    utility-evidence-auditor: 1
  first-code-at: 2026-12-21T06:57:54.210Z
  first-code-latency-ms: 187284210
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-030-work-evaluation/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  utility-evidence-auditor: 1
---
# Pipeline State: Work Evaluation & Reasoning Policy

## Business Goal

Đánh giá công việc & mức độ suy nghĩ: eval harness offline với fixture suite cho TestArchitect/BrowserCoder/Analyzer + scorecard variant; scorecard chất lượng campaign thuần tất định (verdict, pass_rate, heal, retry, tokens/cost, evidence); reasoning policy v2 nạp đủ 7 tín hiệu (context_items, required_tools, ambiguity_markers, artifact_kind), effort floor/ceiling theo profile, m017.2 tương thích ngược, calibration opt-in tắt mặc định. Không LLM phán verdict, không gọi mạng trong eval.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
- utility-evidence-auditor: Changes-requested (2026-12-21)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-030-work-evaluation/module-brief.md`.

## Next Action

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

| Metric | Value |
|---|---|
| First-code latency | 187284210 ms (3121 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-21T06:57:54.210Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py |
