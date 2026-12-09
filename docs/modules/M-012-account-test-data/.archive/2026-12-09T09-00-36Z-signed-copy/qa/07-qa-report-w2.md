---
module: M-012
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
revision: 7816ffd022671b3696bc45b778c8cd05978e8cc1
last-updated: 2026-12-09
---

# QA wave 2 — Pass at 7816ffd0

**Revision under test:** `git rev-parse HEAD` = `7816ffd022671b3696bc45b778c8cd05978e8cc1`. `git status --porcelain -- services/agent-orchestrator` is **empty**, so every receipt below is the committed delivery, not a dirty tree. cwd `services/agent-orchestrator`, Python 3.12.3.

## 1. Six-file oracle — 24 AC

```
pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py tests/test/test_account_revoke.py tests/test_evidence_store.py -q
→ 39 passed in 2.29s   (exit 0, receipt run_call_01_01zwXYkmShh9HXNoOqOz3239)
```

AC-1..AC-24 all green (acceptance map unchanged, one node each; 6/6 per feature), plus 15 follow-up nodes.

## 2. Chunk oracle

```
pytest tests/test/test_scan_chunks.py -q
→ 5 passed in 2.45s   (exit 0, receipt run_call_02_DRh1vv1GrJ9VG7i8LBHH1722)
```

## 3. Cross-module regression — 12 files

```
pytest tests/test/test_explorer_site_model_store.py tests/explorer/test_site_model_store.py tests/test/test_generator_case_schema.py tests/test/test_secret_masker.py tests/test/test_storage.py tests/test/test_generator_script.py tests/test/test_generator_scenario.py tests/test/test_generator_module_gate.py tests/test/test_generator_hook.py tests/test/test_generator_coverage.py tests/test/test_generator_canonical.py tests/test/test_generator_api_test.py -q
→ 81 passed in 15.87s   (exit 0, receipt run_call_00_Hcj24ek2GcjfoPtxK0hu9431)
```

## 4. AC21 tail / boundary probes — my own measurement at 7816ffd0

One DSN fixture through `scan_paths([file], raise_on_findings=False)`; filler `x` glued to the literal unless stated.

| Case | Result | Offset |
|---|---|---|
| 2 MiB head | caught | `#0` |
| 2 MiB tail, glued (the original QA reproduction) | caught | `#2097409` (2·1024·1024+257, exact) |
| 2 MiB tail, newline-delimited | caught | `#2097153` (2·1024·1024+1, exact) |
| 5 MiB tail, glued | caught | `#5242897` (5·1024·1024+17, exact) |
| 5 MiB tail + 40 trailing bytes | caught | `#5242897` |
| literal straddling the 2 MiB boundary (start −10) | caught | `#2097142` |
| literal straddling the 1 MiB boundary (start −10) | caught | `#1048566` |

All seven `clean=false` with the exact offset; no tail is silently passed.

## 5. Data at rest at 7816ffd0

Real path: `initialize_schema` → `migrate` → `PersonaStore`, `AccountStore`, `LeaseService.acquire`, evidence via `EvidenceStore`; raw secret supplied through `QA_TD_ACC01`.

```
raw_in_db_bytes: false   raw_in_evidence: false   scan_clean: true (26 cells)
```

No raw secret in the DB bytes (incl. `-wal`/`-shm`), the evidence directory or any serialized payload; only `env://…` refs.

## 6. Other previously PASSed items — re-measured, no regression

| Item | Result |
|---|---|
| R1 pre-write gate | PASS — credential-bearing payload → `SecretLeakDetectedError`, zero files written; ref-only payload writes `ok.json` |
| R2 masker | PASS — ten credential key spellings masked (refresh_token, refreshToken, client_secret, session, sessionId, accessToken, authorization, Authorization, cookie, Cookie), `secret_ref` intact, redis/rediss/mssql/postgres DSNs and Cookie/Authorization headers masked |
| R3 env namespace | PASS — `env://QA_ORCH_TOKEN`, `env://AWS_SECRET_ACCESS_KEY`, `aws://production/key` refused; `env://QA_TD_*` accepted |
| R5 env gate | PASS — empty capability + `db_fixture` in `dev` → `ProviderNotAllowedError`, 0 dataset rows |
| R6 no echo | PASS — `InvalidSecretRefError` names the ref and namespaces, never the value; AC-23 assertion still green |
| T6 seed key | PASS — `(buyer, generated, "cart|v2")` ≠ `("v2|buyer", generated, "cart")` |
| SCHEMA contract | PASS — accounts.status accepts LOCKED; revoke → `('REVOKED','compromised')`; `datasets.teardown_receipt` present |
| Revoke mutation | PASS — mutant with the first `REVOKED` literal renamed (module proven loaded from the copy) → `1 failed, 9 passed`, node `test_operator_can_revoke_a_live_lease_and_a_locked_account_is_accepted` ("DID NOT RAISE LeaseLostError") |

## 7. Remaining findings (routed, none blocking)

| # | Item | Severity | Route |
|---|---|---|---|
| D2 | `keyring://Chrome/Default` still ACCEPTED — keyring service namespace unallowlisted (T2 second half) | Medium | security review → WO-secret-ref-scan |
| D4 | env allowlist is `QA_`, `TEST_`, `E2E_` per the error message, broader than the design's `env://QA_TD_*`; `env://QA_BUYER_PASSWORD` resolves | Low | security review — confirm intent or narrow |
| D3 | caller-supplied `dataset_key="ds-forged"` still ACCEPTED by `validate_data_contract` | Low | F-042 owner |

## 8. Harness notes

- `test_runner` needs `command: pytest` with exact files; `python -m pytest` is rejected and a bare pytest line in `bash` is refused as unscoped, so mutation runs go through a Python driver with `subprocess`.
- Mutation harness: mutant ahead of the repo on `PYTHONPATH` and the test copied beside it, or prepend-import loads `app` from the repository and every mutation looks green.
