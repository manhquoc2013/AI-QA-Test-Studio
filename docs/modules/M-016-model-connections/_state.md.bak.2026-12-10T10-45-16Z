---
feature-id: M-016
feature-name: Model Connections
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-015
  - M-004
blocked-by: []
created: 2026-12-10T05:48:03Z
last-updated: 2026-12-10T10:39:35Z
current-stage: utility-security-auditor-review
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:03Z
  engineering-solution-designer: 2026-12-10T09:46:08Z
  engineering-qa-engineer-wave-1: 2026-12-10T09:46:08Z
  utility-security-auditor-design: 2026-12-10T09:50:04Z
  engineering-backend-developer-wave-1: 2026-12-10T09:53:45Z
  engineering-qa-engineer-wave-2: 2026-12-10T10:28:26Z
  utility-security-auditor-review: 2026-12-10T10:28:26Z
  engineering-code-reviewer: 2026-12-10T10:28:26Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-016-model-connections
intel-path: docs/intel
stages-queue:
  - utility-security-auditor-review
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:03Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T09:46:08Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T09:50:03Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T09:53:42Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T09:53:44Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-016-model-connections/dev/05-dev-w1-model-connections.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-10T10:39:34Z
    handoff-checkpoint: msg_25f895e1d001CfuvtbWL6aSrSL
  utility-security-auditor-review:
    verdict: Changes-requested
    artifact: docs/modules/M-016-model-connections/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: TM2_HEADER_PLAINTEXT
        description: 'F-057-AC-4 requires a header value to pass `parse_secret_ref`-style masking before it enters the row; the implementation instead accepts any bare string the masker does not recognise, so the value is stored in `app_settings.value_json`, copied verbatim into `app_settings_audit.new_value_json` and returned verbatim by `GET /models/providers` (providers.py:236-262, store.py:296-300, providers.py:325-330, registry.py:165-172). A 32-char hex key under `x-tenant` matches no masker pattern and survives. Fix: require `{"$secret": ref}` per header value via `parse_secret_ref`, or drop `headers` until the client sends them. Closure: that case ⇒ 422 `invalid_secret_ref`, 0 rows, 0 audit; then `SELECT value_json FROM app_settings` holds no bare header value and `scan_db` is clean.'
        request_ref: F-057-AC-4
        check: python -m pytest "tests/test/test_model_providers.py::test_header_values_go_through_parse_secret_ref" -q
        task_id: ses_ace0ef9b11681f9367f3fbacc3d6f654b4bb88224a647981085feb74faea4f3e
      - code: TM3_TEST_SEAM_REGRESSION
        description: "Routing the runtime client through `_OPENER` (adapter.py:150) left M-004's tests monkeypatching `app.llm.adapter.urllib.request.urlopen`, a symbol the code no longer calls, so three adapter oracles cannot intercept and the request-shape and zero-leak contracts are no longer enforced (tests/test/test_test_architect.py:455,883; tests/test/test_agent_runtime_contracts.py:134). Fix: make the opener injectable (`opener=None` defaulting to `_OPENER`) and pass the fake from the tests; add a 302 case asserting one outbound request and no `Authorization` at the redirect target. Closure: both files green."
        check: python -m pytest tests/test/test_test_architect.py tests/test/test_agent_runtime_contracts.py -q
        task_id: ses_ace0ef9b11681f9367f3fbacc3d6f654b4bb88224a647981085feb74faea4f3e
    completed-at: 2026-12-10T10:34:28Z
    rework-receipt:
      checkpoint: msg_25f84ca090017Lb8eC1JDoyg2Y
      targets:
        - engineering-backend-developer-wave-1
      invalidated:
        - engineering-qa-engineer-wave-2
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - utility-security-auditor-design
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-016-model-connections/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: REVIEW_BINDINGS_ETAG_CAS
        description: "`GET /models/bindings` returns the ladder's inherited revision as its ETag while `PUT /models/bindings` CASes the target layer's revision, so a scoped read→write cycle livelocks on 409 `current_revision=0`. Fix: make the GET report the target layer's revision, or CAS the layer the GET reported; add the scoped case to test_model_bindings.py."
        request_ref: F-059-AC-6
        check: test_scoped_get_etag_is_accepted_by_put
        task_id: ses_4c3025fabe19543f326f78a65cca1c27e58b41d952eab156482a879aadeb7955
      - code: REVIEW_PROVIDERS_LAYER_READ
        description: "`GET /models/providers` and `POST /models/providers/{id}/test` read only the exact layer, so a provider stored at `global` is invisible and untestable at project scope although the factory resolves it. Fix: read both through the ladder (`read_providers`), keeping the layer revision for the write precondition only."
        request_ref: correctness of the provider CRUD with mandatory CAS and ETag
        check: test_provider_stored_at_global_is_listed_and_testable_at_project_scope
        task_id: ses_4c3025fabe19543f326f78a65cca1c27e58b41d952eab156482a879aadeb7955
    completed-at: 2026-12-10T10:34:29Z
    rework-receipt:
      checkpoint: msg_25f84ca090017Lb8eC1JDoyg2Y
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
  tokens-total: 71757338
  cycle-time-start: 2026-12-10T05:48:03Z
  tokens-by-stage:
    engineering-business-analyst: 1306279
    engineering-solution-designer: 1611501
    utility-security-auditor-design: 791742
    engineering-qa-engineer-wave-1: 1555797
    engineering-backend-developer-wave-1: 23892169
    engineering-qa-engineer-wave-2: 1339262
    utility-security-auditor-review: 1135681
    engineering-code-reviewer: 1117424
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0419
    engineering-solution-designer: 0.0546
    utility-security-auditor-design: 0.0354
    engineering-qa-engineer-wave-1: 0.049
    engineering-backend-developer-wave-1: 0.2344
    engineering-qa-engineer-wave-2: 0.031
    utility-security-auditor-review: 0.0435
    engineering-code-reviewer: 0.0335
  cost-usd: 0.9348999999999998
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 3
    utility-security-auditor-design: 3
    engineering-qa-engineer-wave-1: 4
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 3
    utility-security-auditor-review: 3
    engineering-code-reviewer: 3
  first-code-at: 2026-12-10T09:48:13.764Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_model_providers.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 2
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-016-model-connections/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: L (security design + review, evidence audit, QA wave 2). Deps M-015, M-004. Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  utility-security-auditor-review: 1
  engineering-code-reviewer: 1
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-10T10:34:28.054Z
---
# Pipeline State: Model Connections

## Business Goal

Người dùng tự cấu hình nhiều nhà cung cấp model: provider record (kind, base_url, timeout, headers allowlist, enabled) với secret là tham chiếu, test kết nối bounded 5 s không echo key, map 5 role → model/binding có fallback, và LLMFactory nối runtime thật — thiếu cấu hình thì /healthz degraded thay vì crash.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-10)
- engineering-solution-designer: Pass (2026-12-10)
- utility-security-auditor-design: Pass (2026-12-10)
- engineering-qa-engineer-wave-1: Pass (2026-12-10)
- engineering-backend-developer-wave-1: Pass (2026-12-10)
- utility-security-auditor-review: Changes-requested (2026-12-10)
- engineering-code-reviewer: Changes-requested (2026-12-10)
- engineering-qa-engineer-wave-2: running (started 2026-12-10 10:28Z)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-security-auditor-review** — Ready to start. Input: `docs/modules/M-016-model-connections/module-brief.md`.

## Next Action

Next stage `utility-security-auditor-review` — dispatched by the project manager (via the build receptionist) together with every other stage its last `sdlc_stage_done` listed in `next_dispatch.ready_level` (one task-batch per level); no slash command to run.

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
