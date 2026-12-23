---
feature-id: F-117
module-id: M-004
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
verdict: Pass
wave: 1
last-updated: 2026-12-22
depends-on: feature-brief.md; ba/00-lean-spec.md; design/00-design-plan.md; docs/intel/_intake/TRI-1797929801218-4563.json
---
# QA Wave 1 — F-117 Dynamic Agent Planning

## Scope and status
- Mapped AC-25..AC-31 in `qa/acceptance-map.json` to 7 named oracle tests in `services/agent-orchestrator/tests/test/test_orchestrator_planning.py` (one test per AC, exact design-plan names).
- Oracles exercise the public contract of `design/00-design-plan.md` D-1..D-3 only: `Orchestrator.__init__(..., planner=None, step_action=None)`, `run_dynamic(run_id, *, project_id, intent, planner=None, step_action=None, case_id=None)`, `resume(run_id, plan=None, *, step_action=None)`, `PlanRequest`, `Planner`, `StepAction`, `runtime_planner`, `Orchestrator.plan_step_key`, using fakes plus real SQLite schema v9 through `Repository` (no network, no new dependency, no langgraph/metagpt/autogen).
- Write scope respected: only the test file, `qa/acceptance-map.json` and this report. No file under `services/agent-orchestrator/app/`, no feature brief, no `_state.md` edited; nothing committed.

## Coverage
| AC | Oracle test | What it checks |
|---|---|---|
| AC-25 | `test_ac25_dynamic_plan_seeds_trimmed_steps_in_order_then_executes` | New `Orchestrator(repo, events=..., step_action=...)`; planner called once with `PlanRequest(run_id, project_id, intent, step_key="<run>:plan")` while 0 `task_steps` rows exist; at `session.started` the k rows are seeded PENDING at 0..k-1 with trimmed names in plan order; payload `steps=k`; then actions run in index order with F-028 keys (`<run>:00`...); RunReport DONE, executed (0..k-1), `session.completed` steps=k |
| AC-26 | `test_ac26_invalid_plan_and_planner_crash_write_nothing` | Empty list, blank name, str/bytes container, non-string item -> ValueError; planner RuntimeError and `StepFailed` propagate unchanged (identity); missing planner and empty project_id -> ValueError (planner not invoked); every case leaves 0 task_steps, 0 execution_runs, 0 memory rows, 0 events, step_action never built, no action run |
| AC-27 | `test_ac27_memory_row_scope_mask_dedupe_and_disabled` | memory.enabled=true -> one `project_memories` row under the run's `project_id` (planner text naming another project never moves it), `kind="decision"` in KINDS, `source_kind="orchestrator_plan"`, `source_id=run_id`, `status="active"`, content = canonical JSON `{"run_id","sub_goals":[{index,name}]}` with secret masked (`[REDACTED_*]`) before persistence; re-running the same plan dedupes to the same single active row; memory disabled (settings None default and explicit false) still plans/executes with 0 memory rows |
| AC-28 | `test_ac28_resume_without_plan_rebuilds_from_memory` | Run fails at step 1 (states DONE/FAILED/PENDING); `recall(conn, project_id, "<sub-goal text>", settings)` returns the stored plan row; a fresh Orchestrator (empty in-memory plan cache) `resume(run_id, step_action=...)` rebuilds from memory, skips DONE step 0, runs 1..k-1 with the original names/indices, all DONE, no duplicate `(run_id, step_index)` row, still one memory row; memory disabled / unknown run / existing run with no plan row -> KeyError; missing step_action on the rebuilt branch -> ValueError with rows untouched |
| AC-29 | `test_ac29_explicit_plan_path_unchanged` | `run(run_id, plan, project_id=...)`, `resume(run_id, plan)` and `cancel(run_id)` behave as F-028 (crash/resume/cancel states, events, no duplicate rows) even with planner configured and memory enabled: planner is never called and no plan memory row is written |
| AC-30 | `test_ac30_runtime_planner_stable_key_and_replay` | `Orchestrator.plan_step_key(run_id) == "<run>:plan"` and differs from `Orchestrator.step_key`; `runtime_planner(runtime, system=, schema=, max_tokens=)` calls `runtime.run_step(step_key="<run>:plan", system=, user=intent, schema=, max_tokens=)`; plan shapes `steps` dict-key + `name` dict item / str and `sub_goals` attribute + `name` attribute item / str both extract trimmed names; redelivering the plan for the same run_id reuses the stable key and replays without a second model call; scan `app/agents/**/*.py` imports and service manifests for langgraph/metagpt/autogen finds none |
| AC-31 | `test_ac31_memory_write_failure_is_best_effort` | memory.enabled=true with plan content over `MAX_CONTENT_CHARS` (rejected by M-023) and with `MemoryStore.create` raising (monkeypatched fault at the M-023 seam): run still seeds/executes all k steps in order, execution_runs DONE, step_action ran for all steps, and 0 project_memories rows are left behind |

## Executed evidence (cwd `services/agent-orchestrator`)
- `python -m ruff check app tests` -> exit 0, `All checks passed!` (declared verify command; includes the new test file).
- `python -m pytest tests/test/test_orchestrator_planning.py -q` -> exit 2, `1 error in 0.44s`: collection `ImportError: cannot import name 'PlanRequest' from 'app.agents.orchestrator'`. Expected pre-dev red: the F-117 contract (`PlanRequest`, `Planner`, `StepAction`, `runtime_planner`, `Orchestrator.run_dynamic`, `planner=`/`step_action=` ctor params, `resume(..., step_action=)`) does not exist in `app/agents/orchestrator.py` yet. No syntax or fixture error in the oracle file.
- Static check: 7 `def test_ac2[5-9]_...` / `test_ac3[0-1]_...` functions present, one per AC, names match `qa/acceptance-map.json`.

## Handoff
- Backend developer wave owns `services/agent-orchestrator/app/agents/orchestrator.py`: implement design-plan D-1..D-3 verbatim (new exports `PlanRequest`, `Planner`, `StepAction`, `runtime_planner`; `Orchestrator.plan_step_key`; ctor keyword-only `planner`/`step_action`; `run_dynamic`; `resume(run_id, plan=None, *, step_action=None)` memory-rebuild branch). Then the test seat re-runs the exact file above; wave 2 expects `7 passed`.
- `qa/acceptance-map.json` in this feature folder maps AC-25..AC-31 -> the 7 test ids above. No module-level map touched (feature-scoped write boundary); wave 2 can append if the module map requires it.
- assumption: none beyond the BA adopted defaults (plan memory row uses `kind="decision"`, `source_kind="orchestrator_plan"`, `source_id=run_id`; memory opt-in via `memory.enabled`, default false); overturnable by the solution designer.
- Gaps: none. Full green execution is deferred to the backend wave by design.
