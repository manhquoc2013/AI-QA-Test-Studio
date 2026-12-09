---
feature-id: M-011
feature-name: Artifact Generation
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-010
blocked-by: []
created: 2026-12-08T12:04:48Z
last-updated: 2026-12-09T07:06:32Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-08T12:04:48Z
  engineering-solution-designer: 2026-12-09T04:12:03Z
  engineering-qa-engineer-wave-1: 2026-12-09T04:12:03Z
  utility-security-auditor-design: 2026-12-09T04:15:57Z
  engineering-backend-developer-wave-1: 2026-12-09T06:40:16Z
  engineering-qa-engineer-wave-2: 2026-12-09T06:52:30Z
  utility-security-auditor-review: 2026-12-09T06:52:30Z
  engineering-code-reviewer: 2026-12-09T06:52:30Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-011-artifact-generation
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - utility-security-auditor-review
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:04:48Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T04:12:03Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T04:23:03Z
    handoff-checkpoint: msg_2590a5537001kEpPLAEDGMjlrE
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T04:24:32Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T06:40:15Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-011-artifact-generation/dev/05-dev-w1-artifact-generation.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T07:06:30Z
    handoff-checkpoint: msg_2599fddb1001y76QEeUlNBNOm1
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: M011_PERSIST_UPSERT_DATA_LOSS
        description: "Second `persist_case_set` demotes a bound case to UNBOUND with `script_path` NULL, and a changed case set (new site_hash or new flow) hits `IntegrityError: UNIQUE constraint failed: test_stories.id` after the artifact files are already written. Derive the story id from site_hash (or upsert story+scenario) and never overwrite an existing BOUND status/script_path."
        request_ref: F-038-AC-19
        check: "repro @1c34d7fe4 (real Repository+SQLite): REPERSIST_SAME_SET binding_status='UNBOUND' script_path=None; SECOND_PERSIST_RAISED IntegrityError: UNIQUE constraint failed: test_stories.id"
        task_id: ses_eac3c236757ec599005aa638e7f0eb6ddd0fc0cfd5b3b35880eeeaf2207fb2a6
      - code: M011_LINT_CLOSED_SET
        description: "`lint()` never returns `orphan_step` (AC-9), emits off-contract `no_assertion`, lacks `empty_then`/`syntax`, and `_DATA_SLUG` accepts uppercase so AC-11's uppercase negative control is unmet. Emit exactly the closed set and a lowercase-only slug."
        request_ref: F-037-AC-9
        check: services/agent-orchestrator/app/generator/scenario.py:290-309 (no orphan_step branch; `_DATA_SLUG` at :30); oracle node test_orphan_step_is_refused_and_no_file_is_written asserts only OrphanStepError
        task_id: ses_eac3c236757ec599005aa638e7f0eb6ddd0fc0cfd5b3b35880eeeaf2207fb2a6
      - code: M011_BOUND_SCRIPT_NOT_RUNNABLE
        description: Generated tests import the hardcoded `pages.generated_page`, which no generator emits; only the oracle creates it, so BOUND scripts cannot be collected in the product. Resolve the page module per flow/page and emit the page object via the frozen `generate_page_object`.
        request_ref: F-039-AC-23
        check: "grep generated_page/generated_page.py: sole producer is tests/test/test_generator_script.py:299; app/generator/__init__.py:40-41,94-95 only reference the constant"
        task_id: ses_eac3c236757ec599005aa638e7f0eb6ddd0fc0cfd5b3b35880eeeaf2207fb2a6
    completed-at: 2026-12-09T07:01:28Z
    rework-receipt:
      checkpoint: msg_2599b565b001SKgaPcNU8TNqW7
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
        revision: 1c34d7fe40a244cead8fb7632704132d9f99caf2
        tree: db29fa067b19669506c6756bac0cd381f80482068eb2bdf0b0bbf89300fb53c5
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a0ab71e9e19e4de6334284cbc84939c423931ce1029d34b7b4c94857665b78c7
        inputs: bc8347e6fd53e1034c3197014f246890388add95a162ce69ea2a50b54d644249
        lane: M-011
      stage: engineering-code-reviewer
      session: ses_eac3c236757ec599005aa638e7f0eb6ddd0fc0cfd5b3b35880eeeaf2207fb2a6
      seat: code-reviewer
      artifact: docs/modules/M-011-artifact-generation/reviewer/08-review-report.md
  utility-security-auditor-review:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: S3_PAYLOAD_JSON_UNMASKED
        description: '`persist_case_set` sends `case.model_dump(mode="json")` raw to `save_artifact` (`case.py:307`) and `update_case_binding` (`case.py:312-317`); `repository.py:181-192,548-552` persists it verbatim, so crawled text the file choke point masks (`canonical.py:120`) is stored cleartext in `payload_json`. Fix: `redact()` the payload before both repository calls (as `render_bind_report` does at `api_test.py:271-284`).'
        check: tests/test/test_generator_case_schema.py::test_persisted_payload_json_masks_secret_shaped_crawl_text
        task_id: ses_2519fdf7382283ce1b1bb5c808980cb4c6ae994a3c6875479886a25008732b61
    completed-at: 2026-12-09T07:01:31Z
    rework-receipt:
      checkpoint: msg_2599b565b001SKgaPcNU8TNqW7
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
        revision: 1c34d7fe40a244cead8fb7632704132d9f99caf2
        tree: db29fa067b19669506c6756bac0cd381f80482068eb2bdf0b0bbf89300fb53c5
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a0ab71e9e19e4de6334284cbc84939c423931ce1029d34b7b4c94857665b78c7
        inputs: bc8347e6fd53e1034c3197014f246890388add95a162ce69ea2a50b54d644249
        lane: M-011
      stage: utility-security-auditor-review
      session: ses_2519fdf7382283ce1b1bb5c808980cb4c6ae994a3c6875479886a25008732b61
      seat: security-auditor
      artifact: docs/modules/M-011-artifact-generation/security/06-security-review.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-011-artifact-generation/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC_ROUNDTRIP_MARKER_CORRUPTION
        description: "AC-10 round-trip is corrupted when step text contains the reserved annotation marker. `_render_step` (`app/generator/scenario.py:172-180`) appends `@ref=… [@expect=…]` to unescaped free text; `_STEP_REF` (`scenario.py:27`) then matches the first in-text marker and `expect` greedily consumes the rest, so a valid `FeatureDoc` (or a real SiteModel element named `… @ref=… @expect=…`) re-parses with a forged `element_id` and truncated text. No oracle node is red (the AC-10 node only uses benign generated docs), so the red check is the independent probe. Fix: escape the marker in `text` with a matching parser un-escape, or reject it with a typed error; then add a marker-bearing case to the AC-10 oracle. Next: backend-developer (fix) → qa-engineer (oracle) → re-run §2 and §6.3; expect `marker_parse_equals_doc=True` with all 48 nodes still green."
        request_ref: 'F-037-AC-10: "AC-10 (Must, boundary — round-trip): Given một FeatureDoc hợp lệ, when `parse_feature(render(doc))`, then model bằng `doc` và `render(parse_feature(text))` bằng `text` từng byte"'
        check: "probe_m011_v2.py (cwd services/agent-orchestrator): build FeatureDoc/Scenario/Step(\"When\", 'bấm \"X @ref=INJECT @expect=FORGED\" trên \"u\"', \"ITEM-REAL\", \"TO-REAL\") + Then with trace/data tags → `parse_feature(render(doc)) == doc` → **False** on 1c34d7fe4 (`marker_parse_equals_doc = False`; parsed ref `INJECT` vs doc `ITEM-REAL`). Full inputs/output: qa/07-qa-report-w2.md §6.3, §7-D1."
        task_id: ses_cb3f13cc8c42fc334dd7a507b05e76671fe95ead21ff9140ff18dc214f66f476
    completed-at: 2026-12-09T07:01:35Z
    rework-receipt:
      checkpoint: msg_2599b565b001SKgaPcNU8TNqW7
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
        revision: 1c34d7fe40a244cead8fb7632704132d9f99caf2
        tree: db29fa067b19669506c6756bac0cd381f80482068eb2bdf0b0bbf89300fb53c5
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: a0ab71e9e19e4de6334284cbc84939c423931ce1029d34b7b4c94857665b78c7
        inputs: bc8347e6fd53e1034c3197014f246890388add95a162ce69ea2a50b54d644249
        lane: M-011
      stage: engineering-qa-engineer-wave-2
      session: ses_cb3f13cc8c42fc334dd7a507b05e76671fe95ead21ff9140ff18dc214f66f476
      seat: qa-engineer
      artifact: docs/modules/M-011-artifact-generation/qa/07-qa-report-w2.md
