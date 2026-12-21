---
stage: engineering-backend-developer-wave-1
module: M-029
wave: 1
verdict: Pass
---
# Wave 1 — WO-m029-usage-cost-control (F-096 → F-097 → F-098)

## Work orders delivered
- WO-m029-usage-cost-control → **implemented** (F-096, F-097, F-098); re-validated after QA oracle rework.

## Files changed
- NEW: `app/llm/usage.py`, `app/models/pricing_catalog.py`, `app/llm/circuit_breaker.py`, `app/api/usage_router.py`.
- EDIT: `app/storage/migrations.py` (single `_v8_*` step, §E verbatim, `SCHEMA_VERSION=8`), `app/llm/adapter.py` (`LLMUsage`, `parse_usage`, `ProviderUnavailable`, reply `usage`/`latency_ms`, `last_reply`, `provider_id`/`model`), `app/llm/factory.py` (`clock`/`breaker`, ledgered clients, paired `FallbackClient` + cooldown, `runtime_for(run_id, max_retries)`), `app/agents/runtime.py` (`BudgetExceeded`, run budget guard, `bind_context`, `run_id`, ledger wrap), `app/settings/registry.py` (`USAGE_SETTING_KEYS`, finite+min number validation, nullable numeric), `app/api/server.py` (`SHIPPED_SETTING_KEYS`, `usage_router` behind the gate).
- Pin updates: the 10 WO files + `test_context_compression.py` (SHIPPED_SETTING_KEYS exact set).

## Tests owed (QA wave 1)
- 5 oracle files (`test_usage_migration_v8`, `test_usage_ledger`, `test_pricing_catalog`, `test_budget_guard`, `test_provider_circuit`), cwd `services/agent-orchestrator`: **74 passed / 74, exit 0** (receipt `run_call_02_U5yciwnP0gIqpISPyejD7666`) after QA realigned the oracle support constants, cost expectation and settings route.
- 11 pin-updated files + 5 oracle files: **182 passed / 182, exit 0** (receipt `run_call_00_8XTnu0vve0QiRKY7FYaI7159`, 45.62s).

## Build, lint and typecheck you ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!".
- `python scripts/check_layers.py` (cwd `.`) → exit 0, "check_layers: OK — 186 file(s) scanned, imports clean".
- `scripts/test-all.ps1` not runnable in this seat (runner scope parser refuses the powershell wrapper); QA owns the module acceptance gate.

## Data and contract changes
- Single v7→v8 step (`_V8_DDL` = §E; `idx_runs_case_created` skipped only on a ladder-only DB without `execution_runs`); rollback = transactional `BEGIN IMMEDIATE`, leaves `user_version=7`. No other persisted shape changed.
- Settings: `usage.budget.max_tokens_per_run` (int, null), `usage.budget.max_cost_usd_per_run` (number, null), `models.cooldown_seconds` (int, 60, min 0) in `SHIPPED_SETTING_KEYS` only; `DEFAULT_SETTING_KEYS` stays `()`.
- SEC-M029-01: `llm_usage` counts clamped to int64 before INSERT. SEC-M029-02: cooldown clamped to one day in `circuit_breaker.clamp_cooldown`.

## Method
Design plan: sequential F-096→F-097→F-098, contract-exact to §Seams and AC-1..AC-18; `LedgeredClient` writes one row per runtime-bound call; cost derived at read time with Decimal; breaker in memory only.

## Open risks
- None blocking. The earlier QA-owned oracle defects (ROLES, cost expectation, settings route) are resolved in QA's rework and re-run green above.
- `scripts/test-all.ps1` (repository-wide gate) stays with the test/QA seat, outside this seat's runner grant.
