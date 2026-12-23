# WO-m035-core-gap — F-114 + shared learning seams

**Verdict:** Pass (rework: code-reviewer + QA wave-2 findings addressed)
**Scope delivered:** F-114 coverage-gap synthesis + shared settings/store/guidance/hooks seams; rework fixed S-1 and R-1 inside the three work orders.

## Work orders delivered
- WO-m035-core-gap → `implemented`; WO-m035-misunderstanding → `implemented`; WO-m035-recurrent → `implemented`.
- Rework: S-1 (guidance kind filter) and R-1 (recurrent-heal hook provenance gap) fixed; S-2 is design intent for `solution-designer` (design plan, not this seat's write scope). QA wave-2 reported no product/oracle defect.

## Files changed (rework)
- `services/agent-orchestrator/app/learning/guidance.py:13,70` — filter `source_kind in LEARNING_SOURCE_KINDS` (was `startswith("learning.")`), so a `learning.guidance` row can never be re-injected as learned guidance (S-1).
- `services/agent-orchestrator/app/learning/hooks.py:82-121` — `after_recurrent_heal(..., case_id=None, run_id=None)` merges supplied ids into a Mapping `outcome` only when absent; the real F-119 `recurrent_healing` outcome omits both (R-1). Additive keyword-only, existing callers unchanged.
- `services/agent-orchestrator/tests/test/test_learning_recurrent_slice.py` — 2 new slice tests (red then green) proving S-1 and R-1.
- Earlier delivery unchanged: `app/learning/*`, `app/api/learning_router.py`, `app/api/learning_recurrent_router.py`, `server.py:164,483`, three slice tests.

## Tests owed (cwd `services/agent-orchestrator`)
- `pytest tests/test/test_learning_recurrent_slice.py -q`: red `run_call_00_eWZvV4B9s7pwuctfuhag4845` — 2 failed / 5, exit 1 (prefix filter admitted `learning.guidance`; hook rejected `case_id` kwarg) → green `run_call_00_1a0ae5htfjdKLvDse8NA8356` — 5 passed / 5, exit 0.
- Six-file battery (`test_f114_coverage_gap_synthesis.py`, `test_f115_misunderstanding_detector.py`, `test_f116_recurrent_failure_optimizer.py`, 3 `test_learning_*_slice.py`): `run_call_00_OkgU0VxVvN1rhPeVYWIm4128` → **38 passed / 38 total**, exit 0, 5.04s. Frozen oracles untouched.
- New tests guard: guidance admits only `LEARNING_SOURCE_KINDS`; hook turns a producer outcome without ids into `insufficient_evidence` (0 writes) and ingests with merged `case_id`/`run_id`.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`, post-fix) → exit 0 `All checks passed!`
- `python scripts/check_layers.py` (repo root, post-fix) → exit 0 `check_layers: OK — 235 file(s) scanned, imports clean`
- typecheck: NONE (Python service).

## Data and contract changes
- none persisted: 0 DDL (`SCHEMA_VERSION=10` unchanged), 0 deps; hook signature additive-optional, rollback = revert filter + drop the two kwargs.

## Method
- Design plan `#seams-and-contracts` Setting/Store/Guidance/F-114/Hooks (OD-1/OD-2/OD-4/OD-7); `MemoryStore` reuse, no LLM when disabled.

## Open risks with owner
- S-2: `guidance.py` re-ranks FTS candidates (confidence/updated_at/rowid) vs design "keep bm25 order"; AC-16 passes as written — `solution-designer`.
- R-1 host wiring: `runner_healer.py` should call `after_recurrent_heal(..., case_id=item["case_id"], run_id=run_id)`; M-035 side is ready — `orchestrator` / M-013 owner.
- `qa/acceptance-map.json` still carries wave-1 baseline `status: "fail"` text — `qa-engineer`.
