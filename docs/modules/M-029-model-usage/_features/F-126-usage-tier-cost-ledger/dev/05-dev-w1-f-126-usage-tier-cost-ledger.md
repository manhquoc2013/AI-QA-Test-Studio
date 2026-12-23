# Dev Wave-1 — F-126 Usage & Cost Ledger by Routing Tier (replan round 1)
## Work orders delivered
- WO-f126-tier-cost-ledger → `implemented` (landed in `d2e8c45dc`; baseline re-verified at HEAD `ee4ef9f85`, no code edit this round): S1–S5 match the design plan; S6 DDL declared for M-002/F-106 (OD-8, `migrations.py` untouched, still `SCHEMA_VERSION = 10`).
## Files changed
- None this round (`git status --porcelain` and `git diff HEAD` are empty for `services/agent-orchestrator/app/llm/usage.py` and `tests/test/test_usage_tier_ledger.py`). Landed surface in `app/llm/usage.py`: `DEFAULT_TIER` (`:44`), `normalize_tier` (`:74-86`), `UsageRow.tier` (`:106`), `CallContext.tier` (`:118`), `_has_tier_column` (`:121-138`), 16/15-column `UsageLedger.record` (`:148-185`), `RoleModelStats` (`:264-277`), `role_model_stats` (`:280-379`), `LedgeredClient._record` tier pass (`:699`), `__all__` +4 (`:704-723`).
- Untouched: `migrations.py`, `pricing_catalog.py`, `usage_router.py`, `runtime.py`, `factory.py`, QA tests.
## Tests owed
- cwd `services/agent-orchestrator`: `pytest tests/test/test_usage_tier_ledger.py tests/test/test_usage_ledger.py tests/test/test_budget_guard.py tests/test/test_usage_migration_v8.py -q` → exit 0, **83 passed / 0 failed** (5.58s), receipt `run_call_00_ho1JYkgAUV06AX2Ir6AV7529`; covers AC-19..AC-24 (21 oracle cases + 12 reused) with QA tests unmodified (red baseline from QA record: 4 passed / 17 failed, receipt `run_call_00_7O8kBneSwkj5uMWwvjgS0505`).
- cwd `services/agent-orchestrator`: `pytest tests/test/test_pricing_catalog.py -q` → exit 0, **7 passed** (1.01s, AC-22 reused entry), receipt `run_call_00_93a44QcBCCyqzzKcYcDl3857`.
## Build, lint and typecheck ran
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, `All checks passed!`.
- `python scripts/check_layers.py` (root) → exit 0, `check_layers: OK — 207 file(s) scanned, imports clean`.
- Build/typecheck: N/A (Python service, no separate gate in the brief).
## Data and contract changes
- expand step only: additive `tier` field + dual-shape 16/15-column INSERT; no persisted schema change owned by F-126 (`migrations.py` untouched; S6 DDL + index declared for M-002/F-106's next additive step). Rollback: revert `app/llm/usage.py`; a DB carrying `tier DEFAULT 'unassigned'` keeps a reverted 15-column INSERT lossless.
## Method
Design plan `design/00-design-plan.md` §Method: `re.fullmatch` label normalisation, stateless `PRAGMA table_info` probe per write/read, single-pass Python int sums + `Decimal` `cost_for`; rejected SQL `SUM`/`COUNT`/`GROUP BY`, rollup table, unconditional 16-column INSERT, and catching `OperationalError` on INSERT.
## Open risks
- OD-8: `llm_usage.tier` + index still absent at head v10 — owner product owner + M-002/F-106 designer; F-126 reads every row as `"unassigned"` until the column lands.
- OD-11: tier is an opaque `str` label (`^[a-z0-9][a-z0-9_-]{0,31}$`); M-034/F-112 must pass `str(tier)` (owner M-028/F-125 + M-034 designer).
- R-2: one `PRAGMA table_info` per ledger write and per stats call (accepted by designer).
