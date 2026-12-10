---
feature-id: F-057, F-058, F-059, F-060 (M-016, revision 1101cab97)
stage: engineering-reviewer
agent: reviewer
verdict: pass
last-updated: 2026-12-10T13:10:00Z
---

## Gates cited
- `python scripts/check_layers.py` → `OK — 114 file(s) scanned, imports clean`, exit 0 (rev 1101cab97, workspace root).
- `git diff --name-only c1aed5285 1101cab97 -- app/settings app/security app/api/events.py app/main.py migrations.py` → empty: no `migrations.py` change, no new WS event (`WS_EVENT_NAMES` still 8), store/registry untouched.
- `git diff --numstat c1aed5285 1101cab97 -- tests` → `36/0 test_llm_factory.py`, `110/0 test_model_connection_test.py`: additions only, no oracle line deleted or edited to match new output.
- `git grep "urllib.request.urlopen =" -- app` → no match: the TM-3 no-redirect guard is not bypassed by any production module.
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → `All checks passed!`, exit 0 on this revision.
- Not re-run here: the 61-case suite (dev and QA wave-2 receipts are green on 1101cab97; the orchestrator's typed gate owns the release run).

## Scope inspected
Fix diff `c1aed5285..1101cab97` (17 files): every changed line of `app/api/{model_bindings,model_providers,model_test}_router.py`, `app/api/server.py`, `app/llm/{adapter,factory,binding_resolver}.py`, `app/models/{providers,provider_probe}.py`; test files by numstat plus a scoped-coverage grep; QA wave-2 and security-review receipts read.

## Findings (prior blockers first)
| # | status | impact × likelihood | path:line | evidence / failure scenario | recheck · owner |
|---|---|---|---|---|---|
| 1 | **closed** — `REVIEW_BINDINGS_ETAG_CAS` | high × possible (was) | `app/api/model_bindings_router.py:57-71` · `app/api/model_providers_router.py:160-171` · `app/settings/store.py:178-185` | GET still serves the ladder value but publishes `layer_revision(...)`, the exact `(key, scope, scope_id)` row the PUT CASes; a scoped GET→PUT advances 0→1 instead of 409 `current_revision=0`. Accepted consequence: the body is the inherited whole map, so a scoped PUT materializes it in the deeper layer (design line 20 whole-map contract). | code-verified at both sites; no oracle (see #4) · backend-developer |
| 2 | **closed** — `REVIEW_PROVIDERS_LAYER_READ` | medium × possible (was) | `app/api/model_providers_router.py:172-196,209,216-222,246` · `app/api/model_test_router.py:34-45` | `GET /models/providers` and the probe route read through `read_providers` (the same ladder the factory uses), so an inherited provider is listed and testable; writes keep the layer precondition and CAS that layer's revision. | code-verified; no oracle (see #4) · backend-developer |
| 3 | **recommendation** — scoped write merge base | medium × possible | `app/api/model_providers_router.py:209,246` | The read is ladder-wide but PUT/DELETE merge over `current_layer()`, so at project scope `DELETE /models/providers/{id}` on a global provider answers 404 `not_found` for a record GET just listed, and a PUT of an inherited id shadows the whole inherited list in that layer. Not blocking: reachable only on a non-default scope and the CAS contract itself holds. | add `test_scoped_delete_of_inherited_provider`, `test_scoped_put_does_not_shadow_global`; `python -m pytest tests/test/test_model_providers.py -q -k scoped` (no such case today — `grep -c 'project\|workspace'` finds only the catalog assertion at `test_model_providers.py:154`) · backend-developer |
| 4 | **recommendation** — regression unguarded | medium × possible | `tests/test/test_model_{providers,bindings}.py` | Both closures rest on code reading: nothing drives a non-global scope round-trip, so the defect can silently return. | qa-engineer materializes the two cases above into `qa/acceptance-map.json` · qa-engineer |
| 5 | **nit** | low | `app/models/providers.py:203,261` | `_OPAQUE_VALUE` refuses a legitimate UUID-shaped plain header (`x-tenant: 3f2504e0-…`, 36 chars) as `invalid_secret_ref` — fail-closed with a ref-shaped workaround, so acceptable, but it is a false positive on ordinary configuration. | `PUT` a provider with that header → 422 · backend-developer |
| 6 | **note** — TM-3 seam | low (accepted) | `app/llm/adapter.py:117-131,190` | `_transport()` returns the redirect-safe `_OPENER` unless `urllib.request.urlopen` is reassigned in-process, so no production path follows a redirect (git grep confirms no reassignment); the side effect is that any future monkeypatch of `urlopen` silently disables the guard — the `_MODULE_URLOPEN` identity check should stay adjacent to the seam. | security-review TM-3 stays closed · security-auditor |
| 7 | **note** — carried, not mine | low | `docs/modules/M-016-model-connections/security/06-security-review.md` | TM-2 partially accepted (header values are ref-or-mask-clean; credential-shaped literals refused at `providers.py:200-270`) — security owns the residual. | — |

## Verdict
**Pass.** Both prior blockers are closed at the lines cited: the ETag a scoped GET publishes is now the revision its PUT CASes, and every provider read uses the factory's ladder while writes keep their layer precondition. Suggestions from the first pass are resolved — `app.state.model_factory` alias (`api/server.py:281-282`), `LLMFactory.probe`/`probe_ttl` with one shared `ProbeCache` (`llm/factory.py:92-152`), resolve projection codes `binding_unbound` 404 / `provider_unknown|provider_disabled` 422 (`llm/binding_resolver.py:21-40,74-114`), dead `PROBE_TIMEOUT_SECONDS` removed. The remaining items are recommendations — the scoped write merge base (#3) and its missing oracle (#4) are conditional on a non-default scope, and #5–#7 are cosmetic or already-owned residuals; nothing contradicts a frozen AC on the default path. `AgentRuntime.llm` still duplicates the designed `client` alias (`agents/runtime.py:121-130`) and `api/server.py:210` keeps the `def create_app(    *,` formatting slip. Release joins this with QA wave-2 (61/61 oracle suite, 25/25 Must ACs); `/healthz` additivity, fallback ≤1 and the probe taxonomy are unchanged and still match design lines 20–21.

## Untested edges
No oracle exercises `scope`/`scope_id` other than `global` on any `/models` route; F-059-AC-4's positive timeout trigger remains a QA-declared gap; the 4.5 s probe deadline is asserted under a live sleep and is load-sensitive.
