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
last-updated: 2026-12-11T12:23:29Z
current-stage: utility-evidence-auditor
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:16Z
  engineering-solution-designer: 2026-12-11T08:20:34Z
  engineering-qa-engineer-wave-1: 2026-12-11T08:20:34Z
  utility-security-auditor-design: 2026-12-11T08:46:33Z
  engineering-backend-developer-wave-1: 2026-12-11T08:59:38Z
  engineering-code-reviewer: 2026-12-11T10:55:33Z
  engineering-qa-engineer-wave-2: 2026-12-11T11:53:47Z
  utility-evidence-auditor: 2026-12-11T11:54:35Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-019-skill-packages
intel-path: docs/intel
stages-queue:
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
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T11:14:50Z
    validation-receipt:
      candidate:
        revision: a0e0ec81de19e471594153ed4bce6c2d0ca2a43f
        tree: 30db1392dd2a6ff9cd0979895b7154b13bdf3c72f453421619dd86ca6d3f4094
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-019
      stage: utility-security-auditor-review
      session: ses_7b4a9e3bb6d22e0ab6ef3640c48068ec08429aef6c59e8b0f3e6f3ef6b9b6532
      seat: security-auditor
      artifact: docs/modules/M-019-skill-packages/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T12:18:12Z
    validation-receipt:
      candidate:
        revision: 62f9ef0c7ff6020166e5a4d615bffb2fa98e2cc4
        tree: bbc12ca8290a4a0dea0dfa72f14ae1acbb27080b766bb172327b8403a6528b1c
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-019
      stage: engineering-code-reviewer
      session: ses_242b41d8ef8d734fcc912fba858b10860478b763a4b953feb7e8f49bff6af49e
      seat: code-reviewer
      artifact: docs/modules/M-019-skill-packages/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-019-skill-packages/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T11:54:34Z
    validation-receipt:
      candidate:
        revision: e3f78070648f9c2219fabba871a9a899fc6e08d9
        tree: e247ec7450add2b9643fa35f45e7318d807e9e187cad4fcaa1f017c49a1154d6
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-019
      stage: engineering-qa-engineer-wave-2
      session: ses_4da40961e608e16fee318a70aa7b7fba5539a321e95f36841d2f6763dbffb488
      seat: qa-engineer
      artifact: docs/modules/M-019-skill-packages/qa/07-qa-report-w2.md
  utility-evidence-auditor:
    verdict: Changes-requested
    artifact: docs/modules/M-019-skill-packages/evidence-audit/09-evidence-audit-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: STALE_RECEIPT
        description: "QA's only executed receipt is on e3f780706; revision 62f9ef0c7 changed six production files after it (git diff --stat e3f780706 62f9ef0c7: loader.py +141, runtime.py +62, manage.py +43, hooks.py +18, skills_router.py +12, factory.py +5). The AC Passes for the delivered revision therefore rest on an older commit. Next action: QA re-runs the battery on 62f9ef0c7 and attaches the new receipts."
        request_ref: AC-10
        check: git diff --stat e3f780706 62f9ef0c7
        task_id: ses_e01e5bc7f942c74fdbf5a87e716e117f62d85f5ccc1dccc5189026c0c85b794d
      - code: ORACLE_ABSENT
        description: "AC-9's load clause has no committed oracle: the pin-at-load fix at loader.py:672-717 is covered only by the reviewer's scratch repro, and none of the eight AC-9 rows in qa/acceptance-map.json exercises a step loading the pinned copy. Next action: QA adds the row and test (workspace 1.2 + project 1.3 with pin 1.2 must put the 1.2 body in the step prompt and report the project copy `pinned`)."
        request_ref: AC-9
        check: git grep -n "apply_pins" -- services/agent-orchestrator/tests
        task_id: ses_e01e5bc7f942c74fdbf5a87e716e117f62d85f5ccc1dccc5189026c0c85b794d
      - code: CONTRADICTED_CLAIM
        description: 'QA records "f067 15 passed / 15" on content identical to the delivered revision, but by static trace the run cannot be green: test_f067:774 asserts the placeholder is absent while the fixture prompt at :756 contains it and app.secret_masker.mask is idempotent (secret_masker.py:16) with no rule matching that shape. Next action: QA re-runs the file, quotes the line-774 result, and either fixes the fixture to use a real key shape (sk-live-…) or corrects the assertion; MF-4 stays open until that receipt exists.'
        request_ref: AC-1
        check: python -m pytest tests/test/acceptance/test_f067_skill_package_install.py -q
        task_id: ses_e01e5bc7f942c74fdbf5a87e716e117f62d85f5ccc1dccc5189026c0c85b794d
    completed-at: 2026-12-11T12:23:28Z
    rework-receipt:
      checkpoint: msg_2650ef110001u2WN2pDLyD8Z96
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
        revision: 62f9ef0c7ff6020166e5a4d615bffb2fa98e2cc4
        tree: bbc12ca8290a4a0dea0dfa72f14ae1acbb27080b766bb172327b8403a6528b1c
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 8d9a01014ff3ae6df3355124dd81dca1e1098d10b4dc972d279619084597a86d
        inputs: bfa4399136cba0f46cba43634fa869d7c0e90c2f8e3698a784b649293cb7f495
        lane: M-019
      stage: utility-evidence-auditor
      session: ses_e01e5bc7f942c74fdbf5a87e716e117f62d85f5ccc1dccc5189026c0c85b794d
      seat: evidence-auditor
      artifact: docs/modules/M-019-skill-packages/evidence-audit/09-evidence-audit-report.md
