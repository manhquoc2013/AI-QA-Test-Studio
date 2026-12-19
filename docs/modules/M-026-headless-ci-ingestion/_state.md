---
feature-id: M-026
feature-name: Headless CI & Multi-format Ingestion
pipeline-type: sdlc
status: done
depends-on:
  - M-011
  - M-013
  - M-003
  - M-009
blocked-by: []
created: 2026-12-19T02:49:31Z
last-updated: 2026-12-19T03:59:08Z
current-stage: closed
stage-starts:
  engineering-business-analyst: 2026-12-19T02:49:31Z
  engineering-solution-designer: 2026-12-19T03:20:36Z
  engineering-qa-engineer-wave-1: 2026-12-19T03:20:36Z
  engineering-backend-developer-wave-1: 2026-12-19T03:34:42Z
  engineering-qa-engineer-wave-2: 2026-12-19T03:55:59Z
  engineering-code-reviewer: 2026-12-19T03:58:58Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-026-headless-ci-ingestion
intel-path: docs/intel
stages-queue: []
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-19T02:49:31Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-026-headless-ci-ingestion/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T03:20:35Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-026-headless-ci-ingestion/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T03:34:35Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-026-headless-ci-ingestion/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T03:34:41Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-026-headless-ci-ingestion/dev/05-dev-w1-headless-ci-ingestion.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T03:45:14Z
  engineering-qa-engineer-wave-2:
    verdict: Pass
    artifact: docs/modules/M-026-headless-ci-ingestion/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T03:58:57Z
    validation-receipt:
      candidate:
        revision: f5207d79baf435d405645320da1173ae21438376
        tree: 06530659bfe5368535a5474d729e1a1e09260ed88e50b5d5dd1b2e3d60ba6d01
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 6ea76873993de99d0d2a170e857faba8e5d0c397f83e211d1418d47af14c26d5
        inputs: 69c677e581a723aae10d68e6ea7d0d5b4f3d4697908d3bf715d262eb128d2ff4
        lane: M-026
      stage: engineering-qa-engineer-wave-2
      session: ses_7907f2f7503e358c5f71de0f44e836ca1b07acd56315d0e3829cb63fd800fbf9
      seat: qa-engineer
      artifact: docs/modules/M-026-headless-ci-ingestion/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Pass
    artifact: docs/modules/M-026-headless-ci-ingestion/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-19T03:59:02Z
    validation-receipt:
      candidate:
        revision: 4d511f20466225639606e629b664b1f611a5b6db
        tree: 06530659bfe5368535a5474d729e1a1e09260ed88e50b5d5dd1b2e3d60ba6d01
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: d3e7950331eb7bddf4a4b4e9b2efc440dbfecc902e43f0bf906544cb2a0699ac
        inputs: 5fd72d0731ba84ef9f3f292a5c3fd62782b31d0ab799b22a94fa649c24522713
        lane: M-026
      stage: engineering-code-reviewer
      session: ses_f5845ff198f310b748e8233669a984b1bc9f98399c9865ee104800a712a1a9ec
      seat: code-reviewer
      artifact: docs/modules/M-026-headless-ci-ingestion/reviewer/08-review-report.md
kpi:
  tokens-total: 21780979
  cycle-time-start: 2026-12-19T02:49:31Z
  tokens-by-stage:
    engineering-business-analyst: 3069474
    engineering-solution-designer: 3513426
    engineering-qa-engineer-wave-1: 6793149
    engineering-backend-developer-wave-1: 2343958
    engineering-qa-engineer-wave-2: 2646191
    engineering-code-reviewer: 3414781
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0728
    engineering-solution-designer: 0.0938
    engineering-qa-engineer-wave-1: 0.1416
    engineering-backend-developer-wave-1: 0.0785
    engineering-qa-engineer-wave-2: 0.0582
    engineering-code-reviewer: 0.0807
  cost-usd: 0.5256000000000001
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 2
    engineering-backend-developer-wave-1: 1
    engineering-qa-engineer-wave-2: 2
    engineering-code-reviewer: 2
  first-code-at: 2026-12-19T03:28:02.837Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_headless_cli.py
escalated-from-class: ""
new-aggregate-unjustified: ""
rework-count:
  engineering-qa-engineer-wave-2: 1
locked-fields: []
version: 1
finalizers: []
children-close-policy: TERMINATE
child-events: []
partial-redo: []
agent-flags: {}
triage-id: ""
feature-req: |
  file:docs/modules/M-026-headless-ci-ingestion/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-19T03:55:59.082Z
