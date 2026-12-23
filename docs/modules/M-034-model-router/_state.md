---
feature-id: M-034
feature-name: Model Router
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-004
  - M-016
  - M-028
  - M-029
blocked-by: []
created: 2026-12-22T08:58:50Z
last-updated: 2026-12-23T06:00:15Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:50Z
  engineering-solution-designer: 2026-12-23T02:17:37Z
  engineering-qa-engineer-wave-1: 2026-12-23T02:17:37Z
  engineering-backend-developer-wave-1: 2026-12-23T03:57:54Z
  engineering-qa-engineer-wave-2: 2026-12-23T04:47:53Z
  engineering-code-reviewer: 2026-12-23T04:47:53Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-034-model-router
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T08:58:50Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-034-model-router/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T02:17:36Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-034-model-router/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T05:59:48Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-034-model-router/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T03:57:53Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-034-model-router/dev/05-dev-w1-model-router.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T06:00:10Z
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-034-model-router/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC11_RECOMMEND_FILTERS_AND_SEAM_MISSING
        description: '`GET /models/recommendations` declares only `role` and always calls `recommend(..., scope="global", role=canonical)`; `recommend()` (`app/llm/recommendation.py:441-448`) lacks `project_id`, `run_id`, `quality_map`, `catalog` and calls `role_model_stats(conn, role=canonical)` with no project/run filter. A client sending `?project_id=P1&run_id=R1` gets global unfiltered suggestions and no 422 on bad query types. Add the query params with typed 422, derive scope `("project", project_id)` when given else `("global","")`, and thread `project_id`, `run_id`, `quality_map`, `catalog` through `recommend` into `role_model_stats`/`build_suggestions` (design seams lines 30-31; brief F-113 AC-7/AC-11).'
        request_ref: F-113 AC-11
        check: "new AC-11 probe: `GET /models/recommendations?project_id=P1` must filter/scope (currently identical to unscoped response) and `inspect.signature(app.llm.recommendation.recommend)` must expose `project_id`, `run_id`, `quality_map`, `catalog` (red on d2e854ed6)"
        task_id: ses_54028f435aeaf408acf8a38fa34f8169a4198796ec488f2679897703ce0fcab1
      - code: AC4_TIER_LABEL_DROPPED_ON_ROLE_BINDING
        description: "`LLMFactory._router_effective_binding` returns `(binding, None, None)` at `app/llm/factory.py:455` for `decision.source==\"role_binding\"`; `runtime_for` then passes `tier_label=None` (`:576,:594`), so `CallContext.tier` is `None` and the ledger records `unassigned` instead of the role's effective tier (`\"1\"`..`\"4\"`) whenever `models.routing_bindings` has no entry for that tier — the default path. Return `(binding, decision.tier, decision.tier_label)` for `uses_llm` role-binding routes; leave `client_for`'s `_pair` stamp off so F-126 AC-19's frozen test (`test_usage_tier_ledger.py:429-436`) stays green."
        request_ref: F-112 AC-4
        check: 'aligned AC-4 probe on key-absent runtime: `factory.runtime_for("test_architect")._llm._context.tier == "2"` (currently `None` on d2e854ed6)'
        task_id: ses_54028f435aeaf408acf8a38fa34f8169a4198796ec488f2679897703ce0fcab1
    completed-at: 2026-12-23T05:08:23Z
    rework-receipt:
      checkpoint: msg_2a14ce8e6001h7El6foWDZlNFA
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-034-model-router/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC8_COST_QUALITY_GATE
        description: '`app/llm/recommendation.py:185-201` (`_quality_gate`, called at `:378-381`) accepts a candidate whose both qualities are non-null and `quality_candidate + quality_tolerance < quality_current` (0.84 < 0.90 − 0.05) with `quality_comparable=False`, emitting a `reason="cost"` suggestion, instead of rejecting it per frozen F-113 AC-8(b). Fix: return `None` (reject) in the both-non-null below-tolerance branch; keep `False` only for the missing-quality branch (BR-8).'
        request_ref: AC-8
        check: tests/test/test_model_recommendation.py::test_ac8_cost_reason_quality_tolerance_and_min_saving
        task_id: ses_18d1a58b872d631d988d3f45e06cb4672e3280fde26b7cb873ffadc8dc3133e3
      - code: F120_ROUTING_OFF_ORACLE_CONFLICT
        description: '`tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical` asserts ledger tier `unassigned` by monkeypatching `app.models.tier_router` to `None`, but `LLMFactory` now routes through `app.llm.router` and design line 29 / AC-4 / ruling B2 require `tier_label` `"2"` for any uses_llm route. Needs M-016/F-120 oracle alignment or a designer ruling; outside M-034 QA write scope.'
        request_ref: AC-4
        check: tests/test/test_llm_tier_routing.py::test_routing_off_is_f060_identical
        task_id: ses_18d1a58b872d631d988d3f45e06cb4672e3280fde26b7cb873ffadc8dc3133e3
      - code: F105_SHIPPED_KEY_PIN_DRIFT
        description: "`tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression` has no entry for F-105 keys `explorer.context_aware.enabled` and `explorer.context_aware.max_interactions_per_page` (`app/api/server.py:166-167`); M-034 keys are already in the pin list. Route to the M-010/F-105 owner to refresh the pin."
        request_ref: AC-12
        check: tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression
        task_id: ses_18d1a58b872d631d988d3f45e06cb4672e3280fde26b7cb873ffadc8dc3133e3
    completed-at: 2026-12-23T05:51:42Z
    rework-receipt:
      checkpoint: msg_2a1749569001fNH9JrUryDLGA6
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
  tokens-total: 106386835
  cycle-time-start: 2026-12-22T08:58:50Z
  tokens-by-stage:
    engineering-business-analyst: 2245776
    engineering-solution-designer: 4622480
    engineering-qa-engineer-wave-1: 264050
    engineering-backend-developer-wave-1: 18203396
    engineering-code-reviewer: 3331020
    engineering-qa-engineer-wave-2: 3001183
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 3
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0563
    engineering-solution-designer: 0.104
    engineering-qa-engineer-wave-1: 0.0095
    engineering-backend-developer-wave-1: 0.2383
    engineering-code-reviewer: 0.0824
    engineering-qa-engineer-wave-2: 0.0729
  cost-usd: 1.6873000000000002
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 1
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 1
    engineering-qa-engineer-wave-2: 1
  first-code-at: 2026-12-23T03:42:24.390Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_model_router.py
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
triage-id: TRI-1797929801218-4563
feature-req: |
  file:docs/modules/M-034-model-router/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 1
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 1
---
# Pipeline State: Model Router

## Business Goal

Engine model router theo tầng cho từng role (normalize_role + complexity + role catalog + usage/cost ledger) và engine đề xuất chấm điểm cost/error_rate/quality để gợi ý cấu hình model — đóng khoảng trống mục tiêu 5.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-034-model-router/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1261 min against a triage budget of 102 min (its share of 306 min shared by 3 modules) (12.4x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
