---
module: M-016
feature: F-120
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
validation-revision: a8d344f7d7e2c01037fe37ddc5caa359732457dc
head-at-verify: dd589b6304ba607b980a7e29f7ee956ce38dcc82
source: feature-brief.md (F-120-AC-1..AC-7); qa/07-qa-report-w1.md; qa/acceptance-map.json (23 rows); design/00-design-plan.md (rev 3, a0734ed9c); dev/05-dev-w1-f-120-tier-routing-factory.md; reviewer/08-review-report.md
reads: feature-brief.md; qa/07-qa-report-w1.md; qa/acceptance-map.json; dev/05-dev-w1-f-120-tier-routing-factory.md; app/llm/factory.py; tests/test/test_llm_tier_routing.py; tests/test/test_llm_factory.py; tests/test/test_model_bindings.py; tests/test/test_budget_guard.py; tests/test/test_usage_tier_ledger.py
---

# QA report — M-016 / F-120 — wave-2 verification

**Verdict: Pass.** Battery first run at `0b62bb1305eaed953a685d04f422c375b37d4306`, then re-confirmed
at validation revision `a8d344f7d7e2c01037fe37ddc5caa359732457dc` and at `dd589b630` (docs-only commit
on top; `git diff --stat 0b62bb130 HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests`
is empty). F-120 battery **70/70**, `test_usage_tier_ledger.py` **21/21**, ruff exit 0,
`check_layers.py` exit 0. All 23 rows of `qa/acceptance-map.json` resolve to present,
executed, passing tests. No source, test, map or wave-1 artifact edited by this stage.

