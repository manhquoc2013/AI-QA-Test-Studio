# Dev wave 1 — M-012 Account & Test Data (rework after security + code review)

## Work orders delivered
WO-migration-lease, WO-data-contract, WO-data-providers, WO-secret-ref-scan → **implemented**, plus every review finding this stage owns.

## Review → fix
- **SEC-REVIEW-1/S1**: `EvidenceStore.record` gates text payloads via `assert_clean_text` before `write_bytes` — a literal-bearing bundle raises `SecretLeakDetectedError` and writes no file.
- **SEC-REVIEW-2/R2**: `_DB_URI_RE` + `redis|rediss|mssql|amqp|amqps`; `_KEY_PLACEHOLDER` + `refresh_token`, `client_secret`, `session(Id)`, `access_token`, `authorization`, `cookie`, `x-api-key` (same 5 placeholders); `_scan_rows` uses `mask_value` on the whole row and dataset rows persist masked.
- **SCHEMA_CONTRACT_INCOMPLETE**: v3 amended in place (unreleased) — `accounts.status`+`LOCKED`, leases `REVOKED`+`revoke_reason`, `datasets.teardown_receipt`, `LeaseService.revoke(lease_id, reason)`, receipts persisted. New oracle `tests/test/test_account_revoke.py`.
- **R3/R6**: env refs bounded to `QA_|TEST_|E2E_` minus an infra denylist (`QA_ORCH_TOKEN` refused); refused refs echo `mask(value)`, so no literal reaches a log and AC-23's assertion still holds.
- **R4/R5**: `scan_paths` scans every 1 MiB chunk with overlap; provider environment gate fails closed.
- **R8/T6 + risk**: length-prefixed `derive_seed_key`, natural key always from the contract; retry on `unique|one_live_lease|locked|busy`; `renew` commits EXPIRED before raising; leak rule/preview fixed.

## Tests owed (owner qa-engineer)
`pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py -q` → **24 passed** (run_call_00_D0DgOGtNDblUUP8zE5yB3222).
Cross-module: those four + `test_account_revoke.py` (new), `test_evidence_store.py`, `test_generator_case_schema.py`, `test_generator_module_gate.py`, `test_secret_masker.py`, `test_storage.py`, `tests/explorer/test_site_model_store.py`, `test_explorer_site_model_store.py` → **84 passed, exit 0** (run_call_01_yUNG7ZHTOuOHQnxNlQhp5809).

## Build, lint and typecheck
pytest exit 0 on both runs; LSP clean on edited files. `ruff` not run — AGENTS.md requires `pip install -e ".[dev]"`, absent here (QA gate).

## Data and contract changes
v3 stays expand-only (4 tables, `one_live_lease`, 3 widened CHECKs + 2 columns). Rollback: `DROP INDEX one_live_lease; DROP TABLE datasets, account_leases, accounts, personas; PRAGMA user_version = 2`.

## Method and open risks
Design D1–D6 with the AC-1 `CONTRACT_ONLY` default (overturnable by solution-designer); `app/evidence/store.py` is outside the ticket list but is the S1 seam the auditor named (10 additive lines).
Accepted, not fixed here: R7 caller-asserted `holder_id` and cross-process auth (HTTP bearer layer, M-013); provider stubs and `generate_all(binding=)` (M-013 / next wave); analyst's AC-10 vs F-042:103 prod conflict.
