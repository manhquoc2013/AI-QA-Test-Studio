# M-016 Model Connections — QA Report, Wave 2 (post-rework battery)

| Field | Value |
|---|---|
| Module | M-016-model-connections |
| Validation revision | `0cbd5d6945e69a29e50d3357033f807cbe88d80f` (= HEAD; product code byte-identical to the reviewed `1101cab97`, tests-only delta) |
| Supersedes | the wave-2 report recorded on `c1aed5285` (pre-rework; deleted by commit `1101cab97`) |
| Product source changed by this stage | none (test files + `qa/acceptance-map.json` only) |
| Working directory for every test command | `services/agent-orchestrator` |
| Verdict | **PASS** — 25/25 Must ACs, TM-1/TM-2/TM-3/TM-5, both reviewer blockers, N-3 and the F-059-AC-4 timeout gap all green |

## 1. Executed commands and counts (all on `1101cab97`)

| # | Command | Result |
|---|---|---|
| R1 | `pytest tests/test/{test_model_providers,test_model_connection_test,test_model_bindings,test_llm_factory,test_settings_api}.py -q` — oracle suite as handed over | **61 passed**, 44.13 s → the rework broke nothing |
| R2 | same five files, after the 8 new cases below landed | **69 passed**, 45.88 s |
| R3 | `pytest tests/test/api/{test_ws_bridge,test_f026_oracle_gaps,test_f026_hardening}.py -q` (frozen) | **18 passed**, 1.38 s |
| R4 | `ai-kit verify --scopes secret_scan --module M-016` | exit 0, `failed: 0`; only the scanner's own medium `gitleaks-unavailable` warning |

Receipts: `run_call_01_nc3JMFav0Q4UtCj7fUYj3079` (R1), `run_call_00_p70f7tZTZpKgOap4VPbN7620` (R2),
`run_call_00_2xUq3Uf6kOrthtJh2Ffl2587` (R3).

**Reported honestly:** one intermediate run was red — `67 passed, 2 failed`
(`run_call_00_xb4GMvHjTd8IeU8EUR0Y7172`). Both failures were in the two cases this stage authored, not in
product code: (a) a `Bearer <key>` header answers `secret_literal`, not `invalid_secret_ref`; (b) the
`projects` table is created by `create_app`, which my test called after the insert. Both fixed in the oracle
and re-run green at R2. Classification: **oracle defect**, corrected.

## 2. The four requested verification points

| Point | Named test | Verdict | Evidence |
|---|---|---|---|
| Blocker 1 — scoped GET etag accepted by PUT | `test_a_scoped_bindings_read_etag_is_accepted_by_the_scoped_put` | **Pass** | map at global; `GET /models/bindings?scope=project&scope_id=P1` → inherited map, `revision 0`, `etag "0"`; `PUT` with `if_revision=0` → **200**, `revision 1`; next GET → `revision 1`, `max_tokens 2048`. No 409 |
| Blocker 2 — global provider listed/testable at project scope | `test_a_provider_stored_at_global_is_listed_and_probed_from_project_scope` | **Pass** | `GET /models/providers?scope=project&scope_id=P1` lists `p1` with `revision 0`; `POST /models/providers/p1/test` at project scope → **200** with a probe result (no `not_found`/404) |
| TM-2 — bare credential-shaped header value | `test_tm2_a_bare_credential_shaped_header_value_is_422_with_zero_rows` | **Pass** | `Bearer …`, `sk-…`, 32-hex each → **422** (`secret_literal` / `invalid_secret_ref`), value not echoed, `invalid_secret_ref` fired at least once; **0** settings rows, **0** audit rows, `scan_db().clean is True`; `{"$secret": "env://…"}` accepted, stored canonically, masked on read |
| TM-3 with the injectable opener | `test_tm3_an_injected_opener_still_refuses_the_redirect` (+ the two default-path cases) | **Pass** | client constructed with `opener=_OPENER`: **1** outbound request, `LLMHTTPError(302)`, redirect target **0 hits**; same result through the probe route and through `LLMFactory.runtime_for('analyzer')` with no injection |

## 3. Gaps closed this stage

