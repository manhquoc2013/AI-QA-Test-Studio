---
feature-id: M-016
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-10T12:55:00Z
---
# Security review — M-016 Model Connections (HEAD `0cbd5d694`)

## Scope
- **Surface.** `/models` subtree, `app/models/{providers,bindings,provider_probe}.py`, `app/llm/{adapter,factory}.py`, `_models_health`/mounts in `app/api/server.py`, `SettingsStore._audit_item`.
- **Method.** OWASP ASVS 5.0 **Level 2** (V2, V4, V6, V8, V13, V14, V16); Top 10:2025 as coverage check; GenAI LLM Top 10 **2026** (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) — same baseline as `security/03-threat-model.md`.
- **Evidence basis.** No shell at this seat: verdicts rest on **source anchors at this HEAD plus cited run receipts** (backend-developer wave-1; QA wave-2 69-case suite, `run_call_00_p70f7tZTZpKgOap4VPbN7620`, 69 passed / 45.88 s, plus 18/18 frozen `tests/test/api/`). Confidence is `medium`; the commands the evidence audit must run are listed below.
- **Re-verified after `1101cab97` → `0cbd5d694`** (product code unchanged, tests + this report moved): every anchor below still resolves to the cited line.
- **Out of scope.** M-020 form, M-017 policy, keyring/TLS internals, supply chain (no dependency change; no advisory feed held).

## Verdicts
| ID | Verdict | Source anchor at `0cbd5d694` / cited receipt | Residual, owner |
|---|---|---|---|
| TM-1 | **closed** | Single mount `server.py:290`, settings at `:287`, gate attached at the mount only; gate body fail-closed and constant-time. Receipt: QA w2 — 401 with zero SQL statements across the subtree | Oracle still enumerates 6 of 7 paths (N-3) |
| TM-2 | **closed** | `_header_value` (`providers.py:206-270`): `{"$secret": ref}` via `parse_secret_ref` (`:214-233`), else single-line mask-clean string with any `://` refused (`:251-259`), masker re-scan (`:260`), credential shape refused — 16+ hex or 32+ opaque chars (`:202-203,261-269`); whole record re-scanned (`:377`); read masked (`:388`). **Receipt `test_model_providers.py:365-402`**: `Bearer …`, `sk-…`, 32-hex each 422 (`secret_literal`/`invalid_secret_ref`, shape rule asserted to fire), value never echoed, 0 settings rows, 0 audit, `scan_db` clean, and the `$secret` path stores canonically then masks the read | **Accepted as Low.** AC-4's frozen oracle asserts the plain `acme` path and AC-4's wording is "masking before the row"; the refused class is a superset of every realistic provider key, and `headers` are never sent outbound (`adapter.py:132-145`) |
| TM-3 | **closed** | `_OPENER = build_opener(_NoRedirect())` (`adapter.py:53`) reached via `_transport()` (`:117-130`) whenever `urllib.request.urlopen` is stock (`:56,128`); `redirect_request`→`None` (`:49-50`) raises `HTTPError` instead of re-sending the bearer. Receipt: QA w2 + `test_model_connection_test.py:440` (probe), `:462` (factory client), `:494` (injected opener keeps one request, no replay) | **Low:** an in-process reassignment of `urllib.request.urlopen` routes to `_UrlopenAdapter` (stock, redirect-following). `git grep "urllib.request.urlopen =" -- app` → none; not API-reachable. Owner M-004 |
| TM-4 | **closed** | `_models_health` requires **both** keys (`server.py:196-206`) then `status()`; body carries status/roles/count/message only; `degraded|unconfigured`→`degraded` (`:296`), always 200 (F-026-AC-1). **Receipt `test_llm_factory.py:348-366`**: `resolve_secret` spied in both modules, `calls == []` after `GET /healthz`, `models.status == "ready"` | none |
| TM-5 | **closed** | `default_store()` cannot raise the ImportError (`data/secrets.py:57-59`, lazy import), so `except ImportError` → `ModelNotConfigured` naming role+provider+scheme (`factory.py:215-219`) is reachable; probe maps it to `AUTH`. Receipt: `test_llm_factory.py::test_tm5_a_missing_keyring_backend_is_model_not_configured`, re-run in QA w2 | `/healthz` cannot observe it (N-2) |
| N-1 | **closed** | `_transport()` (`adapter.py:117-130`): injected opener wins, else a replaced `urllib.request.urlopen` (detected against `_MODULE_URLOPEN`, `:56`) is adapted by `_UrlopenAdapter` (`:59-66`), else `_OPENER`. Source check: the patches at `test_test_architect.py:455,883` and `test_agent_runtime_contracts.py:134` land on the transport by construction again | Receipt: backend-developer, both M-004 files green; re-run below |
| N-2 | **open, Low** | `status()` (`factory.py:155-158`) performs no backend probe, so `/healthz` says `ready` while `runtime_for` raises `ModelNotConfigured` | Owner backend-dev; closure: probe importability without opening a secret (`importlib.util.find_spec("keyring")`) → `degraded`, or amend TM-5 clause 3 |
| N-3 | **open, Low (narrowed)** | The healthz `resolve_secret` spy half is now **closed** (`test_llm_factory.py:348-366`), and the 7th route has behavioural cases (`test_llm_factory.py:320,337,341`); the TM-1 401 matrix still enumerates 6 of 7 paths — `/models/bindings/resolve` is not in it | Owner qa-engineer; the gate is structural (`server.py:290` applies to all 7), so this is coverage only |
| N-4 | **closed** | `required.issubset(keys)` (`server.py:196-203`) returns `not_registered` for a partial registration instead of a 500 | none |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `POST /models/providers/{id}/test?refresh=true` as unbounded outbound consumption | Token-gated, one request per call, 4.5 s wall clock; caller is the operator. Residual: no rate limit, recorded for M-017 | `provider_probe.py:141-176` |
| `GET /models/bindings/resolve` disclosing `base_url`/ids | Same principal may already read `/models/providers`; refs reduced to `scheme://***` and never resolved | `model_bindings_router.py:100-121` |

## Commands the evidence audit must run (`cd services/agent-orchestrator`)
- `python -m pytest tests/test/test_model_providers.py tests/test/test_model_connection_test.py tests/test/test_model_bindings.py tests/test/test_llm_factory.py -q` — 69-case suite; the TM-2 `:365`, TM-3 `:440/:462/:494`, TM-4 `:348` and TM-5 cases must pass.
- `python -m pytest tests/test/test_test_architect.py tests/test/test_agent_runtime_contracts.py -q` — N-1; must be green on `0cbd5d694`.
- `python -m pytest tests/test/test_settings_api.py -q` — audit/mask parity for the `models.providers` non-secret key.
- `python -m ruff check app tests` and `python scripts/check_layers.py`.

## Notes (key_findings)
- `note:` every attempt-1 blocker and its residual is either closed or reduced to a Low with an owner; the wave-2 cases prove the closures at the response and database boundary, not just in source.
- `risk:` two Lows remain — N-2 (`/healthz` cannot see a missing keyring) and N-3 (401 matrix enumerates 6 of 7 paths). Neither is a trust-boundary gap; both for the release note.
- `note:` `intel-drift:` n/a — no canonical intel is listed for this module. Functional, for the code reviewer: `Provider.headers` stays validated-but-unsent (`adapter.py:132-145`), which bounds the TM-2 residual.
- `journal:` `2026-12-10 · M-016 · security re-review @0cbd5d694: TM-1..TM-5, N-1, N-4 closed with wave-2 receipt cases; TM-2 residual accepted Low; N-2/N-3 remain Low with owners.`
