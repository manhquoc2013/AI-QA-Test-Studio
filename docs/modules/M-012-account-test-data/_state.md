---
feature-id: M-012
feature-name: Account &amp; Test Data
pipeline-type: sdlc
status: in-progress
depends-on:
  - M-011
blocked-by: []
created: 2026-12-08T12:05:05Z
last-updated: 2026-12-09T08:50:41Z
current-stage: utility-security-auditor-review
stage-starts:
  engineering-business-analyst: 2026-12-08T12:05:05Z
  engineering-solution-designer: 2026-12-09T07:49:51Z
  engineering-qa-engineer-wave-1: 2026-12-09T07:49:51Z
  utility-security-auditor-design: 2026-12-09T08:20:22Z
  engineering-backend-developer-wave-1: 2026-12-09T08:22:41Z
  engineering-qa-engineer-wave-2: 2026-12-09T08:29:55Z
  utility-security-auditor-review: 2026-12-09T08:29:55Z
  engineering-code-reviewer: 2026-12-09T08:29:55Z
output-mode: lean
repo-type: mono
repo-path: .
project: ""
docs-path: docs/modules/M-012-account-test-data
intel-path: docs/intel
stages-queue:
  - utility-security-auditor-review
  - engineering-qa-engineer-wave-2
  - engineering-code-reviewer
  - utility-evidence-auditor
