---
feature-id: M-029
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-21T06:44Z
---

## Sampling rule
All 18 AC oracles and every SEC/closure oracle re-run in full through the four declared M-029 white-box commands on `4d927f548`; lint/layer receipts corroborated only.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| T1 | "74 AC oracles + 8 committed closure oracles" / "18/18 rows pass" | qa/acceptance-map.json, qa/07-qa-report-w2.md | AC-1..18 | schema cols/constraints, exact Decimal cost, provider-call counts, DB rows, route bodies, secret-sentinel absence | real effects asserted, not "ran" | any oracle red | reproduced |
| T2 | "82 passed / 82 total (74 AC oracles + 8 committed closure oracles ...), exit 0" | qa/07-qa-report-w2.md | all | my declared commands: 31 + 38 + 13 = 82 passed in the five oracle files | matches QA count | count differs | reproduced |
| T3 | SEC-M029-01 "clamped ... cap does not fail open"; SEC-M029-02 "huge cooldown is clamped" | qa/07-qa-report-w2.md, security/06 | SEC-01/02 | `test_sec_m029_01_*` asserts 1 row `tokens_in==INT64_MAX`, `h.net.count==1`; `test_sec_m029_02_*` in provider circuit | committed oracles green | clamp missing | reproduced |
| T4 | "SEC-M029-C1 fixed: _complete_with_tools gates round 1 ... later rounds ... final chat" | qa/07-qa-report-w2.md | SEC-C1 | committed tool-round oracles assert `BudgetExceeded`, `h.net.count==1`, unchanged row count | effect pinned | round uncharged | reproduced |
| T5 | "SEC-M029-C2 ... PASS" (closure oracle committed) | qa/07-qa-report-w2.md, test_usage_ledger.py:810-871 | SEC-C2 | asserts 2 rows `tokens_in==INT64_MAX`, summary `tokens_in==2*INT64_MAX`, budget `spent.tokens==2*(INT64_MAX+1)`, `remaining.tokens==0`, then `BudgetExceeded` with `net.count==2` and still 2 rows | two clamped rows no longer overflow or fail open | SQLite SUM or 500 | reproduced |
| T6 | "B1 / SEC-M029-C3 ... PASS" (closure oracle committed) | qa/07-qa-report-w2.md, test_budget_guard.py:646-665 | AC-11 / SEC-C3 | project-scope `max_tokens_per_run=0` blocks runtime: `BudgetExceeded`, `net.count==0`, 0 rows, route `limits.max_tokens_per_run==0` | scope ladder enforced at runtime | global-only read | reproduced |
| T7 | "B3 / B4 (`/usage/budget` contract) — PASS" | qa/07-qa-report-w2.md, test_usage_ledger.py:877-895, test_budget_guard.py:671-701 | AC-10 / AC-12 | mixed priced+unpriced run: `spent_cost == (100*p_in + 50*p_out)/1e6` exact Decimal and route matches; no `run_id`: 200, limits present, `spent is None and remaining is None`; unpriced row: `cost_usd is None`, tokens 50/950 | contract pinned at route and function | cost 0 or missing keys | reproduced |
| T8 | "regression 108/108 on 11 pin files" | qa/07-qa-report-w2.md | regression | manifest command 4 (15 files, superset): 154 passed | matches or exceeds | red pin | reproduced |
| T9 | "`python -m ruff check app tests` All checks passed!; `check_layers: OK — 186 file(s)`" | qa/07-qa-report-w2.md | lint | shells not re-run by this seat (grant is read-only git + ai-kit-gate); app/ unchanged since cd7dfff2f receipt | receipt only | — | corroborated |

Rework scope `cd7dfff2f..4d927f548`: tests insert-only (`test_budget_guard.py +61/-0`, `test_usage_ledger.py +91/-0`); `services/agent-orchestrator/app/**` and `docs/intel/_gates.json` unchanged; no expectation weakened. Previous blockers T5–T7 are closed by committed, discriminating oracles in the manifest-covered files.

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_usage_ledger.py` | 4d927f548 (M-029 tests/app clean) | 2026-12-21T06:42:41Z | `31 passed in 3.02s`, exit 0 | no | yes |
| `pytest services/agent-orchestrator/tests/test/test_pricing_catalog.py services/agent-orchestrator/tests/test/test_budget_guard.py` | 4d927f548 | 2026-12-21T06:42:48Z | `38 passed in 2.75s`, exit 0 | no | yes |
| `pytest services/agent-orchestrator/tests/test/test_provider_circuit.py` | 4d927f548 | 2026-12-21T06:42:53Z | `13 passed in 1.84s`, exit 0 | no | yes |
| `pytest .../test_context_compression.py ... 15 pin files` (manifest command 4) | 4d927f548 | 2026-12-21T06:43:43Z | `154 passed in 44.21s`, exit 0 | no | yes (superset of QA's 108) |

Environment: win32/cmd, Python 3.12.3 service `services/agent-orchestrator`, pytest 9.2.0 via declared M-029 white-box scope in `docs/intel/_gates.json`; filtered per-command runs merged into `docs/modules/M-029-model-usage/_evidence.json` (`partial: true`).

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none | All 82 oracle tests and 154 pin-file tests pass on the validation revision from committed, gated oracles. | — | — |
