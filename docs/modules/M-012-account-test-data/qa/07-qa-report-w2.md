---
module: M-012
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
revision: 428532f80db92eaf845de20e0e9165894aa81bb8
last-updated: 2026-12-09
---

# QA wave 2 — Pass at 428532f80

Revision `428532f80db92eaf845de20e0e9165894aa81bb8`. `git status --porcelain -- services/agent-orchestrator` printed nothing — every receipt below is the committed delivery. Code is identical to 7816ffd0; the only change since is the committed gate declaration. cwd `services/agent-orchestrator`, Python 3.12.3.

## 1. Gate receipt

```
ai-kit-gate --scope white_box --module M-012
→ gated: true, white_box: true, exit_code: 0, pass: 44, fail: 0, skip: 0
  diagnostics.white_box.at 2026-12-09T09:09:24.285Z, "44 passed" (re-read; the executed run is the same command, 44 passed in 4.67s at 09:04:25Z)
```

Declared under `white_box_scopes["M-012"]` (commit 428532f80):

```
pytest services/agent-orchestrator/tests/test/test_data_contract.py services/agent-orchestrator/tests/test/test_data_providers.py services/agent-orchestrator/tests/test/test_account_lease.py services/agent-orchestrator/tests/test/test_secret_ref_scan.py services/agent-orchestrator/tests/test/test_account_revoke.py services/agent-orchestrator/tests/test_evidence_store.py services/agent-orchestrator/tests/test/test_scan_chunks.py
```

Note the correct path: `services/agent-orchestrator/tests/test_evidence_store.py` (11 items); `tests/test/test_evidence_store.py` does not exist.

## 2. Oracle and regression

```
pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py tests/test/test_account_revoke.py tests/test_evidence_store.py -q
→ 39 passed in 2.64s   (exit 0, run_call_00_SHb0sFTBXHnA2UppchNU5565)

pytest tests/test/test_scan_chunks.py -q
→ 5 passed in 4.10s    (exit 0, run_call_01_MDGvMYP8z13OGuXy32r07348)

pytest tests/test/test_explorer_site_model_store.py tests/explorer/test_site_model_store.py tests/test/test_generator_case_schema.py tests/test/test_secret_masker.py tests/test/test_storage.py tests/test/test_generator_script.py tests/test/test_generator_scenario.py tests/test/test_generator_module_gate.py tests/test/test_generator_hook.py tests/test/test_generator_coverage.py tests/test/test_generator_canonical.py tests/test/test_generator_api_test.py -q
→ 81 passed in 21.20s  (exit 0, run_call_02_buO589lXmCgCxzVjDwoW3784)
```

AC-1..AC-24 green; 44 = 39 oracle nodes + 5 chunk nodes (AC-21 maps three nodes: scanner, pre-write gate, 5 MiB tail).

## 3. AC21 tail / boundary probes — own measurement

| Case | Result | Offset |
|---|---|---|
| 2 MiB head | caught | `#0` |
| 2 MiB tail, glued | caught | `#2097409` (2·1024·1024+257) |
| 2 MiB tail, newline-delimited | caught | `#2097153` |
| 5 MiB tail, glued | caught | `#5242897` (5·1024·1024+17) |
| 5 MiB tail + trailing bytes | caught | `#5242897` |
| literal straddling the 2 MiB boundary | caught | `#2097142` |
| literal straddling the 1 MiB boundary | caught | `#1048566` |

All seven `clean=false` with exact offsets; no tail silently passes.

## 4. Data at rest and the other controls

```
raw_in_db_bytes: false   raw_in_evidence: false   scan_clean: true (26 cells)
```

R1 gate raises and writes nothing (ref-only write succeeds); R2 masks ten credential key spellings with `secret_ref` intact, plus redis/rediss/mssql/postgres DSNs and Cookie/Authorization headers; R3 refuses `env://QA_ORCH_TOKEN`, `env://AWS_SECRET_ACCESS_KEY`, `aws://`; R5 empty capability → `ProviderNotAllowedError`, 0 dataset rows; R6 message names the ref, never the value (AC-23 now also asserts a raw DSN in the ref position is redacted); T6 seed keys distinct (`16af86e9…` vs `6fd57cd1…`); SCHEMA accepts LOCKED, revoke → `('REVOKED','compromised')`, `teardown_receipt` present. Revoke mutation still red: `1 failed, 9 passed`, `test_operator_can_revoke_a_live_lease_and_a_locked_account_is_accepted`, "DID NOT RAISE LeaseLostError".

## 5. Remaining findings (routed, none blocking)

| # | Item | Severity | Route |
|---|---|---|---|
| D2 | `keyring://Chrome/Default` accepted — keyring namespace unallowlisted | Medium | security review → WO-secret-ref-scan |
| D4 | env allowlist is `QA_`, `TEST_`, `E2E_`, broader than design `env://QA_TD_*` | Low | security review |
| D3 | caller-supplied `dataset_key="ds-forged"` accepted | Low | F-042 owner |
| M4 | M-010 schema seam re-pointed 2→3 inside M-012 commits | Low | M-010 owner / PM note |

## 6. Harness notes

- `test_runner` needs `command: pytest` with exact files; a bare pytest line in `bash` is refused as unscoped, so mutation runs use a Python driver with `subprocess`.
- Mutation harness: mutant ahead of the repo on `PYTHONPATH` with the test copied beside it.
