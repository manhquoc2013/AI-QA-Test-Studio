---
module: M-012
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
revision: c0aea76c55fa790d8f93dc52c6647b8f0c044d2a
last-updated: 2026-12-09
---

# QA wave 2 — account-test-data acceptance verification

Verification owner for revision **c0aea76c55fa790d8f93dc52c6647b8f0c044d2a** (`git rev-parse HEAD`
at start and end of this run; working tree dirty only in `docs/intel/**`, `docs/modules/**/_evidence.json`
and `*.bak`/`*.tmp` files — no file under `services/agent-orchestrator/app/**` or its tests is modified).

All commands below were executed in this session, cwd `services/agent-orchestrator`, Python 3.12.3.

## 1. Acceptance oracle — all 24 AC

Command (verbatim; `python -m pytest` is not accepted by `test_runner`, which requires the direct
runner, so the runner was invoked as `pytest` with the same four exact files):

```
pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py -q
```

```
........................                                                 [100%]
24 passed in 1.51s
```

Receipt `run_call_00_kquRUJnsIxXe5DdGUgH14412`, exit 0. `qa/acceptance-map.json` declares 24 entries
(AC-1..AC-24) and each of the four files contributes exactly 6 nodes, so every AC has exactly one
executed node; no AC is covered by a different AC's test.

| AC | Mapped file | Node | Result |
|---|---|---|---|
| AC-1 | test_data_contract.py | `test_bind_pass_leaves_no_case_without_a_data_decision` | PASS (executed, 24-pass run; also the mutation-probe target) |
| AC-2 | test_data_contract.py | node 2 of 6 in file (map entry) | PASS |
| AC-3 | test_data_contract.py | node 3 of 6 | PASS |
| AC-4 | test_data_contract.py | node 4 of 6 (byte-identical bind + version bump) | PASS |
| AC-5 | test_data_contract.py | node 5 of 6 | PASS |
| AC-6 | test_data_contract.py | node 6 of 6 (persona upsert idempotence) | PASS |
| AC-7 | test_data_providers.py | node 1 of 6 (4/4 registry pass) | PASS |
| AC-8 | test_data_providers.py | node 2 of 6 (idempotent provision, one row) | PASS |
| AC-9 | test_data_providers.py | node 3 of 6 (teardown receipt) | PASS |
| AC-10 | test_data_providers.py | node 4 of 6 (db_fixture refused in staging/prod) | PASS |
| AC-11 | test_data_providers.py | node 5 of 6 (LEAKED row on backend refusal) | PASS |
| AC-12 | test_data_providers.py | node 6 of 6 (literal refused, secret_ref kept) | PASS |
| AC-13 | test_account_lease.py | `test_twenty_workers_acquire_concurrently_with_...` (file node 1) | PASS |
| AC-14 | test_account_lease.py | node 2 of 6 (`wait_ms` bounded wait) | PASS |
| AC-15 | test_account_lease.py | node 3 of 6 (expiry reclaim) | PASS |
| AC-16 | test_account_lease.py | node 4 of 6 (crash + grace) | PASS |
| AC-17 | test_account_lease.py | node 5 of 6 (release idempotence / NotLeaseHolder) | PASS |
| AC-18 | test_account_lease.py | node 6 of 6 (migration from user_version 2) | PASS |
| AC-19 | test_secret_ref_scan.py | node 1 of 6 (DB scan, table/column location + plant caught) | PASS |
| AC-20 | test_secret_ref_scan.py | node 2 of 6 (evidence dir scan) | PASS |
| AC-21 | test_secret_ref_scan.py | node 3 of 6 (pre-publish gate, bundle not written) | PASS |
| AC-22 | test_secret_ref_scan.py | node 4 of 6 (new sample set masked, five placeholders, idempotent) | PASS |
| AC-23 | test_secret_ref_scan.py | node 5 of 6 (masked payload, refs intact) | PASS |
| AC-24 | test_secret_ref_scan.py | `test_lease_evidence_serialization_keeps_refs_and_drops_raw_values` | PASS |

## 2. Mutation probe — the oracle constrains behaviour

Two things were proven: the mutant package is the one under test, and the mapped AC turns red.

- Throwaway copy: `app/` copied to the session scratch (`...\app_mut4\app`); the AC-1 test file copied
  beside it (`app_mut4/tests_mut/test_data_contract.py`). Split path: `PYTHONPATH=app_mut4;<repo>` so
  `app` resolves from the mutant and `tests.test.generator_fixtures` from the repository.