| Gap | Test | Verdict |
|---|---|---|
| F-059-AC-4 positive timeout trigger (was oracle gap G1) | `test_fallback_runs_once_when_the_primary_times_out` — primary answers at 2.5 s, provider `timeout=1` | **Pass**: primary hits 1, fallback hits 1, non-empty answer, no third attempt |
| N-3 — `GET /models/bindings/resolve` | `test_the_resolve_route_projects_one_role_and_names_no_key` | **Pass**: 200, `role`, `provider_id p1`, `model gpt-4o-mini`, `fallback`, `secret_ref {"$secret":"env://***"}`; key and raw ref absent |
| N-3 — resolve error statuses not flattened | `test_the_resolve_route_answers_404_unbound_and_422_unknown_role` | **Pass**: 404 `binding_unbound`, 422 `unknown_role` |
| N-3 — `/healthz` never resolves a secret | `test_healthz_never_resolves_a_secret` (spy on `app.security.secrets.resolve_secret` **and** `app.llm.factory.resolve_secret`) | **Pass**: 200, `models.status=ready`, **0** spy calls |

## 4. Per-AC verdicts (25 Must ACs + controls)

All 25 ACs pass at `1101cab97`; the table lists the oracle case that decided each, and every row was executed in R1/R2.

| AC | Deciding oracle | Verdict |
|---|---|---|
| F-057-AC-1…AC-7 | `test_model_providers.py` (schema, base_url matrix, URL credential, header allowlist, kind/timeout/retry, disabled provider, stale CAS) | Pass ×7 |
| F-057-AC-4 | also `test_tm2_…` (header value policy) | Pass |
| F-058-AC-1…AC-6 | `test_model_connection_test.py` (literal refusal, ref schemes, no-echo scan, probe classifier, 5 s bound, 60 s cache) | Pass ×6 |
| F-059-AC-1…AC-6 | `test_model_bindings.py` (closed roles, unbound role, resolution, fallback, fallback targets, stale CAS) | Pass ×6 |
| F-059-AC-4 | + `test_fallback_runs_once_when_the_primary_times_out` (timeout trigger) | Pass |
| F-060-AC-1…AC-6 | `test_llm_factory.py` (client wiring, empty env, boot unconfigured, healthz degraded, unresolvable ref, live rebind) | Pass ×6 |
| TM-1 | `test_every_models_route_is_401_before_any_statement` — 6 routes, 401 + `WWW-Authenticate: Bearer`, `statements == []` | Pass |
| TM-2 | `test_tm2_a_bare_credential_shaped_header_value_is_422_with_zero_rows` | Pass |
| TM-3 | `test_tm3_the_probe_…`, `test_tm3_the_factory_client_…`, `test_tm3_an_injected_opener_…` | Pass |
| TM-5 | `test_tm5_a_missing_keyring_backend_is_model_not_configured` | Pass |

## 5. Flake watch (winerror 10053)

The loopback fixture (drain body, `daemon_threads=False`, `block_on_close=True`) ran the
connection + bindings files **four times** at this revision (R1, the red intermediate, R2, plus the earlier
partial run): **0** errors, **0** `winerror 10053`. The new delayed endpoint and the redirector follow the
same discipline.

## 6. Defects

None open. The only red runs were the two oracle-setup failures in §1, corrected and re-run green; no product
behaviour failed on `1101cab97`.

## 7. Notes and assumptions

- `assumption:` the frozen "healthz/ws suite" is the three files under `tests/test/api/` (18 passed); overturnable by the orchestrator.
- `note:` `gitleaks-unavailable` (medium) is the scanner's own self-warning — regex tier only, not a finding against M-016.
- `note:` product source is untouched by this stage; the tree carries test files + `qa/acceptance-map.json` only.
- `risk:` TM-3 relies on `app/llm/adapter.py` routing the single outbound call through `_OPENER`; a future client that builds a default opener would reopen the finding silently. The injectable-opener case is the guard.
- `deferred:` the reviewer's factory-seam naming suggestion (`app.state.model_factory` + `probe()` + `probe_ttl` vs delivered `app.state.llm_factory`) is a design-vs-code delta for M-017's analyst, not a QA oracle gap.
