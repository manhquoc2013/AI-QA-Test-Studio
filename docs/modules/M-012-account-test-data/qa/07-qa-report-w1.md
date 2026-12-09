---
module-id: M-012
module-name: Account Test Data
stage: qa-engineer-wave-1
artifact: 07-qa-report-w1
generated: 2026-12-09
lane: L
verdict: Pass
test-files: 4
tests-authored: 24
acceptance-map: docs/modules/M-012-account-test-data/qa/acceptance-map.json
expected-red: "pre-development: 24 failed / 0 passed / 0 skipped / 0 collection errors across 4 files"
inputs: docs/modules/M-012-account-test-data/ba/00-lean-spec.md + F-041..F-044 feature briefs
---

# QA wave 1 — M-012 Account Test Data

## 1. What was delivered

| Artifact | Content |
|---|---|
| `services/agent-orchestrator/tests/test/test_data_contract.py` | F-041 AC-1..AC-6 (data contract, persona, binding pass) |
| `services/agent-orchestrator/tests/test/test_data_providers.py` | F-042 AC-7..AC-12 (four providers, reuse, policy, LEAKED, secret refusal) |
| `services/agent-orchestrator/tests/test/test_account_lease.py` | F-043 AC-13..AC-18 (concurrency, typed refusals, TTL/crash, holder scope, migration 3) |
| `services/agent-orchestrator/tests/test/test_secret_ref_scan.py` | F-044 AC-19..AC-24 (DB/file scan, ref-only accounts, masking, errors, evidence JSON) |
| `docs/modules/M-012-account-test-data/qa/acceptance-map.json` | 24 entries, one per AC, `{ac_id, file, test_name}` top-level array |

One test per AC minimum, no AC without a node. Nothing is skipped and no test is marked xfail: a
missing seam raises `AssertionError("missing implementation seam: …")` inside the node, so the four
files always collect (24 collected) and each red names its cause.

## 2. Red proof (executed on the wave-1 working tree, before any `app/data/**` exists)

All runs: cwd `services/agent-orchestrator`, runner `python -m pytest` (Python 3.12.3), exit code 1.

Consolidated verification re-run over all four files:
`python -m pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py -q`
→ `24 failed in 1.74s`, exit 1: 24 collected, 0 passed, 0 skipped, 0 errors, no collection failure. The 24 node ids in that summary match `qa/acceptance-map.json` exactly, and each failure is the expected pre-development red (missing seam / absent migration-3 table / masker gap), not a broken test.

| Verbatim command | Collected | Result |
|---|---|---|
| `python -m pytest tests/test/test_data_contract.py -q` | 6 | `6 failed in 1.78s` |
| `python -m pytest tests/test/test_data_providers.py -q` | 6 | `6 failed in 1.40s` |
| `python -m pytest tests/test/test_account_lease.py -q` | 6 | `6 failed in 1.40s` |
| `python -m pytest tests/test/test_secret_ref_scan.py -q` | 6 | `6 failed in 0.54s` |

`0 passed`, `0 skipped`, no collection error in any run.

### 2.1 `test_data_contract.py`

```
FAILED tests/test/test_data_contract.py::test_bind_pass_leaves_no_case_without_a_data_decision - AttributeError: 'TestCaseArtifact' object has no attribute 'data_contract'
FAILED tests/test/test_data_contract.py::test_unknown_persona_refuses_the_whole_binding_pass - AssertionError: missing implementation seam: app.data.binding (ModuleNotFoundError: No module named 'app.data')
FAILED tests/test/test_data_contract.py::test_missing_contract_is_flagged_and_invents_no_data - AssertionError: missing implementation seam: app.data.binding (ModuleNotFoundError: No module named 'app.data')
FAILED tests/test/test_data_contract.py::test_binding_is_deterministic_across_runs_and_dict_order - AssertionError: missing implementation seam: app.data.binding (ModuleNotFoundError: No module named 'app.data')
FAILED tests/test/test_data_contract.py::test_invalid_contracts_are_refused_with_named_errors_and_write_nothing - AssertionError: missing implementation seam: app.schemas.test_data (ModuleNotFoundError: No module named 'app.schemas.test_data')
FAILED tests/test/test_data_contract.py::test_persona_upsert_is_idempotent_and_returns_only_secret_ref - AssertionError: missing implementation seam: app.data.personas (ModuleNotFoundError: No module named 'app.data')
6 failed in 1.78s
```

AC-1's first failure is the real one: `generate_cases` (M-011) still returns a `TestCaseArtifact`
without the additive `data_contract` field.

