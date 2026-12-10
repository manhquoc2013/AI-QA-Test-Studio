# M-013 Wave 1 — backend delivery
## Work orders delivered
WO-1..WO-4, WO-6..WO-8, WO-10 implemented; WO-5 built + typechecked (Rust tests owed); WO-9 partial (AC-42/44/45/46 green, AC-43 blocked by an oracle defect).
## Files changed
NEW `app/campaigns/{__init__,service,verdict}.py`, `app/evidence/report.py`, `app/agents/{analyzer,runner_healer,optimizer}.py`. EDIT `storage/db.py`, `storage/migrations.py`, `repository/repository.py`, `browser/playwright_binding.py`, `evidence/store.py`, `crates/qa-runner-mcp/src/main.rs`, `crates/qa-core-py/contracts/ipc.schema.json`.
## Tests owed — file + AC → invariant + receipt
- `pytest tests/test/test_f052_campaign_lifecycle.py tests/test/test_f053_verdict_rules.py tests/test/test_f053_frozen_oracle.py tests/test/test_f046_analyzer.py tests/test/test_f047_evidence_v2.py tests/test/test_f047_optimizer.py tests/test/test_storage.py -q` → **71 passed** (run_call_01_hyjhVsY35MoQQHC1Wyk46285): AC-29..37, AC-47..54 + the §4.1 baseline.
- `pytest tests/test/test_f045_runner_healer.py -q -k "not ac43"` → **8 passed** (run_call_00_sK02I6cexng60W4Ltz061213): AC-42 (50 real runs, one row each), AC-44/45 (attempts ≤ 3, ≥0.85 ⇒ one PENDING_APPROVAL patch, source untouched), AC-46.
- AC-43 red: `UNIQUE constraint failed: projects.id` at test_f045:204 via `_seed` line 85 — the second `env.campaign` reseeds the same project. Oracle defect, not product.
- Rust owed (outside this seat's executable grant): `cargo test -p qa-runner-mcp --test checks_http_response` then `--test tools_contract` (AC-38..41). The binary is exercised end-to-end by F-045.
- `tests/explorer/test_site_model_store.py` → **5 failed**, all literal `migrate(...) == 2` / `SCHEMA_VERSION == 2` pins; the design blast radius assigns the `== 3` re-pin to QA wave-2 (run_call_00_ojTAbyA0b2407CobqxSr6506).
## Build / lint / typecheck
`cargo build -p qa-runner-mcp --target-dir target` exit 0; `cargo check --workspace --all-targets` → "No violations found". `ruff` absent → Python lint unrun; pytest collection imports every changed module.
## Data and contract changes
Expand (rollback = restore the pre-migration DB file; `SCHEMA_VERSION` is one-way): v3 adds `campaigns`, `campaign_cases`, five `execution_runs` columns; legacy rows read `verdict='UNKNOWN'`. `campaign_id` has no SQL FK (membership enforced in `Repository`) so a base §4.1 DB stays valid. Additive contract: `run_tests` `checks`; `RunResult` `skipped`/`check_results`.
## Method
Plan F-1..F-6. Forced by the oracle: AC-34 re-records a case and expects the verdict to move, so `record_case_result` UPSERTs one row per `(campaign, case)` instead of F-3's refusal; the pinned case set lives in a `campaign_cases` table (OD-3 names none). Fixed a pre-existing runner bug: `monitor.join()` waited the full timeout (50 cases ⇒ ~50 min); now AC-42 runs in ~15 s.
## Open risks / owner
- qa-engineer: make `_seed` idempotent (AC-43); re-pin the explorer schema-version tests; run the two Rust targets.
- solution-designer: ratify `campaign_cases` and the AC-34 upsert over F-3.
- verify: the Rust `checks` branch has build+typecheck but no executed receipt from this seat.
