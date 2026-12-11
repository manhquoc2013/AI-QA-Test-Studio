---
feature-id: M-017
feature-name: Adaptive Reasoning
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-016
  - M-004
blocked-by: []
created: 2026-12-10T05:48:08Z
last-updated: 2026-12-11T04:35:20Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-10T05:48:08Z
  engineering-solution-designer: 2026-12-11T03:02:21Z
  engineering-qa-engineer-wave-1: 2026-12-11T03:02:21Z
  utility-security-auditor-design: 2026-12-11T03:08:11Z
  engineering-backend-developer-wave-1: 2026-12-11T03:11:38Z
  engineering-qa-engineer-wave-2: 2026-12-11T03:54:43Z
  utility-security-auditor-review: 2026-12-11T03:54:43Z
  engineering-code-reviewer: 2026-12-11T03:54:43Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-017-adaptive-reasoning
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-10T05:48:08Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:02:21Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:08:10Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:10:15Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T04:35:09Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/dev/05-dev-w1-adaptive-reasoning.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T03:54:42Z
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T04:09:01Z
    validation-receipt:
      candidate:
        revision: cff7cf7f6f8ba4478d3ab99471165445e4a43ae6
        tree: 40028db8747d6cac69a5e20c380f526346b9918060acf34af03bf3ef4c8255e8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-017
      stage: engineering-code-reviewer
      session: ses_4064d50d95442a4bff1c8839a7321fa117668302f8adb356ded2c37247a35c6e
      seat: code-reviewer
      artifact: docs/modules/M-017-adaptive-reasoning/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Pass
    artifact: docs/modules/M-017-adaptive-reasoning/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-11T04:09:14Z
    validation-receipt:
      candidate:
        revision: cff7cf7f6f8ba4478d3ab99471165445e4a43ae6
        tree: 40028db8747d6cac69a5e20c380f526346b9918060acf34af03bf3ef4c8255e8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-017
      stage: utility-security-auditor-review
      session: ses_b242e0d5e5b10ce9594ebb04739b05f5c45b5beae7cba3c2e94b7266fb2728d1
      seat: security-auditor
      artifact: docs/modules/M-017-adaptive-reasoning/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: CRITERION_UNVERIFIED
        description: 'F-062-AC-5, second case is not implemented: `SettingsDialog.tsx:184` renders `<ReasoningStatus automaticCopy={AUTOMATIC_REASONING_COPY} />` with no `override`, although `describeReasoning` would render `"high · project"`. The only test for it is skipped ("SettingsDialog … has no store access yet"), and the dev report claims it works. Next action: resolve `reasoning.override` in the settings screen and pass `{level, scope}`.'
        request_ref: trường hợp sau nêu mức + phạm vi đang thắng
        check: node --test tests/reasoning_settings.test.ts → tests 5, pass 4, fail 0, skipped 1 ("F-062-AC-5 the dialog passes the winning override row to the line")
        task_id: ses_1c861583bbc7cc86af0a2acf5fc6ddfae88652d3699b519b10794ca6dbeb56be
      - code: CRITERION_UNVERIFIED
        description: 'F-063-AC-3: (a) `MAX_TOKENS_MULTIPLIER["low"]` is 1.0 in `complexity.py:35` where the AC names 1.25; (b) no base is taken from the M-016 binding, so the scaled ceiling never reaches the wire (`runtime.py:364` sends the raw argument); (c) charge is `estimate + raw max_tokens` (`runtime.py:292`). The developer recorded (c) as an `assumption:` with owner "orchestrator". Next action: implement the binding base + ceiling, or have the analyst/designer amend the AC — and correct the multiplier table either way.'
        request_ref: charge = `estimate_tokens(system, user) + trần hiệu lực`
        check: pytest tests/test/test_reasoning_runtime.py -q -k ac3 → 3 passed while the ceiling is never charged and `low=1.0`; `test_f063_ac3_charge_stays_between_base_and_double_base` passes for both formulas
        task_id: ses_1c861583bbc7cc86af0a2acf5fc6ddfae88652d3699b519b10794ca6dbeb56be
      - code: CRITERION_UNVERIFIED
        description: "F-063-AC-2, second clause: the effort is correctly withheld from a provider that declares no support, but no level ceiling is applied — there is no binding base to scale, so the wire carries `max_tokens=None` and the budget gate charges the prompt only. Same root as the F-063-AC-3 blocker; closing that one should close this clause, with its own payload assertion."
        request_ref: then không gửi effort nhưng trần token theo level vẫn áp (BR-063-3)
        check: pytest tests/test/test_reasoning_runtime.py -q -k ac2 → 3 passed for the remap half; no test asserts a level ceiling on the unsupported branch
        task_id: ses_1c861583bbc7cc86af0a2acf5fc6ddfae88652d3699b519b10794ca6dbeb56be
      - code: CRITERION_UNVERIFIED
        description: 'F-063-AC-6: the closed set of 6 is pinned, but the refusal path the AC names does not exist. `UnknownReasonError` is defined and exported and never raised anywhere in `app/`; no endpoint takes a `reason`, so there is no 422 `unknown_reason`; a bogus reason is refused only by `Enum("because")` raising the native `ValueError`, which is what keeps the test green. Design line 57 recorded this reading and assigned it to qa-engineer + business-analyst. Next action: the analyst decides whether the 422 clause stands (then a surface must validate it) or the AC is amended.'
        request_ref: bị từ chối (422 `unknown_reason` ở API, `UnknownReasonError` trong code) và không bao giờ được phát ra
        check: pytest tests/test/test_reasoning_runtime.py -q -k ac6_out_of_set → 1 passed on the native Enum ValueError; `git grep UnknownReasonError` over `app/` returns only its definition and `__all__`
        task_id: ses_1c861583bbc7cc86af0a2acf5fc6ddfae88652d3699b519b10794ca6dbeb56be
      - code: ACCEPTANCE_ORACLE_NAME_MISMATCH
        description: '`qa/acceptance-map.json` names two F-062-AC-5 cases that do not exist under those names ("F-062-AC-5 no interactive reasoning control in the settings dialog", "F-062-AC-5 read-only line shows the automatic copy"); the file holds "… in the settings surface" and "… the dialog renders the read-only line with the automatic copy". Nothing executes the mapped cases and the module gate refuses a Pass on it. Next action: correct the two `test_name` values (map edit only).'
        check: ai-kit verify --as-gate --module M-017 → would_pass:false, 2 × acceptance_oracle/acceptance_case_test_missing
        task_id: ses_1c861583bbc7cc86af0a2acf5fc6ddfae88652d3699b519b10794ca6dbeb56be
    completed-at: 2026-12-11T04:09:19Z
    rework-receipt:
      checkpoint: msg_2634a8750001Rn9lMWpsnEvNfN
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
    validation-receipt:
      candidate:
        revision: cff7cf7f6f8ba4478d3ab99471165445e4a43ae6
        tree: 40028db8747d6cac69a5e20c380f526346b9918060acf34af03bf3ef4c8255e8
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 3c7f4e05e518ff37a1a225cccac3322afc71a09e2c86f3ce7c3e43f2b582a95a
        inputs: 97e013042ffb4d98de487aa4f2c8ef8239bc929347188240be9d4d1e7d855e7a
        lane: M-017
      stage: engineering-qa-engineer-wave-2
      session: ses_1c861583bbc7cc86af0a2acf5fc6ddfae88652d3699b519b10794ca6dbeb56be
      seat: qa-engineer
      artifact: docs/modules/M-017-adaptive-reasoning/qa/07-qa-report-w2.md
