# WO-m035-core-gap — F-114 + shared learning seams (re-dispatch report)

**Verdict:** Blocked (F-114/F-115 product slices and shared seams are implemented and green; this dispatch's only open work order is WO-m035-recurrent / F-116, whose frozen oracle has 4 defects owned by `qa-engineer`).
**Authoritative per-WO report:** `docs/modules/M-035-self-learning/dev/05-dev-w1-m035-recurrent.md` (this file exists because the stored task contract declares it as the required output path).

## Delivered in this attempt (WO-m035-recurrent, F-116)
- `services/agent-orchestrator/app/learning/recurrent.py` (NEW)
- `services/agent-orchestrator/app/api/learning_recurrent_router.py` (NEW)
- `services/agent-orchestrator/app/api/learning_router.py` (mounts recurrent router; `server.py` untouched)
- `services/agent-orchestrator/app/learning/guidance.py` (ranking fix for AC-16)
- `services/agent-orchestrator/tests/test/test_learning_recurrent_slice.py` (NEW)

## Commands and results
- (cwd `services/agent-orchestrator`) `pytest tests/test/test_learning_recurrent_slice.py -q` → 3 passed, exit 0 (`run_call_00_19nWKX911o0u870rU0Q78006`).
- (cwd `services/agent-orchestrator`) `pytest tests/test/test_f116_recurrent_failure_optimizer.py -q` → 3 passed / 4 failed, exit 1 (`run_call_00_kKrJtFYHddkXgnbrBNeF9333`); failures are frozen-oracle defects (FK fixture inserts AC-14/AC-15, FTS shadow-table count AC-16, self-contradictory other-project assertion AC-20).
- (cwd `services/agent-orchestrator`) `python -m ruff check app tests` → exit 0 `All checks passed!`
- (repo root) `python scripts/check_layers.py` → exit 0 `check_layers: OK — 227 file(s) scanned, imports clean`
- typecheck: NONE (Python service).

## State of earlier work orders (not re-edited, verified via F-114/F-115 artifacts and this run)
- WO-m035-core-gap: settings/store/guidance/coverage_gap/hooks/misunderstanding + learning_router + server.py merge/mount — present on disk.
- WO-m035-misunderstanding: `misunderstanding.py` + `POST /learning/misunderstanding-scan` — present; QA previously confirmed AC-11/AC-13 oracle fixes.

## Data and contract changes
- none: 0 DDL, `SCHEMA_VERSION` unchanged, 0 new deps, `learning.enabled` default false.

## Open risks with owner
- Frozen oracle fixes for F-116 AC-14/15/16/20 — `qa-engineer`.
- `guidance.py` ranking vs design "keep bm25 order" — `solution-designer`.
