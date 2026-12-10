---
module: M-016
stage: engineering-qa-engineer-wave-1
status: complete
verdict: pass
authored: 2026-12-10
revision: 2 (corrections applied, receipts re-taken after the last edit)
inputs:
  - ba/00-lean-spec.md
  - _features/F-057-provider-records/feature-brief.md
  - _features/F-058-secrets-connection-test/feature-brief.md
  - _features/F-059-role-model-bindings/feature-brief.md
  - _features/F-060-runtime-wiring-factory/feature-brief.md
  - docs/modules/M-015-configuration-core/qa/acceptance-map.json (precedent)
artifacts:
  - docs/modules/M-016-model-connections/qa/acceptance-map.json
  - services/agent-orchestrator/tests/test/test_model_providers.py
  - services/agent-orchestrator/tests/test/test_model_connection_test.py
  - services/agent-orchestrator/tests/test/test_model_bindings.py
  - services/agent-orchestrator/tests/test/test_llm_factory.py
---

# M-016 Model Connections — wave-1 acceptance oracle

## 1. What this wave delivers

The executable oracle for 25 Must acceptance criteria (F-057-AC-1..7, F-058-AC-1..6,
F-059-AC-1..6, F-060-AC-1..6) plus the cross-cutting TM-1 gate on `/models`. Every
criterion has one entry in `qa/acceptance-map.json` naming the exact file, the exact
test function, the observable evidence and the layer (unit / API / gate).

The specification governs: the four test files are written against
`ba/00-lean-spec.md` and the four feature briefs, not against any design or existing
implementation. M-016 product code does not exist yet (`app/models/registry.py`,
`app/llm/factory.py` and the `/models` router are absent; `app/api/server.py` mounts
`/settings` only), so this is a correctly red test-first oracle.

## 2. Oracle design

| Criterion family | Level | Why this level still observes the failure |
|---|---|---|
| Provider records, bindings, `/healthz`, 401 gate | API (`TestClient` over `create_app`) | the contract is the HTTP answer *and* the persisted row; every refusal asserts both |
| Secret handling | API + DB + log scan | a literal that slips through shows up as a row, an audit row, a response body or a `caplog` line — all four are read |
| Connection test bound / cache / taxonomy | API over loopback `http.server` | the endpoint counts its own hits and a 30 s hang is a real hang, not a mock; `elapsed <= 5.0 s` is wall clock |
| Factory wiring | unit (`LLMFactory(settings)`) | AC-1/AC-2/AC-5/AC-6 are resolution semantics, not HTTP |

Two oracles per critical claim: the 401 gate asserts the status **and** zero statements
via `connection.set_trace_callback`; every refused provider/binding write asserts the
wire code **and** that `app_settings` / `app_settings_audit` row counts did not move;
the leak criteria assert the response text **and** `scan_db(conn).clean`.

Boundary/negative coverage: the 12-case `base_url` decision table, timeout
`0/1/120/121`, retry `0/3/4/-1`, `max_tokens` `0/1/4096/4097/-5`, secret-ref scheme and
namespace matrix, 401/403 vs 404/429/500 vs hang.

## 3. Execution receipts (this revision, after the last edit)

**Oracle files — expected red before development.**

```
cwd: services/agent-orchestrator
command: python -m pytest tests/test/test_model_providers.py \
         tests/test/test_model_connection_test.py \
         tests/test/test_model_bindings.py \
         tests/test/test_llm_factory.py tests/test/test_settings_api.py -q
outcome: exit 1 — 42 failed, 16 passed in 2.75s
```

- 42 failed = every new oracle test. Each message is `Failed: missing implementation
  seam app.models.registry (No module named 'app.models.registry')`. No test reached a
  product assertion. This is **red-before-development**, the expected wave-1 state; it
  is not a product defect and must not be triaged as one.
- 16 passed = the frozen `test_settings_api.py` suite, green in the same invocation.

**Frozen `/healthz` / F-026 suite — reused, unchanged, green.**

```
command: python -m pytest tests/test/api/test_ws_bridge.py \
         tests/test/api/test_f026_oracle_gaps.py tests/test/api/test_f026_hardening.py -q
outcome: exit 0 — 18 passed in 1.62s
```

**Lint — the pinned ruleset, on the files this wave added.**

```
cwd: services/agent-orchestrator
command: python -m ruff check tests/test/test_model_providers.py \
         tests/test/test_model_connection_test.py tests/test/test_model_bindings.py \
         tests/test/test_llm_factory.py
outcome: exit 0 — All checks passed!
```

Not run in this wave: `python scripts/check_layers.py` and the module's four-file pytest
gate (no product code changed, so the invariant has nothing new to judge). The suite run
for the implementation revision belongs to the test seat.

## 4. Reuse and frozen files

