---
module: M-035
module-name: "Self-Learning Harness"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-114, F-115, F-116]
ac-covered: [AC-1..AC-20]
validation-revision: a6ef2d7d876c5f372d164c998e5930a9c06f9a6a
revision-tested: a6ef2d7d8 (HEAD 331edd08b; empty diff a6ef2d7d8..HEAD under services/app/tests/apps/crates/scripts; later commit touches only M-032 _state.md)
last-updated: 2026-12-23
---
# M-035 — QA wave-2 verification (F-114, F-115, F-116)

## Summary — Pass (high)
All 20 acceptance oracles (AC-1..AC-20) plus the 3 developer slice files execute green on the delivered candidate: **36 passed / 36** (no skips/xfails). Ruff and layer-invariant gates exit 0. No product defect, oracle defect or flake observed; no `app/**`, `tests/**` or other module file edited; nothing committed.

## Receipts (fresh this attempt, validation revision)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_f114_coverage_gap_synthesis.py tests/test/test_f115_misunderstanding_detector.py tests/test/test_f116_recurrent_failure_optimizer.py tests/test/test_learning_core_slice.py tests/test/test_learning_misunderstanding_slice.py tests/test/test_learning_recurrent_slice.py -q` (`services/agent-orchestrator`) | 0 | **36 passed in 8.03s** (36 test functions collected == 36 passed) |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `git diff --stat a6ef2d7d8 HEAD -- services apps crates scripts` (repo root) | 0 | empty — code/tests byte-identical to assigned validation revision; working tree clean under those paths (only `docs/intel/*` metadata modified) |

Typecheck: NONE (Python service).

## Coverage vs `qa/acceptance-map.json` (20/20)
- F-114 AC-1..AC-7 → `test_f114_coverage_gap_synthesis.py` (7/7 pass).
- F-115 AC-8..AC-13 → `test_f115_misunderstanding_detector.py` (6/6 pass).
- F-116 AC-14..AC-20 → `test_f116_recurrent_failure_optimizer.py` (7/7 pass).
Every `test_name` in the map resolves to exactly one `def test_ac<N>_…` in its mapped file (20 definitions) and passed in receipt #1. Slices also green: `test_learning_core_slice.py` (8), `test_learning_misunderstanding_slice.py` (5), `test_learning_recurrent_slice.py` (3). Delivered surface present at `9377e2e3f` (ancestor of validation revision): `app/learning/{coverage_gap,guidance,hooks,misunderstanding,recurrent,settings,store}.py`, `app/api/learning_{,recurrent_}router.py`.

## Defects found
None. The four frozen-oracle defects from developer wave 1 (AC-14/15 FK fixtures, AC-16 FTS shadow-table snapshot, AC-20 other-project row) and the `_IncludedRouter` traversal fix all hold green at AC-14..AC-20 and the slice files.

## Notes (non-blocking, outside this stage's docs write scope)
- `qa/acceptance-map.json` still carries the wave-1 baseline `status: "fail"` evidence text for all 20 entries; receipt #1 supersedes it. Left untouched (only `qa/07-qa-report-w2.md` is in scope); owner `qa-engineer` may flip status to `pass` referencing this report.
- Dev-reported deviation: `app/learning/guidance.py` re-ranks FTS candidates (confidence/updated_at/rowid) instead of design's "keep bm25 order" to satisfy frozen AC-16; AC-16 passes as written — design intent belongs to `solution-designer` if it should change.
- No browser/visual criterion in M-035 (HTTP JSON service only); no rendered-UI receipt owed.

## Assumptions
- `assumption:` Ran the brief's exact six-file battery rather than the whole `services/agent-orchestrator/tests` suite, per the runtime test-scope note; orchestrator can request a whole-service regression if needed at release.
- `assumption:` Zero-DDL / `SCHEMA_VERSION`-unchanged invariants rest on developer reports and `check_layers.py`; no separate schema-diff check was run.
