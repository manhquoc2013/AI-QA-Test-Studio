---
feature-id: M-029 (F-096, F-097, F-098)
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-21
---

## Gates cited
- QA wave 2 on 4d927f548's code state (production identical to 443248ebb/cd7dfff2f; 4d927f548 adds four closure oracles at `test_budget_guard.py:646,671` and `test_usage_ledger.py:810,877`): group receipts 31/31, 38/38, 13/13, 154/154, combined 82/82; earlier cd7dfff2f runs 78/78 (`run_call_00_SKxoEjh6xwvggwGfez2Z7351`) and 108/108 (`run_call_01_SyNtjlYwt5R4csAyfv200710`); ruff + check_layers exit 0.
- Scoped checks run on 4d927f548: `python -m ruff check app/llm/usage.py app/api/usage_router.py app/agents/runtime.py tests/test/test_budget_guard.py tests/test/test_usage_ledger.py` (cwd `services/agent-orchestrator`) exit 0, `All checks passed!`; `python scripts/check_layers.py` exit 0, `OK — 186 file(s) scanned, imports clean`. No test route on this seat; behaviour rests on the receipts above plus source trace.

## Scope inspected
Diff 897af933f→443248ebb (`app/agents/runtime.py`, `app/llm/usage.py`, `app/api/usage_router.py`, oracles in `test_budget_guard.py`, `test_usage_ledger.py`, `test_provider_circuit.py`); `git diff cd7dfff2f..4d927f548` adds only the four closure tests and docs. Read `qa/07-qa-report-w2.md`, `evidence-audit/09-evidence-audit-report.md`, `dev/05-dev-w1-model-usage.md`, `security/06-security-review.md`.

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 budget ladder — FIXED (F-097-AC-9) | high × likely → closed | app/llm/usage.py:222-284; app/agents/runtime.py:372-390,554-557; app/api/usage_router.py:72-90 | project/workspace-scoped `usage.budget.*` was ignored | `_resolve` walks project→workspace→global; runtime passes `_scope_ids()`; `/usage/budget` derives project from `run_id` and workspace from `projects.workspace_path`; `test_sec_m029_c3_project_scope_cap_is_enforced_by_runtime` (`test_budget_guard.py:646`) green | none — closed | backend-developer |
| B2 tool-round gate — FIXED (F-097-AC-10, SEC-M029-C1) | high × possible → closed | app/agents/runtime.py:772-857 | tool rounds and final chat reached the provider unchecked | `_check_usage_budget` runs before round 1, later rounds (added prompt + defs) and the final chat (pending + ceiling), `exclude_memory` avoids double count; both C1 closure oracles green (`net.count == 1`, 1 row) | none — closed (see R1) | backend-developer |
| B3 unpriced spent cost — FIXED (F-097-AC-10) | high × possible → closed | app/llm/usage.py:287-318 | one unpriced row zeroed the run's priced cost | `spent_totals` sums priced rows, skips unpriced token-bearing rows, None only when no priced row exists; Python aggregation also closes SEC-M029-C2; `test_ac10_spent_cost_sums_priced_rows_when_an_unpriced_row_is_present` (`test_usage_ledger.py:877`) and `test_sec_m029_c2_two_int64_clamped_rows...` (`:810`) green | none — closed | backend-developer |
| B4 /usage/budget contract — FIXED (F-097-AC-11) | medium × likely → closed | app/llm/usage.py:321-365; app/api/usage_router.py:57-90 | no-`run_id` returned all-runs spend; unpriced cost returned 0.0/limit | `budget_status` returns null spent/remaining without `run_id`, null `cost_usd`/`remaining.cost_usd` when spent cost is None; `test_ac11_budget_route_without_run_id_and_with_unpriced_cost` (`test_budget_guard.py:671`) green | none — closed | backend-developer |
| R1 round-1 tool-defs estimate | low × possible | app/agents/runtime.py:775-802 | a cap between `attempt_charge` and `attempt_charge + tool_defs_charge` lets the round-1 prompt (which carries `tools`) leave with a pre-call estimate short by the tool-defs tokens | round 1 passes `attempt_charge`; `first_round_in_flight` (attempt + defs) is only `exclude_memory`; QA's round-2 oracle sets `limit = attempt_charge + 1` assuming this | suggestion: pass `first_round_in_flight` as the round-1 charge and raise the round-2 oracle's cap accordingly | backend-developer / qa-engineer |
| R2 mixed priced+unpriced remaining cost | low × possible | app/llm/usage.py:314-317,356-364 | in a run with priced and unpriced token rows, `remaining.cost_usd` subtracts only the priced sum while design line 29 says cost remaining is null if a token-bearing row is unpriced | `spent_totals` returns the priced sum (B3 contract, AC-10); QA's new `test_ac11_..._with_unpriced_cost` encodes the priced-sum reading | suggestion: product owner confirms the mixed-run reading; align design line 29 or null `remaining.cost_usd` when `has_unpriced` | product owner / solution-designer |

Verdict: Pass — B1–B4 verified fixed on the code state 443248ebb carried unchanged into validation candidate 4d927f548; no blocking finding remains; QA closure-oracle receipts are green.

## Untested edges
- R1 above: round-1 prompt tool-definition tokens sit outside the pre-call estimate and no oracle pins a cap inside that gap; QA's round-2 oracle needs adjusting if R1 is taken.
- No `app/` caller passes `run_id`/`project_id` to `LLMFactory.runtime_for` (tests/oracle only), so production per-run ledger attribution was not observed; SEC-M029-02 remains clamp-at-use (`circuit_breaker.py:45-54`), `models.cooldown_seconds` has no write-time upper bound (product-owner residual).
- This seat could not re-run the test suites (no test route); behaviour rests on the QA receipts named above plus source trace and the scoped ruff/check_layers runs on 4d927f548.
