---
module: M-029
feature-name: Model Usage & Cost Control
stage: engineering-qa-engineer-wave-2
verdict: Pass
date: 2026-12-21
revision: 443248ebb8a89b2d78dcd74f667d759650a9cb9f
source-revision: 443248ebb8a89b2d78dcd74f667d759650a9cb9f
criteria: 18
passed: 18
failed: 0
security_closure_passed: 3
security_closure_failed: 0
---

# QA Wave 2 Validation Report (rework re-validation) — M-029 "Model Usage & Cost Control"

## Verdict

**Pass.** All 18 acceptance criteria (F-096-AC-1..AC-6, F-097-AC-7..AC-12,
F-098-AC-13..AC-18) and all three assigned security closure gates
(SEC-M029-01, SEC-M029-02, SEC-M029-C1) are green on validation revision
`443248ebb8a89b2d78dcd74f667d759650a9cb9f` (HEAD, "chore(candidate): M-029 validation
candidate").

The previous wave-2 pass on revision `897af933f` returned **Changes-requested** for one
red closure oracle, SEC-M029-C1 (run-level `usage.budget.*` cap not checked before
tool-round adapter calls). The developer rework fixes it (and SEC-M029-C2, B1/SEC-M029-C3,
B3/B4); the two closure oracles that were red now pass in the same 78-test oracle group
(`run_call_00_LTNa1rp5FQkclR2wmWFY5826`), and no unrelated oracle regressed. The
developer's additional fixes (C2, B1/C3, B3/B4) were confirmed against their closure
scenarios with real runs (4/4 scratch repros, `run_call_00_ET_98KhXNQ4NW1uh1MziExV1619`)
plus code inspection; QA added no further repo edits beyond `qa/` artifacts and the
existing SEC closure oracles.

QA did not modify production source, `docs/intel/_gates.json`, `docs/JOURNAL.md` or any
other module.

## Environment and commands

- Validation revision: `443248ebb8a89b2d78dcd74f667d759650a9cb9f` (HEAD).
- Python 3.12.3; no network/model calls (scripted `urllib.request.urlopen`).
- cwd `services/agent-orchestrator` for pytest and ruff; cwd repo root for `check_layers.py`.

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_usage_migration_v8.py tests/test/test_usage_ledger.py tests/test/test_pricing_catalog.py tests/test/test_budget_guard.py tests/test/test_provider_circuit.py -q` | `run_call_00_LTNa1rp5FQkclR2wmWFY5826` (fresh run, 5.48s) | **78 passed / 78 total**, exit 0 |
| 2 | `python -m pytest tests/test/test_migration_ladder_projects.py tests/test/test_agent_profiles.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_prompt_templates.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_grounding_guard.py tests/test/test_vision_policy_budget.py tests/test/test_context_compression.py -q` | `run_call_01_a4JaP8jTwvOmv00CHfLr8544` (40.44s) | **108 passed / 108 total**, exit 0 |
| 3 | `python -m ruff check app tests` (cwd `services/agent-orchestrator`) | shell exit 0 | `All checks passed!` |
| 4 | `python scripts/check_layers.py` (cwd repo root) | shell exit 0 | `check_layers: OK — 186 file(s) scanned, imports clean` |
| 5 | Scratch repro oracles for C2/B1-C3/B3/B4 (`test_w2_repro.py` in session scratch, not committed; cwd session scratch dir with service tests dir on `sys.path`) | `run_call_00_ET_98KhXNQ4NW1uh1MziExV1619` (fresh run, 1.04s) | **4 passed / 4**, exit 0 |

Command #1 split: 74 original AC oracle tests + 4 SEC closure oracles (`test_sec_m029_01_*` in
`test_usage_ledger.py`, `test_sec_m029_02_*` in `test_provider_circuit.py`,
`test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop` and
`test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds` in `test_budget_guard.py`).
All 78 pass.

## Acceptance map (18 rows)

`qa/acceptance-map.json`: all 18 rows (`F-096-AC-1`..`F-098-AC-18`) re-verified on revision
`443248ebb`; every mapped `test_name` passed in receipt
`run_call_00_LTNa1rp5FQkclR2wmWFY5826`. All 18 rows are `status: pass` and their `evidence`
now cites the rework receipt (earlier wave-1/wave-2 receipts retained as history).

## Developer fix verification

- **SEC-M029-C1 (tool-round budget gate) — PASS.** `test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop`
  and `test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds` pass in
  `run_call_00_LTNa1rp5FQkclR2wmWFY5826` (previously `DID NOT RAISE BudgetExceeded`).
  Code: `_complete_with_tools` now calls `_check_usage_budget` before round 1 (attempt +
  tool-defs charge), before each later round (added prompt) and before the final chat
  (pending prompt + ceiling, `exclude_memory=final_charge`), raising `BudgetExceeded` with
  0 provider requests and 0 new `llm_usage` rows; `_charge_tool_round` returns its charge
  so the profile budget check is unchanged.
- **SEC-M029-C2 (aggregate overflow) — PASS (scratch oracle `test_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks`, `run_call_00_ET_98KhXNQ4NW1uh1MziExV1619`).**
  Two provider calls reporting `2**63` write two `INT64_MAX` rows; `GET /usage/summary` and
  `GET /usage/budget?run_id=…` return 200 with Python-int aggregates
  (`tokens_in = 2*INT64_MAX`, `spent.tokens = 2*(INT64_MAX+1)`), and after setting a
  1000-token cap the next step raises `BudgetExceeded` with 0 new provider requests and 0
  new rows. Code: `summary` and `spent_totals` aggregate in Python; no `SUM(` remains in
  `app/llm/usage.py`.
- **B1 / SEC-M029-C3 (scope ladder) — PASS (scratch oracle `test_b1_project_scope_cap_is_enforced_by_runtime`).**
  A `usage.budget.max_tokens_per_run = 0` written at `project` scope blocks a runtime with
  `project_id="P95"`: `BudgetExceeded`, 0 provider requests, 0 rows; `/usage/budget?run_id=…`
  reports `limits.max_tokens_per_run == 0`. Code: `read_usage_settings` resolves the
  global → workspace → project ladder; `AgentRuntime._scope_ids()` derives project/workspace;
  `usage_router` derives scope from `run_id`.
- **B3 / B4 (`/usage/budget` contract) — PASS (scratch oracles `test_b3_priced_rows_sum_when_unpriced_row_also_present`, `test_b4_budget_route_contract_without_run_and_unpriced_cost`).**
  A run with priced rows plus an unpriced token-bearing row reports `spent.cost_usd` equal
  to the priced-row sum (not 0); `/usage/budget` without `run_id` returns `spent: null`,
  `remaining: null` with limits; a run with only unpriced token rows returns
  `spent.tokens == 50`, `spent.cost_usd: null`, `remaining.tokens == 950`,
  `remaining.cost_usd: null`.

## Security closure checks (carried forward)

### SEC-M029-01 (B4→B3, oversized provider usage ints) — PASS

`test_sec_m029_01_oversized_provider_usage_is_clamped_and_cap_does_not_fail_open` in
`tests/test/test_usage_ledger.py` passes (`run_call_00_LTNa1rp5FQkclR2wmWFY5826`).
`UsageLedger.record` clamps `tokens_in`/`tokens_out`/`latency_ms` to `[0, INT64_MAX]` via
`_bound_int`; a direct `10**30` record stores 1 row with `INT64_MAX` (no OverflowError, no
lost row) and the run token cap blocks the next call. Residual two-row aggregate overflow
was SEC-M029-C2, closed above.

### SEC-M029-02 (B2→B4, unbounded `models.cooldown_seconds`) — PASS

`test_sec_m029_02_huge_cooldown_is_clamped_and_never_overflows` in
`tests/test/test_provider_circuit.py` passes (`run_call_00_LTNa1rp5FQkclR2wmWFY5826`).
`clamp_cooldown` caps any accepted value at `MAX_COOLDOWN_SECONDS = 86400`;
`record_failure(p, 10**400)` never raises, the breaker stays open for 1 day (still skipped
at 86399s, half-open at 86401s), and the factory end-to-end path with the huge setting
falls back to the secondary provider. Remediation chosen is clamp-at-use; the key's
write-time upper domain stays unbounded (non-blocking residual note for the product
owner).

### SEC-M029-C1 (budget gate at every adapter call) — PASS

See "Developer fix verification": both closure oracles are green in
`run_call_00_LTNa1rp5FQkclR2wmWFY5826`.

## Opt-in back-compat / golden / dependencies

- **AC-6** (`test_ac6_default_contract_surface_unchanged_and_golden_payload_zero_diff`,
  `test_ac6_legacy_runtime_without_settings_never_touches_the_ledger`) and **AC-12**
  (`test_ac12_null_budget_defaults_keep_baseline_behaviour_and_add_no_schema`) pass in
  `run_call_00_LTNa1rp5FQkclR2wmWFY5826`: golden payload diff 0, legacy runtime without
  settings never touches the ledger, null-budget defaults change no payload and add no
  schema object.
- **No new runtime dependency:** `pyproject.toml` is untouched in the candidate revision
  (`git show --stat HEAD` shows no `pyproject.toml`); AC-18's dependency pin passes in
  `run_call_00_LTNa1rp5FQkclR2wmWFY5826`.
- The 11 pin-updated regression files that share the schema/settings pins are green:
  108/108 in `run_call_01_a4JaP8jTwvOmv00CHfLr8544`.

## Files changed by QA wave 2 (this rework pass)

- `docs/modules/M-029-model-usage/qa/acceptance-map.json` — evidence refreshed to the
  rework receipt `run_call_00_LTNa1rp5FQkclR2wmWFY5826` (18 rows, all `pass`).
- `docs/modules/M-029-model-usage/qa/07-qa-report-w2.md` — this report (verdict Pass).
- (From the prior pass, already in the candidate commit: the 4 SEC closure oracles in
  `tests/test/test_usage_ledger.py`, `tests/test/test_provider_circuit.py`,
  `tests/test/test_budget_guard.py`.)
