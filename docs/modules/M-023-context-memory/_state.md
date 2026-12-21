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
last-updated: 2026-12-21T09:26:23Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-21T08:38:54Z
  engineering-solution-designer: 2026-12-21T08:46:27Z
  engineering-qa-engineer-wave-1: 2026-12-21T08:46:27Z
  utility-security-auditor-design: 2026-12-21T08:58:32Z
  engineering-backend-developer-wave-1: 2026-12-21T09:00:31Z
  utility-security-auditor-review: 2026-12-21T09:12:51Z
  engineering-qa-engineer-wave-2: 2026-12-21T09:12:51Z
  engineering-code-reviewer: 2026-12-21T09:12:51Z
  utility-evidence-auditor: 2026-12-21T09:20:29Z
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
    artifact: docs/modules/M-023-context-memory/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T08:46:25Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T08:57:31Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:00:26Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:00:30Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/dev/05-dev-w1-context-memory.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:12:50Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:15:04Z
    validation-receipt:
      candidate:
        revision: 484e4a39c0e62d3dfb86db7f6e6603439060b285
        tree: b5abab8f43de9054499d73ffeea772d584c7e54e7dda490975dc1d36f0249ee0
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f369fd842986d36362a08ea399e31adb4cbae54413be5efb8c322d313d6e95f2
        inputs: a5dfe862a089f9f9ae8104884c75adbfe28089a2a54c3bf8986f506c3e9f0801
        lane: M-023
      stage: utility-security-auditor-review
      session: ses_ee862041cb35dafab46558efc68087aa71456afe265233508e0b74aa30fb9d8b
      seat: security-auditor
      artifact: docs/modules/M-023-context-memory/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:19:41Z
    validation-receipt:
      candidate:
        revision: 484e4a39c0e62d3dfb86db7f6e6603439060b285
        tree: b5abab8f43de9054499d73ffeea772d584c7e54e7dda490975dc1d36f0249ee0
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f369fd842986d36362a08ea399e31adb4cbae54413be5efb8c322d313d6e95f2
        inputs: a5dfe862a089f9f9ae8104884c75adbfe28089a2a54c3bf8986f506c3e9f0801
        lane: M-023
      stage: engineering-qa-engineer-wave-2
      session: ses_bc229ea6aeff13bf6a9c94368ccbf6401cdfb849f3f80390b69c06e3ea487fde
      seat: qa-engineer
      artifact: docs/modules/M-023-context-memory/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:20:29Z
    validation-receipt:
      candidate:
        revision: 484e4a39c0e62d3dfb86db7f6e6603439060b285
        tree: b5abab8f43de9054499d73ffeea772d584c7e54e7dda490975dc1d36f0249ee0
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f369fd842986d36362a08ea399e31adb4cbae54413be5efb8c322d313d6e95f2
        inputs: a5dfe862a089f9f9ae8104884c75adbfe28089a2a54c3bf8986f506c3e9f0801
        lane: M-023
      stage: engineering-code-reviewer
      session: ses_f3c55aced38f2edf8eedbc26346241fdd375f8a7568902b9a72c561c1f34a2b6
      seat: code-reviewer
      artifact: docs/modules/M-023-context-memory/reviewer/08-review-report.md
  utility-evidence-auditor:
    verdict: Pass
    artifact: docs/modules/M-023-context-memory/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-21T09:25:59Z
    validation-receipt:
      candidate:
        revision: 484e4a39c0e62d3dfb86db7f6e6603439060b285
        tree: b5abab8f43de9054499d73ffeea772d584c7e54e7dda490975dc1d36f0249ee0
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: f369fd842986d36362a08ea399e31adb4cbae54413be5efb8c322d313d6e95f2
        inputs: a5dfe862a089f9f9ae8104884c75adbfe28089a2a54c3bf8986f506c3e9f0801
        lane: M-023
      stage: utility-evidence-auditor
      session: ses_898c8bacb205d0405531c997c78eaf7eb57a2f36bcabbb86bb35a27bd5b29629
      seat: evidence-auditor
      artifact: docs/modules/M-023-context-memory/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 38576302
  cycle-time-start: 2026-12-19T02:49:14Z
  tokens-by-stage:
    utility-security-auditor-review: 1000600
    engineering-qa-engineer-wave-2: 1592200
    engineering-code-reviewer: 3526471
    utility-evidence-auditor: 3072564
    engineering-business-analyst: 5103413
    engineering-solution-designer: 4508332
    utility-security-auditor-design: 759492
    engineering-qa-engineer-wave-1: 6157361
    engineering-backend-developer-wave-1: 9826675
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    utility-security-auditor-review: 0.0297
    engineering-qa-engineer-wave-2: 0.0459
    engineering-code-reviewer: 0.0818
    utility-evidence-auditor: 0.0807
    engineering-business-analyst: 0.1235
    engineering-solution-designer: 0.1206
    utility-security-auditor-design: 0.0314
    engineering-qa-engineer-wave-1: 0.1448
    engineering-backend-developer-wave-1: 0.1686
  cost-usd: 0.9077999999999999
  model-by-stage:
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
  parallel-batch:
    utility-security-auditor-review: 2
    engineering-qa-engineer-wave-2: 3
    engineering-code-reviewer: 3
    utility-evidence-auditor: 1
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 2
  first-code-gap-reason: M-023 ledger was restored after its record was lost to a stale v1 registration; the original 2026-12-19 developer-wave child settle summary no longer carries first_source_write_at, so kpi.first-code-at is unrecoverable without fabricating a timestamp.
  first-code-at: 2026-12-21T08:52:10.956Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_project_memory.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
  engineering-business-analyst: 1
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
  engineering-qa-engineer-wave-2: 2026-12-21T08:38:54.439Z
  engineering-business-analyst: 2026-12-21T08:38:54.439Z
  engineering-solution-designer: 2026-12-21T08:38:54.439Z
  utility-security-auditor-design: 2026-12-21T08:38:54.439Z
  engineering-qa-engineer-wave-1: 2026-12-21T08:38:54.439Z
  engineering-backend-developer-wave-1: 2026-12-21T08:38:54.439Z
  utility-security-auditor-review: 2026-12-21T08:38:54.439Z
  engineering-code-reviewer: 2026-12-21T08:38:54.439Z
  utility-evidence-auditor: 2026-12-21T08:38:54.439Z
