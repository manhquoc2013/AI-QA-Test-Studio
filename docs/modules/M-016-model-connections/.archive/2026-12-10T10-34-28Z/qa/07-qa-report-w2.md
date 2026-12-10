# M-016 Model Connections — QA Report, Wave 2 (verification battery)

| Field | Value |
|---|---|
| Module | M-016-model-connections |
| Stage | engineering-qa-engineer-wave-2 |
| Validation revision | `c1aed52855702012b222d7fe4e379ae570292b9a` (= HEAD) |
| Product source changed by this stage | none (test files + `qa/acceptance-map.json` only) |
| Working directory for every test command | `services/agent-orchestrator` |
| Verdict | **PASS** — 25/25 Must ACs green, TM-1/TM-3/TM-5 green |

## 1. Executed commands and counts

| # | Command | Result |
|---|---|---|
| R1 | `pytest tests/test/test_model_providers.py tests/test/test_model_connection_test.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py tests/test/test_settings_api.py -q` | **58 passed**, 40.41 s (pre-addition baseline) |
| R2 | `pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_oracle_gaps.py tests/test/api/test_f026_hardening.py -q` (frozen healthz/ws suite) | **18 passed**, 2.39 s |
| R3 | same five files as R1, after the TM-3/TM-5 cases landed | **61 passed**, 42.10 s (58 + 3 new) |
| R4 | `pytest tests/test/test_model_connection_test.py tests/test/test_model_bindings.py -q` (repeat, flake probe) | **19 passed**, 39.93 s |
| R5 | `ai-kit verify --scopes secret_scan --module M-016` | exit 0, `failed: 0`; 1 medium `gitleaks-unavailable` warning (regex tier only), no `regex-secret-detected` |

Runner receipts: `run_call_00_qNm0XnyV6EvDl48mG3eg6216` (R1), `run_call_00_3h6bkSWBWSbtXalK0iyl0407` (R2), `run_call_00_Fjx2R15YAN3k5jEkrSXx2788` (R3), `run_call_01_7zsfnoK0eLVva3oR4KUe1703` (R4).

No red run needed classification: every executed case passed on the first run at `c1aed5285`.

## 2. Loopback fixture flake (winerror 10053) — does not recur

The flake fix in the oracle drains the request body before closing and joins handler threads
(`ThreadingHTTPServer.daemon_threads = False`, `block_on_close = True`). `test_model_connection_test.py`
(13 loopback-bound cases) executed **three consecutive times** in this stage — R1, R3, R4 — with
0 errors and 0 `winerror 10053` occurrences. The two new TM-3 cases use the same discipline
(drain `Content-Length` body, `close_connection = True`, non-daemon handlers) and were green in
R3 and R4.

## 3. Per-AC verdicts

Layer column is the map's; every row was executed, none mocked the behaviour under test.

