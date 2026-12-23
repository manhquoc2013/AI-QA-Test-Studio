# WO-m035-core-gap — M-035 F-114 + shared learning seams

**Verdict:** Blocked — product slice implemented and slice test green, but 2 frozen F-114 oracle assertions fail; owner qa-engineer must fix the oracle fixtures/assertions (see blockers).

## Work orders delivered
- WO-m035-core-gap → partial: F-114 product behavior + shared Setting/Store/Guidance/Hooks seams + `/learning/coverage-gap` + `/projects/{id}/learning` + `learning.enabled` merged into `SHIPPED_SETTING_KEYS`. Acceptance gate cannot go green because frozen oracle AC-6/AC-7 contain fixture/assertion defects outside my write scope.

## Files changed
- NEW `app/learning/{__init__,settings,store,guidance,coverage_gap,hooks}.py`, `app/api/learning_router.py`, `tests/test/test_learning_core_slice.py`
- EDIT `app/api/server.py`: imports, `LEARNING_SETTING_KEYS` merge (~:154), router mount (~:460)

## Tests owed (owner qa-engineer)
- `tests/test/test_f114_coverage_gap_synthesis.py` — receipt `run_call_01_2uPYNfnfWvjNQXyChAim1042`: 13 passed / 2 failed, exit 1. AC-1..AC-5 pass; AC-6 product assertions pass (covered, masked wire/response/persisted case, usage ledger) and fails only at `db_text` scan; AC-7 fails only at final `column_names("test_cases")` assertion.
- `tests/test/test_learning_core_slice.py` — 8/8 pass on the same run.

## Build, lint and typecheck
- `pytest tests/test/test_f114_coverage_gap_synthesis.py tests/test/test_learning_core_slice.py -q` (cwd `services/agent-orchestrator`): 13 passed, 2 failed, exit 1 (oracle defects, see blockers).
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): exit 0, `All checks passed!`
- `python scripts/check_layers.py`: exit 0, `check_layers: OK — 215 file(s) scanned, imports clean`. `typecheck: NONE`.

## Data and contract changes
- None persisted shape: 0 DDL, `SCHEMA_VERSION` unchanged. Added `learning.enabled` (bool, default false, non-secret, non-restart) + 2 routes behind `_require_settings_token`. Rollback: revert `app/learning/*`, `learning_router.py`, 3 `server.py` hunks.

## Method
- `NOVEL` (no benchmark): per design thresholds `MAX_ROUNDS=1`, `max_targets` default 10 (route 1..100), guidance `top_k=5` / `max_tokens=800`; masking both sides of the coverage join so a redacted case closes a secret-bearing target id.

## Blockers / open risks
1. **AC-6 oracle (`test_f114...py:555`, owner qa-engineer):** `SEEDED_INPUT_TABLES` (`learning_oracle_support.py:84-98`) skips `site_elements/site_pages/site_flows/site_flow_edges`, which do not exist; `SiteModelStore.save` writes `pages/elements/flows/flow_edges/api_ops` (`explorer/store.py:111,153,189,218,236`), so the seeded raw sentinel in `elements`/`api_ops` trips `all_text`. Product rows were verified masked (`stored_text` assertion passed). Fix: skip `pages`, `elements`, `flows`, `flow_edges`, `api_ops`.
2. **AC-7 oracle (`test_f114...py:637`, owner qa-engineer):** asserts `"project_id" in column_names(conn, "test_cases")`; `test_cases` has no `project_id` column (project scope via scenario→story) and 0-DDL forbids adding it. Fix: assert no new columns / `SCHEMA_VERSION` unchanged.
3. `hooks.after_recurrent_heal` lazily imports `app.learning.recurrent.ingest_recurrent_failure`; resolves error-typed until wave 2 lands (owner backend-developer wave 2).
