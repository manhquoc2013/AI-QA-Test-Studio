---
feature-id: M-033
feature-name: Test Document Export
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-011
  - M-013
  - M-015
  - M-020
blocked-by: []
created: 2026-12-22T08:58:46Z
last-updated: 2026-12-23T06:23:55Z
current-stage: engineering-qa-engineer-wave-2
stage-starts:
  engineering-business-analyst: 2026-12-22T08:58:46Z
  engineering-solution-designer: 2026-12-23T04:03:09Z
  engineering-qa-engineer-wave-1: 2026-12-23T04:03:09Z
  engineering-backend-developer-wave-1: 2026-12-23T05:50:59Z
  engineering-qa-engineer-wave-2: 2026-12-23T06:01:23Z
  engineering-code-reviewer: 2026-12-23T06:01:23Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-033-test-document-export
intel-path: docs/intel
stages-queue:
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-22T08:58:46Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-033-test-document-export/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T05:33:59Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-033-test-document-export/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T04:13:33Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-033-test-document-export/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T05:50:58Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-033-test-document-export/dev/05-dev-w1-test-document-export.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T06:23:50Z
    handoff-checkpoint: msg_2a1917a370011xeuYVFgF9o6mG
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-033-test-document-export/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-23T06:14:52Z
    rework-receipt:
      checkpoint: msg_2a189c9cb001Ayfe6LFQhoph32
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: a2f2ea66cfd22a5445e9d23d01120c7424c6b326
        tree: f79ebf59e5743ee3c284ca97287da06433960957d5f13266b23ea168ec3754d5
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 33a259af8264d56bc3c0a1494bc03f77dec94916b89625ff34ac614e60fac95e
        inputs: a3b1a76bf36803636445e0beb209f4862d4bbdab964fc42374ec776e312a95fb
        lane: M-033
      stage: engineering-qa-engineer-wave-2
      session: ses_55aa77989e388f0db879bd02667263dc1264168556c9d7088acff5542349e520
      seat: qa-engineer
      artifact: docs/modules/M-033-test-document-export/qa/07-qa-report-w2.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-033-test-document-export/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: REVIEW_MARKDOWN_TITLE_UNESCAPED
        description: "Markdown renderer interpolates `case.title` raw in the heading (markdown.py:76) and `case.status` raw (:82,:122): arbitrary HTML/JS and newline heading breaks reach the `.md` deliverable, failing AC-6/BR-4. Wrap them with `_md_line(...)` (as every other field already does)."
        request_ref: AC-6
        check: python C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\60ee9c7530cf3527904bd8f2eee8c940ae91e8b8f010f70d8ef66a57a627a9f1\probe_m033.py (cwd services/agent-orchestrator)
        task_id: ses_0a329c6f0cd2522e7f8ee3feacf8235d0406a25e94f67964d5243e13c7fd3a4a
      - code: REVIEW_PDF_OFF_PAGE_TEXT
        description: "PDF layout draws unwrapped 9pt Identity-H text at x=50, y=800 with /DW 1000 and LINES_PER_PAGE=70: lines beyond ~60 chars extend past the 595pt MediaBox width and lines 68-70 per page sit at negative y, so most content is clipped/invisible when the PDF is opened although ToUnicode extraction passes. Wrap lines to the page width and bound per-page lines/origin inside MediaBox (AC-2)."
        request_ref: AC-2
        check: python C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\60ee9c7530cf3527904bd8f2eee8c940ae91e8b8f010f70d8ef66a57a627a9f1\probe_m033.py (cwd services/agent-orchestrator)
        task_id: ses_0a329c6f0cd2522e7f8ee3feacf8235d0406a25e94f67964d5243e13c7fd3a4a
      - code: REVIEW_EXPORT_NON_LATIN1_PROJECT_ID_500
        description: '`_project_slug` (exports_router.py:28-34) preserves any Unicode alnum char, but Starlette encodes header values as latin-1 and project ids are caller-supplied verbatim (repository.py:213-219); an existing project id such as `dự-án` makes Response() raise UnicodeEncodeError → unhandled 500 on all formats instead of AC-5/NFR-5 typed 401/404/422. Restrict the ASCII filename slug to `ch.isascii() and ch.isalnum()` (fallback "project").'
        request_ref: AC-5
        check: python C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\60ee9c7530cf3527904bd8f2eee8c940ae91e8b8f010f70d8ef66a57a627a9f1\probe_m033.py (cwd services/agent-orchestrator)
        task_id: ses_0a329c6f0cd2522e7f8ee3feacf8235d0406a25e94f67964d5243e13c7fd3a4a
    completed-at: 2026-12-23T06:14:55Z
    rework-receipt:
      checkpoint: msg_2a189c9cb001Ayfe6LFQhoph32
      targets:
        - engineering-backend-developer-wave-1
      invalidated: []
      round: 1
      upstream:
        - engineering-backend-developer-wave-1
        - engineering-solution-designer
        - engineering-qa-engineer-wave-1
        - engineering-business-analyst
    validation-receipt:
      candidate:
        revision: a2f2ea66cfd22a5445e9d23d01120c7424c6b326
        tree: f79ebf59e5743ee3c284ca97287da06433960957d5f13266b23ea168ec3754d5
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 33a259af8264d56bc3c0a1494bc03f77dec94916b89625ff34ac614e60fac95e
        inputs: a3b1a76bf36803636445e0beb209f4862d4bbdab964fc42374ec776e312a95fb
        lane: M-033
      stage: engineering-code-reviewer
      session: ses_0a329c6f0cd2522e7f8ee3feacf8235d0406a25e94f67964d5243e13c7fd3a4a
      seat: code-reviewer
      artifact: docs/modules/M-033-test-document-export/reviewer/08-review-report.md
