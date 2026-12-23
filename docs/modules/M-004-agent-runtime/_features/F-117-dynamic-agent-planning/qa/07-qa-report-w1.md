---
module: M-004
feature: F-117
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-22
source: feature-brief.md (AC-25..AC-31); ba/00-lean-spec.md; design/00-design-plan.md (D-1..D-3); TRI-1797929801218-4563
---

# QA Wave-1 Report — F-117 Dynamic Agent Planning (Orchestrator)

## Summary
- Acceptance map `qa/acceptance-map.json` kept intact (7 rows, AC-25..AC-31); oracle `services/agent-orchestrator/tests/test/test_orchestrator_planning.py` holds one named oracle test per AC against the design-plan public contract (`run_dynamic`, `PlanRequest`, `Planner`, `StepAction`, `runtime_planner`, `Orchestrator.plan_step_key`, `resume(run_id)` rebuild, F-028 explicit path).
- Rework (attempt 2): fixed the final assertion of `test_ac28_resume_without_plan_rebuilds_from_memory` (lines 533-537). `noact_run` is planned with 2 names `["first task", "second task"]` (line 526), so the table holds exactly 2 rows; expected states changed from `[DONE, FAILED, PENDING]` to `[DONE, FAILED]`. The `ValueError` on `resume(noact_run)` (no `step_action` supplied) leaves those rows unchanged. No other test, assertion or app file touched; `qa/acceptance-map.json` unchanged.
- On the delivered `app/agents/orchestrator.py`: **15 passed / 0 failed** across the 7 F-117 planning oracles + the existing F-028 `test_orchestrator_resume.py` suite (receipt `run_call_00_PIcyAMEb19CjFKrVpkn78415`, exit 0). `python -m ruff check app tests`: exit 0 `All checks passed!`. `python scripts/check_layers.py`: exit 0, `OK — 207 file(s) scanned, imports clean`.
- Every AC-25..AC-31 line is machine-checkable; gap: none. Write scope respected: only `tests/test/test_orchestrator_planning.py` (one assertion block) and this report; no `app/**`, feature brief, `_state.md` or commit made by this seat.

## Criterion → oracle map
| AC | Named oracle test (`tests/test/test_orchestrator_planning.py`) | What it exercises |
|---|---|---|
| AC-25 | `test_ac25_dynamic_plan_seeds_trimmed_steps_in_order_then_executes` | Planner runs before any `task_steps` row; `PlanRequest` frozen contract; trimmed k=3 `PENDING` rows at 0..2 in order; `session.started {steps:3}`; `RunReport` DONE, executed (0,1,2); rows DONE; `test.progress`×3 + `session.completed`. |
| AC-26 | `test_ac26_invalid_plan_and_planner_crash_write_nothing` | Empty list / blank name / `str` / `bytes` / non-str item → `ValueError`; planner crash and `StepFailed` propagate unchanged; missing planner / empty `project_id` refused before planner; 0 rows, 0 events, 0 memory, 0 action calls in every branch. |
| AC-27 | `test_ac27_memory_row_scope_mask_dedupe_and_disabled` | Kind `decision` ∈ `KINDS`, `source_kind="orchestrator_plan"`, `source_id=run_id`, canonical JSON, raw secret masked, row scoped to run's `project_id` only; identical re-write dedupes to 1 active row; disabled (default/`False`) writes 0 rows and still runs. |
| AC-28 | `test_ac28_resume_without_plan_rebuilds_from_memory` | Fresh-process `resume(run_id)` rebuilds steps from memory, skips DONE step 0, executes 1..2, no duplicate `(run_id, step_index)`; `recall(project_id, sub-goal text)` hits the plan row; disabled/unknown/no-plan → `KeyError`; resume without `step_action` → `ValueError` with rows intact `[DONE, FAILED]`. |
| AC-29 | `test_ac29_explicit_plan_path_unchanged` | F-028 `run(run_id, plan)` / `resume(run_id, plan)` / `cancel(run_id)` never invoke the configured planner, keep seed/skip/event/state contracts, and write no plan memory row. |
| AC-30 | `test_ac30_runtime_planner_stable_key_and_replay` | `plan_step_key(run_id) == f"{run_id}:plan"` disjoint from step keys; `runtime_planner` passes system/user/schema/max_tokens to `run_step`; redelivery replays with 1 model call; `app/agents` + service manifests scan for `langgraph`/`metagpt`/`autogen` is clean. |
| AC-31 | `test_ac31_memory_write_failure_is_best_effort` | Content over `MAX_CONTENT_CHARS` and a raising `MemoryStore.create` both leave the run DONE with k ordered steps, 0 dangling active memory rows. |

## Executed checks (receipts)
| Check | Command (cwd) | Outcome | Receipt |
|---|---|---|---|
| F-117 oracles + F-028 regression | `pytest tests/test/test_orchestrator_planning.py tests/test/test_orchestrator_resume.py -q` (services/agent-orchestrator, test_runner) | exit 0: **15 passed in 1.55s** (7 planning + 8 resume) | `run_call_00_PIcyAMEb19CjFKrVpkn78415` |
| Lint | `python -m ruff check app tests` (services/agent-orchestrator) | exit 0: `No violations found. / All checks passed!` | lint tool, 2026-12-22 (attempt 2) |
| Layer invariants | `python scripts/check_layers.py` (root) | exit 0: `check_layers: OK — 207 file(s) scanned, imports clean` | inline shell, 2026-12-22 (attempt 2) |

## Assumptions / risks / handoff
- **Gap: none.** AC-25..AC-31 each map to a named green oracle; the F-028 explicit-plan regression suite is green unchanged.
- **assumption:** `noact_run` in the AC-28 oracle stays a 2-step plan; the expected post-resume state `[DONE, FAILED]` follows from the 2-name plan + crashing index 1, owned by this seat; developer/QA wave 2 may overturn if the fixture plan changes.
- **note:** AC-30 scans `app/agents/**/*.py` imports plus `pyproject.toml`/`requirements.txt` for `langgraph`/`metagpt`/`autogen`; uncommitted edits (this assertion fix, this report) were not committed by this seat, and sibling-seat edits to `_state.md`/feature brief are not mine. **Journal line (`docs/JOURNAL.md` outside grant):** "F-117 wave-1 QA rework: fixed `test_ac28_resume_without_plan_rebuilds_from_memory` expected states to `[DONE, FAILED]` (2-step plan); F-117 oracles + F-028 regression 15 passed; ruff and check_layers clean."
