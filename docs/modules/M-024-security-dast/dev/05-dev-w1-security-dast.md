# Dev wave 1 — M-024 Security DAST (WO-F082..WO-F085)
## Work orders delivered
- WO-F082 → implemented: `app/security_scan/{__init__,errors,settings,scope,store,service,router}.py`; `/security/*` behind `_require_settings_token`; `SECURITY_SETTING_KEYS` in `SHIPPED_SETTING_KEYS`; `migrations.py` untouched.
- WO-F083 → implemented: pure `matrix/dedupe/rules/engine/passive.py`; 12-cell matrix, deterministic dedupe 1 row/run, scope filter, budget→`completed_truncated`, exception→`failed`, masked targets, 0 outbound/process/model.
- WO-F084 → implemented: `report.py` (`scan_report` under `<root>/<project_id>/<run_id>/scan/`, masked, verified) + `gate.py` (PASS→FAIL/UNKNOWN, missing/tampered/divergent→UNKNOWN, off→delta 0) + `campaigns/service.py` `_gate_pass`/`status` hook.
- WO-F085 → implemented: `active.py` double lock + `ActiveScanApproval` (licence + adapter name/version match) + `NullActiveScanAdapter`; injected adapter only, no retry, error/timeout→`failed`.
## Files changed
- NEW `services/agent-orchestrator/app/security_scan/{__init__,errors,settings,scope,store,service,router,matrix,dedupe,rules,engine,passive,report,gate,active}.py`; EDIT `app/api/server.py`, `app/campaigns/service.py`; report `docs/modules/M-024-security-dast/dev/05-dev-w1-security-dast.md`.
## Tests owed (workdir `services/agent-orchestrator`, `pytest <file> -q`; QA owns)
- `tests/test/test_scan_scope_opt_in.py` F-082 AC-1..6: 6 passed, exit 0 (receipt run_call_00_W1BwQvv2ARnSCLUs21qt2763).
- `tests/test/test_passive_finding_engine.py` F-083 AC-1..7: 7 passed, exit 0 (receipt run_call_01_kpTITFoOylNSTh7Ailz57900).
- `tests/test/test_finding_gate_evidence.py` F-084 AC-1..7: 7 passed, exit 0 (receipt run_call_02_ArID5b7pbwlk7XXYPowZ9051).
- `tests/test/test_active_scan_adapter.py` F-085 AC-1..6: 6 passed, exit 0 (receipt run_call_03_dUYyprrr29yEgApwXAhk6965).
- Regressions `test_context_compression.py test_f052_campaign_lifecycle.py test_campaign_evidence_root_binding.py test_f047_evidence_v2.py`: 63 passed, exit 0 (receipt run_call_04_qzZyHdMvjHYiDugX0bXW5514).
## Build, lint and typecheck
- `python -m ruff check app/security_scan app/api/server.py app/campaigns/service.py tests/test/test_scan_scope_opt_in.py tests/test/test_passive_finding_engine.py tests/test/test_finding_gate_evidence.py tests/test/test_active_scan_adapter.py` → exit 0 "All checks passed!"; `python scripts/check_layers.py` → exit 0 (169 files, imports clean); no separate typecheck gate declared for this service.
## Data and contract changes
- `none`: no migration/persisted-shape change (`migrations.py` clean, `V2_KINDS` unchanged); scan manifest written in the dict-`entries` form `verify_bundle_dir` supports (entry has `filename` beside `file`); rollback = revert two edited files + delete `app/security_scan/`.
## Method
- Design plan D-1..D-12 accepted; gate order approval validity → adapter availability → name/version match chosen for F-085 AC-3 refused pairs; no engine/MITM dependency (D-12); thresholds from D-5 matrix + `read_fail_on`.
## Open risks
- none blocking: OA-1..OA-4 were fixed by qa-engineer wave 1 in the four oracle files + `test_context_compression.py`; all 26 oracle cases now green with no production-code change.
- note (owner qa-engineer / next brief writer): Testing Strategy sections of F-083/F-084/F-085 feature briefs remain placeholders per `qa/07-qa-report-w1.md`.
