---
feature-id: M-029 (F-096, F-097, F-098)
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-21
---

## Gates cited
- QA wave 2 on cd7dfff2f (production/test source identical to 443248ebb): 5 oracle files 78/78 exit 0 (`run_call_00_SKxoEjh6xwvggwGfez2Z7351`); 11 pin files 108/108 (`run_call_01_SyNtjlYwt5R4csAyfv200710`); ruff + check_layers exit 0; dev on 443248ebb: oracle+pin 186/186 (`run_call_01_BrKAfahPDXZThBruudun1991`), regression slice 81/81 (`run_call_01_VBVKUnM7cb78OicV8gNi5949`), QA scratch C2/B1/B3/B4 repros 4/4 (`run_call_00_ET_98KhXNQ4NW1uh1MziExV1619`).
- Scoped checks run on cd7dfff2f: `python -m ruff check app/llm/usage.py app/api/usage_router.py app/agents/runtime.py` (cwd `services/agent-orchestrator`) exit 0, `All checks passed!`; `python scripts/check_layers.py` exit 0, `OK — 186 file(s) scanned, imports clean`. No test route on this seat; behaviour rests on the receipts above plus source trace.

## Scope inspected
Diff 897af933f→443248ebb: `app/agents/runtime.py`, `app/llm/usage.py`, `app/api/usage_router.py`, and the added oracles in `test_budget_guard.py`, `test_usage_ledger.py`, `test_provider_circuit.py`; `git diff 443248ebb..cd7dfff2f` touches only docs/intel and module docs. Read `qa/07-qa-report-w2.md`, `dev/05-dev-w1-model-usage.md`, `security/06-security-review.md`.

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 budget ladder — FIXED (F-097-AC-9) | high × likely → closed | app/llm/usage.py:222-284; app/agents/runtime.py:372-390,554-557; app/api/usage_router.py:72-90 | project/workspace-scoped `usage.budget.*` was ignored | `_resolve` walks project→workspace→global via `normalize_workspace_id`; runtime passes `_scope_ids()` (derives workspace from project); `/usage/budget` derives project from `run_id` and workspace from `projects.workspace_path`; `test_b1_project_scope_cap_is_enforced_by_runtime` green | none — closed | backend-developer |
| B2 tool-round gate — FIXED (F-097-AC-10, SEC-M029-C1) | high × possible → closed | app/agents/runtime.py:772-857 | tool rounds and final chat reached the provider unchecked | `_check_usage_budget` runs before round 1, later rounds (added prompt + defs) and the final chat (pending + ceiling), `exclude_memory` avoids double count; both C1 closure oracles green (`net.count == 1`, 1 row) | none — closed (see R1 for the round-1 estimate boundary) | backend-developer |
| B3 unpriced spent cost — FIXED (F-097-AC-10) | high × possible → closed | app/llm/usage.py:287-318 | one unpriced row zeroed the run's priced cost | `spent_totals` sums priced rows, skips unpriced token-bearing rows, returns None only when no priced row exists; Python aggregation also closes SEC-M029-C2 (no `SUM(` in `app/`); `test_b3_priced_rows_sum...` green | none — closed | backend-developer |
| B4 /usage/budget contract — FIXED (F-097-AC-11) | medium × likely → closed | app/llm/usage.py:321-365; app/api/usage_router.py:57-90 | no-`run_id` returned all-runs spend; unpriced cost returned 0.0/limit | `budget_status` returns `spent/remaining: null` when `run_id` is empty, `cost_usd: null` and `remaining.cost_usd: null` when spent cost is None; `test_b4_budget_route_contract...` green | none — closed | backend-developer |
| R1 round-1 tool-defs estimate | low × possible | app/agents/runtime.py:775-802 | a cap between `attempt_charge` and `attempt_charge + tool_defs_charge` lets the round-1 prompt (which carries `tools`) leave with a pre-call estimate short by the tool-defs tokens | round 1 passes `attempt_charge` as the charge; `first_round_in_flight` (attempt + defs) is only `exclude_memory`; QA's round-2 oracle sets `limit = attempt_charge + 1` assuming this | suggestion: pass `first_round_in_flight` as the round-1 charge and raise the round-2 oracle's cap accordingly | backend-developer / qa-engineer |
| R2 mixed priced+unpriced remaining cost | low × possible | app/llm/usage.py:314-317,356-364 | in a run with priced and unpriced token rows, `remaining.cost_usd` subtracts only the priced sum while design line 29 says cost remaining is null if a token-bearing row is unpriced | `spent_totals` returns the priced sum (B3 contract, AC-10); `budget_status` computes remaining from it; QA's B3 repro encodes the priced-sum reading | suggestion: product owner confirms the mixed-run reading; align design line 29 or null `remaining.cost_usd` when `has_unpriced` | product owner / solution-designer |

Verdict: Pass — B1–B4 verified fixed on the code state 443248ebb carried unchanged into validation revision cd7dfff2f; no blocking finding remains; QA wave-2 receipts are green on the same source.

## Untested edges
- R1 above: round-1 prompt tool-definition tokens are outside the pre-call estimate and no oracle pins a cap inside that gap; QA's round-2 oracle needs adjusting if R1 is taken.
- No `app/` caller passes `run_id`/`project_id` to `LLMFactory.runtime_for` (tests/oracle only), so production per-run ledger attribution was not observed; SEC-M029-02 remains clamp-at-use (`circuit_breaker.py:45-54`), `models.cooldown_seconds` still has no write-time upper bound (product-owner residual).
- This seat could not re-run the test suites (no test route); behaviour rests on QA receipt `run_call_00_SKxoEjh6xwvggwGfez2Z7351` and dev receipt `run_call_01_BrKAfahPDXZThBruudun1991`, with the fixes confirmed by source trace and the scoped ruff/check_layers runs.