- `services/agent-orchestrator/tests/test/test_settings_api.py` — reused as the oracle for
  settings revision/ETag/audit semantics; **not modified** (16 passed above). M-016's
  providers and bindings are `models.providers` / `models.bindings` values in that store,
  so its guarantees are inherited.
- `tests/test/api/test_f026_*.py`, `test_ws_bridge.py` — the existing `/healthz` probe;
  **not modified** (18 passed above). `test_llm_factory.py` asserts only the additive
  `models` block and keeps the frozen claim "`/healthz` stays HTTP 200".
- `app/api/server.py`, `app/settings/**`, `app/security/**`, `app/llm/adapter.py` — read
  only, never edited by this seat.

## 5. Contracts this oracle pins (design must satisfy them or this seat re-issues the map)

These are test-side adapters, not specification choices. They are pinned because M-016
must expose *some* seam and a test cannot guess one at run time:

1. `app.models.registry.MODEL_SETTING_KEYS` — the `SettingKey` tuple for
   `models.providers` (`list`) and `models.bindings` (`object`), passed through
   `create_app(settings_keys=...)`. Consistent with `DEFAULT_SETTING_KEYS = ()` at
   `app/settings/registry.py:340` and M-015's "keys are injected" precedent.
2. `app.llm.factory.LLMFactory` with `LLMFactory(settings)`, `resolve(role)` and
   `runtime_for(role)`; `create_app` sets `app.state.llm_factory`.
3. Routes `GET/PUT/DELETE /models/providers[/{id}]`, `POST /models/providers/{id}/test`
   (`?refresh=true`), `GET /models/bindings`, `PUT /models/bindings`,
   `GET /models/bindings/resolve?role=`.
4. Wire codes asserted literally: `invalid_base_url`, `header_not_allowed`,
   `unknown_field`, `invalid_kind`, `provider_disabled`, `secret_literal`,
   `invalid_secret_ref`, `unknown_role`/`invalid_role`, `unknown_provider`,
   `invalid_fallback`, `unbound_role`. Connection-test vocabulary:
   `AUTH | HTTP_4xx | TIMEOUT | TLS | DNS`.
5. `GET /healthz` → HTTP 200 with `models: {status, missing_roles, providers, message}`,
   `status="degraded"` when unconfigured (BA OD-3).

If the solution designer chooses a different seam, the change returns through this seat:
a test change is a contract change.

## 6. Corrections applied in revision 2

1. `test_model_connection_test.py` — the helper `test_endpoint(...)` was collected as a
   test because of its `test_` prefix (the 1 error in revision 1's run). Renamed to
   `run_test_route(...)` and all **9** call sites updated; the revision-2 run shows
   `42 failed` with **0 errors** and no `NameError`.
2. `test_model_connection_test.py` — `log_message` now matches
   `BaseHTTPRequestHandler.log_message(self, format, *args)`; the Pyright
   `reportIncompatibleMethodOverride` is gone.
3. `test_llm_factory.py` — removed a tautological `assert ... or True` so every assertion
   in the file can fail.
4. Receipts re-taken after these edits (§3); the reported outcome is the post-edit run.

## 7. Gaps and residual risk

- **`fallback` oracle is the weakest pin (F-059-AC-4).** It drives the runtime through
  `runtime.complete(...)`, falling back to `runtime.llm.complete(...)`, and imports the
  `AgentRuntime` seam existentially. If the runtime exposes a different entry point, the
  test is red for the wrong reason; the AC (fallback at most once, only on 5xx/timeout) is
  correct and stays. The developer names the entry point and this seat re-issues the test.
- **`/models/bindings/resolve` is not named in the brief** (F-059-AC-3 requires the
  resolved config to be observable). It is a read-only projection pinned to keep the
  criterion machine-checkable; if the designer declines the route, AC-3 is still proven by
  the `LLMFactory.resolve` half of the same test and the route assertion is dropped on
  re-issue.
- **No DNS-failure oracle.** `TLS` is proven by an https request against a plain-HTTP
  loopback port; `DNS` is accepted as an alternative there but not forced, because a real
  NXDOMAIN lookup would make the test depend on host resolver timing.
- **Secrets tests use `env://` refs only** (BA OD-1 namespace `QA_/TEST_/E2E_`). No
  keyring path is exercised; that stays M-012's oracle.
- The `if_revision`/409 and audit-count semantics are asserted through M-016's routes, not
  only through `test_settings_api.py`; if the product reuses the settings routes for
  provider writes the map must be re-cut.

## 8. Verdict

Pass for the wave-1 oracle. All 26 map entries name an existing test function in a file
this seat authored, each AC carries a falsifiable observation, frozen files are intact and
green (16 + 18 passed), lint is clean, and the 42 reds are one signal repeated: the module
has no implementation yet.
