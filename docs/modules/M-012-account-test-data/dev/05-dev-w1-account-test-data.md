# Dev wave 1 — M-012 (rework 3: R4 large-bundle scan)

## Work orders delivered
WO-migration-lease, WO-data-contract, WO-data-providers, WO-secret-ref-scan → **implemented**; review round 1 findings closed; round 2 defect `AC21_LARGE_BUNDLE_SCAN_BYPASS` fixed.

## R4 defect — what changed and why
- **Root cause (measured, not assumed):** the chunk loop already scanned every chunk (probe found the literal at offsets 0, 1 MiB−9, 1 MiB, 2 MiB and 5 MiB when a quote preceded it), but `_DB_URI_RE` required a **left `\b`**, so a DSN glued to filler text (`"…apostgres://u:p@h"`) never matched — at offset 0 the start-of-string *is* a boundary, which is exactly QA's "same string, found at 0, missed at the tail". Both halves are now fixed.
- `secret_masker._DB_URI_RE` no longer requires the left boundary (a redactor fails closed; false-positive redaction is harmless). Benign-prose oracle still green.
- `secrets._scan_file` rewritten so `text` always covers `[base, base+len(text))`: the final short chunk is scanned, `base` advances by the bytes actually new (`len(text) − len(carry)`, correct when `len(text) < CHUNK_OVERLAP`), and `location` is `base + offset` (exact, no carry subtraction).
- New oracle `tests/test/test_scan_chunks.py` (5 nodes): DSN tail at 2 MiB *glued* (QA's reproduction), 5 MiB, straddling a chunk boundary, short final chunk, and a clean 2 MiB bundle. AC-21's existing nodes untouched and green.

## Files changed
`app/security/secrets.py`, `app/security/secret_masker.py`, `tests/test/test_scan_chunks.py` (new), this report. No other module touched in this round.

## Tests owed (owner qa-engineer) — real output
Six-file oracle: `pytest tests/test/test_data_contract.py tests/test/test_data_providers.py tests/test/test_account_lease.py tests/test/test_secret_ref_scan.py tests/test/test_account_revoke.py tests/test_evidence_store.py -q` → **39 passed, exit 0** (run_call_00_ET_NUu86Kkw9qZN9SyRXnZ02671).
Cross-module (those six + `test_generator_case_schema.py`, `test_generator_module_gate.py`, `test_secret_masker.py`, `test_storage.py`, both site-model pin files, `test_scan_chunks.py`) → **89 passed, exit 0** (run_call_00_P3RYDiNe6NLNv6M9XgZk2385).

## Build, lint and typecheck
pytest exit 0 both runs; LSP clean on both edited files. `ruff` still unavailable (needs `pip install -e ".[dev]"` per AGENTS.md) — QA gate.

## Data and contract changes
None in this round (no schema or contract change); v3 DDL and its rollback are unchanged from the previous revision.

## Method and open risks
Diagnosis first: a 5-offset probe test located the miss in the masker's boundary, not the chunk arithmetic; the loop was hardened anyway so completeness no longer depends on delimiter context. Remaining accepted risks unchanged: R7 caller-asserted `holder_id` / cross-process auth (M-013), provider stubs and `generate_all(binding=)` (M-013 / next wave), analyst's AC-10 vs F-042:103 prod conflict.
