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
last-updated: 2026-12-11T10:36:07Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:16Z
  engineering-solution-designer: 2026-12-11T08:20:34Z
  engineering-qa-engineer-wave-1: 2026-12-11T08:20:34Z
  utility-security-auditor-design: 2026-12-11T08:46:33Z
  engineering-backend-developer-wave-1: 2026-12-11T08:59:38Z
  engineering-qa-engineer-wave-2: 2026-12-11T09:36:35Z
  utility-security-auditor-review: 2026-12-11T09:36:35Z
  engineering-code-reviewer: 2026-12-11T09:36:35Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-019-skill-packages
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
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
    completed-at: 2026-12-11T10:36:03Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-019-skill-packages/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AUDIT_TRAIL_MISSING
        description: "No route in api/skills_router.py passes `audit=` (the token does not occur in the file), so install/preview/apply/uninstall/pin/unpin write zero plugin_audit rows and a refused write yields no `deny` row. Next action: resolve PluginAuditWriter from app state and pass it to every skills call."
        request_ref: AC-2
        check: git grep -n "audit" 331c333a3 -- services/agent-orchestrator/app/api/skills_router.py (no match)
        task_id: ses_c2304a881c8f4c16ffaad586516c540a8b52e8b5b9d61a349f8fb29b470eb980
      - code: APPLY_GATE_BYPASSED
        description: "manage.py:425-429 skips the digest check when source_sha256 is absent and skillsClient.ts:111-122 never sends it; apply_token is generated (manage.py:388) and verified nowhere, and _commit names the target from staged.skill_id, so an un-previewed or mismatched package is written. Next action: verify the token server-side and bind skill_id + source digest."
        request_ref: AC-7
        check: git grep -n "apply_token" 331c333a3 -- services/agent-orchestrator/app/skills/manage.py (producer only, no verifier)
        task_id: ses_c2304a881c8f4c16ffaad586516c540a8b52e8b5b9d61a349f8fb29b470eb980
      - code: WRITE_ROOT_UNTRUSTED
        description: "router:155/175/195 take `root` from the request body (caller-chosen absolute write root) and link refusal exists only for two components of uninstall (manage.py:485-490), none on install/apply create+replace. Next action: anchor root to the service's extensions root and lstat-refuse every component."
        request_ref: AC-6
        check: findstr /n "body.get(\"root\")" services/agent-orchestrator/app/api/skills_router.py → 155,175,195
        task_id: ses_c2304a881c8f4c16ffaad586516c540a8b52e8b5b9d61a349f8fb29b470eb980
      - code: SELECTION_READBACK_UNWIRED
        description: "router:258 reads app.state.skill_trail, which nothing assigns; design:34's app/llm/factory.py and app/extensions/hooks.py are absent from the diff, so GET /skills/selection always answers {\"steps\": []} while the runtime only appends to its own selection_traces (runtime.py:314). Next action: wire the process trail and make the AC-17 oracle read the route."
        request_ref: AC-17
        check: git grep -n "skill_trail" 331c333a3 -- services/agent-orchestrator (read only, no assignment)
        task_id: ses_c2304a881c8f4c16ffaad586516c540a8b52e8b5b9d61a349f8fb29b470eb980
      - code: UI_API_CONTRACT_MISMATCH
        description: "skillsClient.ts sends `projectRoot`/body `scope` where the router reads `project_root` (151,171,191,227) and query `scope` (207), and pin writes scope_id from a raw path (233) while list resolves it (140) — project installs land in the base root and pins never apply. Next action: send snake_case keys/query params and one resolved scope_id."
        request_ref: AC-9
        check: findstr /n "projectRoot" apps/desktop-ui/src/components/skills/skillsClient.ts vs findstr /n "project_root" services/agent-orchestrator/app/api/skills_router.py
        task_id: ses_c2304a881c8f4c16ffaad586516c540a8b52e8b5b9d61a349f8fb29b470eb980
    completed-at: 2026-12-11T09:43:35Z
    rework-receipt:
      checkpoint: msg_2647c8ff5001KTS5IXDS45B1Bz
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  utility-security-auditor-review:
    verdict: Changes-requested
    artifact: docs/modules/M-019-skill-packages/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SEC-2-WRITE-PATH-LINK-REFUSAL
        description: "No per-component link refusal before create/replace/delete: `install.py:236-259` performs none and `manage.py:489` uses junction-blind `Path.is_symlink()` on 2 of 4 project components, so a junction at `&lt;project_root&gt;/.qa` or `.qa/extensions` escapes the tree. Fix: one `_refuse_linked_components(path, floor)` reusing `extensions/loader._is_link` (`loader.py:51`) in `install._commit`, `manage.apply_upgrade`, `manage.uninstall_skill`; then make the named tests green. Route: backend-developer wave 2."
        check: 'python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -k "junction_at_qa or junction_below_project_root" -q (cwd services/agent-orchestrator) — exits 5, "no tests ran": test_ac10_uninstall_refuses_junction_at_qa_and_qa_extensions and test_f067_skill_package_install.py::test_ac1_install_refuses_junction_below_project_root are absent at 331c333a3'
        task_id: ses_9d3f55d2acc76db7df011dbda91895b1829c90b3460e5bc669cef504ac679522
      - code: SEC-3-APPLY-TOKEN-UNVERIFIED
        description: "`apply_token` is produced by `preview_upgrade` (`manage.py:336-344,388`) and never read by `apply_upgrade` (`398-459`), so source, `source_sha256`, `from_version` and the installed skill id are all caller-chosen; a package other than the reviewed one installs. Fix: recompute the token from the freshly staged package, `str(existing[0])`, the installed version and `staged.version`, compare it to the body, and require `staged.skill_id == skill_id`. Route: backend-developer wave 2."
        check: "python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -k apply_token_bound -q (cwd services/agent-orchestrator) — exits 5: test_ac7_apply_token_bound_to_previewed_digest_and_swap_refused is absent at 331c333a3"
        task_id: ses_9d3f55d2acc76db7df011dbda91895b1829c90b3460e5bc669cef504ac679522
      - code: SEC-1-DIR-SOURCE-UNBOUNDED-READ
        description: "Directory-source ingest reads each entry whole (`loader.py:167` `read_bytes()`) before `_Writer.add` checks the byte cap, so a large file in a dir package exhausts memory instead of aborting at cap+1; the zip half is correct. Fix: chunk-read `max_bytes - size_bytes + 1` in `_stage_dir` and check the cap before writing, mirroring `_stage_zip`. Route: backend-developer wave 2."
        check: "python -m pytest tests/test/acceptance/test_f067_skill_package_install.py -k dir_source_aborts -q (cwd services/agent-orchestrator) — exits 5: test_ac3_dir_source_aborts_at_byte_cap_without_reading_past_it is absent at 331c333a3"
        task_id: ses_9d3f55d2acc76db7df011dbda91895b1829c90b3460e5bc669cef504ac679522
      - code: F-1-SKILL-ID-PATH-ESCAPE
        description: "The `skill_id` path param is joined unvalidated (`manage.py:180`); `DELETE /skills/%2E%2E?scope=workspace` satisfies the `manage.py:485-491` guard and `rmtree`s the whole level tree. Fix: validate `skill_id` against `manifest._ID_RE` on all six id routes and reject dot segments in `_existing_packages`. Route: backend-developer wave 2."
        check: "python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -k parent_segment_skill_id -q (cwd services/agent-orchestrator) — exits 5: test_ac10_uninstall_refuses_parent_segment_skill_id is absent at 331c333a3"
        task_id: ses_9d3f55d2acc76db7df011dbda91895b1829c90b3460e5bc669cef504ac679522
      - code: SEC-5-AUDIT-SINK-UNWIRED
        description: "Install, upgrade and uninstall pass no audit sink from the router, so `audit_row` returns at `install.py:104` and no operation row exists; `uninstall`/`upgrade` would also fall back to `loaded` pending business-analyst R-1. Fix: pass `app.state.extensions.audit` into all three verbs and assert one row per operation. Route: backend-developer wave 2, R-1 to business-analyst."
        request_ref: AC-2
        check: "python -m pytest tests/test/acceptance/test_f067_skill_package_install.py -k install_route_writes_one_audit_row -q (cwd services/agent-orchestrator) — exits 5: test_ac2_install_route_writes_one_audit_row is absent at 331c333a3"
        task_id: ses_9d3f55d2acc76db7df011dbda91895b1829c90b3460e5bc669cef504ac679522
      - code: SEC-4-CONSENT-SURFACE-MISSING
        description: "Install shows no consent: `InstallReport` lacks prompt excerpt, `requires_mcp` and `permissions`, nothing in `app/skills/**` imports the masker, and `SkillsSection.tsx:125-131` installs on one click (upgrade renders raw `manifest_changes`). Fix: add a `mask`-ed excerpt plus `requires_mcp`/`permissions` to the report and render them before Import. Route: backend-developer (WO-05)."
        request_ref: AC-1
        check: node --test tests/skills_settings.test.ts (cwd apps/desktop-ui) — AC-1 has no assertion on prompt excerpt, requires_mcp or permissions at 331c333a3
        task_id: ses_9d3f55d2acc76db7df011dbda91895b1829c90b3460e5bc669cef504ac679522
    completed-at: 2026-12-11T09:43:36Z
    rework-receipt:
      checkpoint: msg_2647c8ff5001KTS5IXDS45B1Bz
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-019-skill-packages/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC_NOT_MET
        description: "AC-10 / SEC-2 not met: `uninstall_skill` deletes a package outside the project tree when the target path crosses a junction, and never checks the `.qa` or `.qa/extensions` components. Fix in services/agent-orchestrator/app/skills/manage.py: lstat-refuse every component from project_root down using the F-049 `_is_link` helper (S_ISLNK or FILE_ATTRIBUTE_REPARSE_POINT), then re-run the oracle."
        request_ref: AC-10
        check: python -m pytest tests/test/acceptance/test_f068_skill_scope_version.py -q (cwd services/agent-orchestrator) — test_ac10_uninstall_refuses_linked_skills_dir_and_deletes_nothing_outside
        task_id: ses_047b179b03e1510731f031ccf6c668b7ebb1fa99de5b114672c57dddadea6152
    completed-at: 2026-12-11T09:43:38Z
    rework-receipt:
      checkpoint: msg_2647c8ff5001KTS5IXDS45B1Bz
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 191422165
  cycle-time-start: 2026-12-10T05:48:16Z
  tokens-by-stage:
    engineering-business-analyst: 885294
    engineering-qa-engineer-wave-1: 4762956
    engineering-solution-designer: 7051629
    utility-security-auditor-design: 2038703
    engineering-backend-developer-wave-1: 46804516
    engineering-code-reviewer: 2887023
    utility-security-auditor-review: 1417204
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
    engineering-backend-developer-wave-1: 0.3632
    engineering-code-reviewer: 0.0667
    utility-security-auditor-review: 0.0468
    engineering-qa-engineer-wave-2: 0.0949
  cost-usd: 1.9790999999999999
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
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-11T08:24:24.725Z
  first-code-latency-ms: 95768725
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/acceptance/test_f067_skill_package_install.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count: {}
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
  engineering-code-reviewer: 1
  utility-security-auditor-review: 1
  engineering-qa-engineer-wave-2: 1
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
- utility-security-auditor-review: Changes-requested (2026-12-11)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-11)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-019-skill-packages/module-brief.md`.

## Next Action

Next stage `engineering-qa-engineer-wave-2` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
