---
module: M-016
feature: F-120
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-23
source: ba/00-lean-spec.md (F-120-AC-1..7, BR-F120-1..8, NFR-1..4); feature-brief.md; design/00-design-plan.md (S1-S5, OD-1..OD-2, NEW-1..NEW-2)
---

# F-120 (Tier Routing in LLM Factory) — QA wave-1 acceptance oracle

## What was produced

- `services/agent-orchestrator/tests/test/test_llm_tier_routing.py` — 18 new
  executable acceptance tests covering F-120-AC-1..7, written test-first from the
  frozen brief/lean spec and the committed design plan. Every seam the developer
  wave must satisfy is pinned in the module docstring.
- `docs/modules/M-016-model-connections/_features/F-120-tier-routing-factory/qa/acceptance-map.json`
  — 23 rows mapping each criterion to its test(s), layer and observable oracle
  (18 new + 5 reused frozen F-060/F-097 oracles).
- Reused, not rewritten: `tests/test/test_llm_factory.py` (F-060),
  `tests/test/test_usage_tier_ledger.py` (F-126), `tests/test/test_budget_guard.py`
  (F-097) — all unchanged.
- Untouched ticket paths: `app/agents/test_architect.py`, `app/generator/api_test.py`,
  `app/schemas/test_artifact.py` (not in F-120's behaviour; same precedent as F-126).

## Seams pinned by the oracle (design NEW-1..NEW-2 / S1-S5)

| Seam | Contract asserted | Tests |
|---|---|---|
| `app.models.tier_router` (NEW-1, M-034/F-112 owns) | `resolve_tier_route(settings, role, *, scope, scope_id)` returns an object with `effective_tier` (1..4), `provider_id`, `model`, or `None`. Tests never import it; they inject a stub or block it in `sys.modules`. | all AC-1/4/5/6/7; AC-2 blocks the module |
| `LLMFactory(..., tier_router=None)` (NEW-2) | callable stub `(settings, role, *, scope, scope_id)`; `None` => lazy import, `ImportError`/exception/malformed => treated as no route; never passed signals | `_factory()` helper, `test_routing_off_is_f060_identical`, `test_route_miss_*` |
| `binding_resolver.routed_binding(base, *, provider, effective_tier, model)` + `ResolvedBinding.tier: int\|None`, `.source` (`"route"` / `"role_binding"`) | keeps `max_tokens` and `fallback` from the role binding; provider drives `base_url`/`timeout`/`secret_ref`; `source="tier"` (DR-5) | `test_routed_binding_keeps_fallback_max_tokens_and_marks_source` |
| `FallbackClient(..., tier: str\|None)`, read-only `.tier`, `bind_context` stamps `replace(ctx, tier=str(effective_tier))` only when `ctx.tier is None` | routed calls stamp the ledger tier via F-126's existing column; explicit caller tier wins | `test_callcontext_explicit_tier_is_kept_and_unset_tier_is_stamped`, all ledger assertions |
| Ledger (F-126, 16-col v10 surface) | `tier` column stores `"1".."4"` when routed, `"unassigned"` when off | AC-1/2/4/5/6 |
| `/healthz`, `status()`, resolve projection | no new fields (DR-4 / OD-3); status key set unchanged; healthz never resolves routes/secrets | `test_routing_off_is_f060_identical`, `test_healthz_stays_200_with_router_error` |

## Criterion → oracle map

| AC | Criteria (abbrev.) | Tests (all in `test_llm_tier_routing.py` unless prefixed) |
|---|---|---|
| F-120-AC-1 | route target drives provider/model/timeout/secret; keeps `max_tokens` + fallback; no route signals; tier stamped on CallContext/ledger; route change effective next resolve, no restart | `test_routed_target_drives_provider_model_timeout_secret_keeps_max_tokens`, `test_routed_binding_keeps_fallback_max_tokens_and_marks_source`, `test_routed_call_stamps_tier_in_ledger_16_col_surface`, `test_callcontext_explicit_tier_is_kept_and_unset_tier_is_stamped`, `test_route_change_applies_next_resolve` |
| F-120-AC-2 | no route config / default-off => byte-identical F-060 (client, fallback, `max_tokens`, error codes, `/healthz`/resolve shape) | `test_routing_off_is_f060_identical` + reused `test_llm_factory.py::test_the_factory_builds_an_openai_compatible_client_with_the_binding_and_provider`, `::test_a_binding_change_takes_effect_on_the_next_resolve_without_restart` |
| F-120-AC-3 | only `uses_llm` roles (tier 1..4) route; alias `browser_coder`→`optimizer` tier 3; deterministic tier 0 never calls router; unknown role still `ValueError` | `test_llm_roles_route_alias_browser_coder_as_optimizer_tier3`, `test_deterministic_roles_never_call_router`, `test_unknown_role_still_raises_valueerror` |
| F-120-AC-4 | routed primary 5xx/timeout => one hop to `binding.fallback`, no chain; 4xx => no fallback; disabled provider never targeted; tier stays on both attempts | `test_routed_primary_one_hop_fallback_on_5xx_timeout`, `test_4xx_no_fallback_and_disabled_provider_never_targeted` |
| F-120-AC-5 | SecretMasker before every routed call; error names role + provider + scheme only; zero secret/prompt leak in row/log/error/db bytes | `test_routed_payload_masked_error_names_role_provider_scheme_only`, `test_leak_scan_20_routed_5_errors_clean` + reused `test_llm_factory.py::test_no_resolved_secret_reaches_any_log_record` |
| F-120-AC-6 | one row per routed call, charged on routed model's pricing; budget guard (tokens/cost) still refuses routed calls pre-request | `test_routed_call_one_row_charged_routed_model`, `test_budget_exceeded_on_routed_call` + reused `test_budget_guard.py::test_ac9_token_limit_allows_equal_boundary_and_runs_under_limit` |
| F-120-AC-7 | route miss/unknown/disabled/empty/exception/malformed => degrade to role binding; both unusable => F-060 `ModelNotConfigured(role, code)`; `/healthz` 200 under router error | `test_route_miss_unknown_disabled_or_router_error_degrades_to_binding`, `test_both_unusable_raises_model_not_configured_code`, `test_healthz_stays_200_with_router_error` + reused `test_llm_factory.py::test_healthz_never_resolves_a_secret` |

BR / NFR coverage is folded into the same tests: BR-1/BR-2 (no signals, catalog
alias), BR-3 (fallback never routed), BR-4/BR-5 (settings-driven, no new keys),
BR-6/BR-7 (budget guard + ledger on routed model), BR-8 (F-060 error codes);
NFR-1 (no new third-party imports — pure `app` imports), NFR-2 (registry/status
shape unchanged), NFR-3 (zero-leak scan), NFR-4 (fresh resolve, no cache).

## Executed receipts (this revision)

| Run | Command (cwd `services/agent-orchestrator`) | Outcome | Meaning |
|---|---|---|---|
| `run_call_00_95PQ4uczyg0ovmp12nln6920` | `pytest tests/test/test_llm_tier_routing.py -q` | exit 1 — **18 failed, 18 collected** | Expected red before the developer wave. Every failure is at a named missing seam: 17 tests fail with `LLMFactory.__init__() got an unexpected keyword argument 'tier_router'` (reported via `pytest.fail` as NEW-2), 1 with `ImportError: cannot import name 'routed_binding'` (NEW-1/S2). No collection, syntax or harness errors. |
| `run_call_00_zdfLfPM4XtYPqr78ok9m4620` | `pytest tests/test/test_llm_factory.py tests/test/test_usage_tier_ledger.py -q` | exit 0 — **32 passed** | Reused frozen coverage stays green; no regression to F-060/F-126 while the new oracle is red. |

Classify before rerun: the 18 reds are **oracle-state expected** (feature not yet
implemented on this revision), repeatable, and carry exact seam messages. No
product defect is asserted against existing code; wave-2 development turns them
green by landing NEW-2 (`tier_router`), S2 (`routed_binding`), `FallbackClient.tier`
+ `bind_context` stamping, and `LLMFactory._effective_binding` in `factory.py` /
`binding_resolver.py` only (no `adapter.py` change per design).

## Gaps, assumptions and notes

- **Gap: none** in oracle coverage for F-120-AC-1..7. One seam is external by
  design: the real `app.models.tier_router.resolve_tier_route` (NEW-1) belongs to
  M-034/F-112 and is stubbed; a live smoke against it is deferred to that module
  (wave-2 developer must keep the lazy-import degrade path green when the module
  is absent — asserted by `test_routing_off_is_f060_identical`).
- **note: 429 wording drift (F-120 brief vs F-060/F-098).** The F-120 brief error
  flow says "401/403/404/429 → không fallback", but the frozen `FallbackClient`
  (`app/llm/factory.py:52` `QUOTA_STATUS_CODES = {402, 429}`) treats 429 (and
  402) as fallback-eligible, and the design plan keeps that client untouched.
  The oracle asserts no-fallback only on the unambiguous 400/401/403/404 set and
  leaves 429 to the frozen F-098 behaviour; nothing blocks F-120. Recommendation
  for the analyst: align the F-120 brief wording on the next touch.
- **assumption:** the committed `design/00-design-plan.md` is the seam authority
  for this wave (NEW-1/NEW-2/S1-S5); if the designer changes a name (e.g. the
  `tier_router=` keyword or `routed_binding`), the map and test file are updated
  through QA, not in the developer tree. Overturnable by the solution designer
  only before the developer wave starts.
- **note:** wave-2 verification owner should run
  `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_usage_tier_ledger.py tests/test/test_budget_guard.py -q`
  from `services/agent-orchestrator` after the factory/binding changes; the new
  file is the only delta against the green 32-test baseline above.

## Rework amendment (oracle call-site repair)

Implementation landed on main (`8ee04ccf6`); the wave-1 oracle file still carried
seven call-site assumptions written before the concrete seams were visible. All
seven were repaired in `services/agent-orchestrator/tests/test/test_llm_tier_routing.py`
without changing any AC mapping, assertion intent or count (`acceptance-map.json`
stays at 23 rows and is not edited here):

| # | Site (test) | Was | Now (implemented seam) |
|---|---|---|---|
| 1 | L192 `test_routed_binding_keeps_fallback_max_tokens_and_marks_source` | `read_providers(h.store)` | `read_providers(h.store, scope="global", scope_id="")` — `scope`/`scope_id` are required keywords (`app/models/bindings.py:46`) |
| 2 | L206 same test | `routed.source == "route"` | `routed.source == "tier"` — DR-5/NEW-3 (`app/llm/binding_resolver.py:89`) |
| 3 | L311 `test_routing_off_is_f060_identical` | `read_bindings(h.store)` | `read_bindings(h.store, scope="global", scope_id="")` (`app/models/bindings.py:53`) |
| 4 | L510 `test_routed_payload_masked_error_names_role_provider_scheme_only` | `reply.content == '{"ok": true}'` | `reply == '{"ok": true}'` — `FallbackClient.complete` returns `str` (`app/llm/factory.py:208`) |
| 5 | L609–612 `test_routed_call_one_row_charged_routed_model` | `item.model` / `entry.calls` / `entry.cost_usd` | dict access `item["model"]` / `entry["calls"]` / `entry["cost_usd"]` — `role_model_stats` returns `RoleModelStats` TypedDict entries |
| 6 | L547–548, L560 `test_leak_scan_20_routed_5_errors_clean` | leaking last repeating OK behaviour on `junk.m029.test`; expected 25 rows | `h.net._queues.pop("junk.m029.test", None)` before the 5×500 loop; `len(rows) == 26` (20 OK + 3×2 failed-attempt rows before the breaker opens; remaining 2 calls raise `ProviderUnavailable` with zero rows/requests) |
| 7 | L626, L636, L637, L644 `test_budget_exceeded_on_routed_call` | `h.set_setting(...)` (if_revision=0) | `h.put_setting_value(...)` — negotiates the current revision, so the second/third write is not a 409 revision conflict |

### Fresh receipts (current revision, oracle call-site repair)

| Run | Command (cwd) | Outcome |
|---|---|---|
| wave-1 rework | `python -m pytest tests/test/test_llm_tier_routing.py -q` (`services/agent-orchestrator`) | exit 0 — **18 passed** in 4.88s |
| reused frozen coverage | `python -m pytest tests/test/test_llm_factory.py tests/test/test_usage_tier_ledger.py tests/test/test_budget_guard.py -q` (`services/agent-orchestrator`) | exit 0 — **63 passed** in 9.50s |
| lint | `python -m ruff check app tests` (`services/agent-orchestrator`) | exit 0 — All checks passed! |
| invariant | `python scripts/check_layers.py` (repo root) | exit 0 — `check_layers: OK — 215 file(s) scanned, imports clean` |

Verdict remains **Pass**; all F-120-AC-1..7 oracles now execute green against the
landed implementation, with no gaps and no product failure on this revision.

### Addendum — re-run on HEAD `b133bbf73` (after 13 commits landed)

- `pytest tests/test/test_llm_tier_routing.py -q` (cwd `services/agent-orchestrator`)
  — exit 0, **18 passed** (receipt `run_call_00_jBhyDvts7TCgBjy0mHhu7298`).
- `pytest tests/test/test_llm_factory.py tests/test/test_usage_tier_ledger.py tests/test/test_budget_guard.py -q`
  — 62 passed, 1 failed (receipt `run_call_01_WYPH39Es8uBQJNKekxLk8890`). The red is
  **not F-120**: `tests/test/test_usage_tier_ledger.py::test_ac24_summary_unchanged_with_tier_and_existing_http_contracts_hold`
  fails at `assert not [spec for spec in support.shipped_keys() if "tier" in spec.key]`
  because F-112's new setting key `models.tier_bindings` landed. That oracle belongs to
  M-029/F-126 (outside this module's write scope); owner is the M-029/F-126 QA/test seat.
