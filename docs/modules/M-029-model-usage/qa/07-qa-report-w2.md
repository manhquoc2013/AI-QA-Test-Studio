---
module: M-029
feature-name: Model Usage & Cost Control
stage: engineering-qa-engineer-wave-2
verdict: Pass
date: 2026-12-21
revision: cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2
source-revision: 443248ebb8a89b2d78dcd74f667d759650a9cb9f
criteria: 18
passed: 18
failed: 0
security_closure_passed: 3
security_closure_failed: 0
---

# QA Wave 2 Validation Report — M-029 "Model Usage & Cost Control"

## Verdict

**Pass.** All 18 acceptance criteria (F-096-AC-1..AC-6, F-097-AC-7..AC-12,
F-098-AC-13..AC-18) and all closure gates (SEC-M029-01, SEC-M029-02, SEC-M029-C1,
SEC-M029-C2, B1/SEC-M029-C3, B3, B4) are green on validation revision
`cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2` (HEAD, "chore(M-029): declare white-box gate
scope").

Production source is unchanged since `443248ebb8a89b2d78dcd74f667d759650a9cb9f`
("chore(candidate): M-029 validation candidate"); `git diff 443248ebb..cd7dfff2f` touches
only `docs/intel/_gates.json` and module docs.

## Changes since the previous wave-2 pass (evidence-auditor rework)

`utility-evidence-auditor` (`evidence-audit/09-evidence-audit-report.md`) returned
Changes-requested on the previous wave-2 pass because the SEC-M029-C2, B1/SEC-M029-C3 and
B3/B4 closures rested on scratch repro oracles rather than committed tests
(`UNSUPPORTED_EVIDENCE`). Fix in this pass — the four scratch oracles are now committed
(asserting effects: DB rows, request counts, exact Decimals, HTTP route bodies):

- `services/agent-orchestrator/tests/test/test_usage_ledger.py`
  - `test_sec_m029_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks`
    (SEC-M029-C2: two `INT64_MAX` rows; summary/budget 200 with Python-int aggregates;
    next call blocked with 0 requests, 0 new rows).
  - `test_ac10_spent_cost_sums_priced_rows_when_an_unpriced_row_is_present`
    (B3: mixed priced + unpriced run reports the priced-row cost sum).
- `services/agent-orchestrator/tests/test/test_budget_guard.py`
  - `test_sec_m029_c3_project_scope_cap_is_enforced_by_runtime`
    (B1/SEC-M029-C3: project-scoped cap blocks the runtime, 0 requests, 0 rows).
  - `test_ac11_budget_route_without_run_id_and_with_unpriced_cost`
    (B4: `/usage/budget` without `run_id` returns null spent/remaining; unpriced-only run
    returns null cost).

The earlier scratch repro (`test_w2_repro.py`) is no longer part of the evidence chain; the
committed tests above replace it and are executed by the declared M-029 white-box commands.
The 5-oracle group grew from 78 to **82 tests** (74 AC oracles + 8 closure oracles:
SEC-M029-01, SEC-M029-02, 2×SEC-M029-C1, SEC-M029-C2, B1/SEC-M029-C3, B3, B4).

## Environment and commands (revision `cd7dfff2f`)

- Validation revision: `cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2` (HEAD).
- Python 3.12.3; no network/model calls (scripted `urllib.request.urlopen`).
- Declared M-029 white-box commands (`docs/intel/_gates.json` `white_box_scopes.M-029`)
  run from repo root; combined oracle group and ruff from `services/agent-orchestrator`.

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `pytest services/agent-orchestrator/tests/test/test_usage_migration_v8.py services/agent-orchestrator/tests/test/test_usage_ledger.py` (declared #1) | `run_call_00_ezhEqhg1nYAoj3MkYYsC9013` (2.72s) | **31 passed / 31**, exit 0 |
| 2 | `pytest services/agent-orchestrator/tests/test/test_pricing_catalog.py services/agent-orchestrator/tests/test/test_budget_guard.py` (declared #2) | `run_call_01_DbmmOuXx0jLky0ooLwOm6221` (2.49s) | **38 passed / 38**, exit 0 |
| 3 | `pytest services/agent-orchestrator/tests/test/test_provider_circuit.py` (declared #3) | `run_call_02_d2oyqXLwM4XAd9S638Mj0428` (1.70s) | **13 passed / 13**, exit 0 |
| 4 | `pytest services/agent-orchestrator/tests/test/test_context_compression.py … test_vision_policy_budget.py` (declared #4, 15 files) | `run_call_00_JzjCaZjHFZVNBgZHMgqI3776` (39.66s) | **154 passed / 154**, exit 0 |
| 5 | `python -m pytest tests/test/test_usage_migration_v8.py tests/test/test_usage_ledger.py tests/test/test_pricing_catalog.py tests/test/test_budget_guard.py tests/test/test_provider_circuit.py -q` (cwd `services/agent-orchestrator`, combined 5 oracle files) | `run_call_03_mUqvP8zcPHhsehh50Kqt4021` (4.99s) | **82 passed / 82 total**, exit 0 |
| 6 | `python -m ruff check app tests` (cwd `services/agent-orchestrator`) | shell exit 0 | `All checks passed!` |
| 7 | `python scripts/check_layers.py` (cwd repo root) | shell exit 0 | `check_layers: OK — 186 file(s) scanned, imports clean` |

## Acceptance map (18 rows)

`qa/acceptance-map.json`: all 18 rows (`F-096-AC-1`..`F-098-AC-18`) re-verified on
`cd7dfff2f`; every mapped `test_name` is inside the 82-test receipt
`run_call_03_mUqvP8zcPHhsehh50Kqt4021` and passed. All 18 rows are `status: pass`; their
`evidence` cites `run_call_03_mUqvP8zcPHhsehh50Kqt4021` (revision `cd7dfff2f`, 82/82,
8 committed closure oracles), and the AC-4 / AC-10 / AC-11 rows also name the newly
committed closure tests (SEC-M029-C2, B3, B1/SEC-M029-C3, B4).

## Security / closure gates (committed oracles, all green in receipt #5)

- **SEC-M029-01 (B4→B3, oversized provider usage ints)** —
  `test_sec_m029_01_oversized_provider_usage_is_clamped_and_cap_does_not_fail_open`
  (`test_usage_ledger.py`): `UsageLedger.record` clamps counts to `[0, INT64_MAX]`; a
  `10**30` usage stores 1 clamped row (no OverflowError, no lost row) and the run token
  cap blocks the next call.
- **SEC-M029-02 (B2→B4, unbounded `models.cooldown_seconds`)** —
  `test_sec_m029_02_huge_cooldown_is_clamped_and_never_overflows`
  (`test_provider_circuit.py`): `clamp_cooldown` caps accepted values at 86400s;
  `record_failure(p, 10**400)` never raises, breaker open for 1 day and end-to-end
  fallback works. Residual non-blocking note: write-time upper domain stays unbounded
  (clamp-at-use remediation).
- **SEC-M029-C1 (budget gate at every adapter call)** —
  `test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop` and
  `test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds`
  (`test_budget_guard.py`): round 1, later rounds and the final chat all pass
  `_check_usage_budget`; over-cap raises `BudgetExceeded` with 0 provider requests and 0
  new rows.
- **SEC-M029-C2 (aggregate overflow)** —
  `test_sec_m029_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks`
  (`test_usage_ledger.py`): two calls reporting `2**63` store two `INT64_MAX` rows;
  `/usage/summary` and `/usage/budget?run_id=…` answer 200 with
  `tokens_in = 2*INT64_MAX` / `spent.tokens = 2*(INT64_MAX+1)`; with a 1000-token cap
  `remaining.tokens == 0` and the next step raises `BudgetExceeded` with 0 new requests
  and 0 new rows. `summary`/`spent_totals` aggregate in Python; no SQLite `SUM(` in
  `app/llm/usage.py`.
- **B1 / SEC-M029-C3 (scope ladder)** —
  `test_sec_m029_c3_project_scope_cap_is_enforced_by_runtime` (`test_budget_guard.py`):
  `usage.budget.max_tokens_per_run = 0` at `project` scope blocks a runtime with
  `project_id="P95"` (`BudgetExceeded`, 0 requests, 0 rows); `/usage/budget?run_id=…`
  reports `limits.max_tokens_per_run == 0`.
- **B3 (`spent_totals` with mixed priced/unpriced rows)** —
  `test_ac10_spent_cost_sums_priced_rows_when_an_unpriced_row_is_present`
  (`test_usage_ledger.py`): `spent_tokens == 200`, `spent_cost` equals the priced-row sum,
  and `/usage/budget?run_id=…` exposes the same cost.
- **B4 (`/usage/budget` contract)** —
  `test_ac11_budget_route_without_run_id_and_with_unpriced_cost` (`test_budget_guard.py`):
  no `run_id` → `spent: null`, `remaining: null` with limits; unpriced-only run →
  `spent.tokens == 50`, `spent.cost_usd: null`, `remaining.tokens == 950`,
  `remaining.cost_usd: null`.
- Non-blocking product-owner notes from code review remain: R1 (round-1 estimate gap when
  a cap sits between attempt charge and tool-defs charge) and R2 (cost-remaining contract
  for mixed priced/unpriced runs).

## Opt-in back-compat / golden / dependencies

- **AC-6** (`test_ac6_default_contract_surface_unchanged_and_golden_payload_zero_diff`,
  `test_ac6_legacy_runtime_without_settings_never_touches_the_ledger`) and **AC-12**
  (`test_ac12_null_budget_defaults_keep_baseline_behaviour_and_add_no_schema`) pass in
  `run_call_03_mUqvP8zcPHhsehh50Kqt4021`: golden payload diff 0, legacy runtime without
  settings never touches the ledger, null-budget defaults change no payload and add no
  schema object.
- **No new runtime dependency:** `pyproject.toml` is untouched in the source candidate;
  AC-18's dependency pin passes in receipt #5.

## Files changed by QA wave 2 (this rework pass)

- `services/agent-orchestrator/tests/test/test_usage_ledger.py` — +2 committed closure
  oracles (SEC-M029-C2, B3).
- `services/agent-orchestrator/tests/test/test_budget_guard.py` — +2 committed closure
  oracles (B1/SEC-M029-C3, B4).
- `docs/modules/M-029-model-usage/qa/acceptance-map.json` — evidence refreshed to
  `run_call_03_mUqvP8zcPHhsehh50Kqt4021` (82/82) and closure-test notes on AC-4/AC-10/AC-11.
- `docs/modules/M-029-model-usage/qa/07-qa-report-w2.md` — this report.

No production source, no `docs/intel/_gates.json`, no `docs/JOURNAL.md`, no other module
edited.