### 2.2 `test_data_providers.py`

```
FAILED …::test_four_providers_share_the_interface_and_the_registry_is_closed - AssertionError: missing implementation seam: app.data.providers.base (ModuleNotFoundError: No module named 'app.data')
FAILED …::test_second_provision_reuses_the_dataset_and_adds_no_row - AssertionError: missing implementation seam: app.data.datasets (ModuleNotFoundError: No module named 'app.data')
FAILED …::test_teardown_receipt_proves_the_clean_and_second_call_is_noop - AssertionError: missing implementation seam: app.data.datasets (ModuleNotFoundError: No module named 'app.data')
FAILED …::test_db_fixture_is_refused_outside_dev_and_api_seed_is_allowed_everywhere - AssertionError: missing implementation seam: app.data.providers.base (ModuleNotFoundError: No module named 'app.data')
FAILED …::test_failed_teardown_marks_leaked_and_next_provision_refuses - AssertionError: missing implementation seam: app.data.providers.base (ModuleNotFoundError: No module named 'app.data')
FAILED …::test_secret_literal_in_rows_is_refused_before_any_write - AssertionError: missing implementation seam: app.data.providers.base (ModuleNotFoundError: No module named 'app.data')
6 failed in 1.40s
```

### 2.3 `test_account_lease.py`

```
FAILED …::test_twenty_concurrent_workers_never_share_an_account - sqlite3.OperationalError: no such table: accounts
FAILED …::test_small_pool_returns_typed_bounded_failures - sqlite3.OperationalError: no such table: accounts
FAILED …::test_expired_lease_is_reclaimed_and_old_holder_is_lost - sqlite3.OperationalError: no such table: accounts
FAILED …::test_crashed_holder_without_heartbeat_is_reclaimed - sqlite3.OperationalError: no such table: accounts
FAILED …::test_renew_and_release_are_holder_scoped_and_release_is_idempotent - sqlite3.OperationalError: no such table: accounts
FAILED …::test_migration_three_extends_the_ladder_without_if_not_exists - AssertionError: the ladder must bump an existing v2 database to 3
    assert 2 == 3
6 failed in 1.40s
```

`migrations.migrate` on a v2 database returns `2` today, so the ladder red is the version bump
itself, not an artifact of the fixture.

### 2.4 `test_secret_ref_scan.py`

```
FAILED …::test_clean_database_scans_clean_and_planted_leaks_are_found - AssertionError: missing implementation seam: app.security.secrets
FAILED …::test_account_row_keeps_the_ref_and_never_the_raw_credential - AssertionError: missing implementation seam: app.data.accounts (No module named 'app.data')
FAILED …::test_evidence_scan_reports_path_and_offset_and_writes_nothing - AssertionError: missing implementation seam: app.security.secrets
FAILED …::test_masking_covers_new_secret_forms_without_new_placeholders - AssertionError: cookie-header was not masked at all
    assert 'Cookie: sessionid=abc123def456' != 'Cookie: sessionid=abc123def456'
FAILED …::test_secret_ref_errors_are_typed_and_never_echo_the_value - AssertionError: missing implementation seam: app.security.secrets
FAILED …::test_lease_evidence_serialization_keeps_refs_and_drops_raw_values - AssertionError: missing implementation seam: app.data.lease (No module named 'app.data')
6 failed in 0.54s
```

AC-22 is red against **existing** code (`app/security/secret_masker.py` does not mask
`Cookie:`/`Set-Cookie:`/`X-API-Key:` today) — the only node whose red is a behaviour gap rather
than an absent module.

## 3. AC → test map

