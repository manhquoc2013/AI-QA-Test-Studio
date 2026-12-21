---
feature-id: M-029
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-21T06:39Z
---

## Sampling rule
All 18 AC oracles and every SEC/`fixed` claim on money, data-integrity and changed-behaviour paths re-run in full through the four declared M-029 white-box commands; reviewer lint receipts corroborated only.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| T1 | "74 original AC oracle tests + 4 SEC closure oracles" covering AC-1..AC-18 Pass | qa/acceptance-map.json, qa/07-qa-report-w2.md | AC-1..18 | schema cols/constraints, exact Decimal cost, provider-call counts, DB rows, route bodies, secret sentinel absence | real effects, not "ran": e.g. `test_ac11_budget_route_returns_limits_spent_and_remaining` asserts spent/remaining/clamp values; `test_ac9_token_limit_blocks...` asserts 0 requests + 0 rows | any oracle red | reproduced |
| T2 | "78 passed / 78 total, exit 0" (receipt `run_call_00_SKxoEjh6xwvggwGfez2Z7351`) | qa/07-qa-report-w2.md | all | my four declared commands: 29 + 36 + 13 = 78 passed in the oracle files | matches QA count | count differs | reproduced |
| T3 | SEC-M029-01 "clamped ... cap does not fail open"; SEC-M029-02 "huge cooldown is clamped" | qa/07-qa-report-w2.md, security/06 | SEC-01/02 | `test_sec_m029_01_*` (test_usage_ledger.py:725-804) asserts 1 row `tokens_in==INT64_MAX`, `h.net.count==1`; `test_sec_m029_02_*` in provider circuit | committed oracles green | clamp missing | reproduced |
| T4 | "SEC-M029-C1 fixed: _complete_with_tools now gates round 1 ... rounds 2+ ... and the final chat" | qa/07-qa-report-w2.md, reviewer/08 | SEC-C1 | committed tool-round oracles in test_budget_guard.py assert `BudgetExceeded`, `h.net.count==1`, row count unchanged; code runtime.py:772-806,851-854 | effect pinned | round skipped | reproduced |
| T5 | "SEC-M029-C2 (aggregate overflow) — PASS (scratch oracle `test_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks`)" | qa/07-qa-report-w2.md:96-103 | SEC-C2 | oracle lives only in `test_w2_repro.py` "in session scratch, not committed" (QA line 55); grep of services/ finds no `int64_clamped`; code uses Python sums (usage.py:164-209,287-318) but no gated test pins two clamped rows | unrecorded evidence | oracle absent | unsupported |
| T6 | "B1 / SEC-M029-C3 (scope ladder) — PASS (scratch oracle `test_b1_project_scope_cap_is_enforced_by_runtime`)" | qa/07-qa-report-w2.md:104-108 | AC-11 / SEC-C3 | scratch-only; AC-11 oracle pins settings ladder at store level, not runtime enforcement with `project_id`; code runtime.py:372-390,552-557; usage.py:222-251 | unrecorded evidence | oracle absent | unsupported |
| T7 | "B3 / B4 (`/usage/budget` contract) — PASS (scratch oracles `test_b3_priced_rows_sum...`, `test_b4_budget_route_contract_without_run...`)" | qa/07-qa-report-w2.md:109-113 | AC-12 | scratch-only; committed `test_ac11` uses `run_id="no-such-run"` (test_budget_guard.py:473) not absent `run_id`, and seeds no mixed priced/unpriced rows; code usage.py:287-318,343-345 | unrecorded evidence | oracle absent | unsupported |
| T8 | "108 passed ... 11 pin files" regression | qa/07-qa-report-w2.md | regression | manifest command 4 (15 files, superset) 154 passed | matches | red pin | corroborated |
| T9 | "`ruff check ...` All checks passed!; `check_layers: OK — 186 file(s) ...`" | reviewer/08-review-report.md | lint | shells not re-run by this seat (grant is read-only git + gate); no code change since cd7dfff2f | receipt only | — | corroborated |

Test additions between the last accepted oracle state `897af933f` and `443248ebb` are insert-only (test_budget_guard +123/-0, test_provider_circuit +60/-0, test_usage_ledger +84/-0): no expectation weakening.

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_usage_ledger.py` | cd7dfff2f (M-029 files clean) | 2026-12-21T06:36:49Z | `29 passed in 2.65s`, exit 0 | no | yes |
| `pytest services/agent-orchestrator/tests/test/test_pricing_catalog.py services/agent-orchestrator/tests/test/test_budget_guard.py` | cd7dfff2f | 2026-12-21T06:36:56Z | `36 passed in 2.38s`, exit 0 | no | yes |
| `pytest services/agent-orchestrator/tests/test/test_provider_circuit.py` | cd7dfff2f | 2026-12-21T06:37:03Z | `13 passed in 1.76s`, exit 0 | no | yes |
| `pytest .../test_context_compression.py ... 15 pin files` (manifest command 4) | cd7dfff2f | 2026-12-21T06:37:50Z | `154 passed in 40.02s`, exit 0 | no | yes (superset of QA's 108) |

Environment: win32/cmd, Python 3.12 service `services/agent-orchestrator`, pytest via declared white-box scope of M-029 in `docs/intel/_gates.json`; gate recorded `partial: true` (filtered per-command runs, merged into `docs/modules/M-029-model-usage/_evidence.json`).

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| T5 | SEC-M029-C2 "PASS/fixed" on scratch oracle | deciding test is absent from repo and manifest; only source trace + QA scratch receipt (`run_call_00_ET_98KhXNQ4NW1uh1MziExV1619`) exist | qa-engineer | commit `test_c2_two_int64_clamped_rows_...` into `tests/test/test_usage_ledger.py`, re-run `pytest services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_usage_ledger.py` |
| T6 | B1/SEC-M029-C3 "PASS/fixed" on scratch oracle | runtime project-scope cap has no committed/gated oracle | qa-engineer | commit `test_b1_project_scope_cap_is_enforced_by_runtime` into `tests/test/test_budget_guard.py`, re-run `pytest services/agent-orchestrator/tests/test/test_pricing_catalog.py services/agent-orchestrator/tests/test/test_budget_guard.py` |
| T7 | B3/B4 "PASS/fixed" on scratch oracles | mixed priced/unpriced spent and absent-`run_id` budget contract have no committed/gated oracle | qa-engineer | commit `test_b3_*`/`test_b4_*` into `tests/test/test_usage_ledger.py` / `test_budget_guard.py`, re-run the declared M-029 white-box commands |
