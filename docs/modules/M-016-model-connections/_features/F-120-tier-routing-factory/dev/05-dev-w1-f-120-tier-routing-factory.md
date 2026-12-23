## Work orders delivered
- WO-F120-tier-routing → implemented: F-120-AC-1..AC-7 and DR-1..DR-6 hold on HEAD f4f1fec01 (F-120 source/tests byte-identical to QA-verified cbddbbe5c: `git diff --stat` over factory.py, binding_resolver.py, test_llm_tier_routing.py is empty). Rework round: QA wave-2 report `qa/07-qa-report-w2.md` is verdict Pass with zero gap (23/23 acceptance-map rows green); no code or test edit required from this seat.

## Files changed
- services/agent-orchestrator/app/llm/binding_resolver.py — unchanged this round; `ResolvedBinding` trailing `tier`/`source`; `routed_binding(base, *, provider, effective_tier, model)` keeps `max_tokens`/`fallback` (NEW-3/DR-5).
- services/agent-orchestrator/app/llm/factory.py — unchanged this round; `LLMFactory(..., tier_router=None)`, `_route_for`/`_stub_effective_binding` overlay (degrade on fault/unusable provider), `client_for`/`runtime_for` thread tier; M-034 default path `_router_effective_binding` with `routing_on` gate (`factory.py:435-460`, Ruling (c)). F-120 registers no settings key.
- services/agent-orchestrator/tests/test/test_llm_tier_routing.py — QA-owned, not edited (stale `app.models.tier_router` hide at `:293` is a no-op; owner qa-engineer).

## Tests owed
- Receipt run_call_01_KuFNirdwNRk1A0Q9oR5p9034 (cwd `services/agent-orchestrator`): `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_usage_tier_ledger.py -q` → exit 0, 60 passed (18 F-120 + 42 frozen). QA wave-2 receipts run_call_00_cEX3B9e9qQKF4OsS0UDt7496 (70/70 incl. budget_guard) and run_call_01_Baj8pr4JvnDGqkLUZEMH9453 (ledger 21/21) cited for the wider battery.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 "All checks passed!"; `python scripts/check_layers.py` (cwd root) → exit 0 "check_layers: OK — 235 file(s) scanned, imports clean". No standalone Python typecheck gate declared.

## Data and contract changes
- None persisted: no migration (`SCHEMA_VERSION` 10), no F-120 settings key/route/`/healthz`/`status()` field; additive NEW-2/3/4 only; rollback = revert the two files (routing off is F-060 byte-identical). Ledger `tier` column stays with M-002/F-106 (DR-1).

## Method
- DR-6: additive overlay resolver over F-059 `resolve_binding`; immutable `CallContext` decoration in the `bind_context` chain; ordered degrade route → binding → `ModelNotConfigured` reusing F-060 codes; masking/fallback untouched; no `NOVEL` mechanism.

## Open risks
- R5 (business-analyst): brief says 429 → no fallback vs frozen F-059/F-098 `FallbackClient` (`factory.py:52`, `QUOTA_STATUS_CODES={402,429}`); oracles assert no-fallback on 400/401/403/404 only.
- R4 (M-016 solution-designer): design NEW-1 names `app/models/tier_router.py` + `models.tier_routing`; shipped seam is M-034's `app/llm/router.py` + `models.routing_bindings` (F-120 stub seam intact, default path degrades).
- QA wave-2 (qa-engineer): cosmetic `acceptance-map.json` row 2 says `source="route"` (shipped `"tier"`); stale module hide at `test_llm_tier_routing.py:293`.
- Ledger `llm_usage.tier` column absent at v10; tier persists only after M-002/F-106 lands the additive column (owner: M-002/F-106 designer + product owner).
