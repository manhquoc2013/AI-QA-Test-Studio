---
feature-id: M-020
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
module: M-020
claim_key: M-020
revision: 8466d55328bca03fdddf5fe310f097534c529d4c
last-updated: 2026-12-12
---
# M-020 — Security review of the realised diff (rev 8466d553)

## Scope
Surface: F-072/F-073 renderer (`api/settings.ts`, `api/models.ts`, `components/settings/{ConfigurationCenter,SchemaField,sections,AuditLog,themeStore,SettingsDialog}`, `App.tsx`, `ui/StateView.tsx`, `shell/theme.ts`) and the service doors it calls. Method: OWASP ASVS 5.0 **L2** (V1,V2,V3,V5,V8,V12,V13 — local UI, credential refs, bearer-gated loopback); OWASP Top 10:2025 as coverage check; OWASP GenAI LLM Top 10 2026 — **0 categories reached** (no prompt, retrieval, tool call or generated output in this diff; the only outbound calls are loopback `127.0.0.1:<port>`: `settings.ts:239`, `models.ts:53-57`, `McpConnections.tsx:172`), so the SecretMasker ordering is untouched and this diff adds no egress. Boundaries: TB-1 renderer→orchestrator, TB-2 store→DOM, TB-3 renderer→`app_settings`; TB-4/TB-5 unchanged. Out of scope: `services/**` and `apps/**` read-only; `docs/intel/**`; other modules; supply chain (no dependency or build change).
Commands: this chat holds **no exec tool** (`capability_status` → tool list has no shell), so no command ran and no exit code exists. The oracle I would run, from `apps/desktop-ui`, is `node --test tests/configuration_center.test.ts tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` — **not run**. Verification is read/grep at file:line, confidence capped at medium. Sink sweep `dangerouslySetInnerHTML|innerHTML|eval\(|new Function|href=|src=|console\.(log|error|warn|info)` over `apps/desktop-ui/src` → **0 matches**. The revision pin is the dispatch's; this seat cannot run `git rev-parse`, so sha→bytes is unverified here (risk line below).

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| SEC-R1 (=TM-1) | TB-3 | Second write door to a key whose owning route validates it (CWE-863/CWE-20). **Renderer half CLOSED; service half OPEN.** | Residual `AV:L/AC:L/AT:P/PR:L/UI:N/VC:N/VI:H/VA:N/SC:L/SI:H/SA:N` **Medium**, outside this surface (unchanged from design) | Closed by construction: `sections.ts:37` now maps `models.`→providers (TM-1(c) alias fixed, `sections.ts:5-7,37`); `DOMAIN_OWNED_KEYS` `sections.ts:114-123`; `ConfigurationCenter.tsx:234-252` returns a read-only `Field`/`<p>` **before** `SchemaField`, so no `onChange` exists, no draft can be created, and `changedKeys` (`:84`) — the only input to the PUT loop (`:145-155`) — can never carry the key. OPEN residual: `settings_router.py:117-158` → `store.py:169-177` still runs only `validate_value`, so any non-M-020 client can persist a `models.providers` record that skips `providers.validate_provider` (`model_providers_router.py:206-222`). Compensating: `_refuse_literal` (`registry.py:225-245`), `mask_value` (`:228`), `parse_secret_ref` namespace denial. | Route A: dispatch per-key validators or refuse a domain key on the generic PUT. | `backend-developer` (M-015/M-016) |
| SEC-R2 (=TM-2) | TB-2 | Locator of a non-secret composite reaching the DOM; mask round-trip (CWE-200/CWE-201). **CLOSED.** | — none open | The key is never rendered (`ConfigurationCenter.tsx:234-252`); a secret-bearing structured value is read-only through `containsSecret` (`SchemaField.tsx:39-49`, applied `:265-279`); the mask is a `Badge`, never an input value (`:233-237`), so it cannot be round-tripped, and a cleared field yields `undefined` (`:220-223`) which `ConfigurationCenter.tsx:84` filters and `:147` skips. Residual LOW is SEC-R5. | none | — |
| SEC-R3 (=TM-3) | TB-1 | 3xx re-sending `Authorization: Bearer` to a new host (CWE-601/CWE-200). **CLOSED, and the theme write inherits it.** | — none open | `api/settings.ts:239-243` sets `redirect: "error"` inside the single `requestJson` (`:230`) that every settings call uses; `models.ts:10,53-57` and `themeStore.ts:69,79` go through it, never a bare `fetch`. `ui.theme` is now shipped (`server.py:110-117`, `registry.py:377-384`), so `persistThemeChoice` is a live write and still pinned. | none | — |
| SEC-R4 (new) | TB-3 | **`mcp.connections` is editable through the generic JSON box**, so `PUT /settings/mcp.connections` skips `connection_keys.validate_record` and the route's loader-supplied `manifest_sha256` (`connection_keys.py:81-100`; generic door `store.py:176`). LOW. | `AV:L/AC:H/AT:P/PR:L/UI:P/VI:L/VC:N` — **Low** (same token can call the domain route) | Path: MCP tab (`SettingsDialog.tsx:555-560`) → `ConfigurationCenter` section `mcp` → `JsonField` (`SchemaField.tsx:169-181`). No elevation: the token holder could already `PUT /mcp/connections/{id}`; a forged digest fails closed at the spawn gate; unknown fields are refused by `validate_record` on read. Same class as SEC-R1, one tab over. | Add `mcp.connections` to `DOMAIN_OWNED_KEYS`, or land route A. | `frontend-developer` (+`backend-developer`) |
| SEC-R5 (new) | TB-2 | `containsSecret` matches **key names only** (`SchemaField.tsx:31,39-49`), so a locator string under a benign key name (`auth`, `base_ref`) in a *non-domain* composite value would render. LOW, unreachable today. | `AV:L/AC:H/AT:P/PR:H/UI:P/VC:L` — **Low** | Registered composites are `models.*`, `mcp.*`, `skills.*` (`model_keys.py:18-31`, `connection_keys.py:58-71`, `registry.py:346-365`); the only locator-bearing one is `models.providers`, which is never rendered. | Also match `/^(keyring\|env):\/\//` in string values. | `frontend-developer` |

## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Unvalidated schema input → DOM (XSS) | No HTML sink; every schema value renders as React text or an escaped attribute; there is no `href`/`src` anywhere in `src`, so no `javascript:` URL path exists | Sink sweep (0 matches); `SchemaField.tsx:124-191,288-305`; `Field`/`TextInput` `value`/children |
| Token or secret in logs / in the audit view | No `console.*` in `src`; the service logs the key only; the audit table renders key/scope/actor/revision/at and never `old_value`/`new_value` (they reach renderer memory via `settings.ts:141-142` but are never rendered) | `store.py:288-289`; `AuditLog.tsx:88-96` |
| Prototype pollution via a schema key name | Space-separated computed keys and `Object.fromEntries` define own properties and never invoke the `__proto__` setter; keys are code-declared and unknown keys are refused before a transaction | `ConfigurationCenter.tsx:53,108-122`; `store.py:169`; `registry.py:306`; `sections.ts:114-127` |
| "Nâng cao" raw fallback rendering arbitrary registry values | The fallback renders escaped text, the secret guard runs first, and **no registered key is unmapped today** (ui/provider/models/reasoning/mcp/skills cover the registry), so the section is empty in the shipped build | `SchemaField.tsx:265-305`; `sections.ts:26-68`; `server.py:110-117` |
| Unsafe `href`/`src`, `eval`, `new Function` | 0 occurrences across the renderer | Sink sweep |
| `getJson`/`McpConnections` bare `fetch` without a redirect pin | Real, but pre-existing (M-007/M-018) and byte-unchanged by this wave; not M-020's to close | `http.ts:41`; `McpConnections.tsx:172`; `runs.ts:113`; `skillsClient.ts:90` |

## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| — none blocking M-020 | — | — |
| SEC-R1 residual (service, non-blocking) | `backend-developer` | `PUT /settings/models.providers` with `headers:{"x-evil":"<32-hex>"}` or `secret_ref:"env://OPENAI_KEY"` ⇒ 4xx, 0 rows, 0 audit entries; e.g. `python -m pytest services/agent-orchestrator/tests/test/test_model_providers.py -q -k settings` |
| No regression guard pins today's closures | `qa-engineer` / `frontend-developer` | `configuration_center.test.ts` asserts `redirect: "error"` in `settings.ts`, a `models.providers` fixture renders no control, and no `/keyring:\/\/\|env:\/\//` reaches rendered text |

## Notes (key_findings)
- `risk:` receipt `8466d553…` is the dispatch's reading; this seat has no shell, so `git rev-parse HEAD` and "diff empty since 820322b56" were **not** re-run — orchestrator should confirm before release.
- `note:` TM-1(c) verified fixed: `sections.ts:37` maps `models.` so the credential record lands in "Nhà cung cấp model" instead of "Nâng cao".
- `note:` `docs/modules/M-020-workbench-ux/qa/acceptance-map.json` is the only file committed after the previous receipt; it is documentation and changes no reviewed byte.
- `note:` intel-drift: **false** — the brief names no canonical intel; no role slug was compared.
- Journal line for the file's owner: `2026-12-12 — M-020 security review re-certified at 8466d553: TM-2/TM-3 closed, TM-1 closed in renderer scope (models. alias + read-only domain keys); service-side validator dispatch in store.put still owed by M-015/M-016; mcp.connections generic JSON door recorded LOW.`
