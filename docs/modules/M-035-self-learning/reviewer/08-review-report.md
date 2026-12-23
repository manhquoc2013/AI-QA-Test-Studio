---
feature-id: M-035
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`, validation rev `9ec371158`): exit 0 `All checks passed!` (run by this review).
- Revision identity: `git diff --stat 9377e2e3f..9ec371158` over M-035 paths = `app/learning/guidance.py` (+3/-1), `app/learning/hooks.py` (+21), `tests/test/test_learning_recurrent_slice.py` (+63), `app/api/server.py` (+4, M-033 exports router); `git diff 9ec371158..HEAD` on `app`/`tests` empty; working tree clean on those paths; M-035 wiring intact at `server.py:74-75,164,483` behind `_require_settings_token`.
- QA wave-2 re-run on this revision (`qa/07-qa-report-w2.md`): six-file battery 38 passed / 38 (`run_call_01_P4i0FDuvp7rMYiPYrDlh0173`), ruff exit 0, `check_layers.py` OK (235 files), 20/20 AC map coverage. Dev receipt `run_call_00_OkgU0VxVvN1rhPeVYWIm4128` 38/38; red→green for the rework `run_call_00_eWZvV4B9s7pwuctfuhag4845` -> `run_call_00_1a0ae5htfjdKLvDse8NA8356` (5/5 in slice file).
- This seat has no `test_runner` grant and did not re-run pytest; green status rests on the receipts above.
## Scope inspected
Rework diffs `app/learning/guidance.py:13,70`, `app/learning/hooks.py:77-131`, `tests/test/test_learning_recurrent_slice.py:155-214`; unchanged `app/learning/{settings,store,coverage_gap,misunderstanding,recurrent}.py`, `app/api/learning_{,recurrent_}router.py`, `app/api/server.py` learning wiring, `app/agents/{analyzer,runner_healer,recurrent_healer}.py`, `app/memory/store.py`, other slice/oracle files, design plan/feature briefs/acceptance-map/dev+QA w1+w2 reports; exhaustive, no sampling.
## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| R-1 host wiring (M-035 side fixed) | low × possible | `app/learning/hooks.py:77-121`; `app/agents/runner_healer.py:574-611` | F-119 outcome omits `case_id`/`run_id`; M-035 now accepts keyword-only `case_id`/`run_id` and merges them only when absent (prior finding resolved); entry is still not written from the real host until M-013 calls `after_recurrent_heal(..., case_id=item["case_id"], run_id=run_id)` or ingests by `patch_id` | `hooks.py:85-86,105-112`; new slice test `test_learning_recurrent_slice.py:181-214` proves insufficient_evidence without ids and one masked row with ids | wire the M-013 call site passing `case_id`/`run_id` (or `patch_id`) | orchestrator / M-013 owner |
| S-1 guidance kind filter | resolved | `app/learning/guidance.py:13,70` | previously `startswith("learning.")` admitted `learning.guidance`; now `source_kind in LEARNING_SOURCE_KINDS` (`store.py:16-23`), so only `learning.misunderstanding` / `learning.recurrent_failure` are re-injected | diff `guidance.py:70`; slice test `test_learning_recurrent_slice.py:155-178` (red before, green after) | none | — |
| S-2 guidance re-rank deviation | low × certain | `app/learning/guidance.py:47-69` | Sorting by `(confidence, updated_at, rowid)` replaces `MemoryStore.list`'s bm25 order (design-plan:22 "keep bm25 order"); AC-16 requires fresh entries inside `top_k=7` of 8 | `memory/store.py:356`; dev report `05-dev-w1-m035-core-gap.md:33`; QA w2 note | solution-designer records the deviation in the design plan (no functional failure observed) | solution-designer |
| N-1 static advisory `test-no-production-import` | none | `tests/test/learning_oracle_support.py:169-184` | advisory fires because F-11x oracles import production via `need_fn`/`importlib.import_module` at test time; new slice tests import `app.learning.guidance`/`hooks` top-level | `test_learning_recurrent_slice.py:17-25` | none (advisory false positive); no inline exception marker added | — |
| N-2 recurrent router mount / N-3 0-DDL | none | `app/api/learning_router.py:69-114`; `app/storage/migrations.py:39` | router mounted through `learning_router` at `server.py:483` (reachable, token-gated); `SCHEMA_VERSION = 10` unchanged, rework adds no DDL/deps, hook change is additive keyword-only so existing callers and frozen oracles stay compatible | diff; QA w2 20/20 AC incl. AC-20; `check_layers.py` OK | none (accepted deviations) | — |

**Verdict: Pass** — at validation rev `9ec371158` both code-owned prior findings are resolved (S-1 guidance filter; R-1 hook provenance with additive keyword-only params) and covered by red→green slice tests; all other M-035 product/oracle paths are unchanged since the previously passed candidate; ruff exit 0 here, dev and QA wave-2 re-run on this revision pass 38/38 with 20/20 AC coverage; S-2 and the M-013 host wiring remain tracked recommendations with owners; release joins this verdict with QA wave-2's Pass.
## Untested edges
- No pytest executed by this seat (`test_runner` not granted); green status rests on QA wave-2 receipt `run_call_01_P4i0FDuvp7rMYiPYrDlh0173` and dev receipt `run_call_00_OkgU0VxVvN1rhPeVYWIm4128`; whole-service regression not run (six-file scope only).
- Host call sites (`after_generation_batch`, `after_recurrent_heal`, `guided_heal_prompt`) still have no production caller (deferred wiring, owner orchestrator/M-011/M-013); R-1 runtime behaviour unverified until wired.
