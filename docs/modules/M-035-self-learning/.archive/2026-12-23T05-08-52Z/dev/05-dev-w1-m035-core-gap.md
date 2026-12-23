# WO-m035-core-gap — M-035 F-114 + shared learning seams
**Verdict:** Pass — F-114 product slice and shared seams implemented; frozen oracle and slice tests green on current HEAD (b8e304670).
## Work orders delivered
- WO-m035-core-gap → implemented: F-114 coverage-gap synthesis, shared Setting/Store/Guidance/Hooks seams, `POST /learning/coverage-gap` + `GET /projects/{id}/learning` routes, `learning.enabled` merged into `SHIPPED_SETTING_KEYS`.

## Files changed
- NEW `app/learning/{__init__,settings,store,guidance,coverage_gap,hooks}.py`, `app/api/learning_router.py`, `tests/test/test_learning_core_slice.py` (committed in 33d29044e).
- EDIT `app/api/server.py`: `LEARNING_SETTING_KEYS` import/merge (:73-74, :162) and router mount (:479).

## Tests owed (owner qa-engineer)
- `tests/test/test_f114_coverage_gap_synthesis.py` + `tests/test/test_learning_core_slice.py` — receipt `run_call_00_PdwX3ajMpv5vUGJJU8863830`: 15 passed / 15 total, exit 0 (cwd `services/agent-orchestrator`).
## Build, lint and typecheck
- `pytest tests/test/test_f114_coverage_gap_synthesis.py tests/test/test_learning_core_slice.py -q` (cwd `services/agent-orchestrator`): 15 passed in 3.16s, exit 0.
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): exit 0, `All checks passed!`
- `python scripts/check_layers.py` (repo root): exit 0, `check_layers: OK — 225 file(s) scanned, imports clean`. `typecheck: NONE`.

## Data and contract changes
- No persisted-shape change: 0 DDL, `SCHEMA_VERSION` unchanged. Added `learning.enabled` (bool, default false, non-secret, non-restart) + 2 routes behind `_require_settings_token`. Expand step only; migrate/contract none. Rollback: revert `app/learning/*`, `learning_router.py`, 3 `server.py` hunks.
## Method
- `NOVEL` (no benchmark): per design thresholds `MAX_ROUNDS=1`, `max_targets` default 10 (route 1..100), guidance `top_k=5` / `max_tokens=800`; masking both sides of the coverage join so a redacted case closes a secret-bearing target id.

## Open risks
1. `hooks.after_recurrent_heal` lazily imports `app.learning.recurrent.ingest_recurrent_failure`; resolves error-typed until WO-m035-recurrent lands (owner engineering-backend-developer-wave-1, sibling lane).
2. Wave-2 oracles `test_f115_*`, `test_f116_*` remain red until their work orders ship; unchanged by this WO.
