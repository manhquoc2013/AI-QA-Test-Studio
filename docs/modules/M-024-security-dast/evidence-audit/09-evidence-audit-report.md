---
feature-id: M-024
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-21T04:05:00Z
---

# 09 — Evidence Audit: M-024 Web Security Testing (DAST)

**Revision:** `5e8c6c9a8a3149784ff41fd16b35ebd852c56ff8` = HEAD; `git status --porcelain` shows only `docs/` modifications plus untracked `docs/intel/_intake/outcomes/OUT-*.json` — nothing under `services/`, so both re-runs executed the reviewed bytes.

**Sampling rule:** all 26 AC oracles and both M-024 declared gate commands re-executed at their deciding assertion; lint/invariant and prior-round closure claims sampled from same-revision receipts.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "exit 0 — 26 passed in 4.32s" (4 acceptance files) | `qa/07-qa-report-w2.md:70`; `qa/acceptance-map.json:2-30` | all 26 | this seat's run: `26 passed in 4.09s`; map has 26 entries, each `status: pass`, 1:1 with executed nodes | every AC oracle green | any red/skip or 0 collected | reproduced |
| C2 | F-082 AC-1..6 pass | `test_scan_scope_opt_in.py:208-660` | F-082 | `_guard_external` → `calls == []` (:354); 403 `SCAN_DISABLED`/`SCOPE_NOT_OPTED_IN` with 0 `scan_runs`/findings; invalid origin 422; cascade delete → 0 rows; `SCHEMA_VERSION == 7` | default-off, opt-in, filter and non-migration invariants hold | a scan row/socket call on locked path, or migration added | reproduced |
| C3 | F-083 AC-1..7 pass | `test_passive_finding_engine.py:226-511` | F-083 | 12-cell `tier_for` exact + invalid→`INVALID_ARGS`; `raw not in rendered/blob` and `"REDACTED" in blob` (:460-479); budget=2→`completed_truncated`, injected error→`failed` with 0 rows | passive engine deterministic, masked, bounded | raw secret persisted, or retry/rows after error | reproduced |
| C4 | F-084 AC-1..7 pass | `test_finding_gate_evidence.py:268-760` | F-084 | `entry["sha256"] == sha256(raw)`, `verify_bundle_dir → complete`; tamper or DB/report divergence → `verdict == "UNKNOWN"`; gate exception → `counts unknown==1, pass==0` and `exc_row["verdict"]=="UNKNOWN"` (:618-626); HTTP scan → `verify_scan_report` ok (:660-664) | tampered/missing/divergent evidence never yields PASS | a tamper accepted, or exception fails open to PASS | reproduced |
| C5 | F-085 AC-1..6 pass | `test_active_scan_adapter.py:227-661` | F-085 | flags off → 403; mismatched/unverified approval → 403 `ACTIVE_NOT_APPROVED`; null adapter → 503; `_active_runs == 0`, `adapter.calls == []`, `calls == []`; raw key absent from adapter input, findings, report, manifest, API + `REDACTED`; forbidden-dependency scan | double lock and zero side effects before unlock | any row/spawn/connect under lock, or raw secret echoed | reproduced |
| C6 | "exit 0 — 104 passed in 32.11s" (8 regression files) | `qa/07-qa-report-w2.md:88` | regression | this seat's run: `104 passed in 54.64s` | no regression in settings/campaign/evidence/migration suites | any red/skip | reproduced |
| C7 | "pytest 12 assigned files → 130 passed" | `dev/05-dev-w1-security-dast.md:19` | — | 26 + 104 = 130 across the same 12 files | dev receipt reconciles with QA | counts diverge | reproduced |
| C8 | "exit 0 — `All checks passed!`" (`python -m ruff check app tests`) | `qa/07-qa-report-w2.md:105`; `reviewer/08-review-report.md:12` | hygiene | reviewer ran scoped ruff on 5e8c6c9a (exit 0); QA full ruff same revision; not in `_gates.json`, no python grant here | lint clean | a ruff violation | corroborated |
| C9 | "exit 0 — `check_layers: OK — 169 file(s) scanned, imports clean`" | `qa/07-qa-report-w2.md:115`; `dev/05-dev-w1-security-dast.md:21` | hygiene | two seats same revision; script absent from `_gates.json` | layer invariants clean | an import violation | corroborated (unrecorded, non-AC) |
| C10 | "migrations.py untouched"; reviewer B1/R1/R4 + SEC-scope/SEC-gate "closed" | `reviewer/08-review-report.md:15-24`; `git diff 20c1d364..5110e450 --stat`, `5110e450..5e8c6c9a --stat` | F-082-AC-6, F-084-AC-6, F-085-AC-4 | no `migrations.py` in either candidate diff; canonical-exclude oracle (active :542-588), HTTP-report and gate-exception oracles pass | rework closed prior findings without schema change | migrations touched, or an old bug path still green-but-broken | corroborated |
| C11 | "No assertion was weakened"; OA-1..OA-4 oracle corrections | `qa/07-qa-report-w1.md:141-164`; `git diff 5110e450..5e8c6c9a -- tests` | — | delta only adds canonical-exclude, HTTP-report, gate-exception legs and pins `app.state.evidence_store`; loopback-safe guard is the documented w1 OA-1 | oracle strengthened, not relaxed | an assert loosened or test skipped | corroborated |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_scan_scope_opt_in.py services/agent-orchestrator/tests/test/test_passive_finding_engine.py services/agent-orchestrator/tests/test/test_finding_gate_evidence.py services/agent-orchestrator/tests/test/test_active_scan_adapter.py` (declared `_gates.json:98`) | `5e8c6c9a` (tree clean under `services/`) | this pass, `took 5162ms` | `26 passed in 4.09s`, exit 0, skip 0, fail 0; `white_box: null` (filtered) | no — fresh by this seat | yes |
| `pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_migration_ladder_projects.py services/agent-orchestrator/tests/test/test_target_adapter_core.py services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py services/agent-orchestrator/tests/test/test_campaign_evidence_root_binding.py services/agent-orchestrator/tests/test/test_f047_evidence_v2.py` (declared `_gates.json:99`) | `5e8c6c9a` (tree clean under `services/`) | this pass, `took 56680ms` | `104 passed in 54.64s`, exit 0, skip 0, fail 0; `white_box: null` (filtered) | no — fresh by this seat | yes (counts match; duration differs on load) |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none blocking | no AC claim contradicted or unsupported; lint/invariant receipts corroborated only (not declared in `_gates.json`, no python grant here) | qa-engineer | recommendation: declare `ruff`/`check_layers` in `white_box` or cite as unrecorded |

Notes (non-blocking): (a) OA-1 loopback-safe guard lets an app-initiated loopback connect pass silently (documented w1); (b) F-084 gate stays inert for production callers omitting `settings=` (`campaign_run.py:266`, `runner_healer.py:137`, design R-1, owner software-project-manager/M-013); (c) reviewer R3/R5/R6 open suggestions (fail-open corners) remain with backend-developer; (d) nothing deferred to this stage, so no `acceptance-receipts.json` entry is owed; F-083..F-085 brief "Testing Strategy" placeholders are a doc item with qa-engineer.
