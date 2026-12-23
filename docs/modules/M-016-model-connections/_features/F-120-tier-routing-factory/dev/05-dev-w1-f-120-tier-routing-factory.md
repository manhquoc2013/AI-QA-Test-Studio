## Work orders delivered
- WO-F120-tier-routing → implemented: F-120-AC-1..AC-7 and DR-1..DR-6 hold on HEAD 365cd4432 (F-120 code byte-identical to reviewed candidate ccc0f449a; diff empty). Rework round: `reviewer/08-review-report.md` records Pass; R1/R2 closed at candidate, no code or test edit required from this seat (R3/R4 owned by M-016 solution-designer).

## Files changed
- services/agent-orchestrator/app/llm/binding_resolver.py — unchanged this round; `ResolvedBinding` trailing `tier`/`source`; `routed_binding(base, *, provider, effective_tier, model)` keeps `max_tokens`/`fallback` (NEW-3/DR-5).
- services/agent-orchestrator/app/llm/factory.py — unchanged this round; `LLMFactory(..., tier_router=None)`, `_route_for`/`_stub_effective_binding` overlay (degrade on fault/unusable provider), `client_for`/`runtime_for` thread tier; M-034 default path `_router_effective_binding` with `routing_on` gate (`factory.py:435-460`, Ruling (c), commit 3cddd37fe). F-120 registers no settings key.
- services/agent-orchestrator/tests/test/test_llm_tier_routing.py — QA-owned, not edited (`:293` stale `sys.modules["app.models.tier_router"]` hide is a no-op; owner qa-engineer).

## Tests owed
- Receipt run_call_00_VqyJoZL2RC4HBolMhgGF3048 (cwd `services/agent-orchestrator`): `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_usage_tier_ledger.py -q` → exit 0, 60 passed (18 F-120 oracles + 42 frozen F-060/F-126). Guards F-120-AC-1..AC-7 + frozen ledger contracts.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 "All checks passed!". `python scripts/check_layers.py` (cwd root) → exit 0 "check_layers: OK — 235 file(s) scanned, imports clean". No standalone Python typecheck gate declared.

## Data and contract changes
- None persisted: no migration (`SCHEMA_VERSION` 10), no F-120 settings key/route/`/healthz`/`status()` field; additive NEW-2/3/4 only; rollback = revert the two files (routing off is F-060 byte-identical). Ledger `tier` column stays with M-002/F-106 (DR-1).

## Method
- DR-6: additive overlay resolver over F-059 `resolve_binding`; immutable `CallContext` decoration in the `bind_context` chain; ordered degrade route → binding → `ModelNotConfigured` reusing F-060 codes; masking/fallback untouched; no `NOVEL` mechanism.

## Open risks
- R3 (M-016 solution-designer): AC-7 degrade wording vs F-112 AC-5 refusal on unusable tier entry (`ModelNotConfigured(tier_binding_unusable)`, 0 call at `factory.py:414-423`); record precedence in F-120 design risks / AC-7 wording.
- R4 (M-016 solution-designer): design plan NEW-1 (lines 24,47) names `app/models/tier_router.py` + `models.tier_routing`; shipped seam is M-034's `app/llm/router.py` + `models.routing_bindings`.
- QA wave-2 (qa-engineer): optional cosmetic refresh of the stale hide at `test_llm_tier_routing.py:293`; acceptance alignment receipt pending at release.
- Ledger `llm_usage.tier` column absent at v10; tier persists only after M-002/F-106 lands the additive column (owner: M-002/F-106 designer + product owner).
