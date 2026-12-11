---
feature-id: M-019
feature-name: Skill Packages
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-015
  - M-014
  - M-018
blocked-by: []
created: 2026-12-10T05:48:16Z
last-updated: 2026-12-11T11:00:51Z
current-stage: engineering-code-reviewer
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:16Z
  engineering-solution-designer: 2026-12-11T08:20:34Z
  engineering-qa-engineer-wave-1: 2026-12-11T08:20:34Z
  utility-security-auditor-design: 2026-12-11T08:46:33Z
  engineering-backend-developer-wave-1: 2026-12-11T08:59:38Z
  engineering-code-reviewer: 2026-12-11T10:55:33Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-019-skill-packages
intel-path: docs/intel
stages-queue:
  - engineering-code-reviewer
  - utility-security-auditor-review
  - engineering-qa-engineer-wave-2
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:16Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:20:30Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:45:17Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:56:51Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T08:59:38Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/dev/05-dev-w1-skill-packages.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T10:50:44Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-019-skill-packages/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC9_PIN_NOT_ENFORCED_ON_UPGRADE
        description: "AC-9's \"a pinned skill cannot be upgraded until unpinned\" is not enforced on the HTTP surface: `app/api/skills_router.py:291` resolves the pin map at a `scope_id` that is a filesystem path, which `app/settings/resolve.py:147-166` rejects with `unknown_scope_id` and `_pins` (`skills_router.py:144-152`) converts to `{}`; `manage.apply_upgrade` (`app/skills/manage.py:421-429`) never consults pins, so `POST /skills/{id}/upgrade/preview` + `/apply` replaces a pinned skill. Fix: resolve the scope with `_pin_scope` (as `list` does at `skills_router.py:204-212`), re-check the pin inside `apply_upgrade` before the swap, and add the pin→preview→422 `pinned` oracle, then let QA re-run on the fix."
        request_ref: AC-9
        check: "No executed red check exists — pytest is refused by this seat's rule grants, so I do not assert one. Reproducer for the owning seat: `PUT /skills/SK-9/pin {\"version\":\"1.2.0\",\"scope\":\"project\"}`, then `POST /skills/SK-9/upgrade/preview {\"source\":&lt;1.3.0 package&gt;}` — required 422 `pinned`, reviewed code returns 200; the suite's pin case is `tests/test/acceptance/test_f068_skill_scope_version.py::test_ac9_pin_blocks_upgrade_and_unpin_restores_latest` (green, and it never previews with a pin)."
        task_id: ses_c9d666fd4799c8123f1a3b2315fa5cf38a20cbd0aa63604940552dd272846115
    completed-at: 2026-12-11T11:00:45Z
    rework-receipt:
      checkpoint: msg_264c338d2001Uy94FGNcCSbIt8
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 4
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: 0fe5b6afc5b9ca98a10a12715bcf94cdf7cfc833
        tree: b91f5803e3aa3271e9773176dcf3af400308768848cdf22db0fda4ce33642ae1
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-019
      stage: engineering-code-reviewer
      session: ses_c9d666fd4799c8123f1a3b2315fa5cf38a20cbd0aa63604940552dd272846115
      seat: code-reviewer
      artifact: docs/modules/M-019-skill-packages/reviewer/08-review-report.md
kpi:
  tokens-total: 227311642
  cycle-time-start: 2026-12-10T05:48:16Z
  tokens-by-stage:
    engineering-business-analyst: 885294
    engineering-qa-engineer-wave-1: 4762956
    engineering-solution-designer: 7051629
    utility-security-auditor-design: 2038703
    engineering-backend-developer-wave-1: 5726421
    engineering-code-reviewer: 2543604
    utility-security-auditor-review: 2332750
    engineering-qa-engineer-wave-2: 6007106
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0334
    engineering-qa-engineer-wave-1: 0.108
    engineering-solution-designer: 0.124
    utility-security-auditor-design: 0.061
    engineering-backend-developer-wave-1: 0.0779
    engineering-code-reviewer: 0.0555
    utility-security-auditor-review: 0.0581
    engineering-qa-engineer-wave-2: 0.0949
  cost-usd: 2.5812
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 3
    engineering-solution-designer: 3
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
    engineering-code-reviewer: 1
    utility-security-auditor-review: 1
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-11T08:24:24.725Z
  first-code-latency-ms: 95768725
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  utility-security-auditor-review: 2
  engineering-code-reviewer: 2
locked-fields: []
version: 2
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-019-skill-packages/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: L. Deps M-015, M-014, M-018. Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  utility-security-auditor-design: 1
  engineering-code-reviewer: 4
  utility-security-auditor-review: 1
  engineering-qa-engineer-wave-2: 1
requeued-at:
  utility-security-auditor-review: 2026-12-11T10:50:48.664Z
  engineering-qa-engineer-wave-2: 2026-12-11T10:41:21.704Z
  engineering-code-reviewer: 2026-12-11T10:55:33.000Z
---
# Pipeline State: Skill Packages

## Business Goal

Cài đặt, quản lý và chọn custom skill an toàn: import dir/zip có chống zip-slip/symlink, size cap, checksum và rollback; hiển thị nguồn hiệu lực/shadowed, upgrade có diff và pin; chỉ chọn skill khi điều kiện when/requires.mcp/token_budget thoả, kèm lý do khi không chọn.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-11)
- engineering-qa-engineer-wave-1: Pass (2026-12-11)
- engineering-solution-designer: Pass (2026-12-11)
- utility-security-auditor-design: Pass (2026-12-11)
- engineering-backend-developer-wave-1: Pass (2026-12-11)
- engineering-code-reviewer: Changes-requested (2026-12-11)
- utility-security-auditor-review: queued
- engineering-qa-engineer-wave-2: queued
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-code-reviewer** — Ready to start. Input: `docs/modules/M-019-skill-packages/module-brief.md`.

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
| First-code latency | 95768725 ms (1596 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-11T08:24:24.725Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py |
