---
feature-id: M-023
feature-name: Context Compression & Project Memory
pipeline-type: sdlc
status: done
depends-on:
  - M-002
  - M-003
  - M-004
  - M-015
blocked-by: []
created: 2026-12-19T02:49:14Z
last-updated: 2026-12-21T02:26:39Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:14Z
  engineering-solution-designer: 2026-12-21T02:12:14Z
  engineering-qa-engineer-wave-1: 2026-12-21T02:12:14Z
  utility-security-auditor-design: 2026-12-21T02:12:36Z
  engineering-backend-developer-wave-1: 2026-12-21T02:12:59Z
  engineering-qa-engineer-wave-2: 2026-12-21T02:14:19Z
  engineering-code-reviewer: 2026-12-21T02:20:48Z
  utility-evidence-auditor: 2026-12-21T02:22:48Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-023-context-memory
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:14Z
  engineering-business-analyst:
    verdict: Pass
    artifact: ba/00-lean-spec.md
    completed-at: 2026-12-21T02:12:14Z
  engineering-solution-designer:
    verdict: Pass
    artifact: design/00-design-plan.md
    completed-at: 2026-12-21T02:12:24Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: security/03-threat-model.md
    completed-at: 2026-12-21T02:12:51Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: qa/07-qa-report-w1.md
    completed-at: 2026-12-21T02:12:58Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: dev/05-dev-w1-context-memory.md
    completed-at: 2026-12-21T02:13:07Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:20:47Z
    validation-receipt:
      candidate:
        revision: f2c3901556772fdb4756b8e1a8a16d5714a1dbce
        tree: 5235f14c59848eec6894a7d2e9edd756c5e6414b874fb956fde3a3492325f151
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: fc614daacf4b1ffacc301e0077e25735b406d536c64f293d86cd7b97fb312b9e
        lane: M-023
      stage: utility-security-auditor-review
      session: ses_26321afe6b2942e3dacd45583d5623547907adb75a3a51209ffd94445d88597a
      seat: security-auditor
      artifact: docs/modules/M-023-context-memory/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:20:55Z
    validation-receipt:
      candidate:
        revision: f2c3901556772fdb4756b8e1a8a16d5714a1dbce
        tree: 5235f14c59848eec6894a7d2e9edd756c5e6414b874fb956fde3a3492325f151
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: fc614daacf4b1ffacc301e0077e25735b406d536c64f293d86cd7b97fb312b9e
        lane: M-023
      stage: engineering-qa-engineer-wave-2
      session: ses_4b7f7443591dd12ba9920161264adbf85dd8c98dbcd760798fd7f06556437235
      seat: qa-engineer
      artifact: docs/modules/M-023-context-memory/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:22:46Z
    validation-receipt:
      candidate:
        revision: f2c3901556772fdb4756b8e1a8a16d5714a1dbce
        tree: 5235f14c59848eec6894a7d2e9edd756c5e6414b874fb956fde3a3492325f151
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: fc614daacf4b1ffacc301e0077e25735b406d536c64f293d86cd7b97fb312b9e
        lane: M-023
      stage: engineering-code-reviewer
      session: ses_f990005ea82f41df1398065f9ad6a01aca150bdeb11a0bba2f6cce94ab7fa5e1
      seat: code-reviewer
      artifact: docs/modules/M-023-context-memory/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T02:26:22Z
    validation-receipt:
      candidate:
        revision: f2c3901556772fdb4756b8e1a8a16d5714a1dbce
        tree: 5235f14c59848eec6894a7d2e9edd756c5e6414b874fb956fde3a3492325f151
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 47b7369bd0bb9f1a0e37d461f412c64b2a4aff76cce39cf550f2878835daa31b
        inputs: fc614daacf4b1ffacc301e0077e25735b406d536c64f293d86cd7b97fb312b9e
        lane: M-023
      stage: utility-evidence-auditor
      session: ses_fe0bd15e9070d3033e280db03c5fb26f713a347b42c857932fc407d9bf9b54ec
      seat: evidence-auditor
      artifact: docs/modules/M-023-context-memory/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 3029194
  cycle-time-start: 2026-12-19T02:49:14Z
  tokens-by-stage:
    utility-security-auditor-review: 433745
    engineering-qa-engineer-wave-2: 521368
    engineering-code-reviewer: 545920
    utility-evidence-auditor: 1528161
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    utility-security-auditor-review: 0.0124
    engineering-qa-engineer-wave-2: 0.0134
    engineering-code-reviewer: 0.0195
    utility-evidence-auditor: 0.0355
  cost-usd: 0.0808
  model-by-stage:
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
    engineering-code-reviewer: 4
    utility-evidence-auditor: 2
  first-code-gap-reason: M-023 ledger was restored after its record was lost to a stale v1 registration; the original 2026-12-19 developer-wave child settle summary no longer carries first_source_write_at, so kpi.first-code-at is unrecoverable without fabricating a timestamp.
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
  file:docs/modules/M-023-context-memory/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-21T02:14:19.050Z
release-revision: f2c3901556772fdb4756b8e1a8a16d5714a1dbce
release-close-records:
  docs/intel/knowledge/lesson/m-023-rework.md:
    sha256: 3372024c0fc8887bef0d79707697c9fe9c1f7eb555e3e857e792dddd37a023e4
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: 317b10864195ac2f3891f139cd9f62c4c94852e7dc67db462f543a7df792324e
    shared: false
  docs/intel/knowledge/sdlc-run/m-023--5c3192.md:
    sha256: e121f76de6f43df6b6246a5d6a90293385ddcd731cf912bf15d6739b7f9eb6b6
    shared: false
  docs/modules/M-023-context-memory/release/10-release-note.md:
    sha256: f941f875008020da9a927f80a9ff3805588ec6444a2c70fc354994fa4b50c285
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_compression_zero_leak.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_reasoning_runtime.py services/agent-orchestrator/tests/test/test_reasoning_policy.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_gap_runtime_skill_mask.py services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py services/agent-orchestrator/tests/test/test_settings_ui_theme.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-023: 10 accepted / 4 cancelled / 2 failed of 22 work item(s), plus 6 certified by this release record"
---
# Pipeline State: Context Compression & Project Memory

## Business Goal

Nén context trước mỗi lượt gọi LLM (lossless sau SecretMasker, mode off|lossless, metrics tokens_before/after/saved, không sửa placeholder [REDACTED_*]) và bộ nhớ dự án bền trong SQLite+FTS5 (kind fact/convention/flaky/timing/selector/decision, dedupe sha256 active unique, TTL, supersede, provenance, recall có trần token, API CRUD). Không dùng ML/vector DB, không đổi M-017; opt-in memory.enabled=false và context_compression.mode=off mặc định.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-21)
- engineering-solution-designer: Pass (2026-12-21)
- utility-security-auditor-design: Pass (2026-12-21)
- engineering-qa-engineer-wave-1: Pass (2026-12-21)
- engineering-backend-developer-wave-1: Pass (2026-12-21)
- utility-security-auditor-review: Pass (2026-12-21)
- engineering-qa-engineer-wave-2: Pass (2026-12-21)
- engineering-code-reviewer: Pass (2026-12-21)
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
