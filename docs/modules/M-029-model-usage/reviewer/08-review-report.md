---
feature-id: M-029 (F-096, F-097, F-098)
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Changes-requested
last-updated: 2026-12-21
---

## Gates cited
- QA wave 1 oracle on 897af933f: 5 oracle files 74/74 passed, exit 0 (`run_call_00_ET_zvq3PHLk2ljX3IONAcJ03027`); dev combined pin+oracle run 182/182 (`run_call_02_mCIKivVGDglcQmWn7Fpe3410`); ruff + check_layers exit 0 (dev receipts, brief).
- QA wave 2 receipt: pending, due at release gate. Reproductions written to `C:\Users\quoctm\AppData\Local\Temp\ai-studio\sessions\7b29fb45cd944543b2dad8f4bb364bcb68cf4c7a9734bb26c1f9b96be64eadb8\test_review_repro.py`; this seat holds no test route — qa-engineer runs `python -m pytest <that file> -q` from `services/agent-orchestrator`.
- Scoped checks run: none (test route not granted); findings below are source-traced at path:line against the clean checkout of 897af933f.

## Scope inspected
All production hunks of 897af933f (`runtime.py`, `usage.py`, `circuit_breaker.py`, `pricing_catalog.py`, `usage_router.py`, `factory.py`, `adapter.py`, `server.py`, `registry.py`, `migrations.py`), the 5 oracle files, and module artifacts (briefs, lean spec, design plan, threat model, dev and QA wave-1 reports).

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 budget ladder ignored (F-097-AC-9) | high × likely | app/agents/runtime.py:537; app/api/usage_router.py:64; app/llm/usage.py:240-247 | project/workspace-scoped `usage.budget.*` (accepted by settings API and resolved as effective) is never enforced: calls leave the machine and the cap fails open | `_check_usage_budget` and `budget_status` call `read_usage_settings(scope="global", scope_id="")`; `resolve()` at global reads only the global row (`app/settings/resolve.py:127-170`), while `runtime.py:285-290,306-312` resolve other keys through the project/workspace ladder; no oracle tests runtime enforcement at project scope | resolve both keys through the M-015 ladder with the runtime's `project_id`/`workspace_id` (active scope when None); `/usage/budget` uses the same effective scope; add the project-scope limit=0 test | backend-developer; test qa-engineer |
| B2 tool rounds bypass run budget (F-097-AC-10) | high × possible | app/agents/runtime.py:706-812, 814-836 | with `max_tokens_per_run=10` the attempt charge (3) passes, round-1 tool-defs charge exceeds the cap, yet `reply_with` sends round 1, every round and the forced final call to the provider and rows accumulate | `_complete_with_tools` never calls `_check_usage_budget`; `_charge_tool_round` checks only profile `self._budget`; `_check_usage_budget` has one call site (`runtime.py:1107`); no test in `test_budget_guard.py` drives a tool loop | run `_check_usage_budget` in `_charge_tool_round` (or before each `reply_with`) with the round charge; add a tool-loop test asserting `BudgetExceeded`, 0 provider calls, 0 new rows | backend-developer; test qa-engineer |
| B3 unpriced row zeroes spent cost (F-097-AC-10) | high × possible | app/llm/usage.py:259-283 | a run holding priced rows plus one token-bearing unpriced-model row reports spent cost 0 instead of the priced sum, so the cost guard allows calls past `max_cost_usd_per_run` | `spent_totals` returns `cost if priced else Decimal(0)` after any unpriced row (`usage.py:283`); AC-10 defines spent cost as the sum of rows that carry a price | sum priced rows and skip unpriced ones; expose None only when no priced cost exists (for B4's null contract) | backend-developer |
| B4 /usage/budget contract drift (F-097-AC-11) | medium × likely | app/llm/usage.py:286-320; app/api/usage_router.py:57-64 | (a) GET `/usage/budget` without `run_id` on a non-empty ledger returns all-runs spent/remaining instead of null; (b) unpriced rows yield `spent.cost_usd=0.0` and `remaining.cost_usd=limit` instead of null | `budget_status` applies no filter when `run_id` is None and nulls only when `row_count==0`; `spent.cost_usd` is always a float; the oracle only exercises `run_id` given or an unknown run | return limits with spent/remaining null whenever `run_id` is None; propagate unpriced as null for both cost fields | backend-developer; test qa-engineer |

Verdict: Changes-requested — four blocking budget-guard/contract defects (B1–B4) on 897af933f; the QA wave-2 receipt remains due at release.

## Untested edges
- SEC-M029-01/02 closure oracles absent at this revision: `_bound_int` clamps to INT64_MAX with `tokens_estimated=0` (`usage.py:48-56,477-479`; a bogus provider count can exhaust a run's cap) and `registry.py` still accepts unbounded ints for `models.cooldown_seconds` (breaker `clamp_cooldown` bounds the runtime effect). Security review owns close-out.
- Outside-run `_usage_spent` (`runtime.py:514-524`) always returns cost `Decimal(0)`, so a run-less runtime never accumulates cost under a cost cap (OD-7 in-memory priced sum missing).
- No `app/` caller passes `run_id`/`project_id` to `LLMFactory.runtime_for` (only tests and the oracle do), so production per-run ledger attribution was not observed in this tree.