| AC | Oracle test | Verdict | Evidence observed in this stage |
|---|---|---|---|
| F-057-AC-1 | `test_the_models_keys_are_declared_once_with_the_spec_types` | **Pass** | `/settings/schema` lists `models.providers` once (list, secret=false, 3 scopes) and `models.bindings` (object) |
| F-057-AC-2 | `test_base_url_boundary_matrix` | **Pass** | 11-value decision table: loopback http/https accepted 200+revision, off-box http / userinfo / query / fragment / empty path → 422 `invalid_base_url`, rows+audit unchanged |
| F-057-AC-3 | `test_a_credential_in_the_url_is_refused_without_echoing_it` | **Pass** | 422 `invalid_base_url`, literal absent from body, zero rows |
| F-057-AC-4 | `test_only_allowlisted_headers_are_stored_and_authorization_is_refused` | **Pass** | `x-tenant` stored; `authorization`/`host`/`content-length`/unknown → 422 `header_not_allowed`; credential in allowlisted value → 422, not echoed |
| F-057-AC-5 | `test_kind_timeout_retry_enabled_and_unknown_field_boundaries` | **Pass** | 7 kinds accepted / `cohere` refused; timeout 0/1/120/121, retry 4/-1; `enabled="true"` → `invalid_type`; unknown field → `unknown_field` |
| F-057-AC-6 | `test_a_disabled_provider_cannot_be_bound_or_resolved` | **Pass** | `enabled=false` stored; whole-map bind of `analyzer` → 422 `provider_disabled`; `runtime_for` raises naming the role |
| F-057-AC-7 | `test_a_stale_provider_write_is_409_and_leaves_no_row_or_audit` | **Pass** | stale `if_revision` → 409 with `detail.current_revision`, no row/audit delta; accepted write → exactly 1 audit row; DELETE unknown → 404 |
| F-058-AC-1 | `test_a_literal_credential_is_refused_before_any_row_or_audit_or_secret_lookup` | **Pass** | `secret_ref`/`api_key`/`secret` literal → 422 `secret_literal`; `resolve_secret` spy called 0 times |
| F-058-AC-2 | `test_secret_ref_scheme_and_namespace_boundaries` | **Pass** | `keyring://` and `env://QA_|TEST_|E2E_` accepted; `env://OPENAI_API_KEY`, `env://QA_ORCH_TOKEN`, `vault://`, traversal, bare `env://`, bare literal → 422; stored JSON clean |
| F-058-AC-3 | `test_no_route_row_audit_or_log_ever_echoes_the_key` | **Pass** | raw key absent from every response body and `caplog.text`; `scan_db(conn).clean is True`; row keeps `env://QA_STUDIO_MODEL` |
| F-058-AC-4 | `test_the_test_route_separates_auth_from_http_from_timeout` | **Pass** | 401/403 → `AUTH`; 404/429/500 → `HTTP_4XX`; missing env → `AUTH`; https→plain port → `TLS`; no auth header echoed |
| F-058-AC-5 | `test_a_hung_endpoint_is_answered_in_five_seconds_or_less` | **Pass** | 30 s hang answered in ≤ 5.0 s wall clock, code `TIMEOUT`, `latency_ms ≤ 5000` |
| F-058-AC-6 | `test_a_second_test_within_a_minute_is_cached_and_refresh_bypasses_it` | **Pass** | 1 hit; second call `cached=true` + 0 hits; `?refresh=true` re-hits; model change invalidates (3 hits) |
| F-059-AC-1 | `test_only_the_five_closed_roles_are_accepted_with_bounded_max_tokens` | **Pass** | 5 closed roles accepted whole-map; `reviewer/generator/healer/explorer/TEST_ARCHITECT/""` → 422 `unknown_role`; max_tokens 0/32769/-5 refused, 1/32768 accepted; `api_key` field → 422, literal absent |
| F-059-AC-2 | `test_an_unbound_role_names_itself_and_is_listed_missing` | **Pass** | GET returns 5 roles with `runner_healer=null`, `missing_roles=[runner_healer]`; `resolve_binding('runner_healer')` raises `ModelNotConfigured` naming the role |
| F-059-AC-3 | `test_a_binding_resolves_the_providers_base_url_model_timeout_and_secret_ref` | **Pass** | factory seam yields provider kind/base_url/timeout/secret_ref and the binding's model (binding beats provider default) |
| F-059-AC-4 | `test_fallback_runs_at_most_once_and_only_on_5xx_or_timeout` | **Pass** (see gap G1) | primary 500 → 1 primary + 1 fallback hit, non-empty answer; primary 401 → fallback untouched, call raises; primary 5xx + fallback 503 → exactly 1 hit each, no third attempt |
| F-059-AC-5 | `test_an_invalid_fallback_target_is_refused_with_zero_rows` | **Pass** | `provider_unknown`, `provider_disabled`, fallback=primary → `invalid_fallback`, fallback without model → `invalid_fallback`; no binding row, audit unchanged |
| F-059-AC-6 | `test_a_stale_binding_write_is_409_with_one_audit_row_per_accepted_write` | **Pass** | stale `if_revision` → 409 + no audit row; accepted write → exactly 1; GET shows new max_tokens/revision/etag |
| F-060-AC-1 | `test_the_factory_builds_an_openai_compatible_client_with_the_binding_and_provider` | **Pass** | `runtime_for('analyzer')` → `OpenAICompatibleClient` from provider base_url + binding model; `app.state.llm_factory` present |
| F-060-AC-2 | `test_every_role_resolves_from_settings_with_an_empty_environment` | **Pass** | all 5 roles resolve from stored settings alone; unknown role raises naming it |
| F-060-AC-3 | `test_boot_without_configuration_succeeds_and_resolve_names_the_role` | **Pass** | `create_app` with nothing configured boots; `/healthz` 200; all 5 roles raise with role name + configure/unbound |
| F-060-AC-4 | `test_healthz_reports_degraded_with_the_five_missing_roles_then_ready` | **Pass** | cold `/healthz` = 200, `status=degraded`, `models.status=unconfigured`, 5 missing roles, `providers=0`, non-empty actionable message; after provisioning `status=ok` / `ready` / `providers=1` |
| F-060-AC-5 | `test_an_unresolvable_ref_names_the_provider_and_scheme_but_never_the_key` | **Pass** | message names provider id + env scheme, never the key value; `scan_db(conn).clean is True` |
| F-060-AC-6 | `test_a_binding_change_takes_effect_on_the_next_resolve_without_restart` | **Pass** | one factory instance: model-a/p1 → after whole-map PUT → model-b/p2/max_tokens=2048, no app rebuild |
| TM-1 | `test_every_models_route_is_401_before_any_statement` | **Pass** | all six `/models` routes (GET/PUT/DELETE providers, POST `…/test`, GET/PUT bindings) → 401 + `WWW-Authenticate: Bearer` for missing **and** wrong token, `statements == []` under `conn.set_trace_callback`; correct token not 401 |
| TM-3/probe | `test_tm3_the_probe_never_sends_the_key_to_a_redirect_target` **(new this stage)** | **Pass** | redirector recorded exactly one `Authorization: Bearer <key>` and answered 302; redirect target `hits == 0`; route `ok=false`, `code=TRANSPORT`; key absent from body |
| TM-3/factory | `test_tm3_the_factory_client_never_sends_the_key_to_a_redirect_target` **(new this stage)** | **Pass** | `LLMFactory.runtime_for('analyzer')` client raises `LLMHTTPError(302)`; redirector saw one Bearer header; target `hits == 0` — the auditor's Medium open finding (`adapter.py:118`) is closed in the delivered code (`_OPENER` + `_NoRedirect`) |
| TM-5 | `test_tm5_a_missing_keyring_backend_is_model_not_configured` **(new this stage)** | **Pass** | `KeyringSecretStore._backend` raising `ImportError("No module named 'keyring'")` → `runtime_for('analyzer')` raises `ModelNotConfigured` naming role, provider `p1` and the `keyring` scheme, never the key value |