| AC | Test node | Red cause |
|---|---|---|
| AC-1 | `test_data_contract.py::test_bind_pass_leaves_no_case_without_a_data_decision` | `data_contract` field absent |
| AC-2 | `test_data_contract.py::test_unknown_persona_refuses_the_whole_binding_pass` | `app.data.binding` absent |
| AC-3 | `test_data_contract.py::test_missing_contract_is_flagged_and_invents_no_data` | `app.data.binding` absent |
| AC-4 | `test_data_contract.py::test_binding_is_deterministic_across_runs_and_dict_order` | `app.data.binding` absent |
| AC-5 | `test_data_contract.py::test_invalid_contracts_are_refused_with_named_errors_and_write_nothing` | `app.schemas.test_data` absent |
| AC-6 | `test_data_contract.py::test_persona_upsert_is_idempotent_and_returns_only_secret_ref` | `app.data.personas` absent |
| AC-7 | `test_data_providers.py::test_four_providers_share_the_interface_and_the_registry_is_closed` | `app.data.providers.base` absent |
| AC-8 | `test_data_providers.py::test_second_provision_reuses_the_dataset_and_adds_no_row` | `app.data.datasets` absent |
| AC-9 | `test_data_providers.py::test_teardown_receipt_proves_the_clean_and_second_call_is_noop` | `app.data.datasets` absent |
| AC-10 | `test_data_providers.py::test_db_fixture_is_refused_outside_dev_and_api_seed_is_allowed_everywhere` | `app.data.providers.base` absent |
| AC-11 | `test_data_providers.py::test_failed_teardown_marks_leaked_and_next_provision_refuses` | `app.data.providers.base` absent |
| AC-12 | `test_data_providers.py::test_secret_literal_in_rows_is_refused_before_any_write` | `app.data.providers.base` absent |
| AC-13 | `test_account_lease.py::test_twenty_concurrent_workers_never_share_an_account` | migration 3 (`accounts`) absent |
| AC-14 | `test_account_lease.py::test_small_pool_returns_typed_bounded_failures` | migration 3 (`accounts`) absent |
| AC-15 | `test_account_lease.py::test_expired_lease_is_reclaimed_and_old_holder_is_lost` | migration 3 (`accounts`) absent |
| AC-16 | `test_account_lease.py::test_crashed_holder_without_heartbeat_is_reclaimed` | migration 3 (`accounts`) absent |
| AC-17 | `test_account_lease.py::test_renew_and_release_are_holder_scoped_and_release_is_idempotent` | migration 3 (`accounts`) absent |
| AC-18 | `test_account_lease.py::test_migration_three_extends_the_ladder_without_if_not_exists` | `migrate` returns 2 |
| AC-19 | `test_secret_ref_scan.py::test_clean_database_scans_clean_and_planted_leaks_are_found` | `app.security.secrets` absent |
| AC-20 | `test_secret_ref_scan.py::test_account_row_keeps_the_ref_and_never_the_raw_credential` | `app.data.accounts` absent |
| AC-21 | `test_secret_ref_scan.py::test_evidence_scan_reports_path_and_offset_and_writes_nothing` | `app.security.secrets` absent |
| AC-22 | `test_secret_ref_scan.py::test_masking_covers_new_secret_forms_without_new_placeholders` | masker misses cookie/session forms |
| AC-23 | `test_secret_ref_scan.py::test_secret_ref_errors_are_typed_and_never_echo_the_value` | `app.security.secrets` absent |
| AC-24 | `test_secret_ref_scan.py::test_lease_evidence_serialization_keeps_refs_and_drops_raw_values` | `app.data.lease` absent |

## 4. Oracle design notes (why these oracles are strong)

- **AC-13 is genuinely concurrent**: 20 OS threads, `threading.Barrier(20)`, each thread opens its
  OWN connection to ONE shared SQLite file and its own `Repository`; no sequential loop. Two
  independent oracles: the returned leases (20 distinct accounts, zero refusals with 24 accounts)
  and the persisted state (no `account_id` with two `LEASED` rows), plus a raw duplicate `INSERT`
  that must raise `IntegrityError` mentioning `unique` — the DB-level guard, not a Python-only one.
- **AC-2/AC-19/AC-20/AC-24 use real seams**: real migration-3 tables, the real single-writer
  `Repository`, the real M-011 `generate_cases`/`persist_case_set` path for `test_cases`, the real
  masker for the secret-literal refusals. Only a *backend failure* (teardown raising, rows carrying
  a literal secret) is injected, via `DatasetService(..., providers=...)`, because no conforming
  provider can produce that on demand; the graded logic (LEAKED bookkeeping, pre-write refusal) is
  the service's own.
- **Partial oracles where an absolute value is unknowable**: `seed_key` is graded by determinism
  (byte-identical `render_case_json`, dict-order independence, 20 ms apart) and by sensitivity to
  `dataset_kind`, not by pinning the hash delimiter.
- **AC-18** observes the ladder behaviourally: `migrate(v2) == 3`, `migrate(v1) == 3`, the four
  tables exist, the traced v2→3 run opens exactly one `BEGIN IMMEDIATE` before the first
  `CREATE TABLE` and uses no `CREATE TABLE IF NOT EXISTS`, a second `migrate` opens no transaction
  and issues no DDL, and `user_version = 9` is refused with `RuntimeError`.

## 5. Contract pins the designer must honour (or QA re-pins)

