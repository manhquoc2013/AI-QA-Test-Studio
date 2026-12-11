---
feature-id: M-020/F-072+F-073
stage: utility-security-auditor-review
agent: security-auditor
verdict: Changes-requested
last-updated: 2026-12-12
---

# M-020 — Security review of the realised diff (F-072 Configuration Center, F-073 States/a11y)

## Scope
Surface: web (React/Tauri renderer) + the service write door it now exposes. Method: OWASP ASVS 5.0 **level 2** (local-but-personal-data UI, bearer-gated service), chapters V1,V2,V3,V5,V8,V12,V13; OWASP Top 10:2025 as coverage check (A01,A03,A08,A09 touched, no new exposure). Boundarings traced: TB-1 renderer→orchestrator (bearer, loopback), TB-3 schema-renderer→`app_settings` (the second write door), TB-2 store→DOM (masking). Files read at line level: `api/settings.ts`, `api/http.ts`, `components/settings/{sections,SchemaField,ConfigurationCenter,AuditLog}.tsx|ts`; service-side read-only `settings_router.py:111-123`, `store.py:143-199`, `resolve.py:294-320`, `registry.py:220-235`, `model_keys.py:1-9`, `providers.py:42-113,207-232,330-391`, `secret_masker.py:96-151`.
**Commands run: none** — this seat held no shell this turn; every claim below is a file:line read, so confidence ceiling is `medium`. Out of scope: `services/**` and `apps/**` are read-only here; `docs/intel/**`; other modules.

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-R1 (=TM-1) **OPEN** | TB-3 | `PUT /settings/models.providers` never runs `providers.validate_provider`: unknown-field refusal, `HEADER_ALLOWLIST`, `kind` enum, `base_url` scheme/userinfo rules, `secret_ref` namespace check and timeout/retry bounds are all skipped (CWE-20/CWE-693). Delivered UI makes this a first-class door: prefilled JSON editor at `SchemaField.tsx:149-160,241-269`, write at `ConfigurationCenter.tsx:133`. | `CVSS:4.0/AV:L/AC:L/AT:P/PR:L/UI:N/VC:N/VI:H/VA:N/SC:L/SI:H/SA:N` — **Medium** | `settings_router.py:117` `put_setting` has no `models.*` dispatch → `store.py:176` `validate_value(spec, value)` only. `model_keys.py:3-5` states the catalog "never hands a secret value to `mask_ref`" *because* validation is "per element by app.models.providers" — that per-element call does not happen on this path. Partial control: `registry.py:225-235` `_refuse_literal` refuses anything `mask_value` would alter. Escape, documented by the domain module itself (`providers.py:212`): a pattern-less literal under a header name outside the allowlist (e.g. 32-char hex under `x-tenant`) is not masked → stored plaintext in `app_settings` + audit and forwarded by the M-016 factory. Precondition: bearer + local operator (Q-04 single OS user). Compensating at resolve: `parse_secret_ref` denies ORCH/APP/HOST/AWS/OPENAI/ANTHROPIC namespaces, so no ambient credential is read. | Route A (service): dispatch per-key validators in `store.put` (or refuse a registered domain key on the generic door). Route B (M-020 only): render keys whose owner declares a validator as read-only, linking to the M-016 route. | backend/service seat (M-015/M-016 lane); M-020 route-B = frontend wave 2 |
| SEC-R2 (=TM-2, first half) **OPEN** | TB-2 | Non-`secret` composite values reach the DOM unmasked: the provider list arrives with real `secret_ref` and header `$secret` locators and is stringified into a text input (CWE-200). | `CVSS:4.0/AV:L/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** (downgraded from design **Medium**; see dismissal D6) | `model_keys.py:3` "both plain" (`secret=False`) → `resolve.py:298-299` masks only `spec.secret` → `ConfigurationCenter.tsx:53` records → `SchemaField.tsx:85` `current = stored.value` → `:242` `JSON.stringify(current)` → `TextInput`. Now lands in section S2 "Nhà cung cấp", not "Nâng cao", because of the `models.` alias (`sections.ts:37`). Compensating: what is exposed is a *ref*, never a literal (`registry.py:225-235`), and only the OS user who owns the keyring/env can see it. | Mask refs on render for non-secret composites (`scheme://***`, reuse `maskedRef`), or have the service deep-mask `*_ref`/`$secret` on resolve. | frontend wave 2 |
| SEC-R3 (=TM-3) **CLOSED** | TB-1 | 3xx could not re-send `Authorization: Bearer` to a new host. | — | The new wire pins it: `settings.ts:239` `redirect: "error"` on every settings call; the only remaining `getJson` caller is `shell/ProjectSwitcher.tsx:50` (`/projects`, no settings data). | none for this diff | — |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| D1 Masked `***` round-tripped over a real ref (credential loss) | **Closed.** A secret field ignores stored value for editing, only a typed ref becomes a wire value, and "untouched" is skipped before PUT. | `SchemaField.tsx:185-199`, `ConfigurationCenter.tsx:108-111,132`; `isMasked` guard `SchemaField.tsx:26-29` |
| D2 Unvalidated schema input → DOM (XSS) | No HTML sink in `src`: zero matches for `dangerouslySetInnerHTML|innerHTML|href=|src=|eval(|new Function`; every schema field renders through React `value`/text children. | grep over `apps/desktop-ui/src` → "No matching lines" |
| D3 Token/secret written to logs or the audit view | No `console.*` in the settings source; error text is path+status/code only, never the body; `AuditLog` renders key/scope/actor/revision/at and **no** old/new value. | grep `console.(log|error|warn...)` → none; `AuditLog.tsx:82-96` |
| D4 Prototype pollution via a schema key name | Keys are computed properties (`{...current,[key]:value}`, `Object.fromEntries`), which define own properties and never invoke the `__proto__` setter; `fieldId` is sanitised; an unknown key cannot be created (catalog lookup refuses it). | `ConfigurationCenter.tsx:53,107`; `SchemaField.tsx:84`; `registry.py:270-272`, `settings_router.py:112` |
| D5 "Nâng cao" raw fallback renders arbitrary registry values | Rendered into `<TextInput value>` (escaped text, no HTML), and the write still passes type coercion + literal refusal. Residual write-integrity is SEC-R1. | `SchemaField.tsx:252-255` |
| D6 Why SEC-R2 is Low, not Medium | Downgrade is evidenced, not assumed: the value is structurally a ref (literal refused before storage on this path), disclosure is same-OS-user, and the secret itself is never sent. Original rating **Medium** retained for the record; closure still owed. | `registry.py:225-235`, `model_keys.py:3`, `SchemaField.tsx:184-199` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| SEC-R1 | backend/service seat (M-015/M-016) or M-020 wave 2 for route B | A test that `PUT /settings/models.providers` with `headers: {"x-tenant": "<32-hex>"}`, `base_url: "https://u:p@evil.tld/v1"`, or `secret_ref: "env://OPENAI_API_KEY"` is refused `4xx` with no row and no audit entry — e.g. `python -m pytest services/agent-orchestrator/tests/test/test_model_providers.py -q -k settings_put`. On this revision no test exercises the settings door at all (grep for `/settings/models` / `validate_provider` in `tests/` → no match), so the check is red by absence, not by a failing assertion. |
| SEC-R2 | frontend wave 2 | `GET /settings` response for `models.providers` (or the rendered field) contains no `://` scheme other than `<scheme>://***`; a DOM assertion on the S2 field value. |

## Notes for the orchestrator (should-fix, not blocking)
- `apps/desktop-ui/src/api/http.ts:10-23` still follows redirects for `/projects` (`ProjectSwitcher.tsx:50`) carrying the same bearer — pre-existing, same TB-1 token, not introduced here; owner: shell wave.
- `SchemaField.tsx:242` seeds JSON text once per mount, so a reload after save leaves stale list text; a later edit PUTs the stale whole list under a whole-key revision (lost update of sibling providers, CWE-362) — single local operator, low.
- intel-drift: **false** — no canonical intel named in the brief; role slugs not asserted here.
- Journal line for whoever holds `docs/JOURNAL.md`: `2026-12-11 — M-020/F-072+F-073 security review: TM-3 closed (redirect:"error"); TM-1 models.* alias fixes only sectioning, store.put still skips providers.validate_provider (open, backend owner); TM-2 composite refs still render unmasked (open, Low, FE owner).`