kpi:
  tokens-total: 45788294
  cycle-time-start: 2026-12-10T05:48:08Z
  tokens-by-stage:
    engineering-business-analyst: 3674766
    engineering-solution-designer: 2900555
    utility-security-auditor-design: 642408
    engineering-qa-engineer-wave-1: 7518227
    engineering-backend-developer-wave-1: 13868649
    engineering-code-reviewer: 2627440
    utility-security-auditor-review: 1410277
    engineering-qa-engineer-wave-2: 3681003
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0733
    engineering-solution-designer: 0.0837
    utility-security-auditor-design: 0.0232
    engineering-qa-engineer-wave-1: 0.1125
    engineering-backend-developer-wave-1: 0.1627
    engineering-code-reviewer: 0.0673
    utility-security-auditor-review: 0.048
    engineering-qa-engineer-wave-2: 0.0889
  cost-usd: 0.7846000000000001
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 2
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-11T03:06:12.612Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_reasoning_signals.py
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
  file:docs/modules/M-017-adaptive-reasoning/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "P6.0 scaffold (LANE-1796881593378-72e4, seat software-project-manager): record minted only — status proposed, no BA brief, no stage dispatched. `current-stage: engineering-business-analyst` and `stage-starts[engineering-business-analyst]` are scaffold entry stamps, not a stage that ran. Lane fitted at scaffold: M. Deps M-016, M-004. Roadmap: docs/MODULE_PLAN.md §1.2."
review-rounds:
  engineering-backend-developer-wave-1: 1
  engineering-qa-engineer-wave-2: 1
---
# Pipeline State: Adaptive Reasoning

## Business Goal

Hệ thống tự tính độ phức tạp của task (7 tín hiệu tất định, không gọi model) rồi tự chọn reasoning_effort và trần token — không có lựa chọn người dùng; mọi quyết định ghi theo từng step với lý do, escalate tối đa một lần và không vượt trần chi phí.

## Stage Progress

- Intake: Ready for BA (2026-12-10)
- engineering-business-analyst: Pass (2026-12-11)
- engineering-solution-designer: Pass (2026-12-11)
- utility-security-auditor-design: Pass (2026-12-11)
- engineering-qa-engineer-wave-1: Pass (2026-12-11)
- engineering-backend-developer-wave-1: Pass (2026-12-11)
- engineering-code-reviewer: Pass (2026-12-11)
- utility-security-auditor-review: Pass (2026-12-11)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-11)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-017-adaptive-reasoning/module-brief.md`.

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
