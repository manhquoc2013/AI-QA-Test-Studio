---
feature-id: M-018
feature-name: MCP Connections & Policies
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-015
  - M-014
blocked-by: []
created: 2026-12-10T05:48:12Z
last-updated: 2026-12-10T12:15:37Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:12Z
  engineering-solution-designer: 2026-12-10T11:04:49Z
  engineering-qa-engineer-wave-1: 2026-12-10T11:04:49Z
  utility-security-auditor-design: 2026-12-10T11:10:41Z
  engineering-backend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-frontend-developer-wave-1: 2026-12-10T11:16:28Z
  engineering-qa-engineer-wave-2: 2026-12-10T12:06:15Z
  utility-security-auditor-review: 2026-12-10T12:06:15Z
  engineering-code-reviewer: 2026-12-10T12:06:15Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-018-mcp-connections-policies
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:12Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:04:49Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:15:10Z
    handoff-checkpoint: msg_25fa9dd830011OXinN83jRtcMd
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:16:27Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T11:15:17Z
    handoff-checkpoint: msg_25faa244c001eMIVPv4rl3HM9d
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/dev/05-dev-w1-spine.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:15:35Z
  engineering-frontend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-018-mcp-connections-policies/dev/05-fe-dev-w1-ui.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T12:06:14Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-018-mcp-connections-policies/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: CALLER_MANIFEST_BECOMES_SPAWN_ARGV
        description: "`PUT /mcp/connections/{id}` accepts a body `manifest` for an id absent from the load report (404 `unknown_connection` only when `entry` and `provided` are both `None`), stores a caller-computed digest as the pin, and `set_override(spec=spec_of(provided))` makes that argv the spawned child in the same request. F-064-AC-4 ties the spawn to a declared manifest plus a restart; here an undeclared argv runs immediately. Next action: digest and spec from the load report only, body `manifest` validates-and-compares, restore the 404 guard."
        request_ref: F-064-AC-4
        check: python -m pytest tests/test/test_mcp_connections.py -k unknown_id_with_manifest -q
        task_id: ses_abe04ce6e12a1579111ada86a43795e0e1da1f9a73fd05fb60012dc12a4bcf56
      - code: BOOT_APPLY_MISSING
        description: "No `start()` on the runtime and no caller of `apply()` outside the two routes, so after a service restart an enabled+permitted connection has 0 children (`state=declared`). F-066-AC-1's positive half and F-064-AC-4's \"and restart\" half are unimplemented and `test_one_process_when_met` fakes boot with an enable-time PUT. Next action: apply the gate in lifespan, honouring the durable disable."
        request_ref: F-066-AC-1
        check: python -m pytest tests/test/test_mcp_lifecycle.py -k boot -q
        task_id: ses_abe04ce6e12a1579111ada86a43795e0e1da1f9a73fd05fb60012dc12a4bcf56
      - code: HEALTHZ_DEGRADED_IGNORES_ENABLED
        description: '`server.py:314` computes `failed = any(row["state"]=="failed")` without `enabled`, so a cap-disabled connection keeps `status=degraded`; F-066-AC-4 requires at least one **enabled** failed connection. `test_mcp_lifecycle.py:258` asserts degraded while `:263` asserts `enabled is False`, so the oracle locks the wrong side in. Next action: filter on `enabled`; flip `:258` and add the disabled+failed→ok case.'
        request_ref: F-066-AC-4
        check: services/agent-orchestrator/tests/test/test_mcp_lifecycle.py:258
        task_id: ses_abe04ce6e12a1579111ada86a43795e0e1da1f9a73fd05fb60012dc12a4bcf56
      - code: ENV_ALLOWLIST_BYPASS
        description: "`resolve_child_ref` (`process.py:74-80`) returns `os.environ[name]` for any `env://` name without a denied substring, bypassing the `QA_/TEST_/E2E_` namespace allowlist `resolve_secret` enforces (`secrets.py:107-108`); the `_DENIED_SEGMENTS` list only reroutes to the resolver already in use. `env://DATABASE_URL` now reaches a third-party child — the ADR-006 zero-leak surface F-064-AC-3 cites is broken at the M-014 seam. Next action: delete the fast path and keep `resolve_secret`, or tighten the manifest env grammar to the same namespace; do not widen the resolver."
        request_ref: F-064-AC-3
        check: services/agent-orchestrator/app/extensions/mcp/process.py:74
        task_id: ses_abe04ce6e12a1579111ada86a43795e0e1da1f9a73fd05fb60012dc12a4bcf56
      - code: REASON_OUTSIDE_CLOSED_SET
        description: "`reason` is projected as `manifest_changed` (`runtime.py:188` → `mcp_connections_router.py:81`), `not_loaded` (`:81`) and `bundled` (`runtime.py:178`), outside F-066's closed five and outside F-064-AC-4's `reason=\"opt_in_required\"` for a never-opted record; the FE map hard-codes the extras and `test_mcp_lifecycle.py:184-208` uses an `or` that cannot fail on it. Next action: project digest mismatch and ¬enabled to `opt_in_required`, keep `manifest_changed` in `rejected` only, drop `not_loaded`/`bundled` from `reason`."
        request_ref: F-064-AC-4
        check: python -m pytest tests/test/test_mcp_lifecycle.py -k changed_manifest_requires_new_opt_in -q
        task_id: ses_abe04ce6e12a1579111ada86a43795e0e1da1f9a73fd05fb60012dc12a4bcf56
      - code: STALE_ACCEPTANCE_MAP_AND_RECEIPT
        description: "F-066-AC-7 — \"moi server chi spawn dung 1 lan (khong double-spawn do hai duong khoi dong)\" — has no row in `qa/acceptance-map.json`; ≥12 of the map's 39 rows name test functions that do not exist in the named file, the `over_capacity` oracle is absent, and no green receipt exists for f1c7a8512 (QA's record is the wave-1 TDD-red run). Next action: regenerate the map from delivered test names, add AC-7 and over_capacity, and re-run the three pytest suites plus `node --test` at the handed-over revision."
        request_ref: F-066-AC-7
        check: python -m pytest tests/test/test_mcp_lifecycle.py -k bundled_not_counted_single_spawn -q
        task_id: ses_abe04ce6e12a1579111ada86a43795e0e1da1f9a73fd05fb60012dc12a4bcf56
    completed-at: 2026-12-10T12:12:55Z
    rework-receipt:
      checkpoint: msg_25fdeef1f001OEcea811lQnnbS
      targets:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  utility-security-auditor-review:
    verdict: Changes-requested
    artifact: docs/modules/M-018-mcp-connections-policies/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: M18-1
        description: "`PUT /mcp/connections/{id}` with a body `manifest` spawns a caller-chosen argv (CWE-94/829, Critical). Closure: delete `manifest` from `BODY_FIELDS` (`connection_keys.py:21`), refuse ids absent from the load report with `unknown_connection`, drop `set_override`/`spec_of(provided)` so the gate reads argv from `loaded()` only, and invert `test_manifest_boundary_values_are_accepted`."
        request_ref: F-064-AC-2
        check: python -m pytest services/agent-orchestrator/tests/test/test_mcp_connections.py::test_put_manifest_is_not_a_declaration_source -q
        task_id: ses_effdbb15f6d245d4245cd57775d7b8f5b338c3386fc11a53c54ebc0b2de5e631
      - code: M18-3
        description: "A non-global `PUT /mcp/connections` re-materialises the inherited global list and spawns a process-wide child that `/healthz` and the restart-cap durable disable cannot see (CWE-669/863, Medium). Closure: compute the spawn set from the global layer only, or scope the registry per `(scope,scope_id)` and project `health_rows` over every live layer."
        request_ref: F-064-AC-4
        check: python -m pytest services/agent-orchestrator/tests/test/test_mcp_connections.py::test_project_scope_cannot_resurrect_a_revoked_global_opt_in -q
        task_id: ses_effdbb15f6d245d4245cd57775d7b8f5b338c3386fc11a53c54ebc0b2de5e631
    completed-at: 2026-12-10T12:12:58Z
    rework-receipt:
      checkpoint: msg_25fdeef1f001OEcea811lQnnbS
      targets:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: BOOT_APPLY_MISSING
        description: "F-066-AC-1's \"both conditions met ⇒ exactly 1 child\" holds only at `PUT` time. At boot it does not: `app/api/server.py:243-251` (lifespan) starts only the bundled `_app.state.mcp`; `McpConnectionsRuntime` is built at `:300-304` and never started; `app/mcp/runtime.py` has no `start()` although `design/00-design-plan.md:26,33` names it. A connection persisted with `enabled=true` and a matching `manifest_sha256` therefore gets 0 children after every restart, and custom children are never stopped on shutdown (`server.py:254-255` stops bundled only). Next action: implement `McpConnectionsRuntime.start()` (gate the persisted records against the current policy, then the single `McpRegistry.start` door) and wire it into the lifespan on both edges, then add the positive boot-resume oracle the acceptance map already declares."
        request_ref: F-066-AC-1
        check: pytest services/agent-orchestrator/tests/test/test_mcp_lifecycle.py::test_opted_in_connection_runs_with_exactly_one_child
        task_id: ses_52d9b3c4f37495dfdc3e3df53613e4c8890edf1f90244979a8da43d050de623f
      - code: OPT_IN_NOT_RESUMED_AFTER_RESTART
        description: "Same root cause as BOOT_APPLY_MISSING, distinct Must AC. F-064-AC-4's second clause (\"… va restart, tien trinh moi duoc spawn\") is violated in both directions: the spawn happens during the PUT (no restart needed) and after the restart there is none, so the operator's opt-in is silently lost on every service bounce. Only apply sites are `app/api/mcp_connections_router.py:221,259`; `app/api/server.py:300-304` never applies; the two reboot tests assert only the negative direction and pass vacuously. Fixed by the same lifespan wiring; then assert the restart half explicitly."
        request_ref: F-064-AC-4
        check: pytest services/agent-orchestrator/tests/test/test_mcp_lifecycle.py::test_opted_in_connection_runs_with_exactly_one_child
        task_id: ses_52d9b3c4f37495dfdc3e3df53613e4c8890edf1f90244979a8da43d050de623f
    completed-at: 2026-12-10T12:13:00Z
    rework-receipt:
      checkpoint: msg_25fdeef1f001OEcea811lQnnbS
      targets:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-frontend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
