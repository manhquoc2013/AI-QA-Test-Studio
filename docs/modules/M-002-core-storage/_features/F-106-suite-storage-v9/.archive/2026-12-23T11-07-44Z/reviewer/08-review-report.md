---
feature-id: F-106
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Gates cited
- Scoped lint (this seat, cwd `services/agent-orchestrator`, rev c18930e6d): `python -m ruff check app/repository/repository.py app/models/sop.py app/storage/migrations.py app/schemas/sop_models.py tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py` → exit 0, `All checks passed!`.
- Author rework receipts (0d3ca18b1, unchanged for F-106 since): `run_call_01_fOzyA1b1DJtAbgtGt3hh1077` 17 passed; `run_call_00_JcD5vJRqNSrdIOxqdII97793` 42 passed; `run_call_01_CF77a1bvePHPVcVrvAdm6315` 69 passed; `ruff check app tests` exit 0; `check_layers.py` exit 0.
- QA wave-1 pre-dev red `run_call_00_mxzog6UnR97wOTLihPwt0296` (16 failed); QA wave-2 green run on the current revision pending — due at release (this seat holds no test_runner grant; pytest refused by policy).
# Scope inspected
- Diff `0d3ca18b1..c18930e6d` on F-106 paths: `migrations.py`, `sop_models.py`, both oracles unchanged; `models/sop.py:1-8` docstring (nit fixed) and `repository.py:119-141,603-633,1715-1725,1798-1876` read. F-106 suite CRUD/membership/reorder hunks (`repository.py:249-290,1525-1801`) re-read at HEAD; `add_suite_cases`/`latest_case_runs` are F-108/F-117 lane additions, inspected only at boundary. No sampling.
# Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| deferred (QA-owned) | low × possible (clean Windows checkout) | tests/test/test_suite_migration_v10.py:372-375 | `_git_blob_sha1` hashes raw bytes; a clean Windows checkout gives `migrations.py` `w/crlf` (as untouched `db.py`), hash ≠ LF pin `e92bc368…` → false "stale pin" | `git ls-files --eol`: `db.py` `i/lf w/crlf`, `migrations.py` `w/lf`; `.gitattributes` `* text=auto` | add `.replace(b"\r\n", b"\n")` as in `test_storage_indexes._blob_sha1` | QA wave 2 |
| closed (round 2) | — | app/repository/repository.py:1715-1725 | corrupt-row `update_suite` previously committed then raised | `_suite_row(row)` now inside `try` before `conn.commit()` | none | closed |
| closed (round 2) | — | app/models/sop.py:5 | docstring referenced lower-case `05-dev-w1-f-106-…` | diff `0d3ca18b1..HEAD` | none | closed |
| deferred (coverage) | low × possible | tests/test/test_suite_storage.py | corrupt-row `ValueError` in `_suite_row` and explicit `suite_id` trim have no oracle test (wave-1 oracles predate rework) | oracle diff unchanged since 0d3ca18b1 | add two cases in QA wave 2 | QA wave 2 |
# Verdict
Pass — at HEAD c18930e6d (code candidate a14bbb6d6; only `_state.md` on top) AC-20..AC-26 hold: `SCHEMA_VERSION = 10` (`migrations.py:39`), `_V10_DDL` plain `CREATE` (`:659-675`) run by `_v10_test_suites` (`:678-686`) inside `migrate()`'s `BEGIN IMMEDIATE` via `_LADDER[10]` (`:699`), no inner BEGIN, failure rolls back to `user_version=9`; suite CRUD/membership/reorder use bound parameters, `SingleWriterQueue`, one `_tx` per write and in-transaction project-ownership resolution; `_suite_row` raises `ValueError` on corrupt/invalid `criteria_json` (`repository.py:274-286`); `TestSuite`/`SuiteCase` carry `__test__ = False` and are re-exported by `app/models/sop.py`; no stale head-9 pins; frozen surfaces (no F-106 `/suites` route, UI, Rust, `test_artifact.py`) untouched. `_git_blob_sha1(MIGRATIONS_PATH)` = `git rev-parse HEAD:…/migrations.py` = `e92bc368e7e5c3731fda1af3f2ca1335b202e10a`. Remaining items are QA-owned oracle edits deferred to wave 2, due at release.
# Untested edges
- QA wave-2 green run on c18930e6d (due at release).
- Corrupt-row `ValueError` and explicit `suite_id` trim oracle tests (deferred to QA wave 2).
- `docs/modules/M-002-core-storage/qa/acceptance-map.json` F-106 rows (QA wave 2 owns the append).
- Fresh-checkout CRLF behaviour of the oracle blob hash (deferred finding).
