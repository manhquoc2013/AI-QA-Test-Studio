---
feature-id: M-018
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-10
---

# M-018 — security review of the realised diff (re-certification)

## Scope
Revision `6b1f1218e` (HEAD; tree clean for every code path — `changes_walkthrough` shows only `docs/intel/*`), diff base `4ffae0113`, re-measured against `437101fdc` (the QA wave-2 receipt) to isolate the delta. Surface: `app/mcp/{globs,connection_keys,policy,runtime,gateway}.py`, `app/api/{mcp_connections_router,mcp_policy_router}.py`, `app/api/server.py`, `app/extensions/{loader.py,mcp/{registry,process}.py}`, `src/components/settings/{McpConnections,SettingsDialog}.tsx`.
Method: OWASP ASVS 5.0 **level 2** + OWASP GenAI LLM Top 10 2026 (LLM05/LLM06 at the tool-call boundary) + STRIDE per trust boundary from `security/03-threat-model.md`. Top 10:2025 A01/A02/A03/A04/A08/A09/A10 — no unaddressed category.
Boundaries: TM-1 UI→API bearer; TM-2 CLI/manifest→child (spawn); TM-3 policy→evaluator; TM-4 child→response/mask; TM-5 restart-cap→store; TM-6 anonymous `/healthz`. Out of scope: `app.mcp.lifecycle` / `extensions/mcp/client.py` (M-014, unchanged here), Tauri shell, keyring backends.

