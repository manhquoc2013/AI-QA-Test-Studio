---
feature-id: M-030
feature-name: Work Evaluation & Reasoning Policy
pipeline-type: sdlc
status: done
depends-on:
  - M-004
  - M-011
  - M-013
  - M-015
  - M-017
  - M-029
blocked-by: []
created: 2026-12-19T02:56:30Z
last-updated: 2026-12-23T11:37:35Z
current-stage: closed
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
stages-queue: []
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
    completed-at: 2026-12-21T07:34:50Z
    validation-receipt:
      candidate:
        revision: 9bb0d36df3e526ba7c18c346066f09cce1a1a757
        tree: cbe2224a364fd86eff98726c1a1733057dafa477de7159984dfeecffb6ff8494
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: engineering-qa-engineer-wave-2
      session: ses_46c323e76a38e82d7890816eceaa9a6147378fe9498e34dba234dee2923e7b66
      seat: qa-engineer
      artifact: docs/modules/M-030-work-evaluation/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:38:36Z
    validation-receipt:
      candidate:
        revision: 9bb0d36df3e526ba7c18c346066f09cce1a1a757
        tree: cbe2224a364fd86eff98726c1a1733057dafa477de7159984dfeecffb6ff8494
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: utility-evidence-auditor
      session: ses_ab23c338796ab275ebd52b3321fa31a050ed8427c4311ce281dc8c8ce63bf110
      seat: evidence-auditor
      artifact: docs/modules/M-030-work-evaluation/evidence-audit/09-evidence-audit-report.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:38:28Z
    validation-receipt:
      candidate:
        revision: 9bb0d36df3e526ba7c18c346066f09cce1a1a757
        tree: cbe2224a364fd86eff98726c1a1733057dafa477de7159984dfeecffb6ff8494
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: engineering-code-reviewer
      session: ses_79c087a2a9908e53ad7ff232f11607442cd8953206f0939f0e4fd64d13f35f44
      seat: code-reviewer
      artifact: docs/modules/M-030-work-evaluation/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-030-work-evaluation/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T07:38:32Z
    validation-receipt:
      candidate:
        revision: 9bb0d36df3e526ba7c18c346066f09cce1a1a757
        tree: cbe2224a364fd86eff98726c1a1733057dafa477de7159984dfeecffb6ff8494
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f970be47143508141d4039f0d6c0a90e83b85cfd1683c84b399b23a6af3f6bf2
        inputs: cde4698d5c5d41349153357a2454f20aff7ed882adfa994265afd298bd358f08
        lane: M-030
      stage: utility-security-auditor-review
      session: ses_15e180ef5015a10468ae3c885bd21cc4317c0883f509a845b62613857cd0e038
      seat: security-auditor
      artifact: docs/modules/M-030-work-evaluation/security/06-security-review.md
kpi:
  tokens-total: 182301201
  cycle-time-start: 2026-12-19T02:56:30Z
  tokens-by-stage:
    engineering-business-analyst: 3773614
    engineering-solution-designer: 2992401
    engineering-qa-engineer-wave-1: 7854414
    utility-security-auditor-design: 849563
    engineering-backend-developer-wave-1: 10132154
    engineering-qa-engineer-wave-2: 176099
    utility-security-auditor-review: 2721213
    engineering-code-reviewer: 272185
    utility-evidence-auditor: 3301117
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0929
    engineering-solution-designer: 0.0629
    engineering-qa-engineer-wave-1: 0.1288
    utility-security-auditor-design: 0.0352
    engineering-backend-developer-wave-1: 0.1532
    engineering-qa-engineer-wave-2: 0.0046
    utility-security-auditor-review: 0.0739
    engineering-code-reviewer: 0.0051
    utility-evidence-auditor: 0.0785
  cost-usd: 3.5303999999999998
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
    engineering-solution-designer: 1
    engineering-qa-engineer-wave-1: 1
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 2
    utility-security-auditor-review: 3
    engineering-code-reviewer: 1
    utility-evidence-auditor: 1
  first-code-at: 2026-12-21T06:57:54.210Z
  first-code-latency-ms: 187284210
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-code-reviewer: 1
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
  file:docs/modules/M-030-work-evaluation/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  utility-evidence-auditor: 1
requeued-at:
  engineering-code-reviewer: 2026-12-21T07:34:54.519Z
  utility-security-auditor-review: 2026-12-21T07:34:54.519Z
release-revision: 9bb0d36df3e526ba7c18c346066f09cce1a1a757
release-close-records:
  docs/intel/knowledge/lesson/m-030-rework.md:
    sha256: 060fdc8c161883de97afdb733092f7cb5c30efd5ca5a3d4af176e3b8136045e6
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: ae6a9e676c6341edfb1974ff04eaff91e40d02b35d486970bee9c136192ceb04
    shared: false
  docs/intel/knowledge/sdlc-run/m-030--5bbda6.md:
    sha256: 212ad7535b083dec4f1598f34f45e3f0d3ad96d525614ce1bd8363580c48a433
    shared: false
  docs/modules/M-030-work-evaluation/release/10-release-note.md:
    sha256: 2c78cb750f8674fd2b309e3fd0229f158314fa20c930f2c5249ce3666ea60d36
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_eval_harness.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_work_scorecard.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py services/agent-orchestrator/tests/test/test_reasoning_compat.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_reasoning_runtime.py services/agent-orchestrator/tests/test/test_reasoning_policy.py services/agent-orchestrator/tests/test/test_reasoning_signals.py services/agent-orchestrator/tests/test/test_reasoning_complexity.py services/agent-orchestrator/tests/test/test_campaign_report.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_resolve.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-030: 0 accepted / 1 cancelled / 1 failed of 11 work item(s), plus 8 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_d48db894-6a05-4123-88d5-5db2f70a2e63) — they settle when that run ends and are certified by this release record on the next closure"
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
- utility-evidence-auditor: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)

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
| First-code latency | 187284210 ms (3121 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-21T06:57:54.210Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/work_evaluation_oracle_support.py |