Delta note: since revision `54130da32`, `app/llm/factory.py` changed (`_router_effective_binding`
unknown-role branch now calls instance seam `self.resolve_binding(role)` at line 433, D-6 seam;
the `resolve_binding` method is at line 381) and unrelated target/suite files changed; F-120
test files are unchanged. The battery was re-run fresh on this tree (receipt #1) and is green.
Design plan rev 3 (`a0734ed9c`) changed only a revision note; DR/AC contract unchanged.

## Receipts (verified at `0b62bb130`, re-confirmed at validation revision `a8d344f7` / `dd589b630`)

| # | Check | Command (cwd) | Outcome | Receipt |
|---|---|---|---|---|
| 1 | F-120 battery | `pytest tests/test/test_llm_tier_routing.py tests/test/test_llm_factory.py tests/test/test_model_bindings.py tests/test/test_budget_guard.py -q` (`services/agent-orchestrator`) | exit 0 — **70 passed, 70 total** (11.32s) | `run_call_00_plUxeZDYz7FFFjGJCthP9907` |
| 2 | Ledger suite | `pytest tests/test/test_usage_tier_ledger.py -q` (`services/agent-orchestrator`) | exit 0 — **21 passed, 21 total** (2.11s) | `run_call_02_do33L3097M108hDAtptv8320` |
| 3 | Lint | `python -m ruff check app tests` (`services/agent-orchestrator`) | exit 0 — `All checks passed!` | — |
| 4 | Layer invariants | `python scripts/check_layers.py` (repo root) | exit 0 — `check_layers: OK — 235 file(s) scanned, imports clean` | — |

Battery composition: 18 (`test_llm_tier_routing`) + 11 (`test_llm_factory`) + 10 (`test_model_bindings`) + 16 (`test_budget_guard`) defs, 70 executed cases with parametrization.

## Acceptance-map coverage (23/23 rows, all passing in receipt #1)

All 23 declared test names confirmed present in their declared files (`grep` on
`^def <name>(` across `services/agent-orchestrator/tests/test/` returns 23/23 matches:
18 in `test_llm_tier_routing.py`, 4 in `test_llm_factory.py`, 1 in `test_budget_guard.py`).

| AC | Rows | Executed tests (`services/agent-orchestrator/tests/test/`) |
|---|---|---|
| F-120-AC-1 | 5 | `test_llm_tier_routing.py::{test_routed_target_drives_provider_model_timeout_secret_keeps_max_tokens, test_routed_binding_keeps_fallback_max_tokens_and_marks_source, test_routed_call_stamps_tier_in_ledger_16_col_surface, test_callcontext_explicit_tier_is_kept_and_unset_tier_is_stamped, test_route_change_applies_next_resolve}` |
| F-120-AC-2 | 3 | `test_llm_tier_routing.py::test_routing_off_is_f060_identical`; `test_llm_factory.py::{test_the_factory_builds_an_openai_compatible_client_with_the_binding_and_provider, test_a_binding_change_takes_effect_on_the_next_resolve_without_restart}` |
| F-120-AC-3 | 3 | `test_llm_tier_routing.py::{test_llm_roles_route_alias_browser_coder_as_optimizer_tier3, test_deterministic_roles_never_call_router, test_unknown_role_still_raises_valueerror}` |
| F-120-AC-4 | 2 | `test_llm_tier_routing.py::{test_routed_primary_one_hop_fallback_on_5xx_timeout, test_4xx_no_fallback_and_disabled_provider_never_targeted}` |
| F-120-AC-5 | 3 | `test_llm_tier_routing.py::{test_routed_payload_masked_error_names_role_provider_scheme_only, test_leak_scan_20_routed_5_errors_clean}`; `test_llm_factory.py::test_no_resolved_secret_reaches_any_log_record` |
| F-120-AC-6 | 3 | `test_llm_tier_routing.py::{test_routed_call_one_row_charged_routed_model, test_budget_exceeded_on_routed_call}`; `test_budget_guard.py::test_ac9_token_limit_allows_equal_boundary_and_runs_under_limit` |
| F-120-AC-7 | 4 | `test_llm_tier_routing.py::{test_route_miss_unknown_disabled_or_router_error_degrades_to_binding, test_both_unusable_raises_model_not_configured_code, test_healthz_stays_200_with_router_error}`; `test_llm_factory.py::test_healthz_never_resolves_a_secret` |

## Cross-module finding (not F-120 — currently green)

`test_usage_tier_ledger.py::test_ac24_summary_unchanged_with_tier_and_existing_http_contracts_hold`
(line 1212, M-029/F-126 oracle) was red on earlier revisions because M-034/F-112
(`5698ea515`) registered `models.tier_bindings` in `app/api/server.py:164`. It is **not F-120**
(F-120 registers no settings key; owner M-034/M-029). On this revision it is **green**:
M-034 commit `109ee8511` renamed the key to `models.routing_bindings`; receipt #2 shows the
whole file 21/21 including AC-24. No F-120 follow-up. (Flagged for awareness only — if it
recurs on another lane it returns to M-034/M-029.)

## Notes and gaps

- **Gap: none** for F-120-AC-1..AC-7.
- **note (cosmetic, owner qa-engineer; outside this stage's write scope):** `test_llm_tier_routing.py:293` hides stale `app.models.tier_router` (now `app.llm.router`) — a no-op. AC-2 still holds for the right reason: with no `models.routing_bindings`, M-034's `routing_on` gate (`app/llm/factory.py:437,456`) takes the F-060 path (`tier=None`, ledger `unassigned`); test passes.
- **note (map narrative lag, owner QA wave-1 map):** `acceptance-map.json` row 2 text says `source="route"`; shipped DR-5 seam and test (`test_llm_tier_routing.py:206`) assert `source == "tier"`. Narrative only; no coverage/behaviour impact.
- **note (carried from w1):** brief says 429 → no fallback, frozen `FallbackClient` (`factory.py:52`, `QUOTA_STATUS_CODES={402,429}`) treats 429 as fallback-eligible; oracle asserts no-fallback on the unambiguous {400,401,403,404} set and leaves 429 to frozen F-098 behaviour. Recommendation for analyst on next brief touch.
- **note (design naming drift):** design NEW-1 names `app/models/tier_router.py` / `models.tier_routing`; shipped is M-034's `app/llm/router.py` / `models.routing_bindings`. F-120 stub seam and default degrade path both pass; owner M-016 solution-designer.
- **assumption:** injected `tier_router=` stub seam plus M-034 default path together satisfy AC-1..7; F-120 oracles target the injected seam by design (NEW-2); overturnable by solution-designer.

## Verdict — Pass

70/70 battery (`run_call_00_plUxeZDYz7FFFjGJCthP9907`), 21/21 ledger (`run_call_02_do33L3097M108hDAtptv8320`),
ruff exit 0, check_layers exit 0 on validation revision `a8d344f7d7e2c01037fe37ddc5caa359732457dc`
(re-confirmed at `dd589b630`, F-120 app/tests tree identical to `0b62bb130`);
23/23 acceptance-map rows present and green; no F-120 blockers.
