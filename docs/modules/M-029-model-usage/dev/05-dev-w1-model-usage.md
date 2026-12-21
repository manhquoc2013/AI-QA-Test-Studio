---
stage: engineering-backend-developer-wave-1
module: M-029
wave: 1
verdict: Pass
---
# Wave 1 — WO-m029-usage-cost-control (F-096 → F-097 → F-098)

## Work orders delivered
- WO-m029-usage-cost-control → **implemented**; wave-2 review findings fixed (SEC-M029-C1/C2/C3, code-review B1/B3/B4).

## Files changed
- NEW: `app/llm/usage.py`, `app/models/pricing_catalog.py`, `app/llm/circuit_breaker.py`, `app/api/usage_router.py`.
- EDIT: `app/storage/migrations.py` (single `_v8_*` step, §E verbatim, `SCHEMA_VERSION=8`), `app/llm/adapter.py` (`LLMUsage`, `parse_usage`, `ProviderUnavailable`, reply `usage`/`latency_ms`, `last_reply`, `provider_id`/`model`), `app/llm/factory.py` (`clock`/`breaker`, ledgered clients, paired `FallbackClient` + cooldown, `runtime_for(run_id, max_retries)`), `app/agents/runtime.py` (run budget gate, `BudgetExceeded`, `bind_context`, `run_id`, ledger wrap), `app/settings/registry.py` (`USAGE_SETTING_KEYS`, finite+min number validation, nullable numeric), `app/api/server.py` (`SHIPPED_SETTING_KEYS`, `usage_router` behind the gate).
- Pin updates: the 10 WO files + `test_context_compression.py`.

## Wave-2 fixes (what changed and why)
- **SEC-M029-C1 / B2:** `_complete_with_tools` now calls `_check_usage_budget` before every `reply_with`: round 1 with the attempt charge, rounds 2+ with that round's added prompt (`_charge_tool_round` now returns the charge), final chat with pending prompt + answer ceiling; raises `BudgetExceeded` with 0 provider requests / 0 new rows; duplicate FAILED `StepRecord` suppressed.
- **SEC-M029-C2:** `summary` and `spent_totals` aggregate in Python over int64-clamped rows (no SQLite `SUM`), so two near-`INT64_MAX` rows cannot overflow.
- **B1 / SEC-M029-C3:** `read_usage_settings` resolves down the M-015 ladder (`project_id`/`workspace_id`, `normalize_workspace_id`); runtime uses `_scope_ids()`; `/usage/budget` accepts `project_id`/`workspace_id` and derives them from `run_id` when absent.
- **B3/B4:** `spent_totals` sums priced rows, skips unpriced token-bearing rows, returns `None` only when no priced cost exists; `/usage/budget` returns `spent`/`remaining` `null` without `run_id`, and `cost_usd` `null` for both when spent cost is unknown. Out-of-run spend cost now priced from the bound model (OD-7 edge).

## Tests owed (QA wave 1/2)
- 5 oracle files (`test_usage_migration_v8`, `test_usage_ledger`, `test_pricing_catalog`, `test_budget_guard`, `test_provider_circuit`), cwd `services/agent-orchestrator`: **78 passed / 78, exit 0** (receipt `run_call_00_EsFbVb52TKeFnCckBTK03847`), incl. 4 new SEC closure oracles.
- 11 pin-updated files + 5 oracle files: **186 passed / 186, exit 0** (receipt `run_call_01_BrKAfahPDXZThBruudun1991`, 49.75s).
- Regression slice (tool-round charge, llm factory, mcp policy/tool calling, agent profiles, context compression): **81 passed / 81, exit 0** (receipt `run_call_01_VBVKUnM7cb78OicV8gNi5949`).

## Build, lint and typecheck you ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!".
- `python scripts/check_layers.py` (cwd `.`) → exit 0, "check_layers: OK — 186 file(s) scanned, imports clean".
- `scripts/test-all.ps1` not runnable in this seat (runner scope parser refuses the powershell wrapper); QA owns the module acceptance gate.

## Data and contract changes
- Single v7→v8 step (§E verbatim; `idx_runs_case_created` skipped only on a ladder-only DB without `execution_runs`); rollback = transactional `BEGIN IMMEDIATE`, `user_version=7`.
- Settings: `usage.budget.max_tokens_per_run` (int, null), `usage.budget.max_cost_usd_per_run` (number, null), `models.cooldown_seconds` (int, 60, min 0) in `SHIPPED_SETTING_KEYS` only; `DEFAULT_SETTING_KEYS` stays `()`.
- SEC-M029-01: counts clamped to int64 before INSERT. SEC-M029-02: cooldown clamped to one day.

## Method
Design plan: sequential F-096→F-097→F-098; `LedgeredClient` one row per runtime-bound call; cost at read time with Decimal; breaker in memory only; budget gate at every adapter call including tool rounds.

## Open risks
- Aggregate sums are Python ints by design (arbitrary precision); no SQLite `SUM` remains on `llm_usage`.
- `scripts/test-all.ps1` (repository-wide gate) stays with the test/QA seat, outside this seat's runner grant.
