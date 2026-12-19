---
feature-id: M-027
feature-name: Skill Catalog & Evidence Diagrams
pipeline-type: sdlc
status: done
depends-on:
  - M-019
  - M-014
  - M-015
  - M-003
blocked-by: []
created: 2026-12-19T02:49:35Z
last-updated: 2026-12-19T04:41:46Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:35Z
  engineering-backend-developer-wave-1: 2026-12-19T04:22:06Z
  engineering-qa-engineer-wave-2: 2026-12-19T04:32:36Z
  utility-security-auditor-review: 2026-12-19T04:32:36Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-027-skill-catalog-diagrams
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:35Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-027-skill-catalog-diagrams/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:20:22Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-027-skill-catalog-diagrams/dev/05-dev-w1-skill-catalog-diagrams.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:32:35Z
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-027-skill-catalog-diagrams/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:35:02Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-027-skill-catalog-diagrams/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T04:41:27Z
kpi:
  tokens-total: 9484424
  cycle-time-start: 2026-12-19T02:49:35Z
  tokens-by-stage:
    engineering-business-analyst: 1162447
    engineering-backend-developer-wave-1: 4053857
    utility-security-auditor-review: 755188
    engineering-qa-engineer-wave-2: 3512932
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0364
    engineering-backend-developer-wave-1: 0.0942
    utility-security-auditor-review: 0.0267
    engineering-qa-engineer-wave-2: 0.0722
  cost-usd: 0.22949999999999998
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-backend-developer-wave-1: 3
    utility-security-auditor-review: 2
    engineering-qa-engineer-wave-2: 2
  first-code-at: 2026-12-19T04:23:55.681Z
  first-code-latency-ms: 5660681
  first-code-seat: backend-developer
  first-code-path: services/agent-orchestrator/app/skills/selection.py
  first-code-advisory-shown: true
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
triage-id: TRI-1797654123378-5df2
feature-req: |
  file:docs/modules/M-027-skill-catalog-diagrams/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
triage-history:
  - from: TRI-1797653735882-75cc
    to: TRI-1797654123378-5df2
    at: 2026-12-19T04:22:06Z
    scope_added:
      - services/agent-orchestrator/app/api/server.py
      - services/agent-orchestrator/app/api/skills_catalog_router.py
      - services/agent-orchestrator/tests/test/test_report_diagram.py
      - services/agent-orchestrator/tests/test/test_skill_catalog_budget.py
    scope_removed: []
    risk_groups_added: []
    requeued:
      - engineering-backend-developer-wave-1
    added: []
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_skill_catalog_budget.py services/agent-orchestrator/tests/test/test_report_diagram.py
        ok: true
        exit_code: 0
      - command: pytest services/agent-orchestrator/tests/test/acceptance/test_f069_skill_selection_runtime.py services/agent-orchestrator/tests/test/test_campaign_report.py services/agent-orchestrator/tests/test/test_f047_evidence_v2.py services/agent-orchestrator/tests/test/test_ext_manifest.py services/agent-orchestrator/tests/test/test_ext_skill_registry.py services/agent-orchestrator/tests/test/test_builtin_skills_wired.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-027: 0 accepted / 1 cancelled / 0 failed of 6 work item(s), plus 4 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_66b567be-ed48-4f20-9135-0405b7cb0ff7) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Skill Catalog & Evidence Diagrams

## Business Goal

Skill catalog progressive disclosure (metadata ~30 token/skill trước, chỉ skill được chọn mới nạp full body, pack builtin + mappings/*.json, từ chối field thực thi theo D-05) và sơ đồ báo cáo SVG inline tự chứa (chỉ svg/rect/path/text, escape XML, CSP default-src 'none', golden). Không marketplace, không Mermaid/CDN, không script/href ngoài.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-19)
- engineering-backend-developer-wave-1: Pass (2026-12-19)
- utility-security-auditor-review: Pass (2026-12-19)
- engineering-qa-engineer-wave-2: Pass (2026-12-19)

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
| 2026-12-19 | triage rebind TRI-1797653735882-75cc → TRI-1797654123378-5df2 | Re-queued: engineering-backend-developer-wave-1 |

## Delivery Metrics

| Metric | Value |
|---|---|
| First-code latency | 5660681 ms (94 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-19T04:23:55.681Z |
| First-code seat | backend-developer |
| First-code path | services/agent-orchestrator/app/skills/selection.py |
