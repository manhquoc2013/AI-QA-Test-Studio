---
feature-id: M-006
feature-name: Browser Automation & Self-Healing
pipeline-type: sdlc
status: in-progress
depends-on: []
blocked-by: []
created: 2026-11-30T03:10:55Z
last-updated: 2026-12-07T09:03:16Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-11-30T03:10:55Z
  engineering-solution-designer: 2026-12-07T06:50:59Z
  engineering-qa-engineer-wave-1: 2026-12-07T06:50:59Z
  engineering-backend-developer-wave-1: 2026-12-07T07:53:53Z
  engineering-code-reviewer: 2026-12-07T08:35:42Z
output-mode: lean
repo-type: mini
repo-path: .
project: ""
docs-path: docs/modules/M-006-browser-self-healing
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-11-30T03:10:55Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-006-browser-self-healing/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-07T06:50:59Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-006-browser-self-healing/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-07T07:12:30Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: services/agent-orchestrator/tests/test_browser_coder.py
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-07T09:03:16Z
    handoff-checkpoint: msg_24fbdbb34001U2FbH67VS5Vp55
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-006-browser-self-healing/dev/05-dev-w1-browser-coder.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-07T08:35:37Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-006-browser-self-healing/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: QA-ACCEPTANCE-MAP-STALE-PATH
        description: "acceptance-map.json:27,38 (AC-19/AC-27) và qa/07-qa-report-w1.md:16 (lệnh G3) trỏ services/agent-orchestrator/tests/test_storage.py (và test_sop_models.py) — không tồn tại tại HEAD f72e5835f; file thật ở tests/test/ sau khi M-002 tái cấu trúc. Hành động tiếp: cập nhật 2 entry map sang tests/test/test_storage.py, sửa lệnh G3 theo đường dẫn thật, chạy lại G3 lấy receipt rev hiện hành."
        request_ref: '{"ac_id":"AC-19","file":"services/agent-orchestrator/tests/test_storage.py","test_name":"test_schema_has_all_9_tables_and_fts_idempotent"}'
        check: git ls-files services/agent-orchestrator/tests tại f72e5835f → chỉ có tests/test/test_storage.py; gate release acceptance_case_file_missing sẽ đỏ với đường dẫn map hiện tại.
        task_id: ses_0ed37036c48e721358e8d61bc3af3a7647c5d33f6c0b85d34bc0fc7b89769767
    completed-at: 2026-12-07T08:55:51Z
    rework-receipt:
      checkpoint: msg_24fb76f240014RdwrR5A3gP3bZ
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 26340038
  cycle-time-start: 2026-11-30T03:10:55Z
  tokens-by-stage:
    engineering-business-analyst: 1658283
    engineering-solution-designer: 900173
    engineering-qa-engineer-wave-1: 4933441
    engineering-backend-developer-wave-1: 16278168
    engineering-code-reviewer: 2569973
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.2274
    engineering-solution-designer: 0.1736
    engineering-qa-engineer-wave-1: 0.5176
    engineering-backend-developer-wave-1: 0.0017
    engineering-code-reviewer: 0.2938
  cost-usd: 1.2141
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-v4-pro
    engineering-solution-designer: etc-ai/deepseek-v4-pro
    engineering-qa-engineer-wave-1: etc-ai/deepseek-v4-pro
    engineering-backend-developer-wave-1: etc-ai/ETC AI
    engineering-code-reviewer: etc-ai/deepseek-v4-pro
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-code-reviewer: 1
  first-code-at: 2026-12-07T07:47:20.453Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test_browser_coder.py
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
  file:docs/modules/M-006-browser-self-healing/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-code-reviewer: 1
---
# Pipeline State: Browser Automation & Self-Healing

## Business Goal

Tự động hoá trình duyệt qua @playwright/mcp với Accessibility Tree rút gọn (max_nodes ≤ 150), BrowserCoderAgent ánh xạ UNBOUND→BOUND + sinh POM, Dual-Loop Self-Healing (0.65/0.85) và evidence store (§6).

## Stage Progress

- Intake: Ready for BA (2026-11-30)
- engineering-business-analyst: Pass (2026-12-07)
- engineering-solution-designer: Pass (2026-12-07)
- engineering-qa-engineer-wave-1: Pass (2026-12-07)
- engineering-backend-developer-wave-1: Pass (2026-12-07)
- engineering-code-reviewer: Changes-requested (2026-12-07)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-006-browser-self-healing/module-brief.md`.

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