## Realised vs design (each with the line that carries the control)
| ID | Realised? | Evidence |
|---|---|---|
| F-1 | **Yes** | Record is exactly 4 fields — `mcp_connections_router.py:211-216`; digest written from the loader report `:210` (`runtime.digest_of`, `runtime.py:170-174`), never from the caller; gate `runtime.py:192-198` rejects on `current != record["manifest_sha256"]` → `manifest_changed`, 0 spawn; argv only from the load report `runtime.py:213` (`spec_of(loaded[rid])`), body `manifest` validated then discarded `:208-209`; id absent from the report → 404 `unknown_connection` `:193`. |
| F-2 | **Yes** | `RunBindings.begin_run/role_for` `runtime.py:55-71`; `_identity` `mcp_policy_router.py:41-53` — `role` with no `run_id` → 403 `role_mismatch` `:46`, unknown run → 403 `unknown_run` `:50`, disagreeing role → 403 `:52`. No HTTP route mints a run (`begin_run` caller = tests only; `RunBindings()` built once at `server.py:309`) ⇒ a role can never be asserted on the wire; unbound ⇒ role-scoped `when` never allows (fail closed). |
| F-3 | **Yes** | `simulate` `mcp_policy_router.py:151-198` holds no registry/client handle: corpus from `_declared(runtime)` `:71-86` (load report), pure `policy.evaluate`, `preview` = `mask_value` of caller payloads (`gateway.py:37-39`). No dispatch, no ledger write. |
| F-4 | **Yes** | Grammar `is_valid_tool_name` enforced at `policy.py:238` (`visible_tools`), `:174` (`simulate`), `mcp_policy_router.py:210-213` (`/tools/call`); child error text replaced by the closed reason set (`runtime.py:28-41`, registry `detail={"reason","error": classname}`), `gateway` maps failures to `UpstreamFailed.as_dict()`. |
| F-5 | **Yes** | Body outside `PUT_FIELDS` → 422 `unknown_field` before any store call `mcp_connections_router.py:178-180`; the stored record is constructed field-by-field `:211-216`, so `command`/`args`/`env` cannot enter a row (0 writes). |
| M18-1 / M18-4 | Closed | `runtime.py:213` + `:208-209` + `:193`; `/tools/call` grammar refusal `mcp_policy_router.py:210-213`. |
| M18-2 | Closed | `max_calls` binds per connection when no run exists — `policy.py:220-225` (`key = f"connection:{connection}"`). |
| M18-3 | Closed | Spawn set is global-only `runtime.py:230-242`, re-applied from global after every write `mcp_connections_router.py:236-237`; durable disable writes `scope="global"` `runtime.py:294-300`. A project-scope write can neither raise nor revoke a global opt-in. |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| M18-5 | TM-4 child→response | Child-chosen tool names reach the response **unmasked** — contradicts design L22 "every child-derived string passes `mask()`" (CWE-209/CWE-532) | `AV:N/AC:L/AT:L/PR:H/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** | Child controls `tools/list`; the name is grammar-filtered (`policy.py:238`) but a provider-key-shaped token fits `[A-Za-z0-9_.-]{1,64}`; returned raw at `mcp_policy_router.py:143-148`. Reachable only with the bearer token; no consumer feeds `/mcp/tools` to an LLM in this diff (that would raise it to Medium). | Mask the pair before the response (`gateway.masked_text(tool)`). | backend-wave-2 |
| M18-6 | TM-5 cap→store | `last_error` carries an exception **message**, not a class name (design L29) (CWE-209) | `AV:N/AC:H/AT:P/PR:H/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N` — **Low** | `runtime.py:222` stores `f"{type(exc).__name__}: {exc}"` under key `"spawn"`; surfaced only via `mcp_connections_router.py:105` when a connection id is literally `spawn`. Carries no child text. | Store `type(exc).__name__` only, as `:305`/`:313` already do. | backend-wave-2 |
Clean elsewhere: no plaintext secret in a row (closed record), response (`gateway` mask), audit row (closed reason/decision strings) or log (`server.py:150-157`). TM-1 bearer mounted once for **both** `/mcp` routers (`server.py:316-317`) — the only two `APIRouter(prefix="/mcp")` by grep — constant-time, fails closed (`:160-190`). Deny beats allow; one evaluator serves simulate, runtime and list (`policy.evaluate`/`visible_tools`). Schema v6 (max key `migrations.py:375-380`, no v7); `WS_EVENT_NAMES` 8 (`events.py:31-40`).
**Boot guard — no new path.** Lifespan apply gated `server.py:257-260`; `/healthz` returns `[]` (`mcp_connections_router.py:289-290`); both `_settings` doors 503 `{"code":"not_registered"}` (`connections:57-60`, `policy:29-33`) — constant body, raised *after* the token dependency. Oracle `test_mcp_lifecycle.py:522-549`.
## Dismissed candidates
| Candidate | Why not a finding | Evidence |
|---|---|---|
| Project scope raises a global opt-in, or materialises an inherited record so that scope's list shows `enabled=true` while nothing spawns | Spawn input, `/healthz` and the cap-disable all read global; `applied` and `/healthz` are truthful; one principal, no privilege boundary | `runtime.py:240-242`, `mcp_connections_router.py:237,244`, `runtime.py:294-300` |
| Path/ref escape via `child_env` / `resolve_child_ref` | `resolve_secret` only; scheme allowlist, `..`/`/` refused, orchestrator and provider env prefixes denied; `keyring://` unresolvable (no store) ⇒ fail closed | `process.py` `child_env`, `secrets.py` namespace gate |
| Unbounded child spawn | `apply` stops before start and the registry caps custom children at 2; spawn is reachable only from an authenticated write or boot | `runtime.py:214-220`, registry cap |
| 503 leaks state | Constant body, post-auth | `connections:57-60` |
| `/healthz` `mcp.connections` leaks | 5-field projection only (id/state/restarts/reason/enabled) — no name, digest or `last_error` | `mcp_connections_router.py:320-326` |
| Anonymous `/healthz` `mcp.runner`/`workspace` strings can carry child error text | **Pre-existing M-014** (`lifecycle.py:71`, `client.py:111`), untouched by this diff; loopback bind | recommendation to M-014 owner |

## Closure oracles
All five exist: `test_changed_manifest_requires_new_opt_in` (`test_mcp_lifecycle.py:192`), `test_role_and_run_id_bound_server_side` (`test_mcp_policy.py:146`), `test_simulate_dispatch_count_zero`/`test_simulate_preview_masked` (`:251`/`:282`), `test_child_error_text_not_forwarded` (`:277`), `test_record_rejects_argv_fields` (`test_mcp_connections.py:291`). They passed at `437101fdc` (QA wave-2 receipt, archived copy L3-4, 58 passed / 0 failed); the `437101fdc..6b1f1218e` delta is 4 files `+63/-2` — the boot guard plus one **appended** test — and leaves every oracle body byte-identical. I execute nothing, so pass-at-HEAD is a static trace over a body-identical oracle: **medium**.
## Must-fix items
| ID | Owner | Closure oracle |
|---|---|---|
| none blocking — no Critical/High open | — | — |
| M18-5 / M18-6 (Low, non-blocking) | backend-wave-2 | M18-5: stub child advertising a provider-key-shaped tool name ⇒ `GET /mcp/tools` item equals the masker's API-key placeholder, not the raw name. M18-6: every `runtime.last_error` value matches `^[A-Za-z_][A-Za-z0-9_]*$` |
