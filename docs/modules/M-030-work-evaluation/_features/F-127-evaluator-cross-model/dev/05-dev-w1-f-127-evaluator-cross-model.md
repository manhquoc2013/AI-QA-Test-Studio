# Dev wave 1 — F-127 evaluator cross-model (rework F127-R1)
## Work orders delivered
- WO-f127-cross-model: implemented; rework F127-R1 fixed — evaluator selection now inspects the resolved binding's primary model AND its paired `fallback` chain (loop-safe), rejecting explicit roles with `same_model` 409 and skipping clashing roles on auto-pick (AC-14/BR-11: no fallback self-judging as generator).
- R2/R3 (QA-owned oracle defects AC-15 `:508`, AC-20 `:1157`) and suggestions R4/R5/R6 were not carried per defect-check; outcome unchanged.
## Files changed
- `services/agent-orchestrator/app/evaluation/cross_model.py`: `_binding_models(factory, role)` returns `(primary_model, every_model_the_runtime_may_call)` following `binding.fallback` (visited-guard); `_select_generator` reads primary; `_select_evaluator` rejects `same_model` when `generator_model in models` (explicit) and skips such roles on auto-pick; docstring gate 2 updated. Only this file changed in the rework.
- Earlier delivery unchanged: NEW `app/evaluation/settings.py`, `app/settings/registry.py:501+`, `app/api/server.py`, `app/api/eval_router.py`, `app/repository/repository.py` `flag_cases_for_review`.
## Tests owed
- QA-owned `services/agent-orchestrator/tests/test/test_cross_model_evaluator.py`: `pytest tests/test/test_cross_model_evaluator.py -q` (workdir `services/agent-orchestrator`) → receipt `run_call_02_z508rxtByZSHU7IIRDud4992`: 5 passed, 2 failed (AC-15 `:508`, AC-20 `:1157` — oracle defects R2/R3, not reached by this fix).
- Scratch F127-R1 proof (`test_verify_f127.py`, session scratch) → `run_call_00_ET_ECYL0DMG7uTbE8066E806518`: 3 passed — explicit role with fallback model == generator → 409 `same_model`, auto-pick → 409 `cross_model_unavailable`, 0 net calls, DB unchanged; fallback differing → 200 `evaluator_model=gpt-4o`.
## Build, lint and typecheck you ran
- `python -m ruff check app tests` (workdir `services/agent-orchestrator`) → All checks passed (exit 0). `python -m ruff check services/agent-orchestrator/app` (workspace root) → All checks passed (exit 0). No separate Python typecheck declared.
## Data and contract changes
- None new in rework. Additive only overall (one non-secret bool setting, one route, one repository method; 0 DDL/no migration). Rollback: revert edits and delete the 2 new modules.
## Method
- Design-plan entry; F127-R1 fix inside `_select_evaluator`/`_binding_models` only — no change to the judge prompt, ledger, flag write, or response contract.
## Open risks with an owner
- `qa-engineer` (wave-2): add the real-binding fallback oracle to `tests/test/test_cross_model_evaluator.py` (explicit fallback clash → 409 `same_model`; auto-pick skips fallback-clashing roles); also fix R2/R3 oracle assertions (`:508`, `:1157`, `:1234`).
- `solution-designer`: R4/R5 remain open (ok-row `review_flag=None` vs design line 32; `_ground_case` per-field fallback vs design line 30). `qa-engineer`: R6 settings resolve-error fall-through is a suggestion, untouched.