completed-stages:
  consulting-intelligence-extractor:
    verdict: Ready for BA
    completed-at: 2026-12-08T12:05:05Z
  engineering-business-analyst:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/ba/00-lean-spec.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T07:49:51Z
  engineering-qa-engineer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/qa/07-qa-report-w1.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:02:19Z
  engineering-solution-designer:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/design/00-design-plan.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:20:22Z
  utility-security-auditor-design:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/security/03-threat-model.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:22:41Z
  engineering-backend-developer-wave-1:
    verdict: Pass
    artifact: docs/modules/M-012-account-test-data/dev/05-dev-w1-account-test-data.md
    performed: dispatched
    acting-agent: software-project-manager
    completed-at: 2026-12-09T08:50:40Z
  utility-security-auditor-review:
    verdict: Changes-requested
    artifact: docs/modules/M-012-account-test-data/security/06-security-review.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SEC-REVIEW-1
        description: "Reviewed boundary B4 (evidence → reviewer/LLM) is unprotected: the leak scan has no write-side call site, so a bundle carrying a raw credential is written to disk and design must-fix S1 remains open. Next action: wrap `EvidenceStore.record`/`record_text` with `scan_paths` before `write_bytes` and call it from the publisher, then run the S1 oracle. The M-013 wiring of the publisher is a separate consumer side and is outside this module's grant."
        request_ref: 'AC-21: "bundle không được ghi, và run bị đánh dấu failed"'
        check: 'grep -n "scan_paths\|assert_clean\|SecretLeakDetectedError" services/agent-orchestrator/app/evidence/store.py → no match (exit 1); and record_text(text="authorization: Bearer eyJ…") currently writes the file with no error'
        task_id: ses_b48e2fc60b761c8934b403b15806c4b30d3d7c7fa1768aec85ce3d3862da7b87
      - code: SEC-REVIEW-2
        description: 'AC-22 fails on the connection-string and session/credential-key samples: `_DB_URI_RE` lacks the design-D6 `redis|rediss|mssql` schemes and `_KEY_PLACEHOLDER` covers 7 exact keys only, so `redis://:pw@host` and `{"refresh_token":"…"}` pass `mask` unchanged, survive `_scan_rows`, are persisted raw into `datasets.rows_json` and are invisible to `scan_db`. Design must-fix S3 remains open. Next action: extend the catalogue and serialise dataset rows through `mask_value`.'
        request_ref: 'AC-22: "mọi mẫu được thay bằng đúng một trong năm placeholder chuẩn"'
        check: python -c "from app.security.secret_masker import mask; assert mask('redis://:s3cr3t@cache:6379/0')!='redis://:s3cr3t@cache:6379/0'" → exit 1 (D6 scheme extension absent; oracle traced from source, not executed by this seat)
        task_id: ses_b48e2fc60b761c8934b403b15806c4b30d3d7c7fa1768aec85ce3d3862da7b87
    completed-at: 2026-12-09T08:38:43Z
    rework-receipt:
      checkpoint: msg_259f4756b001JUXytEfRZg2iBf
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
    validation-receipt:
      candidate:
        revision: c0aea76c55fa790d8f93dc52c6647b8f0c044d2a
        tree: c039d7696b7da2ceefa2fb27efd9c5ccbb3848e81768a6b9137a0658557ef783
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 5c8965d112e9f9dc136d73cb99ecdb7251aac82eb100d16ee9b626038cbf8d7f
        inputs: 00c65cb7d4e809cd98ee0f784ac8c16b9f85d073f411b510f24a0ea908fbeba8
        lane: M-012
      stage: utility-security-auditor-review
      session: ses_b48e2fc60b761c8934b403b15806c4b30d3d7c7fa1768aec85ce3d3862da7b87
      seat: security-auditor
      artifact: docs/modules/M-012-account-test-data/security/06-security-review.md
  engineering-code-reviewer:
    verdict: Changes-requested
    artifact: docs/modules/M-012-account-test-data/reviewer/08-review-report.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: SCHEMA_CONTRACT_INCOMPLETE
        description: "Migration v3 ships an incomplete lease/account contract: migrations.py:207 CHECK omits `LOCKED`, migrations.py:214 CHECK omits `REVOKED`, and `LeaseService.revoke`/`_revoke_tx` do not exist in data/lease.py — all three are specified by design:24,26,27 and brief F-043:93,113,134. Failure: an operator cannot revoke a lease held by a dead or compromised run (containment falls back to the 900 s TTL or manual DB surgery), and setting `accounts.status='LOCKED'` raises IntegrityError. Next action: amend `_v3_account_data` before release (only test DBs are at v3) with both status values plus `revoke(lease_id, reason)` via `_revoke_tx` and a test covering revoke and a LOCKED account; alternatively the requirement owner records an accepted reduction in the F-043 brief. The red check below is the static one this seat could execute; a runtime INSERT probe for status='REVOKED'/'LOCKED' is unavailable to it (no test_runner grant, `python` refused)."
        request_ref: AC-18
        check: grep -rn "REVOKED\|LOCKED" services/agent-orchestrator/app
        task_id: ses_a13bd21aa46f450678caf3d683b4311155e77ef47dfa43d44bb7be87261abc50
    completed-at: 2026-12-09T08:38:45Z
    rework-receipt:
      checkpoint: msg_259f4756b001JUXytEfRZg2iBf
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
        revision: c0aea76c55fa790d8f93dc52c6647b8f0c044d2a
        tree: c039d7696b7da2ceefa2fb27efd9c5ccbb3848e81768a6b9137a0658557ef783
        locks: 4be338894393f3d211e6fd5974cb469e1843433e89e15d4fecf775592faaf9f7
        gates: 5c8965d112e9f9dc136d73cb99ecdb7251aac82eb100d16ee9b626038cbf8d7f
        inputs: 00c65cb7d4e809cd98ee0f784ac8c16b9f85d073f411b510f24a0ea908fbeba8
        lane: M-012
      stage: engineering-code-reviewer
      session: ses_a13bd21aa46f450678caf3d683b4311155e77ef47dfa43d44bb7be87261abc50
      seat: code-reviewer
      artifact: docs/modules/M-012-account-test-data/reviewer/08-review-report.md
  engineering-qa-engineer-wave-2:
    verdict: Changes-requested
    artifact: docs/modules/M-012-account-test-data/qa/07-qa-report-w2.md
    performed: dispatched
    acting-agent: software-project-manager
    blockers:
      - code: AC21_LARGE_BUNDLE_SCAN_BYPASS
        description: "`scan_paths` does not detect a credential beyond the first chunk: a 2 MiB file whose tail holds a DB connection string returns `clean=true`, while the identical string at offset 0 is caught. AC-21 therefore does not hold for realistic evidence bundles, and the oracle cannot see it (its fixtures are sub-kilobyte). R4 was claimed closed by the dev; measured behaviour says it is not. Next action: make the chunk loop scan every chunk (and every short final chunk) with a carry-over, add a test with the literal past the first chunk, re-run the six-file oracle."
        request_ref: '"R4 (Low, B4): `scan_paths` scans only the first 4 MiB and silently passes the tail (`secrets.py:25,179`). Owner: backend-developer." — AC-21 (Must): a bundle about to publish that contains a literal secret must raise SecretLeakDetectedError and not be published.'
        check: "`scan_paths` probe: `probe3/2MiB_head.txt` → clean=false (finding `#0`); `probe3/2MiB_tail_no_trailing.txt` → clean=true; `probe3/5MiB_tail_no_trailing.txt` → clean=true. AC-21 node `tests/test/test_secret_ref_scan.py::test_evidence_scan_reports_path_and_offset_and_writes_nothing` stays green on the same revision."
        task_id: ses_089db7adb56a3168c2540ea2030fdb0588dc5443607e8bb6491c77a8508df196
    completed-at: 2026-12-09T08:45:51Z
