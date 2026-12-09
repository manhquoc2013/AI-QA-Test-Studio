# Dev wave 1 — M-012 Account & Test Data

## Work orders delivered
WO-migration-lease, WO-data-contract, WO-data-providers, WO-secret-ref-scan → **implemented** (AC-1..AC-24).

## Files changed
NEW `app/schemas/test_data.py`, `app/data/{binding,personas,datasets,accounts,secrets,lease}.py`, `app/data/providers/{__init__,base,static_fixture,generated,api_seed,db_fixture}.py`, `app/security/secrets.py`, `app/repository/lease_repository.py`.
EDIT `app/storage/migrations.py` (v3 step), `app/repository/repository.py` (`write_tx`, `connection`), `app/generator/case.py` (`binding=`, default contract from `@data:` tag), `app/schemas/test_artifact.py` (`data_contract`, `data_contract_counts`), `app/security/secret_masker.py` (cookie/api-key header rules; same 5 placeholders), both site-model version-pin test files (2 → 3).

## Tests owed (owner qa-engineer; written by QA, run here on exact files)
`python -m pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py -q` → **24 passed** (run_call_01_ET_YJqVt1wCC3FkqaVDXPiZ1454). One node per AC; guards closed schema + all-or-nothing bind (AC-5), `one_live_lease` under 20 threads (AC-13), reclaim (AC-15/16), leak locations `table.column#rowid` / `path#offset` (AC-19..21), ref-never-value (AC-23/24).
Regression (same files + `tests/explorer/test_site_model_store.py`, `tests/test/test_explorer_site_model_store.py`, `test_generator_case_schema.py`, `test_secret_masker.py`) → **55 passed** (run_call_00_EwvwLUPKO9UcBootDURd7775).

## Build, lint and typecheck
pytest exit 0 both runs. `ruff` not run — AGENTS.md says it needs `pip install -e ".[dev]"`, absent here (QA gate). Pyright/LSP clean on every file written; two remaining diagnostics are pre-existing (`list[TestCase]` invariance in `case.py`, `set(...)` in the pin test), untouched.

## Data and contract changes
Expand step: migration **3** adds `personas`, `accounts`, `account_leases` (+ `one_live_lease` partial index), `datasets` — one `BEGIN IMMEDIATE` per step, no `IF NOT EXISTS`; v1→v3 two steps, v2→v3 one, re-run no-op, v9 refused. Additive only, v2 readers keep running. Rollback: `DROP INDEX one_live_lease; DROP TABLE datasets, account_leases, accounts, personas; PRAGMA user_version = 2`.

## Method
Design D1–D6, two recorded deviations: (1) AC-1's oracle calls the no-binder generator yet D5 keeps binding opt-in for M-011's `review_flag == "VERIFIED"` oracle — `generate_cases` therefore emits `CONTRACT_ONLY` from the mandatory `@data:` tag, satisfying both; (2) `PersonaStore`/`DatasetService`/`AccountStore` live at the paths the oracle imports (`app.data.personas`/`datasets`/`accounts`), re-exported from `binding.py`/`providers/__init__.py`. `heartbeat_at` nullable so AC-13's raw insert reaches the unique index.

## Open risks
- AC-21 publish-time call site unwired (`EvidenceStore.record` writes verbatim) — **owner M-013** (security T1).
- `SecretRef` namespace unbounded (any `env://`/`keyring://` key) — security T2 needs an allowlist decision — **owner security design**.
- `api_seed`/`db_fixture` are deterministic stubs, not wired to a target — **owner M-013**.
- `generate_all(binding=)` in `app/generator/__init__.py` outside this grant — **owner next wave**.