kpi:
  tokens-total: 54648978
  cycle-time-start: 2026-12-10T05:48:12Z
  tokens-by-stage:
    engineering-business-analyst: 3001099
    engineering-solution-designer: 3732394
    utility-security-auditor-design: 1711096
    engineering-qa-engineer-wave-1: 4844255
    engineering-backend-developer-wave-1: 3223574
    engineering-frontend-developer-wave-1: 3688053
    engineering-code-reviewer: 2870493
    utility-security-auditor-review: 2391051
    engineering-qa-engineer-wave-2: 3297538
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0697
    engineering-solution-designer: 0.0943
    utility-security-auditor-design: 0.0509
    engineering-qa-engineer-wave-1: 0.0843
    engineering-backend-developer-wave-1: 0.0497
    engineering-frontend-developer-wave-1: 0.0637
    engineering-code-reviewer: 0.073
    utility-security-auditor-review: 0.0693
    engineering-qa-engineer-wave-2: 0.0762
  cost-usd: 1.0948
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-frontend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-frontend-developer-wave-1: 1
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-10T11:09:05.035Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_mcp_policy.py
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
triage-id: TRI-1796900252206-32dd
feature-req: |
  file:docs/modules/M-018-mcp-connections-policies/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: L. Deps per dispatch brief and MODULE_PLAN §1.2: M-015, M-014 (the P6 appendix also lists M-009 — unresolved, recorded in the lane verdict). Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  utility-security-auditor-design: 1
  engineering-backend-developer-wave-1: 1
  engineering-code-reviewer: 1
  utility-security-auditor-review: 1
  engineering-qa-engineer-wave-2: 1
---
# Pipeline State: MCP Connections & Policies

## Business Goal

Quản lý kết nối MCP custom (manifest 3 cấp, opt-in rõ ràng, start/stop/restart có kiểm soát crash-loop và kill cả cây tiến trình) và điều kiện sử dụng tool (rule when/then, deny-wins, lọc list_tools, max_calls, simulate) để agent chỉ dùng những tool đã được phép và giải thích được lý do bị chặn.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-10)
- engineering-solution-designer: Pass (2026-12-10)
- utility-security-auditor-design: Pass (2026-12-10)
- engineering-qa-engineer-wave-1: Pass (2026-12-10)
- engineering-backend-developer-wave-1: Pass (2026-12-10)
- engineering-frontend-developer-wave-1: Pass (2026-12-10)
- engineering-code-reviewer: Changes-requested (2026-12-10)
- utility-security-auditor-review: Changes-requested (2026-12-10)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-10)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-018-mcp-connections-policies/module-brief.md`.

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

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
