# P9 UAT — Designer Partition C (Flow 3+4)

Status: authored (awaiting approval in Test Studio panel). Authoring only; no execution, no app/doc edits.
Suite: `docs/intel/_tests/suite.json` — resulting revision observed after writes: **32** (70 cases total; existing M002-*/M020-* preserved untouched).
New: **26 P9 UAT cases**, **30 coverage items** (all claimed; every case `test_type: uat`, `oracle_confidence: spec`, labels `ci:<item_id>`, `p9`, `uat`).

## Sources read
- `docs/modules/M-011-artifact-generation/_features/F-107-coverage-oracle-generation/feature-brief.md` (AC-31..AC-37) + `qa/acceptance-map.json` + `qa/07-qa-report-w2.md`
- `docs/modules/M-004-agent-runtime/_features/F-117-dynamic-agent-planning/feature-brief.md` (AC-25..AC-31) + `qa/acceptance-map.json` + `qa/07-qa-report-w2.md`
- `docs/modules/M-033-test-document-export/_features/F-110-test-doc-export/feature-brief.md` (AC-1..AC-6) + `docs/modules/M-033-test-document-export/qa/acceptance-map.json` + `qa/07-qa-report-w2.md`
- `docs/modules/M-033-test-document-export/_features/F-111-video-report-embedding/feature-brief.md` (AC-7..AC-11) + module `qa/acceptance-map.json` + `qa/07-qa-report-w2.md`
- `docs/modules/M-013-execution-healing/_features/F-118-video-evidence-capture/feature-brief.md` (AC-55..AC-60) + `qa/acceptance-map.json` + `qa/07-qa-report-w2.md`
- `docs/modules/M-013-execution-healing/_features/F-119-recurrent-failure-healing/feature-brief.md` (AC-61..AC-67) + `qa/acceptance-map.json` + `qa/07-qa-report-w2.md`
- Seam/contract sources: `app/api/exports_router.py`, `app/api/runs_router.py`, `app/suites/router.py`, `tests/test/test_export_route.py`, `tests/test/m033_oracle_support.py`, `tests/test/test_export_formats.py`, `tests/test/test_export_document.py`, `tests/test/test_video_report_embedding.py`, `tests/test/test_generator_oracle_quota.py`, `tests/test/test_orchestrator_planning.py`, `tests/test/test_f118_video_evidence.py`, `tests/test/test_f119_recurrent_failure_healing.py`

## AC ↔ tc_id map (with item_ids)

### F-107 Coverage Oracle — 4 cases / 5 items
| tc_id | priority | Covers AC | item_ids |
|---|---|---|---|
| P9-F107-UAT-J1 | Critical | AC-31, AC-32, AC-33, AC-34, AC-35 | F-107.journey.1, F-107.rule.1 |
| P9-F107-UAT-N1 | Major | AC-31, AC-35 (negative control) | F-107.negative.1 |
| P9-F107-UAT-B1 | Major | AC-37 | F-107.state.1 |
| P9-F107-UAT-I1 | Major | AC-34, AC-35, AC-36 | F-107.integration.1 |

### F-117 Dynamic Agent Planning — 5 cases / 6 items
| tc_id | priority | Covers AC | item_ids |
|---|---|---|---|
| P9-F117-UAT-J1 | Critical | AC-25 | F-117.journey.1 |
| P9-F117-UAT-U1 | Major | AC-26 | F-117.negative.1 |
| P9-F117-UAT-B1 | Critical | AC-28 | F-117.state.1 |
| P9-F117-UAT-M1 | Major | AC-27, AC-31 | F-117.rule.1, F-117.permission.1 |
| P9-F117-UAT-I1 | Major | AC-29, AC-30 | F-117.integration.1 |

### F-110 Test Document Export — 4 cases / 5 items
| tc_id | priority | Covers AC | item_ids |
|---|---|---|---|
| P9-F110-UAT-J1 | Critical | AC-1, AC-2, AC-4 | F-110.journey.1 |
| P9-F110-UAT-R1 | Major | AC-3 | F-110.rule.1 |
| P9-F110-UAT-N1 | Major | AC-5 | F-110.negative.1, F-110.permission.1 |
| P9-F110-UAT-S1 | Major | AC-4, AC-6 | F-110.field.1 |