contract-closure: "ticket closure for M-023: 13 accepted / 6 cancelled / 1 failed of 28 work item(s), plus 7 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_b50a9826-61c7-4ecb-81e8-66202aaa58a0) — they settle when that run ends and are certified by this release record on the next closure"
reopened-at: 2026-12-21T08:38:54Z
reopened-reason: reopen via update_state
reopen-resolution:
  reopened-at: 2026-12-21T08:38:54Z
  closed-at: 2026-12-21T09:25:59Z
  re-recorded:
    - "engineering-business-analyst: Pass (dispatched)"
    - "engineering-solution-designer: Pass (dispatched)"
    - "utility-security-auditor-design: Pass (dispatched)"
    - "engineering-qa-engineer-wave-1: Pass (dispatched)"
    - "engineering-backend-developer-wave-1: Pass (dispatched)"
    - "utility-security-auditor-review: Pass (dispatched)"
    - "engineering-qa-engineer-wave-2: Pass (dispatched)"
    - "engineering-code-reviewer: Pass (dispatched)"
    - "utility-evidence-auditor: Pass (dispatched)"
release-revision: 484e4a39c0e62d3dfb86db7f6e6603439060b285
release-close-records:
  docs/intel/knowledge/lesson/m-023-rework.md:
    sha256: 09e580b786a8c93fc0ef02c92274b0a02f0944d7ad027f7f66eeb15cde8d14df
    shared: false
  docs/intel/knowledge/sdlc-run/m-023--5c3192.md:
    sha256: b508cdb82972125fcf6c1b87e4c7e4299da740c12433e476e9d625f9353b0714
    shared: false
  docs/modules/M-023-context-memory/release/10-release-note.md:
    sha256: ba654fabf3520508459d8cb651d4df716bdb3c02db8221b7a3c6be8c64150995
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
      - command: pytest services/agent-orchestrator/tests/test/test_project_memory.py services/agent-orchestrator/tests/test/test_memory_zero_leak.py services/agent-orchestrator/tests/test/test_memory_migration_v9.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/test_storage_indexes.py services/agent-orchestrator/tests/test/test_migration_ladder_projects.py services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_target_mobile_evidence.py services/agent-orchestrator/tests/test/test_vision_policy_budget.py services/agent-orchestrator/tests/test/test_vision_grounding_guard.py services/agent-orchestrator/tests/test/test_agent_profiles.py services/agent-orchestrator/tests/test/test_active_scan_adapter.py services/agent-orchestrator/tests/test/test_mcp_policy.py services/agent-orchestrator/tests/test/test_prompt_templates.py
        ok: true
        exit_code: 0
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
