---
module-id: M-024
stage: engineering-code-reviewer
output: review-report
verdict: Pass
generated-at: 2026-12-21T02:20:00Z
revision: 5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8
sources: ba/00-lean-spec.md; _features/F-082..F-085/feature-brief.md; design/00-design-plan.md; dev/05-dev-w1-security-dast.md; qa/07-qa-report-w1.md; qa/07-qa-report-w2.md; qa/acceptance-map.json; security/06-security-review.md; prior reviewer/08-review-report.md
---
## Gates cited
- qa-engineer w2 receipt on 5e8c6c9a (current, supersedes 5110e450): acceptance `pytest` 26 passed in 4.32s; 8 declared regression suites; `check_layers.py` 169 files — all exit 0 (`qa/07-qa-report-w2.md:8,70,213`).
- This seat, scoped ruff on 5e8c6c9a: `python -m ruff check app/security_scan app/api/server.py app/campaigns/service.py tests/test/{test_scan_scope_opt_in,test_passive_finding_engine,test_finding_gate_evidence,test_active_scan_adapter,test_context_compression}.py` → exit 0, no violations.
- pytest was not re-run by this seat (test execution not in this seat's grant; QA owns acceptance execution).
## Scope inspected
Whole candidate `20c1d3645..5e8c6c9a8` (41 files, +6626/−74): production `app/security_scan/{service,scope,router,passive,active,gate,report,settings,store,engine,rules,matrix,dedupe,errors,__init__}.py`, `app/api/server.py`, `app/campaigns/service.py` read in full; rework delta `5110e450e..5e8c6c9a8` (prod + 4 oracle tests + `test_context_compression.py`) reviewed hunk by hunk. No `migrations.py`, `evidence/store.py` (`V2_KINDS`), Rust crates, IPC schema or `knowledges/` path in the diff.
## AC traceability
26/26 ACs map to oracle cases in `qa/acceptance-map.json` — F-082 AC-1..6 (6), F-083 AC-1..7 (7), F-084 AC-1..7 (7), F-085 AC-1..6 (6) — all green on 5e8c6c9a (QA w2). The rework adds oracle proof for the HTTP path `POST /security/scans` → `run_scan` → `record_scan_report` → `verify_scan_report`, canonical exclude bypass, and gate-evaluation exception → UNKNOWN. `CampaignService(settings=...)` stays an additive kwarg; absent ⇒ `_scan_gate_decision` returns None (inert, design-plan R-1, owner M-013).
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 closed | — | service.py:132-193,195-205 | HTTP scan left no `scan_report` | `run_scan` records report for every `COMPLETED_STATUSES` result (L184-192); `run_passive_scan` delegates to it (no double record); router POST calls `run_scan`; oracle green | none | — |
| R1/R4 closed | — | service.py:127-129,143-144,167-181 | 422 left a `running` row; rerun of non-running row | patterns validated before `insert_run`; `run_scan` requires `status=="running"`; exception on still-running row rolls back, marks `failed`, re-raises | none | — |
| SEC-scope closed | — | scope.py:68-115; passive.py:127-133; active.py:150-167 | encoded/dot-segment exclude bypass (`/api/%2e%2e/admin`) | `canonicalize_path` bounded decode + dot-segment clamp; applied before scope match and mask; canonical-exclude oracle green | none | — |
| SEC-gate closed | — | campaigns/service.py:402-451 | exception in gate check/evaluation failed open to PASS | exception → `FindingGateDecision("UNKNOWN", ...)`; `_gate_pass` and `status()` apply override; oracle green | none | — |
| R3 | low × possible (suggestion) | settings.py:78-85 | `settings.resolve` raises unexpectedly → `_resolve` returns unregistered → `fail_on` "off" → gate inert (fail-open to PASS) | blank `except Exception` in `_resolve`; `is_gate_active` sees (False,"off") | narrow the catch or propagate so `campaigns/service.py:421-432` maps it to UNKNOWN | backend-developer |
| R5 | low × rare (suggestion) | campaigns/service.py:413-420 | `ImportError` of gate module returns None (inert) even with scan keys enabled | lazy-import guard returns None unconditionally | treat missing module as inert only when scan keys are unregistered | backend-developer |
| R6 | low × rare (suggestion) | passive.py:145-174; active.py:222-248 | direct callers of `run_passive_scan`/`run_active_scan` bypassing `run_scan`: gate/pattern `ScanError` after row creation leaves it `running` | pre-validation sits outside the runners' try blocks; `run_scan` path marks failed (service.py:167-181) | move gate/pattern validation before row use, or wrap every runner entry | backend-developer |
## Verdict
PASS — no blocking finding remains on validation revision 5e8c6c9a8: prior B1, R1/R4 and the security fixes (canonical scope path, gate fail-closed UNKNOWN) are verified in code and covered by the QA w2 receipt on this revision; remaining R3/R5/R6 are non-blocking suggestions.
## Untested edges
- Acceptance/regression execution is cited from QA w2, not re-run by this seat (pytest not granted; ruff run directly).
- F-084 gate stays inert for production campaign callers that omit `settings=` (design-plan R-1, owner software-project-manager / M-013) — wiring, not a defect.
- `_LOGGER.exception` payloads (passive.py:191, active.py:259) not leak-scanned here; active adapter inputs are masked before the call.
