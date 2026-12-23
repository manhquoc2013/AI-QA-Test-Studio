# WO-m035-core-gap — F-114 + shared learning seams

**Verdict:** Pass (re-verified against revised design plan: S-2 guidance ordering and R-1 `after_recurrent_heal` optional `case_id`/`run_id` now recorded at `design/00-design-plan.md:22,26`)
**Scope delivered:** F-114 coverage-gap synthesis + shared settings/store/guidance/hooks seams across WO-m035-core-gap, WO-m035-misunderstanding, WO-m035-recurrent.

## Work orders delivered
- WO-m035-core-gap → `implemented`; WO-m035-misunderstanding → `implemented`; WO-m035-recurrent → `implemented`.
- Re-verification: `app/learning/guidance.py:44-63` re-ranks FTS candidates by `(confidence, updated_at, rowid)` and filters `source_kind in LEARNING_SOURCE_KINDS` (`:70`) — matches plan line 22 (S-2 accepted deviation). `app/learning/hooks.py:77-112` accepts optional keyword-only `case_id`/`run_id` and merges them into a Mapping `outcome` only when absent; `ingest_recurrent_failure` signature unchanged — matches plan line 26 (R-1 accepted deviation).

## Files changed
- Earlier delivery unchanged: `app/learning/{__init__,settings,store,guidance,coverage_gap,hooks,misunderstanding,recurrent}.py`, `app/api/learning_router.py`, `app/api/learning_recurrent_router.py`, `app/api/server.py`, three `tests/test/test_learning_*_slice.py`.
- No product, oracle or other file edited in this re-verification pass; only this report.

## Tests owed (cwd `services/agent-orchestrator`)
- Six-file battery (`test_f114_coverage_gap_synthesis.py`, `test_f115_misunderstanding_detector.py`, `test_f116_recurrent_failure_optimizer.py`, `test_learning_core_slice.py`, `test_learning_misunderstanding_slice.py`, `test_learning_recurrent_slice.py`): test_runner `run_call_00_xB2hTabPcEXIImMJXAVo0510` → **38 passed / 38 total**, exit 0, 4.60s. Frozen oracles untouched.
- Slice tests guard S-1 (`guidance` admits only `LEARNING_SOURCE_KINDS`), S-2 (deterministic confidence/recency/rowid re-rank), R-1 (hook merges `case_id`/`run_id` into outcome; no ids ⇒ `insufficient_evidence`, 0 writes).

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 `All checks passed!`
- `python scripts/check_layers.py` (repo root) → exit 0 `check_layers: OK — 235 file(s) scanned, imports clean`
- typecheck: NONE (Python service).

## Data and contract changes
- none persisted: 0 DDL (`SCHEMA_VERSION=10` unchanged), 0 deps; hook signature additive-optional, rollback = revert filter + drop the two kwargs.

## Method
- Design plan `#seams-and-contracts` Setting/Store/Guidance/F-114/Hooks (OD-1/OD-2/OD-4/OD-7), lines 22 and 26 for S-2/R-1; `MemoryStore` reuse, no LLM when disabled.

## Open risks with owner
- R-1 host wiring: `runner_healer.py` should call `after_recurrent_heal(..., case_id=item["case_id"], run_id=run_id)`; M-035 side is ready — `orchestrator` / M-013 owner.
- `qa/acceptance-map.json` still carries wave-1 baseline `status: "fail"` text — `qa-engineer`.
- `design/00-design-plan.md` carries an uncommitted working-tree change from `solution-designer` (S-2/R-1 wording) — `orchestrator`.
