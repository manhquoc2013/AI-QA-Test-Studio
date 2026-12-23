## Work orders delivered
- WO-F120-tier-routing → implemented: F-120-AC-1..AC-7 green on HEAD 3a1d229c2. Reviewer rework round: findings R1 (qa-engineer), R2 (M-034 solution-designer), R3 (M-016 solution-designer) are all outside this seat's write scope; no product-code or test edit required from backend-developer.

## Files changed
- services/agent-orchestrator/app/llm/binding_resolver.py — unchanged this round; `ResolvedBinding` trailing `tier`/`source` (default `"role_binding"`); `routed_binding(base, *, provider, effective_tier, model)` → `source="tier"`, keeps `max_tokens`/`fallback` (NEW-3/DR-5).
- services/agent-orchestrator/app/llm/factory.py — unchanged this round; F-120 slots kept on HEAD: `LLMFactory(..., tier_router=None)`, `_tier_router_callable`/`_route_for`/`_stub_effective_binding` overlay (degrade on fault/unusable provider), `client_for`/`runtime_for`/`_pair` thread tier. M-034 now owns the default path via `_route`/`_router_effective_binding` (`models.routing_bindings`, `routing_on` gate per Ruling (c), commit 3cddd37fe); F-120 stub path untouched.
- services/agent-orchestrator/tests/test/test_llm_tier_routing.py — QA-owned (not edited by this seat).

## Tests owed
- F-120 acceptance battery on HEAD 3a1d229c2 (receipt run_call_00_JFJKMRUVb3qAaiqLry2D4941, cwd `services/agent-orchestrator`): `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_budget_guard.py -q` → exit 0, 70 passed (18 F-120 + 52 frozen).
- `test_usage_tier_ledger.py` on HEAD (receipt run_call_00_5drfYzU8g4CClB79CzCu4654): 21 passed — earlier external red at `:1212` is resolved: M-034 renamed the key to `models.routing_bindings` (`app/llm/router.py:28`), no shipped key contains "tier".

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!".
- `python scripts/check_layers.py` (cwd root) → exit 0, "check_layers: OK — 235 file(s) scanned, imports clean". No standalone Python typecheck gate declared.

## Data and contract changes
- None persisted: no migration (`SCHEMA_VERSION` 10), no settings key/route/`/healthz`/`status()` field from F-120; additive NEW-2/3/4 only; rollback = revert the two files (routing off is F-060 byte-identical). Ledger `tier` column stays with M-002/F-106 (DR-1).

## Method
- DR-6: additive overlay resolver over F-059 `resolve_binding`; immutable `CallContext` decoration in the `bind_context` chain; ordered degrade route → binding → `ModelNotConfigured` reusing F-060 codes; masking/fallback untouched; no `NOVEL` mechanism.

## Open risks
- R1 (qa-engineer): candidate 3dc0a445 lacked the `routing_on` gate, making the AC-2 oracle at `test_llm_tier_routing.py:324` stale; on HEAD 3a1d229c2 (gate restored by 3cddd37fe) all 18 oracles pass; QA wave-2 still owns the alignment receipt.
- R2 (M-034 solution-designer / orchestrator): M-034/F-112 design Ruling (c) conflicts with the ruling-B2 contract note; amend the design so HEAD `routing_on` behaviour is the governing rule.
- R3 (M-016 solution-designer): F-120 AC-7 wording vs F-112 AC-5 refusal on unusable tier entry (`ModelNotConfigured(tier_binding_unusable)`, 0 call at `factory.py:414-423`); record precedence in F-120 design risks / AC-7 wording.
- M-034 adoption: F-112 shipped `app/llm/router.py` + `models.routing_bindings` instead of the design's `app/models/tier_router.py` / `models.tier_routing`; F-120's `tier_router=` stub seam is intact and degrades. Owner: M-034 solution-designer.
- Ledger `llm_usage.tier` column absent at v10; tier persists only after M-002/F-106 lands the additive column. Owner: M-002/F-106 designer + product owner.
