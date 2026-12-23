---
feature-id: F-106
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
# Gates cited
- Scoped lint (this seat, cwd `services/agent-orchestrator`, rev 0d3ca18b1): `python -m ruff check app/repository/repository.py app/models/sop.py tests/test/test_storage_indexes.py tests/test/test_suite_storage.py tests/test/test_suite_migration_v10.py` → exit 0, `All checks passed!`.
- Rework receipts (author, cwd `services/agent-orchestrator`): `run_call_01_fOzyA1b1DJtAbgtGt3hh1077` (F-106 oracles + storage index) 17 passed; `run_call_00_JcD5vJRqNSrdIOxqdII97793` (WO-f106-v10-schema 8-file verify) 42 passed; `run_call_01_CF77a1bvePHPVcVrvAdm6315` (7 pins + f125) 69 passed; full `ruff check app tests` exit 0; `python scripts/check_layers.py` exit 0 (207 files).
- QA wave-1 pre-dev red `run_call_00_mxzog6UnR97wOTLihPwt0296` (16 failed); QA wave-2 green run on 0d3ca18b1 pending — due at release (this seat holds no test_runner grant; pytest refused by policy).
# Scope inspected
- Rework `913082837..0d3ca18b1`: `repository.py:254-271,1545-1550,1660-1671`, `models/sop.py:4`, `test_storage_indexes.py:17-28,60-66`, dev report; retained F-106 hunks `migrations.py:39,659-700`, `repository.py:111-271`, `sop_models.py:77-93`, both oracles, 14 pin diffs. Every hunk read; no sampling.
# Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| deferred (round 1, partially resolved) | low × possible (clean Windows checkout) | tests/test/test_suite_migration_v10.py:372-375 | `_git_blob_sha1` hashes raw bytes; a clean Windows checkout gives `migrations.py` `w/crlf` (as untouched `db.py`), hash ≠ LF pin `e92bc368…` → false "stale pin" | `git ls-files --eol`: db.py `i/lf w/crlf`, migrations.py `w/lf` only from manual normalisation; `.gitattributes` `* text=auto`; QA-owned file | add `.replace(b"\r\n", b"\n")` as in `test_storage_indexes._blob_sha1` | QA wave 2 |
| nit | low × rare | app/repository/repository.py:1664-1671 | on a corrupt row, `update_suite` commits the UPDATE then `_suite_row` raises → error returned but write persisted | `_suite_row(row)` called after `conn.commit()` at 1670-1671 | call `_suite_row` inside the `try` before commit | backend follow-up |
| nit | low × rare | app/models/sop.py:4 | docstring points to `dev/05-dev-w1-f-106-…`; actual file is `05-dev-w1-F-106-…` (case-only, Windows-resolvable) | `dev/` listing; `_state.md` artifact path | fix case when next touched | backend follow-up |
| closed (round 1) | — | app/repository/repository.py:254-271,1545-1550; tests/test/test_storage_indexes.py:19-28 | corrupt/non-object criteria_json now raises `ValueError`; explicit `suite_id` trimmed; blob pin `e92bc368…` = `git rev-parse HEAD:…/migrations.py`, helper normalises CRLF→LF | diff `913082837..0d3ca18b1`; `git rev-parse`; lint | none | closed |
# Verdict
Pass — rework closes the developer-scope round-1 findings; AC-20..AC-26 still hold at 0d3ca18b1 (`_LADDER[10]` plain CREATE in `BEGIN IMMEDIATE`; suite CRUD on `SingleWriterQueue`; models re-exported; no stale head-9 pins; frozen surfaces untouched). Remaining item is a one-line fix in the QA-owned oracle, deferred to QA wave 2 (running) and due at release.
Re-confirmed 2026-12-23 on HEAD de724efc3 (only `chore(P9)` lane docs/state on top of 0d3ca18b1; `git diff 0d3ca18b1..de724efc3 -- app tests` empty; F-106 paths clean in worktree); this report is re-written in the fresh attempt so the Pass is recorded against unchanged code.
# Untested edges
- QA wave-2 green run on 0d3ca18b1 (due at release).
- Corrupt-row `ValueError` in `_suite_row` and explicit `suite_id` trim have no oracle test (wave-1 oracles predate rework).
- `docs/modules/M-002-core-storage/qa/acceptance-map.json` still lacks F-106 rows (QA wave 2 owns the append).
- Fresh-checkout CRLF behaviour of the oracle blob hash (deferred finding).
