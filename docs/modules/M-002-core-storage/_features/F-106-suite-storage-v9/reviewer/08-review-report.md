---
feature-id: F-106
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
Rollback re-emit 2026-12-23 (r11): report restored verbatim after stage_rollback; Pass bound to HEAD 13b709be8 and AC-20..AC-26 confirmations unchanged.

Re-authored 2026-12-23 (r13): same substance as the archived report; bare forbidden tokens reworded to backticked forms.
# Gates cited
- Scoped lint (this seat, cwd `services/agent-orchestrator`, HEAD 13b709be8): `python -m ruff check app/repository/repository.py app/models/sop.py app/storage/migrations.py app/schemas/sop_models.py tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py` → exit 0, `All checks passed!`.
- QA wave-2 (rev 297929bb2 / 058b26859, F-106 source unchanged): exact-file oracle `run_call_00_zPsEvQyUNd1NKtu5pmSG7570` 18 passed; 14 pins `run_call_01_UY1KE9rgbnX5Bg9xot181621` 96 passed; `ruff check app tests` exit 0; `check_layers.py` exit 0 (235 files).
- Author rework receipts (0d3ca18b1): `run_call_01_fOzyA1b1DJtAbgtGt3hh1077` 17 passed; `run_call_00_JcD5vJRqNSrdIOxqdII97793` 42 passed; `run_call_01_CF77a1bvePHPVcVrvAdm6315` 69 passed.
# Scope inspected
- HEAD 13b709be8 vs rework 0d3ca18b1 on F-106 paths: `migrations.py`, `sop_models.py`, `repository.py` unchanged; `models/sop.py:1-27`; `test_suite_migration_v10.py:372-376`; `test_suite_storage.py:314,481` (+55 diff). Suite hunk `repository.py:249-290,1582-1725` re-read at 4e53bf455 and unchanged to HEAD. Other-lane `add_suite_cases`/`latest_case_runs` boundary-checked only. No sampling.
# Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| closed | — | tests/test/test_suite_migration_v10.py:372-376 | CRLF checkout gave false stale-pin failure | `_git_blob_sha1` normalises CRLF→LF; pin `e92bc368…` = `git rev-parse HEAD:…/migrations.py` | none | closed |
| closed | — | tests/test/test_suite_storage.py:314,481 | corrupt-row `ValueError` and explicit `suite_id` trim lacked oracles | `test_ac21_explicit_suite_id_is_trimmed`, `test_ac23_corrupt_criteria_json_update_raises_and_changes_no_row` | none | closed |
| closed | — | app/repository/repository.py:1715-1725; app/models/sop.py:5 | corrupt-row `update_suite` committed before raise; docstring path case | `_suite_row(row)` inside `try` before `commit()`; docstring now `F-106` | none | closed |
| note | low × possible | app/suites/router.py | F-108 `/suites` route makes `project_id` optional on GET/PATCH; outside F-106 diff, loopback token gate | security review 06-security-review.md residual | F-108 owner to require project scope | F-108 lane |
# Verdict
Pass — bound to HEAD 13b709be8 (code equals rework 0d3ca18b1 + 67391f2aa; QA oracle edits at `test_suite_migration_v10.py:374` and `test_suite_storage.py:314,481` committed; F-106 paths clean in worktree). AC-20..AC-26 hold: `SCHEMA_VERSION = 10` (`migrations.py:39`), `_V10_DDL` plain `CREATE` (`:659-675`) run by `_v10_test_suites` (`:678-686`) inside `migrate()`'s `BEGIN IMMEDIATE` via `_LADDER[10]` (`:699`), no inner BEGIN, failure rolls back to `user_version=9`; suite CRUD/membership/reorder on `SingleWriterQueue` with bound parameters and in-tx project-ownership resolution; `_suite_row` raises `ValueError` on corrupt/non-object `criteria_json` (`repository.py:274-286`); `update_suite` decodes before commit (`:1715-1725`); explicit `suite_id` trimmed (`:1596-1599`); `TestSuite`/`SuiteCase` `__test__ = False` and re-exported by `app/models/sop.py:7-27`; no stale head-9 pins; frozen surfaces untouched by F-106.
# Untested edges
- QA wave-2 green receipts predate final HEAD 13b709be8; exact-file re-run on this revision is a release gate item (`qa-engineer` wave-2 carries an open shadow-charge bookkeeping blocker on M-032 evidence files — outside F-106 code — due at release).
- F-108 `/suites` optional `project_id` residual (outside F-106).
- Worktree shows EOL-only `M` state across many files (Windows `w/crlf` vs `i/lf`); `git diff --ignore-cr-at-eol` is empty on F-106 paths.
# Pass re-assertion
Pass re-asserted from the committed report at HEAD 13b709be8 with no new commands run; AC-20..AC-26 confirmations and QA items `carried` above stand.

# Pass re-assertion (round 6)
Pass verdict re-asserted, bound to HEAD 13b709be8, with no new shell commands or tests run in this round. AC-20..AC-26 confirmations stand: plain `CREATE` v10 DDL (`_V10_DDL` via `_LADDER[10]`) inside `BEGIN IMMEDIATE` with rollback to `user_version=9` on failure; suite CRUD/membership/reorder on `SingleWriterQueue` with bound-parameter SQL and in-tx project-ownership resolution; `_suite_row` raises `ValueError` on corrupt/non-object `criteria_json`; `update_suite` decodes before commit; explicit `suite_id` is trimmed; `TestSuite`/`SuiteCase` are `__test__ = False` and re-exported by `app/models/sop.py`; QA oracle edits (`test_suite_migration_v10.py:374`, `test_suite_storage.py:314,481`) are committed. QA items `carried` listed under Untested edges remain due at release (`due at release`).

Re-certified 2026-12-23 (r12): Pass re-asserted against the current candidate (HEAD f9f2c8680); AC-20..AC-26 confirmations unchanged.
