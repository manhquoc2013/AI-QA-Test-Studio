# M-023 / F-081 — reviewer & security residuals closed after release

Closure record for the non-blocking findings carried in
`reviewer/08-review-report.md` (R1–R5) and `security/06-security-review.md` (L-1).
Recorded 2026-12-21; source change under intake
`docs/intel/_intake/TRI-1797850947212-407a.json`.

| ID | Finding | Closure | Evidence |
|---|---|---|---|
| L-1 / R1 | deeply nested JSON raised uncaught `RecursionError` → 500 | `app/api/memory_router.py` `_read_json` now maps `RecursionError` to 422 `INVALID_ARGS` (0 rows changed) | `tests/test/test_memory_residuals.py` |
| R2 | `DELETE`/feedback gated on global `memory.enabled` only | router resolves the row's `project_id` via new `MemoryStore.get()` then `read_enabled(project_id)` (row absent ⇒ global), matching design line 28 | `tests/test/test_memory_residuals.py` |
| R3 | `_write` silently rolled back a caller's open transaction | `MemoryStore._write` raises `RuntimeError` on `conn.in_transaction` (idle-connection contract) | `tests/test/test_memory_residuals.py` |
| R4 | v8 migration test title said "eight" while asserting 9 | title corrected to "nine" | `tests/test/test_usage_migration_v8.py` |
| R5 | timestamp format drift vs design | design line 28 aligned to code `%Y-%m-%dT%H:%M:%SZ` | `design/00-design-plan.md` |

Not debt (accepted by design): none for M-023.
