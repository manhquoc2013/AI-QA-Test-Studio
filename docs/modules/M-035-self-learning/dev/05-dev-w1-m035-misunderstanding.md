# WO-m035-misunderstanding — F-115 slice unblock (included router traversal)

**Verdict:** Pass
**Scope delivered:** `tests/test/test_learning_misunderstanding_slice.py` only — route registration assertion flattens included routers (`_IncludedRouter`) before building the path→methods map. Product code unchanged.

## Rework (QA wave-2 Changes-requested)
- QA report `qa/07-qa-report-w2.md` found no product or oracle defect; all four F-116 oracle fixes and this slice fix hold green on the validation revision. No code edit was needed for the rework.
- Re-verified on current HEAD (`8091d8e34`): slice file is committed clean (`git status --porcelain -- <file>` empty); six-file battery re-run below.

## Change
- `test_route_body_contract_and_router_registration`: walks `router.routes` with a stack; direct routes (`path` + `methods`) are recorded, wrappers exposing `.routes`/`.router.routes` are expanded. Fixes `AttributeError: '_IncludedRouter' object has no attribute 'path'` introduced when `app/api/learning_router.py` began including `learning_recurrent_router`.

## Verification (cwd `services/agent-orchestrator` unless noted)
- `pytest tests/test/test_f114_coverage_gap_synthesis.py tests/test/test_f115_misunderstanding_detector.py tests/test/test_f116_recurrent_failure_optimizer.py tests/test/test_learning_core_slice.py tests/test/test_learning_misunderstanding_slice.py tests/test/test_learning_recurrent_slice.py -q` → 36 passed / 36 total, exit 0, 6.65s (receipt `run_call_00_NWGGVDc3wdKUeLK2vSV12255`).
- `python -m ruff check app tests` → exit 0 `All checks passed!`
- `python scripts/check_layers.py` (repo root) → exit 0 `check_layers: OK — 235 file(s) scanned, imports clean`
- typecheck: NONE (Python service).

## Data and contract changes
- none.

## Open risks
- none.
