# Dev Wave 1 — M-029 / F-126 Usage & Cost Ledger by Routing Tier
## Work orders delivered
- WO-f126-tier-cost-ledger → `partial`: S1–S5 delivered in `app/llm/usage.py` to the design contract; 20/21 F-126 oracles + all existing M-029 pins green; 1 QA-owned oracle red on its own keying defect (Open risks).
## Files changed
- `services/agent-orchestrator/app/llm/usage.py` — `DEFAULT_TIER`/`normalize_tier` (`:44,74`); trailing `tier: str | None = None` on `UsageRow` (`:106`) and `CallContext` (`:118`), copied by `LedgeredClient._record` (`:699`); `_has_tier_column` PRAGMA probe (`:121`); `UsageLedger.record` 16-column INSERT with `normalize_tier(row.tier)` when `tier` exists else the 15-column one, failure path unchanged; `RoleModelStats` (`:264`) + `role_model_stats` (`:280`) — one SELECT, `_filters` + verbatim `tier = ?`, Python int sums, `Decimal` `cost_for`, sorted `(role, model)`, normalised `tiers`; `__all__` +4.
- Untouched: `migrations.py` (`SCHEMA_VERSION = 9`), `pricing_catalog.py`, `usage_router.py`, `runtime.py`, `factory.py`, QA tests. Working tree on `main`: only `usage.py` modified (+197/−22).
## Tests owed
- cwd `services/agent-orchestrator`: `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` (receipt `run_call_00_3NizGGGPUWutSBj0vMkh3200`) → **82 passed, 1 failed** (pre-implementation red: 4 passed / 17 failed on missing seams).
- Red: `test_usage_tier_ledger.py::test_ac22_unpriced_and_zero_token_boundaries:886` — oracle keying defect (Open risks). Green: AC-19 5/5, AC-20 3/3, AC-21 4/4, AC-22 2/3, AC-23 3/3, AC-24 3/3, all existing `test_usage_ledger`/`test_budget_guard`/`test_usage_migration_v8`.
- `pytest tests/test/test_pricing_catalog.py tests/test/test_provider_circuit.py -q` → 20 passed (receipt `run_call_01_vhMJrXh4DL25aXYwS5Z87899`).
## Build, lint and typecheck ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`; `python scripts/check_layers.py` (root) → exit 0, `check_layers: OK — 207 file(s) scanned, imports clean`; build/typecheck N/A (Python service, no separate gate).
## Data and contract changes
- `expand` only: additive `tier` field/param and dual-shape INSERT; no persisted column shipped (`migrations.py` untouched; S6 DDL declared for M-002/F-106, `DEFAULT 'unassigned'` keeps a reverted 15-column INSERT lossless). Rollback: revert `app/llm/usage.py` alone.
## Method
Design plan `design/00-design-plan.md` §Method: regex fullmatch normalisation, per-call `PRAGMA table_info` probe, single-pass Python int sums + `Decimal` `cost_for`; rejected SQL `GROUP BY`/`SUM`, rollup table, unconditional 16-column INSERT.
## Open risks
- `test_ac22_unpriced_and_zero_token_boundaries` (`tests/test/test_usage_tier_ledger.py:883`) keys `{e["role"]: e}` while seeding roles with two models (`mixed`, `zero`, `priced-plus-unpriced-zero`); under AC-21/BR-10/S5 (one entry per `(role, model)`) the dict collapses each pair (calls 1 ≠ 2). QA must key by `(role, model)` and assert per pair; QA test left unmodified (owner: qa-engineer).
- assumption: `tiers` breakdown normalises stored labels on read while the `tier` filter binds verbatim — per S4/S5; owner solution-designer can overturn.
