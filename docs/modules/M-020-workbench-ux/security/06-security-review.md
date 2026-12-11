---
feature-id: M-020/F-072+F-073
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-12
---

# M-020 — Security review of the realised diff (restored and re-signed, rev bf1a4170b)

Re-signed against commit bf1a4170b after a release-bound rollback; code unchanged since the previous review.

## Scope
Surface: web renderer (React/Tauri) + the service write door its settings popup can reach. Method: OWASP ASVS 5.0 **level 2** (local UI holding personal data, bearer-gated loopback service), chapters V1,V2,V3,V5,V8,V12,V13; OWASP Top 10:2025 as coverage check (A01,A03,A08,A09; no new exposure). Boundaries traced: TB-1 renderer→orchestrator (bearer), TB-2 store→DOM (masking), TB-3 schema renderer→`app_settings` (generic write door). Re-confirmed on `bf1a4170b` at line level: `api/settings.ts:236-240` (`redirect: "error"` at `:239`), `sections.ts:114-123` (`DOMAIN_OWNED_KEYS`), `SchemaField.tsx:39-49` (`containsSecret`), plus `ConfigurationCenter.tsx:216-239`, `SchemaField.tsx:262-279`, `AuditLog.tsx:90-94`, `themeStore.ts:62-93`, `shell/ProjectSwitcher.tsx:50`; service side read-only `settings_router.py:111-123`, `store.py:143-199`, `resolve.py:294-320`, `registry.py:225-235`, `providers.py:42-113,207-232`.
These are the same bytes as the previous review, so every disposition below stands unchanged rather than being re-argued; this pass re-read the three decisive regions to confirm that, it did not re-derive them.
Checks: this seat holds **no shell** (no exec tool granted), so no command was run and no exit code exists to report; verification is by `read`/`grep` at file:line, and the stage owns no automated check of its own. Prior sink sweep over all of `apps/desktop-ui/src` for `dangerouslySetInnerHTML|innerHTML|href=|console.(log|error|warn)|redirect:|getJson` returned **5 matches, all expected**: `api/settings.ts:13,239`, `api/http.ts:10`, `shell/ProjectSwitcher.tsx:3,50`. No HTML sink, no `href`, no console logging. Out of scope: `services/**` and `apps/**` read-only; `docs/intel/**`; other modules.

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-R1 (=TM-1) **CLOSED in M-020 scope**, residual open at the service door | TB-3 | Generic `PUT /settings/{key}` reaches `store.put` with only `validate_value`, so a hand-built `models.providers` record skips `providers.validate_provider`; the popup no longer offers that door (CWE-20). | `CVSS:4.0/AV:L/AC:L/AT:P/PR:L/UI:N/VC:N/VI:H/VA:N/SC:L/SI:H/SA:N` — **Medium**, outside the reviewed surface | Closed by construction: `sections.ts:114-123` declares `DOMAIN_OWNED_KEYS` (`models.providers`, `models.bindings`) and `ConfigurationCenter.tsx:220-239` returns an early read-only `Field` **without rendering `SchemaField`** — no `onChange` is wired, so no draft can exist and `changedKeys` (`:75`, sole input to the PUT loop `:136-145`) can never contain them. Residual: any *other* client still hits `settings_router.py:117` → `store.py:176`, contradicting `model_keys.py:3-5`; the escape documented at `providers.py:212` (pattern-less literal under a non-allowlisted header name) survives, bounded by `_refuse_literal` (`registry.py:225-235`) and `parse_secret_ref` namespace denial. | Route A only: dispatch per-key validators inside `store.put`, or refuse a domain-registered key on the generic door. | `backend-developer` (M-015/M-016) |
| SEC-R2 (=TM-2) **CLOSED** | TB-2 | Credential locators of a non-secret composite could reach the DOM. | — | Two independent closures: the key is never rendered (`ConfigurationCenter.tsx:220-239`), and any structured value holding `$secret`/`secret_ref`/token-shaped keys renders a read-only note instead of a JSON box (`SchemaField.tsx:39-49`, applied `:265-279`). Secret fields keep `maskedRef` display (`:206-207`) and never PUT the mask (`:220-223`). | none | — |
| SEC-R3 (=TM-3) **CLOSED, holds on the new write path** | TB-1 | A 3xx re-sending `Authorization: Bearer` to a new host. | — | `api/settings.ts:239` `redirect: "error"` inside the single `fetch` at `:236-240`, used by every settings call; the added theme write inherits it (`themeStore.ts:62-93` uses `fetchSchema`/`fetchSettings`/`putSetting`, never a bare `fetch`). Only redirect-following caller left is `shell/ProjectSwitcher.tsx:50` (`/projects`, no settings data). | none | — |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| D1 Whole-form save round-trips `***` over a real ref | Cleared text yields `undefined`, and `save` skips undefined before PUT. | `SchemaField.tsx:220-223`, `ConfigurationCenter.tsx:114-117,138` |
| D2 Unvalidated schema input → DOM (XSS) | No HTML sink in `src`; every schema field renders through React `value`/text children. | sink sweep above |
| D3 Secret or token in logs / audit view | No `console.*` in the app source; audit renders key/scope/actor/revision/at only, never old/new value. | sweep above; `AuditLog.tsx:90-94` |
| D4 Prototype pollution via a schema key name | Computed properties and `Object.fromEntries` define own properties and never invoke the `__proto__` setter; `fieldId` sanitised; unknown keys refused by the catalog. | `ConfigurationCenter.tsx:53,113`; `SchemaField.tsx:104`; `registry.py:270-272` |
| D5 "Nâng cao" raw fallback renders arbitrary registry values | Escaped `TextInput` value, no HTML sink; a secret-bearing value is read-only there too. | `SchemaField.tsx:265-279,288-305` |
| D6 `containsSecret` depth cap (6) | A `$secret` nested deeper would fall back to the JSON box, but no registered non-domain key has a composite shape and `_refuse_literal` still runs server-side → unreachable today; recommendation only. | `SchemaField.tsx:40`; `registry.py:225-235` |
| D7 JSON string built before the read-only branch | `useState` runs before the early return (hooks rule), so the string is materialised in memory but never rendered or transmitted. | `SchemaField.tsx:262,265` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — none blocking this module | — | — |
| SEC-R1 residual (service, non-blocking for M-020) | `backend-developer` (M-015/M-016) | A test that `PUT /settings/models.providers` with `headers: {"x-tenant": "<32-hex>"}`, a `base_url` carrying userinfo, or `secret_ref: "env://OPENAI_API_KEY"` is refused `4xx` with no row and no audit entry — e.g. `python -m pytest services/agent-orchestrator/tests/test/test_model_providers.py -q -k settings_put`. No test in `services/agent-orchestrator/tests/` exercises the settings door today (grep → no match), so the oracle is red by absence. |

## Notes (recommendations, non-blocking)
- `shell/ProjectSwitcher.tsx:50` still uses the redirect-following `getJson` for `/projects` with the same bearer — pre-existing, untouched by this wave; owner `frontend-developer`.
- `SchemaField.tsx:262` seeds JSON text once per mount, so a reload after save leaves stale list text (lost update of sibling values on a later whole-key PUT) — low, single local operator.
- `themeStore.ts:88-92` swallows a failed `ui.theme` write and falls back to the local mirror — right for availability, but an operator sees no signal that the store copy diverged.
- intel-drift: **false** — no canonical intel named in the brief.
- Journal line for whoever holds `docs/JOURNAL.md`: `2026-12-11 — M-020/F-072+F-073 security review restored and re-signed against bf1a4170b after release-bound rollback: TM-2/TM-3 closed, TM-1 closed in M-020 scope; service-side validator dispatch in store.put still owed by M-015/M-016.`
