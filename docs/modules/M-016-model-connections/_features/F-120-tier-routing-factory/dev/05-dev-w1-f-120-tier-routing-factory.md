## Work orders delivered
- WO-F120-tier-routing → implemented: F-120-AC-1..AC-7 verified green on current HEAD; no product-code edit needed this pass (F-120 code committed at 8ee04ccf6, QA oracle repair at 238e426aa).

## Files changed
- services/agent-orchestrator/app/llm/binding_resolver.py — `ResolvedBinding` trailing `tier`/`source` (default `"role_binding"`); `routed_binding(base, *, provider, effective_tier, model)` returns `source="tier"`, keeps `max_tokens`/`fallback` (NEW-3/DR-5).
- services/agent-orchestrator/app/llm/factory.py — `LLMFactory(..., tier_router=None)`; `FallbackClient(..., tier=None)` read-only `.tier`; `bind_context` stamps `replace(context, tier=...)` only when caller tier is `None`; `_effective_binding`/`_stub_effective_binding`/`_route_for` route provider/model/endpoint/timeout/secret_ref; `client_for`/`runtime_for`/`_pair` thread the tier.
- services/agent-orchestrator/tests/test/test_llm_tier_routing.py — QA-owned oracle (not edited by this seat); 7 call-sites repaired by qa-engineer in 238e426aa.

## Tests owed
- F-120 acceptance battery (cwd `services/agent-orchestrator`): receipt run_call_00_lk0cUlV8OqsKAiu9opF58364 — `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_budget_guard.py -q` → exit 0, 70 passed (18 F-120 + 52 frozen F-060/F-059/F-097 oracles).
- Earlier receipts: run_call_00_OWdeoVTHh0uArvn1OmIt9209 (`test_llm_tier_routing.py -q` → 18 passed); run_call_01_X3cYvzlOqFd4pbZ3KMn75323 (frozen set incl. `test_usage_tier_ledger.py` → 72 passed, 1 external red, see Open risks).

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!".
- `python scripts/check_layers.py` (cwd root) → exit 0, "check_layers: OK — 218 file(s) scanned, imports clean".
- No standalone Python typecheck gate declared in this repo; build gate = pytest/ruff/check_layers.

## Data and contract changes
- None persisted: no migration (`SCHEMA_VERSION` stays 10), no settings key/route/`/healthz`/`status()` field; additive NEW-2/3/4 only; rollback = revert the two files (routing off is F-060 byte-identical). Ledger `tier` column expand/migrate/contract stays with M-002/F-106 (DR-1).

## Method
- DR-6: additive overlay resolver over F-059 `resolve_binding`; immutable `CallContext` decoration in the existing `bind_context` chain; ordered degrade route → binding → `ModelNotConfigured` reusing F-060 codes; masking/fallback untouched; no `NOVEL` mechanism.

## Open risks
- M-034 adoption (design risk realised): M-034/F-112 commit 5698ea515 shipped `app/llm/router.py` + `models.tier_bindings` instead of the design's `app/models/tier_router.py` / `models.tier_routing`; committed HEAD 8ee04ccf6 carries the lazy `importlib` lookup of `app.models.tier_router` (per-resolve, degrade on `ImportError`), while current HEAD replaces it with a module-level `app.llm.router` import. F-120's `tier_router=` stub seam stays intact and the default path still degrades. Owner: M-034 solution-designer.
- Cross-module red (open risk, not F-120's gate): `test_usage_tier_ledger.py:1212` (M-029/F-126 frozen AC-24 oracle: no shipped setting key contains "tier") fails on M-034/F-112's committed `models.tier_bindings` (`app/api/server.py:164`, commit 5698ea515). F-120 registers no settings key and cannot own that file; owners M-034 solution-designer + M-029/F-126 QA; noted for the release gate.
- Ledger `llm_usage.tier` column absent at head v10; tier persists only after M-002/F-106 lands the additive column. Owner: M-002/F-106 designer + product owner.
