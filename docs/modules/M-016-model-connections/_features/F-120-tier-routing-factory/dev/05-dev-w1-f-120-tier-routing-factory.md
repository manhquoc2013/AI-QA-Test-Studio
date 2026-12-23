## Work orders delivered
- WO-F120-tier-routing → partial: product code complete for AC-1..AC-7 and contract-aligned (`source="tier"`); oracle repair blocked by seat grant (test file owned by qa-engineer) — see Open risks.

## Files changed
- services/agent-orchestrator/app/llm/binding_resolver.py — `ResolvedBinding` trailing `tier`/`source` (default `"role_binding"`); `routed_binding(base, *, provider, effective_tier, model)` returns `source="tier"` per DR-5/NEW-3, keeps `max_tokens`/`fallback`.
- services/agent-orchestrator/app/llm/factory.py — `LLMFactory(..., tier_router=None)`; `_tier_router_callable`/`_route_for`/`_effective_binding`; `FallbackClient(..., tier=None)` read-only `tier` + `bind_context` stamp when caller tier unset; `client_for`/`runtime_for`/`_pair` route.

## Tests owed
- `tests/test/test_llm_tier_routing.py` (F-120-AC-1..AC-7) — receipt run_call_00_FvT2LoX6hEm8UnuBemh31294 (cwd `services/agent-orchestrator`, `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_usage_tier_ledger.py -q`): 54 passed, 6 failed; the 12 reachable tier-routing cases + 42 factory/bindings/ledger cases pass, the 6 failures are QA oracle call-site defects; corrected-oracle scratch run `verify_f120_oracle_repair.py` = 6/6 PASS (session scratch, not committed).
- `tests/test/test_freellmapi_provider.py`, `tests/test/test_mcp_tool_calling.py`, `tests/test/test_review_llm_agent_fixes.py` (direct `FallbackClient` callers) — receipt run_call_00_wPxTROPc6EINIPg5dvtI0767: 52 passed.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!"; `python scripts/check_layers.py` (cwd root) → exit 0, "check_layers: OK — 207 file(s) scanned, imports clean"; no Python typecheck gate declared, pyright diagnostics clean on edited files.

## Data and contract changes
- None persisted: no migration (`SCHEMA_VERSION` stays 10), no settings key, no route//healthz/status field; additive contract NEW-2/3/4 only; rollback = revert the two files (routing off is F-060 byte-identical). Ledger `tier` column expand/migrate/contract stays with M-002/F-106.

## Method
- DR-6: additive overlay resolver over F-059 `resolve_binding`; immutable `CallContext` decoration in the existing `bind_context` chain; degrade route → binding → `ModelNotConfigured` reusing F-060 codes; no `NOVEL` mechanism.

## Open risks
- BLOCKER qa-engineer (edit refused by seat grant on `tests/test/test_llm_tier_routing.py`; source `edit` policyBlocked): 7 oracle edits needed — L192 `read_providers(h.store, scope="global", scope_id="")`; L206 `assert routed.source == "tier"` (DR-5/NEW-3); L311 `read_bindings(h.store, scope="global", scope_id="")`; L510 `assert reply == '{"ok": true}'` (`complete` returns str); L609-612 stats dicts `item["model"]`/`entry["calls"]`/`entry["cost_usd"]`; L547-548 pre-queue 5×500 after `h.net._queues.pop("junk.m029.test", None)` (FakeNet reuses trailing behaviour) and L560 `len(rows) == 26` (20 ok + 3 failed steps × 2 rows; breaker threshold 3 then yields 2 `ProviderUnavailable` with 0 rows); L626/636/637/644 `put_setting_value` instead of `set_setting` (second PUT on a key 409s on `if_revision=0`).
- M-034 solution-designer: must ship `app/models/tier_router.py` `resolve_tier_route(settings, role, *, scope, scope_id)`; until then routing is off (lazy `importlib` import per resolve).
