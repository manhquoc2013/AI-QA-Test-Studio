---
feature-id: M-018-mcp-connections-policies
stage: utility-security-auditor-review
agent: security-auditor
verdict: Changes-requested
last-updated: 2026-12-10
---

## Scope
Loopback `/mcp/*` + `/healthz` on `services/agent-orchestrator`, the spawn gate, and the `apps/desktop-ui` settings panel. Checklist: OWASP ASVS 5.0 **L2** (operator control plane, personal data); GenAI LLM Top 10 2026 (https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) for the tool path; STRIDE over the four designed boundaries. Traced: `PUT /mcp/connections/{id}` → store → `runtime.apply` → `registry.start` → `process.spawn`; `POST /mcp/tools/call` → `_identity` → `evaluate` → `gateway.call`; `/healthz` → `health_rows` → `gate`.
Out of scope: Tauri launcher/token delivery, the Rust crates, `knowledges/`. I execute nothing; test *pass* claims below cite the developer receipt `run_call_00_kNH7ywRAPsI5B1S17e9T9007` (52/52), not my own run.

## F-1..F-5 realised vs design
| ID | Design control | Verdict | Evidence (file:line) |
|---|---|---|---|
| F-1 | record closed to `{id,name,enabled,manifest_sha256}`; digest from loader report; gate compares pin | **Realised** for the file-declared path | `connection_keys.py:19,21,78-93`; digest from report `mcp_connections_router.py:183`; gate `runtime.py:187` → `manifest_changed`, 0 spawn. Caveat: the `manifest` body branch pins a *computed body* digest (`:179-183`) — M18-1 |
| F-2 | `role`/`run_id` server-bound; 403 `unknown_run`/`role_mismatch` | **Realised as mechanism; inert** | `mcp_policy_router.py:37-49`; `runtime.py:29-53`. `begin_run` has **no product caller** (`app/api/server.py:298`); only `test_mcp_policy.py:69` calls it, so a wire `role` can never bind → every `when.role` rule is permanently `when_unmet` (fails closed) |
| F-3 | `simulate` holds no registry/client handle, dispatches nothing | **Realised** | `mcp_policy_router.py:252-283` reads `_declared` (`:67-76`) = load report only; `runtime.clients()` unreachable |
| F-4 | names `^[A-Za-z0-9_.-]{1,64}$`; closed reason set; every child string masked | **Partially realised** | errors `gateway.py:30-33` (`from None`); masking `gateway.py:34`; names enforced on `/mcp/tools` + `simulate` (`policy.py:218`, `:172`) but **not** on `/tools/call` (`:206`) → M18-4 |
| F-5 | `command`/`args`/`env` in a record → 422 `unknown_field`, 0 rows | **Realised for the record** (`connection_keys.py:19,78-80`; `mcp_connections_router.py:154-157`). The argv control it leans on (design L30c "the gate reads argv only from the loader report") is **absent** | `mcp_connections_router.py:161,170,183-195`; `runtime.py:202-206,210-214` — M18-1 |

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, compensating controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| M18-1 | settings→spawn | A `PUT` body manifest becomes the spawned argv: arbitrary local code execution with no file on disk and no loader/audit row (CWE-94, CWE-829) | `AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H` — **Critical** (the design's F-1 vector; no new precondition, and the loader gate F-1 assumed is removed, so no downgrade) | `mcp_connections_router.py:161` `body["manifest"]` → `:170` `parse_manifest` (no command allowlist, `manifest.py:193,205-208`) → `:183` digest of the body → `set_override(spec_of(provided))` → `runtime.py:202-206` `overrides[rid]["spec"]` → `:210-214` `registry.start` → `process.spawn`. A missing id is not refused when a body manifest is present, so a **phantom id** with no manifest file spawns too. Precondition: bearer token (PR:L), loopback (AV:L). No control on the path. Proved green by `test_mcp_connections.py::test_manifest_boundary_values_are_accepted` | Delete `manifest` from `BODY_FIELDS` (`connection_keys.py:21`); refuse ids absent from the load report with `unknown_connection`; drop `set_override`/`spec_of(provided)` so `gate` reads argv from `loaded()` only | backend |
| M18-2 | wire→run | `max_calls` unenforceable on the only call path: `run_id` is optional and nothing mints one, so `evaluate` returns before the ledger (CWE-1050, CWE-863) | `AV:L/AC:L/PR:L/UI:N/S:U/C:N/I:L/A:N` — **Medium** (abuse/cost cap; `deny`/`allow` still hold) | `policy.py:211` `if run_id is None or ledger is None: return outcome`; `mcp_policy_router.py:209,218-219` passes the wire `run_id` (always `None`, per F-2 inertness) → 4 calls under `max_calls:3` all allow | Require `run_id` on `/tools/call`, or consume against a per-connection key when it is `None` | backend |
| M18-3 | scope ladder→spawn | A non-global write re-materialises the inherited global list, so a project-scope `PUT` can resurrect an opt-in global revoked, and its child is invisible to `/healthz` and to the restart-cap disable (CWE-669, CWE-863) | `AV:L/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:L` — **Medium** | `mcp_connections_router.py:104` reads the *laddered* value, `:208-214` writes it back at `ctx.scope`, `:221` `runtime.apply` is one process-global registry; `health_rows:273` and `read_self` `runtime.py:292-297` read **global only**. Precondition: token + a real project id + `if_revision:0` (`read_connections` publishes the *winning* layer's revision, `connection_keys.py:107`) | Compute the spawn set from the global layer only, or scope the registry per `(scope,scope_id)` and project `health_rows` over every live layer | backend |
| M18-4 | wire→child | Tool-name grammar not applied on `/tools/call`: any non-empty colon-free string reaches the child (CWE-20) | `AV:L/AC:L/PR:L/UI:N/S:U/C:N/I:L/A:N` — **Low** (no framing break — the name is JSON-encoded) | `mcp_policy_router.py:206-208` uses `split_target` only (`globs.py:35-41`) and `:232` forwards `str(tool)`; a `conn:*` allow glob covers it. Contradicts design L22 and `05-dev-w1-spine.md:6` ("refused on `call`") | Add `is_valid_tool_name(tool)` refusal before `evaluate` | backend |

## Hunt areas
| Area | Result |
|---|---|
| secret in response/row/audit/log/`last_error` | **Clean**: `gateway.call:34` `mask_value`; `UpstreamFailed` carries no text; `_item:76,82` `last_error` is the exception class name only; `/healthz` projects 5 keys and drops `name`/`last_error`/digest |
| TM-1 gate on every `/mcp` route | **Covered**: both routers behind one `Depends(_require_settings_token)` (`server.py:305-306`), no route outside them; the unauthenticated seam needs `auth_token is None and not owns_connection` (test-only) |
| scope/ladder raising a global opt-in | **M18-3** |
| `process.child_env` / `resolve_child_ref` | **Clean**: `:85` builds from a 10-name allowlist, never `dict(os.environ)` (no `QA_ORCH_TOKEN` inheritance); a denied segment falls through to `resolve_secret`, which re-refuses it → fail-closed; literal env values already refused at `manifest.py:276` |
| unbounded child spawn | **Bounded**: cap 2, `over_capacity` refused, `apply` stops before starting; residual PUT churn is self-DoS by a token holder (no finding) |
| `/healthz` `mcp` block | **Clean** (anonymous, no secret, no spawn); reports `ok` while a project-scope child is `failed` — a consequence of M18-3 |

## Dismissed candidates
| Candidate | Why not a finding | Evidence |
|---|---|---|
| Child inherits the orchestrator token | Minimal allowlist, never `os.environ` | `process.py:83-88` |
| `env://QA_ORCH_TOKEN` smuggled past `_DENIED_SEGMENTS` | Fall-through hits `resolve_secret`'s own refuse list → raises, spawn fails closed | `process.py:74-80`; `secrets.py` `_env_key_allowed` |
| Child error text in the 502 body / `/healthz` leaking names | Closed `{"code","reason"}`; 5-key projection | `gateway.py:18-19`; `mcp_connections_router.py:296-308` |
| `last_error` for a connection named `spawn` | `runtime.last_error["spawn"]` holds `f"{type}: {exc}"`, but no secret value crosses it (`UnresolvableSecretRefError` names the ref, not the value) | `runtime.py:216` |

## Must-fix
| ID | Owner | Closure oracle |
|---|---|---|
| M18-1 | backend | `test_mcp_connections.py::test_put_manifest_is_not_a_declaration_source` (**red today — the node does not exist**) then inverted `test_manifest_boundary_values_are_accepted`: `PUT` with a body `manifest` for an id absent from the load report → 404 `unknown_connection`, 0 rows, 0 spawns |
| M18-2 | backend | New: 4 × `POST /mcp/tools/call` under an allow rule `max_calls:3` with no `run_id` → 4th is 403 `reason:"max_calls"` |
| M18-3 | backend | `test_mcp_connections.py::test_project_scope_cannot_resurrect_a_revoked_global_opt_in` (**red today — the node does not exist**): global `enabled=false` then `PUT ?scope=project&scope_id=P` → 0 spawns; `/healthz` `status:"degraded"` when a child `failed` at any scope |
| M18-4 | backend | New: `POST /mcp/tools/call` with `tool="bad name"` → refused, never reaches `gateway.call` |
