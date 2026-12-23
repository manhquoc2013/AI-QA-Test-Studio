---
feature-id: M-035
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Changes-requested
last-updated: 2026-12-23
---

## Gates cited
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`, rev `d2e854ed`) -> exit 0, `All checks passed!` (this review).
- Dev receipt `run_call_00_WEoue8uFNLPOXWFhUBZm2465` (cwd `services/agent-orchestrator`): F-114 + F-115 oracles and both learning slices -> 26 passed; F-116 oracles were not in that command.
- Static probes (rev `d2e854ed`): `git ls-files` + glob -> `app/learning/recurrent.py`, `app/api/learning_recurrent_router.py`, `tests/test/test_learning_recurrent_slice.py` absent; grep -> `app.learning.recurrent` referenced only at `hooks.py:90` and tests.
- QA wave-2 receipt pending (due at release; no `qa/07-qa-report-w2.md` or updated acceptance map on disk); no `test_runner` grant, so no pytest run here.

## Scope inspected
Learning package (`settings.py`, `store.py`, `guidance.py`, `hooks.py`, `coverage_gap.py`, `misunderstanding.py`, `__init__.py`), `app/api/learning_router.py`, learning wiring in `app/api/server.py`, `tests/test/test_f114_*`, `test_f115_*`, `test_f116_recurrent_failure_optimizer.py`, `learning_oracle_support.py`, and the M-035 brief/design/QA/dev artifacts; exhaustive (no sampling).

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| F-116-B1 recurrent seam absent | high × certain | `services/agent-orchestrator/app/learning/recurrent.py` (absent); `app/learning/hooks.py:90` | With `learning.enabled=true`, `after_recurrent_heal` imports missing `app.learning.recurrent`, returns `learning_unavailable`; no recurrent pattern is persisted; AC-14, AC-15, AC-17, AC-18 (hook leg), AC-19 red | File absent from `git ls-files`/glob at `d2e854ed`; `test_f116_recurrent_failure_optimizer.py:74-89` calls `need_fn(RECURRENT_MODULE, ...)` -> `pytest.fail` | Implement `app/learning/recurrent.py` (`ingest_recurrent_failure`, `ingest_project_recurrent_failures`) per design-plan:25,35 | backend-developer |
| F-116-B2 recurrent route absent | high × certain | `services/agent-orchestrator/app/api/learning_router.py:69-114`; `app/api/learning_recurrent_router.py` (absent) | `POST /learning/recurrent-failures/ingest` is not mounted -> 404; AC-20 red | Router declares only coverage-gap, misunderstanding-scan and `GET /projects/{id}/learning`; recurrent router file absent | Add `app/api/learning_recurrent_router.py` and include it from `learning_router.py` per design-plan:25,35 | backend-developer |
| S-1 guidance kind filter | low × possible | `services/agent-orchestrator/app/learning/guidance.py:49` | `source_kind.startswith("learning.")` admits `learning.guidance` instead of only the two real learning kinds; no observable failure today | `store.py:16-23` defines `LEARNING_SOURCE_KINDS` (2 kinds); guidance checks only the prefix | Use `source_kind in LEARNING_SOURCE_KINDS` | backend-developer |

**Verdict: Changes-requested** — F-116 (WO-m035-recurrent) is unimplemented at `d2e854ed`; F-114/F-115 code (`coverage_gap.py`, `misunderstanding.py`, `settings.py`, `store.py`, `learning_router.py`) shows no blocking defect and matches its oracle receipt, pending QA wave-2.

## Untested edges
- No pytest run by this seat (`test_runner` not granted); F-116 red is proven statically plus QA wave-1 baseline, not re-executed here.
- QA wave-2 acceptance (F-114/F-115, fixed AC-11/AC-13 oracles), cross-module regression suite and any live browser/UI check not run; release joins QA's verdict.