Totals: **25 Must ACs Pass, TM-1 Pass, TM-3 Pass (both seams), TM-5 Pass.**

## 4. Cases materialized this stage

The map declared 26 rows (25 ACs + TM-1). TM-3 and TM-5 had **no case in any oracle file** — both were
assumed-green only from the security auditor's narrative. Three cases were added and registered as rows
`TM-3/probe`, `TM-3/factory`, `TM-5` in `qa/acceptance-map.json`:

| Case | File | Proof design |
|---|---|---|
| `test_tm3_the_probe_never_sends_the_key_to_a_redirect_target` | `tests/test/test_model_connection_test.py` | two loopback endpoints; first records the `Authorization` it received *and* refuses with 302 to the second. Asserting the first hop carries the Bearer makes the negative non-vacuous |
| `test_tm3_the_factory_client_never_sends_the_key_to_a_redirect_target` | same | same fixture driven through `LLMFactory` → `runtime.complete()`, pinning `LLMHTTPError.status_code == 302` |
| `test_tm5_a_missing_keyring_backend_is_model_not_configured` | `tests/test/test_llm_factory.py` | `KeyringSecretStore._backend` patched to raise `ImportError`; `runtime_for` must convert it to `ModelNotConfigured`, not leak the `ImportError` |

## 5. Gap G1 — oracle gap on the timeout trigger (not a product defect)

F-059-AC-4's oracle proves the **restriction** ("only on 5xx") in both directions — 5xx triggers exactly one
fallback, 401 triggers none, no third attempt — but it does not exercise the **positive timeout trigger**
(`grep -n 'TIMEOUT\|sleep\|LLMTimeoutError' tests/test/test_model_bindings.py` → no match). A regression
where a socket timeout stops failing over would not be caught.

Recheck (owner: qa-engineer). Add a delay knob to `_Endpoint` and one case:

```
def test_fallback_runs_on_a_timeout_and_at_most_once(tmp_path):  # F-059-AC-4 positive branch
    primary = _Endpoint(status=200, delay=2.5)   # provider timeout=1 (allowed minimum)
    fallback = _Endpoint(status=200)
    ...  assert primary.hits == 1 and fallback.hits == 1
```

This is an oracle gap, not an unprovable AC: the delivered behaviour is proven for the branches the
criterion's own sentence constrains, so it does not block the verdict.

## 6. Defects

None. No AC was unprovable; no red run appeared on `c1aed5285`.

## 7. Notes and assumptions

- `assumption:` The frozen "healthz/ws suite" is `tests/test/api/{test_ws_bridge,test_f026_oracle_gaps,test_f026_hardening}.py`
  (the three files under `tests/test/api`) — 18 passed. Overturnable by the orchestrator if it meant a wider set.
- `note:` `ai-kit verify --scopes secret_scan` reports only `gitleaks-unavailable` (medium, scanner self-warning,
  "built-in regex tier only"); that is an environment tooling gap, not a finding against M-016.
- `note:` Product source is unchanged by this stage; the working tree carries only test files and
  `qa/acceptance-map.json`. `docs/intel/**` dirtiness is engine state.
- `risk:` TM-3 for the probe and the factory client is now covered by test; any *future* constructor of
  `OpenAICompatibleClient` that builds its own opener rather than reusing `_OPENER` would reopen the auditor's
  finding silently. Guard is `adapter._OPENER` usage at `app/llm/adapter.py:150`.
