---
module: M-035
module-name: "Self-Learning Harness"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-114, F-115, F-116]
ac-covered: [AC-1..AC-20]
validation-revision: 9ec3711586f27e9357ec686778e4f5ce3a370540
revision-tested: 9ec371158 (HEAD observed 722fbdc87; diff 9ec371158..HEAD and working tree are empty on all M-035 app/learning, api routers and oracle/slice test paths; later commits touch only docs)
last-updated: 2026-12-23
---
# M-035 — QA wave-2 verification (rework candidate: F-114, F-115, F-116)

## Summary — Pass (high)
All 20 acceptance oracles (AC-1..AC-20) plus the 3 developer slice files execute green on the reworked candidate: **38 passed / 38** (2 new slice tests added by the rework; no skips/xfails). Ruff and layer-invariant gates exit 0. Rework changed `app/learning/guidance.py` (source-kind filter) and `app/learning/hooks.py` (optional `case_id`/`run_id`); frozen F-11x oracles and `learning_oracle_support.py` are byte-identical to the previously passed candidate. No product or oracle defect observed; no `app/**`/`tests/**` edited by this seat, nothing committed.

## Receipts (fresh this attempt, validation revision 9ec371158)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | test_runner, exact 6 files `test_f114_coverage_gap_synthesis.py`, `test_f115_misunderstanding_detector.py`, `test_f116_recurrent_failure_optimizer.py`, `test_learning_{core,misunderstanding,recurrent}_slice.py` (`services/agent-orchestrator`) | 0 | receipt `run_call_01_P4i0FDuvp7rMYiPYrDlh0173` → **38 passed / 38 total** (6.06s) |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`, typed lint tool) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `git diff --stat 9ec371158 HEAD` + `git status --porcelain` on M-035 app/test paths (repo root) | 0 | empty — verified code identical to validation revision; working tree clean under `services/agent-orchestrator/{app/learning,tests/test}` |

Typecheck: NONE (Python service).

## Coverage vs `qa/acceptance-map.json` (20/20)
- F-114 AC-1..AC-7 → `test_f114_coverage_gap_synthesis.py` (7/7 pass).
- F-115 AC-8..AC-13 → `test_f115_misunderstanding_detector.py` (6/6 pass).
- F-116 AC-14..AC-20 → `test_f116_recurrent_failure_optimizer.py` (7/7 pass).
Every `test_name` in the map resolves to one `def test_ac<N>_…` (20 definitions) and passed in receipt #1. Slices in receipt #1: `test_learning_core_slice.py` (8), `test_learning_misunderstanding_slice.py` (5), `test_learning_recurrent_slice.py` (5; was 3 — rework added 2 guarding the new kind filter and hook id merge).

## Earlier findings re-checked on the rework
- Prior wave-2 notes (acceptance-map baseline status, guidance re-rank vs design, exact-file battery assumption) stand unchanged; none was a blocker.
- Rework S-1 (guidance admits only `LEARNING_SOURCE_KINDS`, no `startswith("learning.")`) and R-1 (`after_recurrent_heal(..., case_id, run_id)` merges ids into outcome) covered by the 2 new slice tests, green in receipt #1; AC-16 guidance still passes on the changed `guidance.py`.
- No browser/visual criterion in M-035 (HTTP JSON service only); no rendered-UI receipt owed.

## Open risks (non-blocking, not owned by this seat)
- S-2: `app/learning/guidance.py` re-ranks FTS candidates (confidence/updated_at/rowid) vs design "keep bm25 order"; AC-16 passes as written — owner `solution-designer`.
- R-1 host wiring: `runner_healer.py` should pass `case_id`/`run_id` to `after_recurrent_heal` — owner `orchestrator` / M-013.
- `qa/acceptance-map.json` still carries the wave-1 baseline `status: "fail"` text for all 20 entries; receipt #1 supersedes it. Left untouched (only `qa/07-qa-report-w2.md` is in scope) — owner `qa-engineer` may flip to `pass`.

## Assumptions
- `assumption:` Ran the brief's exact six-file battery rather than the whole `services/agent-orchestrator/tests` suite, per the runtime test-scope note; orchestrator can request a whole-service regression at release.
- `assumption:` Zero-DDL / `SCHEMA_VERSION`-unchanged invariants rest on developer reports and `check_layers.py`; no separate schema-diff check was run.