kpi:
  tokens-total: 87738477
  cycle-time-start: 2026-12-22T08:58:46Z
  tokens-by-stage:
    engineering-business-analyst: 2122791
    engineering-solution-designer: 2055450
    engineering-qa-engineer-wave-1: 364326
    engineering-backend-developer-wave-1: 7162369
    engineering-qa-engineer-wave-2: 879971
    engineering-code-reviewer: 3627196
  tokens-by-feature: {}
  appetite-turns: 1032
  appetite-wall-clock-ms: 18360000
  appetite-shared-by: 2
  lane-class: C3
  cost-by-stage:
    engineering-business-analyst: 0.0589
    engineering-solution-designer: 0.0521
    engineering-qa-engineer-wave-1: 0.0101
    engineering-backend-developer-wave-1: 0.1239
    engineering-qa-engineer-wave-2: 0.0196
    engineering-code-reviewer: 0.0699
  cost-usd: 1.6496000000000002
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 2
    engineering-solution-designer: 2
    engineering-qa-engineer-wave-1: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 2
    engineering-code-reviewer: 2
  first-code-at: 2026-12-23T05:13:54.754Z
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/m033_oracle_support.py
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
  file:docs/modules/M-033-test-document-export/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: ""
review-rounds:
  engineering-qa-engineer-wave-1: 6
  engineering-qa-engineer-wave-2: 1
  engineering-code-reviewer: 1
---
# Pipeline State: Test Document Export

## Business Goal

Xuất tài liệu kiểm thử ISO 29119 từ dữ liệu test case/scenario/evidence sang Markdown, DOCX, PDF, XLSX và chuẩn hóa video evidence (cờ evidence.video.enabled, record_video_dir, nhúng <video> vào HTML report) — đóng khoảng trống mục tiêu 4.

## Stage Progress

- Intake: Ready for BA (2026-12-22)
- engineering-business-analyst: Pass (2026-12-23)
- engineering-solution-designer: Pass (2026-12-23)
- engineering-qa-engineer-wave-1: Pass (2026-12-23)
- engineering-backend-developer-wave-1: Pass (2026-12-23)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-23)
- engineering-code-reviewer: Changes-requested (2026-12-23)

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**engineering-qa-engineer-wave-2** — Ready to start. Input: `docs/modules/M-033-test-document-export/module-brief.md`.

## Next Action

⏱ OVER APPETITE — this work item has run 1285 min against a triage budget of 153 min (its share of 306 min shared by 2 modules) (8.4x); the turn budget was 1032. You are past twice the appetite: CONVERGENCE IS NO LONGER OPTIONAL. Finish the stage in front of you with the evidence you already have and close the item — as delivered if its acceptance holds, as failed if it does not. Do NOT open new investigation, do NOT add scope, and do NOT re-dispatch a stage that has already passed. Both closures end the run; drifting does not.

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
