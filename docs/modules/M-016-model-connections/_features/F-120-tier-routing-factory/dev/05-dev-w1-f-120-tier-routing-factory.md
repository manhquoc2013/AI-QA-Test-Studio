## Work orders delivered
- WO-F120-tier-routing → implemented: F-120-AC-1..AC-7 and NEW-1..4 / DR-1..DR-6 hold at HEAD `a0734ed9c`; `app/llm/factory.py`, `app/llm/binding_resolver.py`, `tests/test/test_llm_tier_routing.py`, `tests/test/test_llm_factory.py` are byte-identical to QA-verified HEAD `c4db06eac` (`git diff --stat c4db06eac HEAD` empty). Light confirmation pass — no code or test edit. Design plan rev 3 (`a0734ed9c`) changed only the revision note: DR-1..DR-6, NEW-1..4, WO row and AC mapping stand; QA wave-2 `qa/07-qa-report-w2.md` Pass, 23/23 rows.

## Files changed
- services/agent-orchestrator/app/llm/binding_resolver.py — no edit this attempt; `ResolvedBinding` trailing `tier`/`source`; `routed_binding(base, *, provider, effective_tier, model)` keeps `max_tokens`/`fallback` (NEW-3/DR-5).
- services/agent-orchestrator/app/llm/factory.py — no edit this attempt; `LLMFactory(..., tier_router=None)`, `_route_for`/`_stub_effective_binding` overlay with degrade, `client_for`/`runtime_for` tier thread, M-034 `_router_effective_binding` with `routing_on` gate (`factory.py:436-461`; the +1 offset vs plan anchor `425-460` is the committed D-6 seam at `factory.py:430-433`, whose unknown-role branch still delegates to `resolve_binding` → same `ValueError`).
- services/agent-orchestrator/tests/test/test_llm_tier_routing.py — QA-owned, not edited this attempt.

## Tests owed
- This attempt (cwd `services/agent-orchestrator`): `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_usage_tier_ledger.py -q` → receipt `run_call_00_vTVNGKTjmJ5eNwTFdMid0599` exit 0, 60 passed; plus `tests/test/test_budget_guard.py` → `run_call_00_HQkQJzUx16tAl6PwDPzn8088` exit 0, 70 passed. All 23 `qa/acceptance-map.json` rows (AC-1..AC-7) map to these files; QA wave-2 receipts `run_call_00_OrM0TMSzjYaa1OMu3vU05430` (70) and `run_call_01_9TrROI5VCsG4cawBL9kD2213` (21) cited.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 `All checks passed!`; `python scripts/check_layers.py` (cwd root) → exit 0 `check_layers: OK — 235 file(s) scanned, imports clean`. No standalone Python typecheck gate declared.

## Data and contract changes
- None: no migration (`SCHEMA_VERSION` 10), no F-120 settings key/route/`/healthz`/`status()` field; additive NEW-2/3/4 only; rollback = revert the two files (routing off is F-060 byte-identical). Ledger `tier` column stays with M-002/F-106 (DR-1).

## Method
- DR-6: additive overlay resolver over F-059 `resolve_binding`; immutable `CallContext` decoration in `bind_context`; ordered degrade route → binding → `ModelNotConfigured` reusing F-060 codes (+ M-034 `tier_binding_unusable` refusal on the integrated path, 0 model call); masking/fallback untouched; no `NOVEL` mechanism.

## Open risks
- R5 (business-analyst): brief says 429 → no fallback vs frozen F-059/F-098 `FallbackClient` (`factory.py:52`, `QUOTA_STATUS_CODES={402,429}`); oracles assert no-fallback on 400/401/403/404 only.
- R4 (M-016 solution-designer): plan `sources`/context still name placeholder `app/models/tier_router.py`; shipped seam is M-034's `app/llm/router.py` + `models.routing_bindings` (DR-2/NEW-1 already as-built; stub seam intact).
- QA wave-1/wave-2 (qa-engineer): `acceptance-map.json` row 2 narrative says `source="route"` (shipped `"tier"`); stale module hide at `test_llm_tier_routing.py:293`; `feature-brief.md` Testing Strategy still "(populated by qa stage)" (analyst-owned).
- Ledger `llm_usage.tier` column absent at v10; tier persists only after M-002/F-106 lands the additive column (owner: M-002/F-106 designer + product owner).