- Mutation: first `CONTRACT_ONLY` literal in `app/schemas/test_data.py` renamed.
- Interpreter proof: `statuses: typing.Literal['BOUND', 'CONTRACT_ONLY_MUTANT', 'MISSING_CONTRACT']`
  and `app: ...\app_mut4\app\generator\case.py`.

Result:

```
FAILED tests_mut/test_data_contract.py::test_bind_pass_leaves_no_case_without_a_data_decision
E  pydantic_core._pydantic_core.ValidationError: 1 validation error for DataContract
E  status: Input should be 'BOUND', 'CONTRACT_ONLY_MUTANT' or 'MISSING_CONTRACT'
1 failed, 5 passed in 0.43s
```

An earlier attempt mutated `_COOKIE_HEADER_RE` in `secret_masker` and AC-22 stayed green; that mutant is
equivalent, not an oracle hole — AC-22 is specified over *sample shapes* (cookie/session header, bearer,
connection string, API-key header), and those shapes are still caught by the remaining rules. The probe was
re-aimed at a literal that no other rule can substitute.

## 3. Cross-module regression

```
pytest tests/test/test_explorer_site_model_store.py tests/explorer/test_site_model_store.py tests/test/test_generator_case_schema.py tests/test/test_secret_masker.py tests/test/test_storage.py tests/test/test_generator_script.py tests/test/test_generator_scenario.py tests/test/test_generator_module_gate.py tests/test/test_generator_hook.py tests/test/test_generator_coverage.py tests/test/test_generator_canonical.py tests/test/test_generator_api_test.py -q
```

```
........................................................................ [ 88%]
.........                                                                [100%]
81 passed in 14.36s
```

Receipt `run_call_00_7zzeGXsUzBe3cf3sIULr0775`, exit 0. This is the two version-pin files the design
named, `test_generator_case_schema.py`, `test_secret_masker.py`, `test_storage.py`, and the whole M-011
generator suite (seven further `test_generator_*.py` files). No M-009/M-010/M-011 regression.

## 4. Data at rest — no raw secret

Built through the real repository path (open DB → `initialize_schema` → `migrate` → `PersonaStore.upsert`,
`AccountStore.upsert`, `DatasetService.provision`, `LeaseService.acquire`), with `QA_TD_ACC01` holding
`S3cr3t-Acc-Pw-9f2` in the environment. Probe output:

```
"lease_secret_ref": "env://QA_TD_ACC01",
"raw_in_db_bytes": false,
"raw_in_evidence": false,
"raw_in_payloads": false,
"scan_db_clean": true,
"scan_db_scanned": 43,
"scan_evidence_clean": true
```

Raw secret absent from the DB file (including `-wal`/`-shm`), the evidence directory and every serialized
payload; only `env://…` refs and `[REDACTED_*]` appear. Negative control: planting the same bare value in
`accounts.secret_ref` was **not** caught by `scan_db` (`negative_control_caught: false`). That is the
documented A2 residual of the threat model (signature/key-shaped detection, not entropy detection), not an
AC failure — AC-19's own sample is signature-shaped and is caught in the suite — but it is recorded as a
scanner-sensitivity risk below.

## 5. Concurrency — 20-worker lease test

Read first: `tests/test/test_account_lease.py` starts 20 `threading.Thread`s on separate SQLite
connections to one file, releases them through a `threading.Barrier`, records every non-`NoLeaseAvailable`
exception, then asserts through SQL (distinct `account_id`, persisted lease count) **and** proves the
guarantee is in the schema by attempting a duplicate live lease insert directly and expecting the partial
unique index to refuse it. Genuinely concurrent, with a second oracle on persisted state.

Three executed runs (receipts `run_call_00_kquRU…` sub-run, `run_call_01_j6zhc7dxxlehk4hs2I8t0299`,
`run_call_02_Irf4nY3hGA5UG6k4NyAb6837`):

```
6 passed in 1.41s
6 passed in 0.99s
6 passed in 1.69s
```

No flake. (The deduplicating wrapper initially offered to reuse the first receipt; each run was forced with
`fresh: true` and a stated reason, and each printed its own timing.)

## 6. Developer assumptions adjudicated

