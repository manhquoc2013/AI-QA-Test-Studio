---
module: M-035
module-name: "Self-Learning Harness"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-114, F-115, F-116]
ac-covered: [AC-1..AC-20]
validation-revision: 1159ff4fdd1ce4e9ac4498d7e6b2d9b3373b1407
revision-tested: 1159ff4fd (HEAD observed; diff e0ffe48eb..HEAD and working tree are empty on all M-035 app/learning, api routers, oracle and slice test paths; code is byte-identical to the reworked candidate 9ec371158 and prior QA run e0ffe48eb)
last-updated: 2026-12-23
---
# M-035 — QA wave-2 verification (final candidate: F-114, F-115, F-116)

## Summary — Pass (high)
All 20 acceptance oracles (AC-1..AC-20) plus the 3 developer slice files execute green on the handed-over revision: **38 passed / 38** (no skips/xfails). Ruff and layer-invariant gates exit 0. S-2 (FTS candidate re-rank by confidence/updated_at/rowid) and R-1 (optional keyword-only `case_id`/`run_id` on `after_recurrent_heal`) are recorded in `design/00-design-plan.md:22,26` and match code, so no open design/deviation defect remains. Frozen F-11x oracles untouched; no `app/**`/`tests/**` edited by this seat; nothing committed.

## Receipts (fresh this attempt, validation revision 1159ff4fd)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | test_runner, exact 6 files `test_f114_coverage_gap_synthesis.py`, `test_f115_misunderstanding_detector.py`, `test_f116_recurrent_failure_optimizer.py`, `test_learning_{core,misunderstanding,recurrent}_slice.py` (`services/agent-orchestrator`) | 0 | receipt `run_call_00_zAndwA7zAIp5PsutGA7g2605` → **38 passed / 38 total** (5.37s, fresh re-run) |
| 2 | `python -m ruff check app tests` (`services/agent-orchestrator`, typed lint tool) | 0 | `All checks passed!` |
| 3 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 4 | `git diff --stat e0ffe48eb HEAD` + `git status --porcelain` on M-035 product/test paths (repo root) | 0 | empty — code byte-identical to reworked candidate; HEAD `1159ff4fd` equals validation revision |

Typecheck: NONE (Python service).

## Coverage vs `qa/acceptance-map.json` (20/20)
- F-114 AC-1..AC-7 → `test_f114_coverage_gap_synthesis.py` (7/7 pass).
- F-115 AC-8..AC-13 → `test_f115_misunderstanding_detector.py` (6/6 pass).
- F-116 AC-14..AC-20 → `test_f116_recurrent_failure_optimizer.py` (7/7 pass).
Every `test_name` in the map resolves to one `def test_ac<N>_…` (20 definitions) and passed in receipt #1. Slices in receipt #1: `test_learning_core_slice.py` (8), `test_learning_misunderstanding_slice.py` (5), `test_learning_recurrent_slice.py` (5, covering S-1 kind filter and R-1 id merge).

## Findings and deviations
- No product defect, oracle defect or flake. Earlier wave-1 oracle fixes (AC-14/15 FK fixtures, AC-16 FTS shadow snapshot, AC-20 other-project row) and the `_IncludedRouter` traversal fix remain green.
- S-1 (`guidance.py` limits candidates to `LEARNING_SOURCE_KINDS`), S-2 (re-rank per revised design plan:22) and R-1 (hooks.py:77-112 accepts/merges `case_id`/`run_id`, plan:26) hold under receipts #1/#2.
- The earlier Pass refusal was a seat-mutation shadow charge on shared-tree `docs/intel/_run-claim.json` (since committed in 11a6cd18d), not a product finding; this run on `1159ff4fd` is clean with only the report written.
- Residual host wiring: `runner_healer.py` should pass `case_id`/`run_id` to `after_recurrent_heal` — owner `orchestrator` / M-013, non-blocking for M-035.

## Notes
- `qa/acceptance-map.json` still carries the wave-1 baseline `status: "fail"` text for all 20 entries; receipt #1 supersedes it. Left untouched (only `qa/07-qa-report-w2.md` is in this stage's docs write scope) — owner `qa-engineer` may flip to `pass`.
- No browser/visual criterion in M-035 (HTTP JSON service only); no rendered-UI receipt owed.

## Assumptions
- `assumption:` Ran the brief's exact six-file battery rather than the whole `services/agent-orchestrator/tests` suite, per the runtime test-scope note; orchestrator can request a whole-service regression at release.
- `assumption:` Zero-DDL / `SCHEMA_VERSION`-unchanged invariants rest on developer reports and `check_layers.py`; no separate schema-diff check was run.
