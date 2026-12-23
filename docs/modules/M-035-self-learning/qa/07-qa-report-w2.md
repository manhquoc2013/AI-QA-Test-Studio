---
module: M-035
module-name: "Self-Learning Harness"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-114, F-115, F-116]
ac-covered: [AC-1..AC-20]
validation-revision: e0ffe48ebf9bb915cb6a58179fdc5fcc687bb270
revision-tested: e0ffe48eb (HEAD observed; diff 9ec371158..HEAD and working tree are empty on all M-035 app/learning, api routers, oracle and slice test paths; the only M-035 change since 9ec371158 is design/00-design-plan.md lines 22/26 recording S-2 and R-1)
last-updated: 2026-12-23
---
# M-035 — QA wave-2 verification (final candidate: F-114, F-115, F-116)

## Summary — Pass (high)
All 20 acceptance oracles (AC-1..AC-20) plus the 3 developer slice files execute green on the handed-over revision: **38 passed / 38** (no skips/xfails). Ruff and layer-invariant gates exit 0. The two earlier deviations are now recorded in the revised design plan (line 22 S-2 FTS candidate re-rank by confidence/updated_at/rowid; line 26 R-1 optional keyword-only `case_id`/`run_id` on `after_recurrent_heal`), so no open design contradiction remains. Frozen F-11x oracles untouched; no `app/**`/`tests/**` edited by this seat; nothing committed.

## Receipts (fresh this attempt, validation revision e0ffe48eb)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | test_runner, exact 6 files `test_f114_coverage_gap_synthesis.py`, `test_f115_misunderstanding_detector.py`, `test_f116_recurrent_failure_optimizer.py`, `test_learning_{core,misunderstanding,recurrent}_slice.py` (`services/agent-orchestrator`) | 0 | receipt `run_call_00_NkeWw6HdxPe9hxTr17G85233` → **38 passed / 38 total** (4.11s) |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`, typed lint tool) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `git diff --stat 9ec371158 HEAD` + `git status --porcelain` on M-035 app/test paths (repo root) | 0 | empty — product and test code byte-identical to the rework candidate; only `design/00-design-plan.md` changed (2 lines, S-2/R-1) |

Typecheck: NONE (Python service).

## Coverage vs `qa/acceptance-map.json` (20/20)
- F-114 AC-1..AC-7 → `test_f114_coverage_gap_synthesis.py` (7/7 pass).
- F-115 AC-8..AC-13 → `test_f115_misunderstanding_detector.py` (6/6 pass).
- F-116 AC-14..AC-20 → `test_f116_recurrent_failure_optimizer.py` (7/7 pass).
Every `test_name` in the map resolves to one `def test_ac<N>_…` (20 definitions) and passed in receipt #1. Slices in receipt #1: `test_learning_core_slice.py` (8), `test_learning_misunderstanding_slice.py` (5), `test_learning_recurrent_slice.py` (5, covering S-1 kind filter and R-1 id merge).

## Findings and deviations
- No product defect, oracle defect or flake. Earlier wave-1 oracle fixes (AC-14/15 FK fixtures, AC-16 FTS shadow snapshot, AC-20 other-project row) and the `_IncludedRouter` traversal fix remain green.
- S-1 (`guidance.py` limits candidates to `LEARNING_SOURCE_KINDS`) and R-1 (hook accepts/merges `case_id`/`run_id`) hold under receipts #1/#2.
- S-2 and R-1 are accepted and recorded in `design/00-design-plan.md:22,26` (commit 67293d9fb), matching code (`guidance.py:44-63,70`; `hooks.py:77-112`); no remaining design/code mismatch.
- Residual host wiring: `runner_healer.py` should pass `case_id`/`run_id` to `after_recurrent_heal` — owner `orchestrator` / M-013, non-blocking for M-035.

## Notes
- `qa/acceptance-map.json` still carries the wave-1 baseline `status: "fail"` text for all 20 entries; receipt #1 supersedes it. Left untouched (only `qa/07-qa-report-w2.md` is in this stage's docs write scope) — owner `qa-engineer` may flip to `pass`.
- No browser/visual criterion in M-035 (HTTP JSON service only); no rendered-UI receipt owed.

## Assumptions
- `assumption:` Ran the brief's exact six-file battery rather than the whole `services/agent-orchestrator/tests` suite, per the runtime test-scope note; orchestrator can request a whole-service regression at release.
- `assumption:` Zero-DDL / `SCHEMA_VERSION`-unchanged invariants rest on developer reports and `check_layers.py`; no separate schema-diff check was run.