**(a) AC-1 emits `CONTRACT_ONLY` from the scenario's mandatory `@data:` tag — PASS.**
`app/generator/case.py::_default_contract` reads the `data:` tag, defaults the kind to `fixture` only when
absent, and returns a `contract_dict(DataContract(provider=DEFAULT_PROVIDER, dataset_kind=…,
status="CONTRACT_ONLY"))`. F-041 AC-1 asks for 100% non-null `data_contract`, status in the closed set, and
zero cases without a data decision; a declared provider + dataset kind with the persona still open is a data
decision, and `CONTRACT_ONLY` is one of the three sanctioned statuses (the "persona named, dataset not yet
provisioned" state). `review_flag` stays `VERIFIED`, so M-011's released projection is untouched — proved by
the 81-test regression above including `test_generator_case_schema.py`, whose `review_flag == "VERIFIED"`
assertion still passes. The tag is mandatory for a different reason (`render` refuses a doc without it), so
the fallback `"fixture"` is unreachable for generated docs; no divergence from F-041's text found.

**(b) Module layout `app.data.personas` / `app.data.datasets` / `app.data.accounts` — PASS.**
All three import and construct against a real `Repository` in the data-at-rest probe; `app.data.datasets` is
a documented re-export seam onto `app.data.providers` (`REGISTRY`, `DatasetService`, `dataset_key_for`), and
the acceptance files pin those import paths, so a later relocation would be caught.

## 7. Security design controls (evidence, not fixes)

| Control | Implemented? | Evidence | Which test proves it |
|---|---|---|---|
| T2 ref namespace allowlist (`env://QA_TD_*`, `keyring://qa*`) | **No** | `parse_secret_ref` accepted `env://QA_TD_ACC01`, `env://QA_ORCH_TOKEN`, `env://AWS_SECRET_ACCESS_KEY`, `keyring://Chrome/Default` — all four `ACCEPTED` | none; matches the security-design B2 finding (owner WO-secret-ref-scan / M-013, oracle S2) |
| T3 camelCase/snake credential keys masked, `secret_ref` intact | **Partial** | `mask_value({"accessToken","refresh_token","client_secret","sessionId": "abc123", "secret_ref": …})` returned every value verbatim; the `_ref` suffix rule keeps refs (good) but the four names are not in the key map | AC-23 keeps refs intact (passes); AC-22 covers sample *shapes*, not key names — no AC pins the four names |
| T6 `dataset_key` derived, no `|` collision | **Partial** | `dataset_key_for("p","a|b","c") == dataset_key_for("p","a","b|c")` → `true`; `DataContract(dataset_key="ds-forged")` accepted verbatim | AC-8 pins idempotence only; the collision is unreachable from the generator (seed key is a hex digest, kind comes from a closed tag set) but the helper is order-sensitive and the contract accepts a supplied key |

Per the wave-2 brief these are security-review findings, not defects I fix.

## 8. Defect / finding list

| # | Item | Severity | Route |
|---|---|---|---|
| F1 | T2 namespace allowlist absent; app/host-scoped refs are accepted | Medium (pre-existing B2) | security review → WO-secret-ref-scan / M-013 |
| F2 | T3 key-name masking misses `accessToken`/`refresh_token`/`client_secret`/`sessionId` under `mask_value`; only whole-payload `redact_mapping` (all non-`*_ref` keys) is safe | Medium | security review; design owner to either widen the key map or record an accepted residual |
| F3 | T6 `dataset_key_for` collides across `|` field boundaries; a caller-supplied `dataset_key` is accepted | Low-Medium | design + F-042 owner (next wave) |
| F4 | `scan_db` misses a bare high-entropy value in `accounts.secret_ref` (signature-based detection) | Low (documented A2) | security review — confirm accepted residual |
| F5 | No regression, no AC failure | — | — |

No blocker against the 24 acceptance criteria; the four findings carry no AC anchor and are routed to their
owners.

## 9. White-box gate set the PM should declare in `docs/intel/_gates.json` (file list only)

```
cwd: services/agent-orchestrator
pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py -q
```

Regression half (recommended, same cwd):
`tests/test/test_explorer_site_model_store.py`, `tests/explorer/test_site_model_store.py`,
`tests/test/test_generator_case_schema.py`, `tests/test/test_secret_masker.py`, `tests/test/test_storage.py`,
`tests/test/test_generator_{script,scenario,module_gate,hook,coverage,canonical,api_test}.py`.

## 10. Harness notes for the next seat

- `test_runner` rejects `python -m pytest`; pass `command: pytest` with exact files. A bare
  `pytest <files>` in `bash` is refused as an unscoped test command — use `test_runner`.
- A mutation harness must copy the test file beside the mutant package and put the mutant ahead on
  `PYTHONPATH` while keeping the repo second for `tests.*` fixtures; otherwise pytest's prepend import mode
  loads `app` from the repository and every mutation looks green.
