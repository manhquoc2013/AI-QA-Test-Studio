---
feature-id: F-057, F-058, F-059, F-060 (M-016, revision 0cbd5d694)
stage: engineering-code-reviewer
agent: reviewer
verdict: pass
last-updated: 2026-12-10T14:05:00Z
---

## Gates cited
- `python scripts/check_layers.py` → `OK — 114 file(s) scanned, imports clean`, exit 0 (HEAD 0cbd5d694, workspace root).
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → `All checks passed!`, exit 0.
- `git diff --name-only c1aed5285 0cbd5d694 -- app/settings app/security app/api/events.py app/main.py migrations.py` → empty: no `migrations.py` change, no new WS event (`WS_EVENT_NAMES` still 8), store/registry untouched.
- `git diff --numstat c1aed5285 0cbd5d694 -- tests` → `92/0`, `81/1`, `131/0`, `76/0`; the single removed line is the `_Endpoint.__init__` signature widened with `delay=` (`test_model_bindings.py:45-47`) — no assertion deleted or edited to match new output.
- `git diff --stat 1101cab97 0cbd5d694` → docs + tests only: product code is byte-identical to the revision I read line by line in the previous pass.
- Not re-run here: the five-file oracle suite (QA wave-2: 69 passed / 45.88 s on 1101cab97 including the 8 new cases; the orchestrator's typed gate owns the release run).

## Scope inspected
Cumulative change set `c1aed5285..0cbd5d694` (25 files): every line of the eight changed app modules read in the previous pass and unchanged here; the wave-2 oracle diff (`test_model_{providers,bindings,connection_test}.py`, `test_llm_factory.py`) and `qa/acceptance-map.json` read; QA wave-2 and security-review receipts read.

## Findings
| # | status | impact × likelihood | path:line | evidence | recheck · owner |
|---|---|---|---|---|---|
| 1 | **closed** — `REVIEW_BINDINGS_ETAG_CAS` | high × possible (was) | `app/api/model_bindings_router.py:57-71` · `app/api/model_providers_router.py:160-171` · `app/settings/store.py:178-185` | GET serves the ladder value but publishes `layer_revision(...)`, the exact `(key, scope, scope_id)` revision the PUT CASes. Oracle `test_a_scoped_bindings_read_etag_is_accepted_by_the_scoped_put` (`tests/test/test_model_bindings.py:416-447`): project GET → inherited map with `revision 0`/`etag "0"`, PUT `if_revision=0` → 200 `revision 1`, re-GET `1`. | suite green (QA wave-2) · backend-developer |
| 2 | **closed** — `REVIEW_PROVIDERS_LAYER_READ` | medium × possible (was) | `app/api/model_providers_router.py:172-196,209,216-222,246` · `app/api/model_test_router.py:34-45` | GET and the probe route read through `read_providers` (the factory's ladder); writes keep the layer precondition and CAS that layer's revision. Oracle `test_a_provider_stored_at_global_is_listed_and_probed_from_project_scope` (`tests/test/test_model_providers.py:408`): global provider listed at project scope, probe answers 200, not 404. | suite green (QA wave-2) · backend-developer |
| 3 | **closed** — pass-1 suggestions | — | `app/api/server.py:281-282` · `app/llm/factory.py:92-152` · `app/llm/binding_resolver.py:21-40,74-114` · `app/models/provider_probe.py:29-32` | `app.state.model_factory` alias present, `LLMFactory.probe`/`probe_ttl` with one shared `ProbeCache`, resolve projection splits `binding_unbound`/404 from `provider_unknown|provider_disabled`/422, dead `PROBE_TIMEOUT_SECONDS` removed. | — |
| 4 | **release note** — scoped write merge base | medium × possible | `app/api/model_providers_router.py:209,246` | The read is ladder-wide but PUT/DELETE merge over `current_layer()`, so at a non-default scope DELETE of an inherited provider answers 404 `not_found` for a record GET just listed, and a PUT of an inherited id shadows the whole inherited list in that layer. Non-blocking (default scope path unaffected, CAS contract holds). | `python -m pytest tests/test/test_model_providers.py -q -k "scoped and not global"` after adding `test_scoped_delete_of_inherited_provider` · backend-developer |
| 5 | **nit** | low | `app/models/providers.py:206-270` · `app/api/server.py:210` · `app/agents/runtime.py:121-130` | `_OPAQUE_VALUE` refuses a legitimate UUID-shaped `x-tenant` header (fail-closed, ref workaround); `def create_app(    *,` formatting slip; `AgentRuntime.llm` duplicates the designed `client` alias. | tidy-up · backend-developer |
| 6 | **note** — TM-3 seam | low (accepted) | `app/llm/adapter.py:117-131,181` | `_transport()` returns the redirect-safe `_OPENER` whenever `urllib.request.urlopen` is stock; `git grep "urllib.request.urlopen =" -- app` → no match, so no production path follows a redirect. Residual: a future in-process monkeypatch of `urlopen` would silently disable the guard. | security-review TM-3 stays closed · security-auditor |
| 7 | **note** — carried | low | `docs/modules/M-016-model-connections/security/06-security-review.md` | TM-2 now closed by the header shape rules (`providers.py:206-270`) with the zero-row oracle `test_tm2_a_bare_credential_shaped_header_value_is_422_with_zero_rows` (`test_model_providers.py:365`); TM-1/TM-4 receipts unchanged. | security owns the closure · security-auditor |

## Verdict
**Pass.** Both blockers are closed with line-level evidence and a red-then-green oracle each, and the gates I re-ran on 0cbd5d694 are green (layer invariants, ruff, frozen-file diff empty, oracle diff additions-only apart from one widened helper signature). The single open item is the scoped write merge base (#4), a release-note recommendation reachable only on a non-default scope; #5–#7 are cosmetic or already-owned. `/healthz` additivity, fallback ≤1 and the probe taxonomy are unchanged and still match design lines 20–21.

## Untested edges
No oracle yet drives a scoped DELETE or a scoped PUT over an inherited provider (#4's recheck); F-059-AC-4's positive timeout trigger now has an oracle but is asserted with a 2.5 s live delay, so it is load-sensitive; the 4.5 s probe deadline is likewise asserted under a live sleep.