kpi:
  tokens-total: 49737072
  cycle-time-start: 2026-12-08T12:05:05Z
  tokens-by-stage:
    engineering-business-analyst: 1284557
    engineering-qa-engineer-wave-1: 3016191
    engineering-solution-designer: 2919408
    utility-security-auditor-design: 836006
    engineering-backend-developer-wave-1: 11846525
    engineering-qa-engineer-wave-2: 4803650
    utility-security-auditor-review: 809531
    engineering-code-reviewer: 1744268
  tokens-by-feature: {}
  appetite-turns: 0
  appetite-wall-clock-ms: 0
  appetite-shared-by: 1
  lane-class: ""
  cost-by-stage:
    engineering-business-analyst: 0.0398
    engineering-qa-engineer-wave-1: 0.0889
    engineering-solution-designer: 0.0713
    utility-security-auditor-design: 0.0294
    engineering-backend-developer-wave-1: 0.1293
    engineering-qa-engineer-wave-2: 0.0874
    utility-security-auditor-review: 0.0267
    engineering-code-reviewer: 0.0484
  cost-usd: 0.8079000000000001
  model-by-stage:
    engineering-business-analyst: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-1: etc-ai/deepseek-flash
    engineering-solution-designer: etc-ai/deepseek-flash
    utility-security-auditor-design: etc-ai/deepseek-flash
    engineering-backend-developer-wave-1: etc-ai/deepseek-flash
    engineering-qa-engineer-wave-2: etc-ai/deepseek-flash
    utility-security-auditor-review: etc-ai/deepseek-flash
    engineering-code-reviewer: etc-ai/deepseek-flash
  parallel-batch:
    engineering-business-analyst: 1
    engineering-qa-engineer-wave-1: 2
    engineering-solution-designer: 2
    utility-security-auditor-design: 1
    engineering-backend-developer-wave-1: 2
    engineering-qa-engineer-wave-2: 1
    utility-security-auditor-review: 2
    engineering-code-reviewer: 2
  first-code-at: 2026-12-09T07:54:30.259Z
  first-code-latency-ms: 71365259
  first-code-seat: qa-engineer
  first-code-path: services/agent-orchestrator/tests/test/test_data_contract.py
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
  file:docs/modules/M-012-account-test-data/module-brief.md
  canonical-fallback:docs/intel/_snapshot.md
  scope-modules: []
  scope-features: []
  dev-unit: ""
clarification-notes: "Registered proposed from LANE-1796731181134-eda8 (P3). current-stage=engineering-business-analyst and stage-starts are ai-kit-scaffold's entry-stage stamp, not a stage that ran: no BA brief, no verdict, no claim. Feature briefs still carry scaffold placeholders until the BA stage runs."
review-rounds:
  utility-security-auditor-review: 1
  engineering-code-reviewer: 1
  engineering-qa-engineer-wave-2: 1
requeued-at:
  engineering-qa-engineer-wave-2: 2026-12-09T08:38:43.222Z
---
# Pipeline State: Account &amp; Test Data

## Business Goal

Tách dữ liệu khỏi kịch bản: persona/account/lease và 4 provider dữ liệu chuẩn hoá, kèm secret-ref để DB và evidence không bao giờ chứa bí mật thô; 20 worker song song không cấp trùng lease.

## Stage Progress

- Intake: Ready for BA (2026-12-08)
- engineering-business-analyst: Pass (2026-12-09)
- engineering-qa-engineer-wave-1: Pass (2026-12-09)
- engineering-solution-designer: Pass (2026-12-09)
- utility-security-auditor-design: Pass (2026-12-09)
- engineering-backend-developer-wave-1: Pass (2026-12-09)
- utility-security-auditor-review: Changes-requested (2026-12-09)
- engineering-code-reviewer: Changes-requested (2026-12-09)
- engineering-qa-engineer-wave-2: Changes-requested (2026-12-09)
- utility-evidence-auditor: queued

Artifacts and timings: frontmatter `completed-stages`.

## Current Stage

**utility-security-auditor-review** — Ready to start. Input: `docs/modules/M-012-account-test-data/module-brief.md`.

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

| Metric | Value |
|---|---|
| First-code latency | 71365259 ms (1189 min) |
| Class target | — (unset) |
| Verdict | target not configured (no advisory) |
| First-code at | 2026-12-09T07:54:30.259Z |
| First-code seat | qa-engineer |
| First-code path | services/agent-orchestrator/tests/test/test_data_contract.py |
