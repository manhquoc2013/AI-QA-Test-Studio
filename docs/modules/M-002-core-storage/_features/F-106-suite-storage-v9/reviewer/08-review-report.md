---
feature-id: F-106
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Gates cited
- Scoped lint (this seat, cwd `services/agent-orchestrator`, HEAD 4e53bf455): `python -m ruff check app/repository/repository.py app/models/sop.py app/storage/migrations.py app/schemas/sop_models.py tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py` → exit 0, `All checks passed!`.
- QA wave-2 (rev 297929bb2, same F-106 code): `run_call_00_zPsEvQyUNd1NKtu5pmSG7570` exact-file oracle 18 passed; `run_call_01_UY1KE9rgbnX5Bg9xot181621` 14 pins 96 passed; `ruff check app tests` exit 0; `check_layers.py` exit 0 (235 files).
- Author rework receipts (0d3ca18b1): `run_call_01_fOzyA1b1DJtAbgtGt3hh1077` 17 passed; `run_call_00_JcD5vJRqNSrdIOxqdII97793` 42 passed; `run_call_01_CF77a1bvePHPVcVrvAdm6315` 69 passed.
# Scope inspected
- Candidate 87a6cd62 / HEAD 4e53bf455 vs rework 0d3ca18b1 on F-106 paths: `migrations.py`, `sop_models.py` unchanged; `repository.py:249-290,1582-1725` re-read at HEAD; `models/sop.py:1-27`; `test_suite_migration_v10.py:370-398`; `test_suite_storage.py` +55 diff. Other-lane `add_suite_cases`/`latest_case_runs` boundary-checked only. Every hunk read; no sampling.
# Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| closed | — | tests/test/test_suite_migration_v10.py:372-376 | CRLF checkout gave false stale-pin failure | `_git_blob_sha1` now `.replace(b"\r\n", b"\n")`; pin `e92bc368…` = `git rev-parse HEAD:…/migrations.py` | none | closed |
| closed | — | tests/test/test_suite_storage.py:314-329,481-514 | corrupt-row `ValueError` and explicit `suite_id` trim lacked oracles | two new tests assert 0-row change on corrupt `criteria_json` and trimmed id | none | closed |
| closed | — | app/repository/repository.py:1715-1725; app/models/sop.py:5 | corrupt-row `update_suite` committed before raise; docstring path case | `_suite_row(row)` inside `try` before `conn.commit()`; docstring now `F-106` | none | closed |
| open (QA-owned, non-F-106-source) | low × possible | docs/modules/M-002-core-storage/qa/acceptance-map.json | module-level AC-20..AC-26 rows not appended (feature map ready) | QA w2 `08-qa-report-w2.md`: write guard refused append | append 7 feature rows at module scope | QA wave 2 |
| note | low × possible | app/suites/router.py:212-242 | F-108 `/suites` route makes `project_id` optional on GET/PATCH; outside F-106 diff, behind loopback token gate | security review 06-security-review.md residual | F-108 owner to require project scope | F-108 lane |
# Verdict
Pass — bound to candidate 87a6cd62 / HEAD 4e53bf455 (code equals rework 0d3ca18b1 + 67391f2aa plus QA oracle edits in 8058dddf0). AC-20..AC-26 hold: `SCHEMA_VERSION = 10` (`migrations.py:39`), `_V10_DDL` plain `CREATE` (`:659-675`) run by `_v10_test_suites` (`:678-686`) inside `migrate()`'s `BEGIN IMMEDIATE` via `_LADDER[10]` (`:699`), no inner BEGIN, failure rolls back to `user_version=9`; suite CRUD/membership/reorder on `SingleWriterQueue`, bound parameters, in-tx project-ownership resolution; `_suite_row` raises `ValueError` on corrupt/non-object `criteria_json` (`repository.py:274-286`); `update_suite` decodes before commit (`:1715-1725`); explicit `suite_id` trimmed (`:1596-1599`); `TestSuite`/`SuiteCase` `__test__ = False` and re-exported by `app/models/sop.py:7-27`; no stale head-9 pins; F-106 frozen surfaces untouched.
# Untested edges
- QA wave-2 green receipts are at 297929bb2; HEAD 4e53bf455 adds only the `_git_blob_sha1` CRLF normalisation (8058dddf0), chore 87a6cd62 and docs — exact-file re-run on the final HEAD is a release gate item.
- Module-level `qa/acceptance-map.json` F-106 rows still pending (QA-owned).
- F-108 `/suites` optional `project_id` residual (outside F-106).
- Worktree shows EOL-only `M` state across many files (Windows `w/crlf` vs `i/lf`); `git diff --ignore-cr-at-eol` is empty on F-106 paths.