kpi:
  tokens-total: 388297909
  cycle-time-start: 2026-12-10T05:48:16Z
  tokens-by-stage:
    engineering-business-analyst: 885294
    engineering-qa-engineer-wave-1: 4762956
    engineering-solution-designer: 7051629
    utility-security-auditor-design: 2038703
    engineering-backend-developer-wave-1: 5726421
    engineering-code-reviewer: 3477400
    utility-security-auditor-review: 5721605
    engineering-qa-engineer-wave-2: 1685370
    utility-evidence-auditor: 2390854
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
    engineering-code-reviewer: 0.0637
    utility-security-auditor-review: 0.1185
    engineering-qa-engineer-wave-2: 0.0504
    utility-evidence-auditor: 0.0546
  cost-usd: 4.6582
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-evidence-auditor: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 3
    engineering-solution-designer: 3
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 1
    engineering-code-reviewer: 1
    utility-security-auditor-review: 1
    engineering-qa-engineer-wave-2: 1
    utility-evidence-auditor: 1
  first-code-at: 2026-12-11T08:24:24.725Z
  first-code-latency-ms: 95768725
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  utility-security-auditor-review: 3
  engineering-code-reviewer: 3
  engineering-qa-engineer-wave-2: 2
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
  engineering-code-reviewer: 8
  utility-security-auditor-review: 1
  engineering-qa-engineer-wave-2: 4
  utility-evidence-auditor: 1
requeued-at:
  utility-security-auditor-review: 2026-12-11T11:13:18.974Z
  engineering-qa-engineer-wave-2: 2026-12-11T11:53:47.918Z
  engineering-code-reviewer: 2026-12-11T11:13:18.974Z