release-revision: f5207d79baf435d405645320da1173ae21438376
release-close-records:
  docs/intel/knowledge/lesson/m-026-rework.md:
    sha256: 6b0c498874cb2bd41c5309124c122f5a677ffc304acbeae57a042110e9815553
    shared: false
  docs/intel/knowledge/retro/recurring-themes.md:
    sha256: c9f6425156e91320c0284d528f6282b55c58db406f1153040c308f4bc73acb83
    shared: false
  docs/intel/knowledge/sdlc-run/m-017--1d57fa.md:
    sha256: e0777ffcb1362f2249f3afbd6f9b30f8276351872a27aee0e3d3d90457c881ea
    shared: false
  docs/intel/knowledge/sdlc-run/m-019--24be39.md:
    sha256: 1be63473d63acba837806837ed404072df0b38a9984a8cfe83c0ec3b4c2892cc
    shared: false
  docs/intel/knowledge/sdlc-run/m-014--3b2485.md:
    sha256: ca5bb250a65814c96fa66a2d8fc19022dbf292d3a25c7c7bb75640f60a31a059
    shared: false
  docs/intel/knowledge/gotcha/direct-writer-pytest-ownership--3f7610.md:
    sha256: f5e078a8800c16289a73b09009b876f060ca8d4620620e3a35485dfe748b92cb
    shared: false
  docs/intel/knowledge/sdlc-run/m-016--4671c2.md:
    sha256: 025520926086d9f6bd234125643ec6ac061d9c98e6737923aea6b0b19fd26191
    shared: false
  docs/intel/knowledge/sdlc-run/m-026--4ec9fb.md:
    sha256: cd57521826606f8b3c2941e9f3e2e12b08e3b8cf7b4e384d06e6f74833acd6b5
    shared: false
  docs/intel/knowledge/sdlc-run/m-020--578e51.md:
    sha256: 3fae1b67808f091aae1636994cfd55e0c956f655beab9663f212d23e6e92e7f0
    shared: false
  docs/intel/knowledge/gotcha/projection-vs-released-gate--b4c1af.md:
    sha256: 870c9b1355c2880109d0d90541f755aafc4fb89336f958834756004ef7fdebd7
    shared: false
  docs/intel/knowledge/sdlc-run/m-015--bfad2e.md:
    sha256: e02e1920ea1ee4cb7c85ad2282fd90ba6d20b6d6be006bca58772b8ebf857ff4
    shared: false
  docs/intel/knowledge/gotcha/m-011-feature-status-needs-state-tool--c19f47.md:
    sha256: c64e15b3d549ca002c65efcf62bf79cbc68e5a09ed4104e757bacb763d516599
    shared: false
  docs/intel/knowledge/sdlc-run/m-018--e77327.md:
    sha256: f272513daf26a924aa5006454b61fd1c78edc794f6521dcdc6a6af0b47b95e9a
    shared: false
  docs/modules/M-026-headless-ci-ingestion/release/10-release-note.md:
    sha256: 65658de8f8b2488be3073f59c734a180e1a2ec9fe0d2f35991d5e38a05a0fb85
    shared: false
released: true
release-gates:
  white_box:
    source: declared
    ran: true
    pass: true
    results:
      - command: pytest services/agent-orchestrator/tests/test/test_headless_cli.py services/agent-orchestrator/tests/test/test_ingestion_multiformat.py services/agent-orchestrator/tests/test/test_ingestion.py
        ok: true
        exit_code: 0
contract-closure: "ticket closure for M-026: 0 accepted / 0 cancelled / 2 failed of 7 work item(s), plus 4 certified by this release record; 1 orchestrator run contract(s) of the releasing session deferred (tct_ce75536f-72fe-46a6-b406-e7ef1a543f0e) — they settle when that run ends and are certified by this release record on the next closure"
---
# Pipeline State: Headless CI & Multi-format Ingestion

## Business Goal

Chạy campaign headless cho CI bằng CLI `qa-studio campaign run --project --campaign --max-parallel --json` (exit 0/1/2, stdout mask secret, gọi RunnerHealer.run_campaign + campaign_report.write) và parse tài liệu đa định dạng docx/pdf/xlsx/csv/html/openapi → {kind, content} + breadcrumb đa cấp, fail-closed, size cap. Không có scheduler L3, không fetch URL, không outbound mạng.

## Stage Progress

- Intake: Ready for BA (2026-12-19)
- engineering-business-analyst: Pass (2026-12-19)
- engineering-solution-designer: Pass (2026-12-19)
- engineering-qa-engineer-wave-1: Pass (2026-12-19)
- engineering-backend-developer-wave-1: Pass (2026-12-19)
- engineering-qa-engineer-wave-2: Pass (2026-12-19)
- engineering-code-reviewer: Pass (2026-12-19)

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

## Delivery Metrics

No first source-file write recorded yet — the lane's first-code stamp (intake → first code) lands here once a seat writes source.
