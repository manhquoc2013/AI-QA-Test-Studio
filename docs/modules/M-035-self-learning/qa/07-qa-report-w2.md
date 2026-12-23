---
module: M-035
stage: engineering-qa-engineer-wave-2
verdict: Pass
confidence: high
features: [F-114, F-115, F-116]
ac-covered: [AC-1..AC-20]
validation-revision: 5d83030ee2bee74c837350bdc3ee2ef88faa09ae
revision-tested: 5d83030ee (HEAD == validation revision; no M-035 working-tree diff on product/oracle/slice/design paths)
last-updated: 2026-12-23
---
# M-035 — QA wave-2 verification (F-114, F-115, F-116)
## Summary — Pass (high)
All 20 acceptance oracles (AC-1..AC-20) + 3 slice files green on **5d83030ee**: **38 passed / 38** (no skips/xfails); ruff and
layer gates exit 0. Deviations match code: S-2 (`design/00-design-plan.md:22`; `app/learning/guidance.py:44-70` re-rank +
`LEARNING_SOURCE_KINDS` filter at :70) and R-1 (`design/00-design-plan.md:26`; `app/learning/hooks.py:77-112` optional
`case_id`/`run_id` merged only when absent). Frozen oracles untouched; no `app/**`/`tests/**` edited; this seat committed nothing.

## Receipts (fresh on 5d83030ee)
| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | test_runner `pytest` 6 exact files `-q` (`services/agent-orchestrator`) | 0 | `run_call_00_Gp2t6gg9ANjbi9vnhElN4839` → **38 passed / 38** (6.43s) |
| 2 | test_runner same 6 files `-v` (`services/agent-orchestrator`) | 0 | `run_call_00_1EKZemGkNv7UyhaTL0rs0470` → **38 passed / 38** (9.13s) |
| 3 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 4 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 235 file(s) scanned, imports clean` |
| 5 | ai-kit-gate `--declare white_box --module M-035 "<6-file pytest>"` | 0 | added `white_box_scopes.M-035` in `docs/intel/_gates.json` (declare runs no tests) |
| 6 | ai-kit-gate `--scope white_box --module M-035` (repo root) | 0 | `white_box: true`, 38 pass / 0 fail / 0 skip (5185ms), `gateFindings: []` |

## Coverage vs `qa/acceptance-map.json` (20/20)
F-114 AC-1..AC-7 → `tests/test/test_f114_coverage_gap_synthesis.py` (7/7); F-115 AC-8..AC-13 → `test_f115_misunderstanding_detector.py`
(6/6); F-116 AC-14..AC-20 → `test_f116_recurrent_failure_optimizer.py` (7/7); every `test_name` resolves to one `def test_ac<N>_…`
(20 defs), all passed in #1/#2/#6. Slices: core 8, misunderstanding 5, recurrent 5 (S-1/S-2/R-1). Typecheck: NONE (Python service).

## Findings
Gate rework resolved: M-035 had no bounded white-box command (intake affected-tests-empty); receipts #5/#6 add and run it, 0 gate findings.
No product/oracle/flake defect; prior refusal was shared-tree `docs/intel/_run-claim.json` seat-mutation shadow (harness), not product.
Residual `runner_healer.py` `case_id`/`run_id` wiring — owner `orchestrator`/M-013. `qa/acceptance-map.json` wave-1 `status:"fail"`
text superseded by #1/#2/#6, untouched (stage scope names only this report) — `qa-engineer` may flip it. `note:` no browser criterion.
`assumption:` zero-DDL/`SCHEMA_VERSION` rests on dev report + `check_layers.py`. Orchestrator to commit `docs/intel/_gates.json`.
