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
F-098-AC-13..AC-18) and all three assigned security closure gates
(SEC-M029-01, SEC-M029-02, SEC-M029-C1) are green on validation revision
`cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2` (HEAD, "chore(M-029): declare white-box gate
scope").

Production source and tests are unchanged since `443248ebb8a89b2d78dcd74f667d759650a9cb9f`
("chore(candidate): M-029 validation candidate"): `git diff --stat 443248ebb..cd7dfff2f`
touches only `docs/intel/_gates.json` (white-box scope declaration), the M-029 `_state.md`,
`qa/acceptance-map.json` and the previous wave-2 report. The battery was re-executed fresh
on `cd7dfff2f` and matches the rework results: 78/78 oracle tests, 108/108 regression pin
tests, ruff clean, `check_layers` clean.

History: the wave-2 pass on `897af933f` returned **Changes-requested** for one red closure
oracle, SEC-M029-C1 (run-level `usage.budget.*` cap not checked before tool-round adapter
calls). The developer rework at `443248ebb` fixed SEC-M029-C1 and also SEC-M029-C2,
B1/SEC-M029-C3 and B3/B4; the previously red closure oracles now pass in the 78-test oracle
group, and the additional fixes were confirmed with 4/4 executed scratch repros (C2, B1/C3,
B3, B4) plus code inspection.

QA did not modify production source, `docs/intel/_gates.json`, `docs/JOURNAL.md` or any
other module.

## Environment and commands (revision `cd7dfff2f`)

- Validation revision: `cd7dfff2fddf88606a6387a8b752bb15ee9bf1c2` (HEAD).
- Python 3.12.3; no network/model calls (scripted `urllib.request.urlopen`).
- cwd `services/agent-orchestrator` for pytest and ruff; cwd repo root for `check_layers.py`.

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_usage_migration_v8.py tests/test/test_usage_ledger.py tests/test/test_pricing_catalog.py tests/test/test_budget_guard.py tests/test/test_provider_circuit.py -q` | `run_call_00_SKxoEjh6xwvggwGfez2Z7351` (fresh run on `cd7dfff2f`, 4.65s) | **78 passed / 78 total**, exit 0 |
| 2 | `python -m pytest tests/test/test_migration_ladder_projects.py tests/test/test_agent_profiles.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_prompt_templates.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_grounding_guard.py tests/test/test_vision_policy_budget.py tests/test/test_context_compression.py -q` | `run_call_01_SyNtjlYwt5R4csAyfv200710` (fresh run on `cd7dfff2f`, 36.64s) | **108 passed / 108 total**, exit 0 |
| 3 | `python -m ruff check app tests` (cwd `services/agent-orchestrator`) | shell exit 0 | `All checks passed!` |
| 4 | `python scripts/check_layers.py` (cwd repo root) | shell exit 0 | `check_layers: OK — 186 file(s) scanned, imports clean` |
| 5 | Scratch repro oracles for C2/B1-C3/B3/B4 (`test_w2_repro.py` in session scratch, not committed; cwd session scratch dir with service tests dir on `sys.path`); app/ and tests/ identical between `443248ebb` and `cd7dfff2f` | `run_call_00_ET_98KhXNQ4NW1uh1MziExV1619` (4 passed in 1.04s) | **4 passed / 4**, exit 0 |

Command #1 composition: 74 original AC oracle tests + 4 SEC closure oracles
(`test_sec_m029_01_*` in `test_usage_ledger.py`, `test_sec_m029_02_*` in
`test_provider_circuit.py`, `test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop`
and `test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds` in
`test_budget_guard.py`). All 78 pass.

## Acceptance map (18 rows)

`qa/acceptance-map.json`: all 18 rows (`F-096-AC-1`..`F-098-AC-18`) re-verified on
`cd7dfff2f`; every mapped `test_name` is inside the 78-test receipt
`run_call_00_SKxoEjh6xwvggwGfez2Z7351` and passed. All 18 rows are `status: pass` and their
`evidence` now cites `run_call_00_SKxoEjh6xwvggwGfez2Z7351` (revision `cd7dfff2f`), keeping
the earlier receipts as history.

## Security closure gates

- **SEC-M029-01 (B4→B3, oversized provider usage ints) — PASS.** Closure oracle
  `test_sec_m029_01_oversized_provider_usage_is_clamped_and_cap_does_not_fail_open`
  (`tests/test/test_usage_ledger.py`) passes in `run_call_00_SKxoEjh6xwvggwGfez2Z7351`:
  `UsageLedger.record` clamps `tokens_in`/`tokens_out`/`latency_ms` to `[0, INT64_MAX]`
  via `_bound_int`; a `10**30` provider value stores 1 clamped row (no OverflowError, no
  lost row) and the run token cap blocks the next call (0 requests, 0 new rows).
- **SEC-M029-02 (B2→B4, unbounded `models.cooldown_seconds`) — PASS.** Closure oracle
  `test_sec_m029_02_huge_cooldown_is_clamped_and_never_overflows`
  (`tests/test/test_provider_circuit.py`) passes in `run_call_00_SKxoEjh6xwvggwGfez2Z7351`:
  `clamp_cooldown` caps any accepted value at `MAX_COOLDOWN_SECONDS = 86400`;
  `record_failure(p, 10**400)` never raises, the breaker stays open for 1 day and the
  end-to-end factory path falls back to the secondary provider. Remediation chosen is
  clamp-at-use; the key's write-time upper domain stays unbounded (non-blocking residual
  note for the product owner).
- **SEC-M029-C1 (budget gate at every adapter call) — PASS.** Both closure oracles
  (`test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop`,
  `test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds`) pass in
  `run_call_00_SKxoEjh6xwvggwGfez2Z7351`. `_complete_with_tools` gates round 1, every later
  round and the final chat through `_check_usage_budget`, raising `BudgetExceeded` with 0
  provider requests and 0 new `llm_usage` rows.

## Developer rework fixes confirmed

- **SEC-M029-C2 (aggregate overflow) — PASS** (scratch oracle
  `test_c2_two_int64_clamped_rows_keep_summary_budget_200_and_guard_blocks`,
  `run_call_00_ET_98KhXNQ4NW1uh1MziExV1619`): two provider calls returning `2**63` write
  two `INT64_MAX` rows; `GET /usage/summary` and `GET /usage/budget?run_id=…` return 200
  with Python-int aggregates (`tokens_in = 2*INT64_MAX`, `spent.tokens = 2*(INT64_MAX+1)`);
  after setting a 1000-token cap the next step raises `BudgetExceeded` with 0 new
  requests and 0 new rows. `summary`/`spent_totals` aggregate in Python; no SQLite `SUM(`
  remains in `app/llm/usage.py`.
- **B1 / SEC-M029-C3 (scope ladder) — PASS** (scratch oracle
  `test_b1_project_scope_cap_is_enforced_by_runtime`): a `usage.budget.max_tokens_per_run
  = 0` written at `project` scope blocks a runtime with `project_id="P95"`
  (`BudgetExceeded`, 0 requests, 0 rows) and `/usage/budget?run_id=…` reports
  `limits.max_tokens_per_run == 0`.
- **B3 / B4 (`/usage/budget` contract) — PASS** (scratch oracles
  `test_b3_priced_rows_sum_when_unpriced_row_also_present`,
  `test_b4_budget_route_contract_without_run_and_unpriced_cost`): a run with priced rows
  plus an unpriced token-bearing row reports `spent.cost_usd` as the priced-row sum;
  `/usage/budget` without `run_id` returns `spent: null`, `remaining: null` with limits;
  a run with only unpriced token rows returns `spent.tokens == 50`, `spent.cost_usd: null`,
  `remaining.tokens == 950`, `remaining.cost_usd: null`.
- Code review suggestions R1/R2 remain non-blocking notes for the product owner (round-1
  estimate gap when cap sits between attempt charge and tool-defs charge; cost remaining
  contract for mixed priced/unpriced runs).

## Opt-in back-compat / golden / dependencies

- **AC-6** (`test_ac6_default_contract_surface_unchanged_and_golden_payload_zero_diff`,
  `test_ac6_legacy_runtime_without_settings_never_touches_the_ledger`) and **AC-12**
  (`test_ac12_null_budget_defaults_keep_baseline_behaviour_and_add_no_schema`) pass in
  `run_call_00_SKxoEjh6xwvggwGfez2Z7351`: golden payload diff 0, legacy runtime without
  settings never touches the ledger, null-budget defaults change no payload and add no
  schema object.
- **No new runtime dependency:** `pyproject.toml` is untouched between the source
  candidate and `cd7dfff2f`; AC-18's dependency pin passes in
  `run_call_00_SKxoEjh6xwvggwGfez2Z7351`.
- 11 pin-updated regression files green: 108/108 in
  `run_call_01_SyNtjlYwt5R4csAyfv200710`.

## Files changed by QA wave 2 (this pass)

- `docs/modules/M-029-model-usage/qa/07-qa-report-w2.md` — fresh report (verdict Pass,
  revision `cd7dfff2f`).
- `docs/modules/M-029-model-usage/qa/acceptance-map.json` — evidence refreshed to receipt
  `run_call_00_SKxoEjh6xwvggwGfez2Z7351` on revision `cd7dfff2f` (18 rows, all `pass`).

No production source, no `docs/intel/_gates.json`, no `docs/JOURNAL.md`, no other module
edited. (The 4 SEC closure oracles were added in the prior wave-2 attempt and are already
committed in the source candidate.)
