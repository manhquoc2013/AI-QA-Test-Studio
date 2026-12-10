---
feature-id: M-016
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-10T12:20:00Z
---
# Security review — M-016 Model Connections (HEAD `1101cab97`)

## Scope
- **Surface.** `/models` subtree, `app/models/{providers,bindings,provider_probe}.py`, `app/llm/{adapter,factory}.py`, `_models_health`/mounts in `app/api/server.py`, `SettingsStore._audit_item`.
- **Method.** OWASP ASVS 5.0 **Level 2** (V2, V4, V6, V8, V13, V14, V16); Top 10:2025 as coverage check; GenAI LLM Top 10 **2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) — same baseline as `03-threat-model.md`. Re-review of the two blockers from attempt 1 plus re-confirmation of TM-1/3/4/5.
- **Evidence basis.** No shell at this seat, so verdicts rest on **source anchors at this HEAD plus cited run receipts** (backend-developer wave-1 for the M-004 files; QA wave-2 for TM-1/TM-3/TM-5). Confidence is therefore `medium`; the commands the evidence audit must run are listed below.
- **Out of scope.** M-020 form, M-017 policy, keyring/TLS internals, supply chain (no dependency change; no advisory feed held).

## Verdicts
| ID | Verdict | Source anchor at `1101cab97` / cited receipt | Residual, owner |
|---|---|---|---|
| TM-1 | **closed** | Single mount `server.py:290`, settings at `:287`, gate in `dependencies` only; gate body unchanged (fail-closed, constant-time). Receipt: QA w2 — 401 with zero SQL statements across the subtree | Oracle still lists 6 of 7 routes (N-3) |
| TM-2 | **closed** | `_header_value` (`providers.py:206-270`): a value is `{"$secret": ref}` through `parse_secret_ref` (`:214-233`), else a single-line mask-clean string with `://` refused (`:251-259`), masker re-scan (`:260`) and credential shape refused — 16+ hex or 32+ opaque chars (`:202-203,261-269`); whole record re-scanned at `:377`; response masked at `:388`. Audit copy unchanged (`store.py:298-300`) but by construction holds only a ref or non-credential text | **Accepted as Low.** AC-4's frozen oracle asserts the plain `acme` path and AC-4's wording is "masking before the row", not ref-only; the refused class (credential-shaped) is a superset of every realistic provider key, and `headers` are still never sent outbound (`adapter.py:132-145` takes no headers) |
| TM-3 | **closed** | `_OPENER = build_opener(_NoRedirect())` (`adapter.py:53`) used at `:181` via `_transport()` (`:130`) whenever `urllib.request.urlopen` is stock; `redirect_request`→`None` (`:49-50`) makes urllib raise `HTTPError` instead of re-sending the bearer. Receipt: QA w2 — redirect target receives zero hits. Probe 3xx → `TRANSPORT` (`provider_probe.py:112-121`); fallback re-raises 302 (`status<500`) | **Low:** the no-redirect property is now conditional on the identity check `:127-129`; an in-process replacement of `urlopen` re-enables redirect-following. Not API-reachable — requires already-in-process code. Owner M-004 |
| TM-4 | **closed** | `_models_health` requires **both** keys (`server.py:196-206`) then `status()`; body carries status/roles/count/message only, `degraded|unconfigured`→`degraded` at `:296`, always 200 (F-026-AC-1); `status()` never calls `resolve_secret` (`factory.py:155-158`) | none |
| TM-5 | **closed** | `default_store()` cannot raise the ImportError (`data/secrets.py:57-59`, lazy import), so `except ImportError` → `ModelNotConfigured` naming role+provider+scheme (`factory.py:215-219`) is reachable; probe maps it to `AUTH`. Receipt: QA w2 — `ImportError` → `ModelNotConfigured` | `/healthz` still cannot report it (N-2) |
| N-1 | **closed** | `_transport()` (`adapter.py:117-130`): injected opener wins, else a replaced `urllib.request.urlopen` (detected against `_MODULE_URLOPEN`, `:56`) is adapted by `_UrlopenAdapter` (`:59-66`), else `_OPENER`. Source check: the patches at `test_test_architect.py:455,883` and `test_agent_runtime_contracts.py:134` now land on the transport by construction. Receipt: backend-developer — both M-004 files green | Re-run required (below) |
| N-2 | **open, Low** | `status()` (`factory.py:155-158`) performs no backend probe, so `/healthz` says `ready` while `runtime_for` raises `ModelNotConfigured` | Owner backend-dev; closure: probe importability without opening a secret (`importlib.util.find_spec("keyring")`) → `degraded`, or amend TM-5's clause 3 |
| N-3 | **open, Low** | `grep bindings/resolve` over `tests/` → 0 matches: the 7th route is in no test; TM-4's healthz oracle has no `resolve_secret` spy | Owner qa-engineer; both are gated/non-resolving by construction (`server.py:290`, `factory.py:155-158`) |
| N-4 | **closed** | `required.issubset(keys)` (`server.py:196-203`) returns `not_registered` for a partial registration instead of 500 | none |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `POST /models/providers/{id}/test?refresh=true` as unbounded outbound consumption | Token-gated, one request per call, 4.5 s wall clock; caller is the operator. Residual: no rate limit, recorded for M-017 | `provider_probe.py:141-176` |
| `GET /models/bindings/resolve` disclosing `base_url`/ids | Same principal may already read `/models/providers`; refs reduced to `scheme://***` and never resolved | `model_bindings_router.py:100-121` |

## Open items and the commands the evidence audit must run
| Item | Command / oracle |
|---|---|
| TM-2 residual, TM-3, TM-1, N-3 | `cd services/agent-orchestrator && python -m pytest tests/test/test_model_providers.py tests/test/test_model_connection_test.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` — plus the 401 matrix incl. `/models/bindings/resolve`, the redirect case (one request, no `Authorization` at the target) and a `{"$secret": ref}` header round-trip |
| N-1 | `python -m pytest tests/test/test_test_architect.py tests/test/test_agent_runtime_contracts.py -q` (must be green on `1101cab97`) |
| Audit/mask parity | `python -m pytest tests/test/test_settings_api.py -q`; then `python -m ruff check app tests` and `python scripts/check_layers.py` |

## Notes (key_findings)
- `note:` attempt-1 blockers are both resolved: TM-2 now refuses every credential-shaped plain header value while honouring AC-4's frozen `acme` case, and the M-004 transport seam is restored without weakening the production no-redirect path.
- `risk:` two Low residuals stay open with owners — N-2 (`/healthz` cannot see a missing keyring) and N-3 (6-of-7 route oracle, no `resolve_secret` spy). Neither is a trust-boundary gap; both are carried to the release note.
- `note:` `intel-drift:` n/a — no canonical intel is listed for this module. Functional, for the code reviewer: `Provider.headers` remains validated-but-unsent (`adapter.py:132-145`), which is what bounds the TM-2 residual.
- `journal:` `2026-12-10 · M-016 · security re-review @1101cab97: TM-1..TM-5 and N-1/N-4 closed; TM-2 residual accepted (mask-clean non-credential plain headers only); N-2/N-3 remain Low with owners.`