Authored from the spec, not from the design (designer was drafting in parallel).

- `app/schemas/test_data.py`: `DataContract`, `validate_data_contract(payload) -> DataContract`,
  `InvalidDataContractError`, `SecretLiteralRefusedError` (both `ValueError`), `PROVIDERS` tuple.
- `TestCaseArtifact.data_contract: dict | None` — raw mapping validated **at bind** so invalid input
  raises the named errors rather than pydantic's `ValidationError`; `CaseSet.data_contract_counts`.
- `app/data/binding.py`: `bind_case_set(case_set, personas)` where `personas` is anything with
  `.get(persona_key)` (a mapping or a `PersonaStore`); `UnknownPersonaError`.
- `app/data/personas.py`: `PersonaStore(repository).upsert(persona) -> record`, `.get(key)`.
- `app/data/accounts.py`: `AccountStore(repository).upsert(account)`, `.get(account_id)`.
- `app/data/providers/base.py`: `DataProvider`, `Dataset`, `TeardownReceipt` (`cleaned: bool`,
  `status` ∈ `cleaned|already_cleaned|failed`, `checked`, `dataset_key`), `REGISTRY` (or
  `PROVIDERS`), `get_provider`, `UnknownProviderError`, `ProviderNotAllowedError`,
  `ProviderSecretRefusedError`, `LeakedDatasetError`.
- `app/data/datasets.py`: `DatasetService(repository, providers=None)` with
  `provision(contract, environment=...)` and `teardown(dataset)`.
- `app/data/lease.py`: `LeaseService(repository)` with `acquire(pool, holder_id, ttl_s=, wait_ms=)`,
  `renew(lease_id, holder_id)`, `release(lease_id, holder_id) -> "released"|"already_released"`,
  `NoLeaseAvailableError`, `LeaseLostError`, `NotLeaseHolderError`; `Lease` carries
  `lease_id, account_id, secret_ref, expires_at, status`.
- `app/storage/migrations.py`: `SCHEMA_VERSION = 3`, one explicit transaction per step, tables
  `personas, accounts, account_leases, datasets`; timestamps as `YYYY-MM-DDTHH:MM:SSZ` TEXT
  (AC-15/16 back-date `expires_at`/`heartbeat_at` through SQL).
- `app/security/secrets.py`: `SecretRef` (`scheme`, `key`), `parse_secret_ref`,
  `resolve_secret(raw, store=None)`, `scan_db(conn)`, `scan_paths(paths)`,
  `InvalidSecretRefError`, `UnresolvableSecretRefError`, `SecretLeakDetectedError.findings[*].location`
  (`<table>.<column>` for DB, `<file>#<offset>` for files).
- `app/data/secrets.py`: `EnvSecretStore`, `InMemorySecretStore(values).get(key)`.

## 6. Gaps and risks (not mine to fix; named for their owners)

1. **M-010 tests pin the ladder at 2** — `services/agent-orchestrator/tests/test/test_explorer_site_model_store.py`
   asserts `migrate(...) == 2` (l.65, l.153, l.166) and `SCHEMA_VERSION == 2` (l.150). The moment
   M-012 raises the ladder to 3 those nodes go red. Owner: M-010/PM (`uat-reconcile`/re-pin), not
   this wave, and not editable from M-012's lane.
2. **Gate registration** — `docs/intel/_gates.json` carries no M-012 white-box entry; `docs/intel/**`
   is not editable from this seat. The declaring owner should append the exact command:
   `python -m pytest services/agent-orchestrator/tests/test/test_data_contract.py services/agent-orchestrator/tests/test/test_data_providers.py services/agent-orchestrator/tests/test/test_account_lease.py services/agent-orchestrator/tests/test/test_secret_ref_scan.py`
   (cwd `services/agent-orchestrator`).
3. **Designer alignment** — the designer is drafting in parallel; §5 is the contract this oracle
   grades. A different module layout must be reconciled through `uat-reconcile` in wave 2, not by
   weakening these assertions.
4. **Performance target** — AC-14 grades the uncontended acquire against NFR-2's `< 250 ms` and the
   contended run as bounded (`< 120 s`, no deadlock); a fuller p95 measurement belongs to the
   performance gate, not to a unit run.

## 7. Verdict

`Pass` for the QA wave-1 assignment: 24 tests exist, all 24 ACs are mapped by
`qa/acceptance-map.json`, and every file was executed and recorded red with its verbatim command
and failure output. All reds are the expected pre-development reds; no assertion was weakened and
no production code was written.
