# Dev W1 M-024 rework — MF-4 / MF-6 / B1 (Pass)

## Work orders delivered
- WO-F082 → implemented; WO-F083 → implemented; WO-F084 → implemented; WO-F085 → implemented (production fixes below; QA-owned oracle additions landed and verified green)

## Files changed
- `app/security_scan/scope.py` — `canonicalize_path` (percent-decode ≤8 rounds, `\`→`/`, collapse `//`, resolve `.`/`..` clamped at root), `canonicalize_url_path`; `ScopeFilter.matches_url` matches the canonical path.
- `app/security_scan/passive.py` — in-scope observations rebuilt with canonical URL before evaluation (`_canonical_observation`).
- `app/security_scan/active.py` — `_mask_observation` canonicalises `url` and `path_template` before the active adapter.
- `app/security_scan/service.py` — R1: validate include/exclude patterns in `begin_scan` before insert; R4: `run_scan` requires `status=="running"`, marks still-running row failed on exception; B1: records `scan_report` for every COMPLETED_STATUSES result (passive + active); `run_passive_scan` convenience no longer double-records.
- `app/campaigns/service.py` — `_scan_gate_decision` checks `is_gate_active`, wraps `evaluate_project_scan_gate`; any failure while active returns `FindingGateDecision("UNKNOWN", …)` in `_gate_pass`/`status()`.
- Tests (authored by qa-engineer, not backend-developer): `tests/test/test_passive_finding_engine.py`, `tests/test/test_active_scan_adapter.py`, `tests/test/test_finding_gate_evidence.py`, `tests/test/test_scan_scope_opt_in.py`.

## Tests owed
- none. QA-owned oracles in place: canonical exclude in passive AC-3 (`test_passive_finding_engine.py:321-341`) and active AC-4 (`test_active_scan_adapter.py:542-588`); gate-exception → UNKNOWN + `status()` fence and HTTP `POST /security/scans` → `verify_scan_report` (`test_finding_gate_evidence.py:610-671`).

## Build, lint and typecheck
- `pytest` 12 assigned files (workdir services/agent-orchestrator) → 130 passed, run_call_00_mRTIzj3h3BaSvByoVtdL9042 (exit 0).
- `python -m ruff check app tests` → All checks passed (exit 0).
- `python scripts/check_layers.py` → OK, 169 files (exit 0); `migrations.py` untouched; no Rust IPC/V2_KINDS change.

## Data and contract changes
- none (no migration/SCHEMA_VERSION; reuses F-084 `record_scan_report` on service `run_scan`).

## Method
- Design plan seams (`scope.py`, `run_scan`); stdlib `urllib.parse` canonicalisation, existing `FindingGateDecision`/`record_scan_report`; all 26 existing oracles + regressions green.

## Open risks with an owner
- Non-blocking: M-013 production callers still construct `CampaignService` without `settings=` so the F-084 gate stays inert until wired (design-plan R-1, owner software-project-manager / M-013).