deferred-defects:
  - stage: engineering-code-reviewer
    code: AC10_AUDIT_ROW_PER_COPY
    description: "Uninstall writes one audit row per removed directory instead of one per operation: `manage.uninstall_skill` loops every existing copy and appends an `allow` row (`app/skills/manage.py:552-563`), and a project install populates both declared project dirs (`app/skills/install.py:196-197`, `app/extensions/loader.py:609-616`), so a single delete yields two `uninstall` rows. AC-10 freezes exactly one, and the oracle at `tests/test/acceptance/test_f068_skill_scope_version.py:1125` asserts N rows instead of failing. Corrections: emit exactly one `uninstall` row per operation; restore the AC-10 assertion to `== 1`; add a case that installs at project scope (both dirs) and uninstalls."
    request_ref: "AC-10 (Must): Given `SK-9` có bản `project` và bản `workspace`, when operator gỡ bản `project`, then thư mục bản project bị xoá, `SK-9` chuyển sang `effective_level=workspace` với `sha256` của bản workspace, đúng một audit row `uninstall`; gỡ một skill `builtin` ⇒ từ chối `builtin_read_only` và không ghi gì."
    check: python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q (cwd services/agent-orchestrator) — green on 9493bf1dd only because :1125 asserts `len(uninstall_rows) == len(copies)`; with the AC-10 assertion restored to `== 1` and a two-dir project install it is red. This seat's grant refused pytest, so the red condition is established by the code trace above and by the oracle's own assertion.
    task_id: ses_21d4c3b546bba6dd39ed636869babd03e479585d487e07cee888f5d72e4df738
    deferred_by: ses_39dd78abf72fa51d87739c57177657489f8d787691d41fb1052f0e2f8470990a
    at: 2026-12-11T11:22:52Z
  - stage: engineering-code-reviewer
    code: AC9_WORKSPACE_PIN_NOT_IN_INVENTORY
    description: "`GET /skills` reads only one pin layer: `pins = _pins(settings, *_pin_scope(request, request.query_params))` (`app/api/skills_router.py:267`), and `_pin_scope` returns just the project layer when a `project_root` is named (:172-221), while preview/apply use `_governing_pins` which merges global+workspace+project (:320,:342,:224-250). A pin stored with `scope=workspace` is therefore invisible to the inventory: 1.3 is reported effective with `pinned:false`, yet `POST /{id}/upgrade/preview` answers 422 `pinned`. Correction: use `_governing_pins(settings, request, request.query_params)` in the list route and add an oracle that pins at workspace scope then lists."
    request_ref: "AC-9 (Must): Given operator ghim `SK-9` vào `version=1.2`, when một package `1.3` được import hoặc nâng cấp ở bất kỳ cấp nào, then `SK-9` vẫn nạp bản `1.2` (`effective_level`/`version` không đổi), bản `1.3` được báo là `pinned` với `reason_code` `pinned` và không thành hiệu lực."
    check: 'No committed oracle: the AC-9 tests (`tests/test/acceptance/test_f068_skill_scope_version.py:422-456`, `qa/acceptance-map.json:30`) pin the read model directly or at project scope and never list with a workspace-layer pin. Red condition by code trace: after `manage.pin_skill("SK-9","1.2.0",scope="workspace",...)`, `GET /skills?project_root=<registered>` returns 1.3 with `pinned:false` while `POST /skills/SK-9/upgrade/preview` returns 422 `pinned`.'
    task_id: ses_21d4c3b546bba6dd39ed636869babd03e479585d487e07cee888f5d72e4df738
    deferred_by: ses_39dd78abf72fa51d87739c57177657489f8d787691d41fb1052f0e2f8470990a
    at: 2026-12-11T11:22:52Z
  - stage: engineering-qa-engineer-wave-2
    code: AC_NOT_MET
    description: "AC-10 is not met: `manage.uninstall_skill` appends one audit row per removed directory, so a project-scope uninstall writes two `uninstall` rows where AC-10 freezes exactly one. Fix in services/agent-orchestrator/app/skills/manage.py: audit once per operation (after the directory loop) instead of once per removed path, then re-run the oracle; if the intended contract is one row per directory, the analyst must amend AC-10 rather than QA relaxing the assertion."
    request_ref: AC-10
    check: python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q (cwd services/agent-orchestrator) — test_ac10_uninstall_writes_exactly_one_audit_row
    task_id: ses_047b179b03e1510731f031ccf6c668b7ebb1fa99de5b114672c57dddadea6152
    deferred_by: ses_39dd78abf72fa51d87739c57177657489f8d787691d41fb1052f0e2f8470990a
    at: 2026-12-11T11:38:15Z
  - stage: engineering-code-reviewer
    code: AC9_PIN_NOT_APPLIED_AT_LOAD
    description: "Skill pins are enforced in the inventory and the upgrade gate but never in the load that feeds a step: the registry is built from the unpinned, process-global `last_load()` (`app/agents/runtime.py:298`) and `before_step` takes no pin map (`app/extensions/hooks.py:296-307`), although design `00-design-plan.md:25` freezes `hooks.before_step(..., pins)` and `run_step(..., skill_pins)`. An operator who pins SK-9 to 1.2 while a 1.3 copy sits at project scope is told 1.2 is effective while the agent receives the 1.3 prompt — the failure BR-4 exists to prevent, and AC-9's own \"SK-9 vẫn nạp bản 1.2\". Next action: thread `skill_pins` (from `skills.pins` at the request's layer) into the load source and `before_step`, and add an oracle that pins 1.2, installs 1.3 at project scope, runs a step and asserts the loaded manifest version is 1.2. The alternative — narrowing AC-9 to the inventory and the upgrade gate — is a requirement decision for the business-analyst, not a code change."
    request_ref: AC-9
    check: "code trace, no oracle exists: `git grep -in pin -- app/agents/runtime.py app/extensions/hooks.py app/extensions/loader.py app/skills/selection.py` matches only `typing`; `app/agents/runtime.py:298` returns `last_load()`; `app/extensions/hooks.py:296-307` declares no `pins` argument"
    task_id: ses_8957b19fecfe00babe01cd923555bab5d0fa5b4a048850dd7167ea2672e4c81b
    deferred_by: ses_39dd78abf72fa51d87739c57177657489f8d787691d41fb1052f0e2f8470990a
    at: 2026-12-11T11:59:46Z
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
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Pass (2026-12-11)
- utility-evidence-auditor: Changes-requested (2026-12-11)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-evidence-auditor** — Ready to start. Input: `docs/modules/M-019-skill-packages/module-brief.md`.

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
| First-code latency | 95768725 ms (1596 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-11T08:24:24.725Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py |