kpi:
  tokens-total: 61653593
  cycle-time-start: 2026-12-08T12:04:48Z
  tokens-by-stage:
    engineering-business-analyst: 1879131
    engineering-solution-designer: 3358873
    utility-security-auditor-design: 2637899
    engineering-qa-engineer-wave-1: 5763636
    engineering-backend-developer-wave-1: 11830670
    engineering-code-reviewer: 2965154
    utility-security-auditor-review: 1178687
    engineering-qa-engineer-wave-2: 4435374
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0541
    engineering-solution-designer: 0.0731
    utility-security-auditor-design: 0.1569
    engineering-qa-engineer-wave-1: 0.1211
    engineering-backend-developer-wave-1: 0.1513
    engineering-code-reviewer: 0.0653
    utility-security-auditor-review: 0.0368
    engineering-qa-engineer-wave-2: 0.085
  cost-usd: 1.2196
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
    engineering-solution-designer: 3
    utility-security-auditor-design: 2
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 1
    engineering-code-reviewer: 3
    utility-security-auditor-review: 3
    engineering-qa-engineer-wave-2: 3
  first-code-at: 2026-12-09T06:34:41.248Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_generator_canonical.py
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
  file:docs/modules/M-011-artifact-generation/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Registered proposed from LANE-1796731181134-eda8 (P2). current-stage=engineering-business-analyst and stage-starts are ai-kit-scaffold's entry-stage stamp, not a stage that ran: no BA brief, no verdict, no claim. Feature briefs still carry scaffold placeholders until the BA stage runs."
review-rounds:
  utility-security-auditor-design: 1
  engineering-code-reviewer: 1
  utility-security-auditor-review: 1
  engineering-qa-engineer-wave-2: 1
---
# Pipeline State: Artifact Generation

## Business Goal

Từ SiteModel + tài liệu sinh bộ artifact kiểm thử chạy được: coverage matrix, scenario Gherkin, case JSON có assertion, script Playwright thật (0 pytest.skip cho case BOUND) và test API truy vết được về yêu cầu.

## Stage Progress

- Intake: Ready for BA (2026-12-08)
- engineering-business-analyst: Pass (2026-12-09)
- engineering-solution-designer: Pass (2026-12-09)
- utility-security-auditor-design: Pass (2026-12-09)
- engineering-qa-engineer-wave-1: Pass (2026-12-09)
- engineering-backend-developer-wave-1: Pass (2026-12-09)
- engineering-code-reviewer: Changes-requested (2026-12-09)
- utility-security-auditor-review: Changes-requested (2026-12-09)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-09)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-011-artifact-generation/module-brief.md`.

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