### F-111 Video Report Embedding — 4 cases / 4 items
| tc_id | priority | Covers AC | item_ids |
|---|---|---|---|
| P9-F111-UAT-J1 | Critical | AC-7, AC-8 | F-111.journey.1 |
| P9-F111-UAT-U1 | Major | AC-9 | F-111.negative.1 |
| P9-F111-UAT-S1 | Major | AC-11 | F-111.field.1 |
| P9-F111-UAT-C1 | Major | AC-10 | F-111.rule.1 |

### F-118 Video Evidence Capture — 3 cases / 4 items
| tc_id | priority | Covers AC | item_ids |
|---|---|---|---|
| P9-F118-UAT-J1 | Major | AC-55, AC-57, AC-58 | F-118.journey.1, F-118.permission.1 |
| P9-F118-UAT-N1 | Major | AC-56, AC-59, AC-60 | F-118.negative.1 |
| P9-F118-UAT-B1 | Major | AC-58, AC-60 | F-118.state.1 |

### F-119 Recurrent Failure Self-Healing — 6 cases / 6 items
| tc_id | priority | Covers AC | item_ids |
|---|---|---|---|
| P9-F119-UAT-J1 | Critical | AC-61, AC-64 | F-119.journey.1 |
| P9-F119-UAT-D1 | Major | AC-65 | F-119.journey.2 |
| P9-F119-UAT-U1 | Major | AC-62, AC-66 | F-119.negative.1 |
| P9-F119-UAT-L1 | Major | AC-63 | F-119.rule.1 |
| P9-F119-UAT-S1 | Major | AC-67 | F-119.state.1 |
| P9-F119-UAT-P1 | Major | AC-64, AC-65, AC-66 | F-119.field.1 |

## Coverage items (30, all status open, all claimed)
F-107: journey.1, rule.1, negative.1, state.1, integration.1
F-117: journey.1, negative.1, state.1, rule.1, permission.1, integration.1
F-110: journey.1, rule.1, negative.1, permission.1, field.1
F-111: journey.1, negative.1, field.1, rule.1
F-118: journey.1, permission.1, negative.1, state.1
F-119: journey.1, journey.2, negative.1, rule.1, state.1, field.1

## ACs unaddressed
None. All frozen ACs of the six features (AC-31..AC-37, AC-25..AC-31, AC-1..AC-6, AC-7..AC-11, AC-55..AC-60, AC-61..AC-67) are covered.

## Source discrepancies / notes for reviewer
1. **F-107 AC-32** still carries `[CẦN BỔ SUNG: ...]` markers in the frozen brief (N negative cases per flow_rule; boundary definition when flow has no constraints). Quoted verbatim; QA report references OD-1 (`NEGATIVE_QUOTA = 1`). Confirm by BA/QA product owner.
2. **F-117** and **F-107**, **F-111**, **F-118 capture path**, **F-119** have no direct HTTP route; cases run at the public Python service seam (`app.orchestrator`, `app.generator`, `EvidenceStore.render_report`/`campaign_report.write`, `RunnerHealer`), matching how the acceptance suites exercise them. F-118 setting schema/write/read uses HTTP `GET /settings/schema`, `PUT /settings/evidence.video.enabled`, `GET /settings`.
3. **F-118** setting write body shape `{scope, scope_id, value, if_revision}` follows the shipped settings route contract; the brief only pins the key semantics — verify against live route if it differs.
4. **F-110/F-111/F-118/F-119 fixtures**: exact preconditions state the seeded DB/evidence fixture (project P1/P2, runs, bundles, manifest) because no API creates test stories/cases or runs history directly; no SQL is in case steps.
5. Acceptance-map `status: red-expected` entries in M-033 were already superseded by `07-qa-report-w2.md` (Pass); provenance still cites both.
6. No credentials appear in prose: loopback token is referenced only as "token loopback từ biến môi trường QA_ORCH_TOKEN"; sample secrets in fixtures are synthetic (`sk-abc...`, `hunter2`) used only to assert masking.
7. Concurrent partition writes raced the suite revision during authoring (18 → 32); final writes merged cleanly, existing M002-*/M020-* cases preserved; report revision 32 was read after the last write.
