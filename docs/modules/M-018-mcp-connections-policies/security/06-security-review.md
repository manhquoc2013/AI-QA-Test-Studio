---
feature-id: M-018
stage: utility-security-auditor-review
agent: security-auditor
verdict: Pass
last-updated: 2026-12-11
---
# Security review — M-018 MCP connections & policies (revision `9efbd860`, working tree)
**Scope.** Surface: `app/mcp/{globs,connection_keys,policy,runtime,gateway}.py`, `app/api/{mcp_connections_router,mcp_policy_router}.py`, `server.py` (mount + `/healthz`), `app/extensions/{loader,manifest,mcp/registry,mcp/process}.py`, `McpConnections.tsx`. Out of scope: the M-009 token contract itself, child-side MCP server behaviour, `knowledges/**`.
**Method & evidence.** OWASP ASVS 5.0 **level 2** (loopback settings surface that holds spawn authority): V1/V2/V3/V4/V5/V8/V12/V14, then Top 10:2025 as a coverage pass; severity by CVSS v4.0 with each metric justified below. I read every cited line and execute nothing: oracle *existence* is source-verified here, oracle *green* is the backend seat's receipt (`05-dev-w1-spine.md:15-16` — 62/62, `run_call_00_1PlkQqqPqAyphmeFxQz50885`, `run_call_00_2oBKGpQ3NRRU8DV71I351581`), not re-run by this seat.
**Boundaries traced.** B1 caller/UI→HTTP (bearer) → B2 connection record→spawn gate → B3 policy→dispatch → B4 loader/child→response, row, audit, log.
## Realised vs design (F-1..F-5) — all five closure oracles exist at the anchors below
| ID | Verdict | Evidence at the reviewed revision |
|---|---|---|
| F-1 | **REALISED** | record closed to `{id,name,enabled,manifest_sha256}` (`connection_keys.py:85-91`); digest from `runtime.digest_of(entry)` and never from the caller (`mcp_connections_router.py:210-216`, `runtime.py:170-174`); gate compares the pin (`runtime.py:195-198`); oracle `test_mcp_lifecycle.py:192` (0 children, `manifest_changed`) |
| F-2 | **REALISED** | `_identity` refuses an unbound wire role (403 `role_mismatch`) and an unknown run (403 `unknown_run`) — `mcp_policy_router.py:41-53`; role enters only via `RunBindings.begin_run` (`runtime.py:44-70`); oracle `test_mcp_policy.py:146` |
| F-3 | **REALISED** | `simulate` holds no registry/client: its corpus is the load report (`mcp_policy_router.py:71-80,151-198`), preview is mask-only (`gateway.py:37-39`); no `clients()`/`call()` in the handler; oracle `test_mcp_policy.py:251` (registry `None`, 0 dispatch) |
| F-4 | **REALISED** | grammar enforced at call (`mcp_policy_router.py:210-214`) and list/simulate (`policy.py:238-240`); child text replaced by one closed reason (`gateway.py:30-34`); `mask_value` on every result/preview (`gateway.py:34,39`); oracles `test_mcp_policy.py:264,277` |
| F-5 | **REALISED** | `PUT_FIELDS` excludes `command/args/env`, so they are 422 `unknown_field` before any write (`mcp_connections_router.py:178-180`); the row written is only the 4-key dict (`:211-216`); oracle `test_mcp_connections.py:292-295` (0 rows written) |
## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 / severity | Path, preconditions, controls | Remediation | Owner |
|---|---|---|---|---|---|---|
| M18-5 | B2 record→spawn | any PUT re-pins a changed digest, so the gate never sees the mismatch on the write path (CWE-345/CWE-620) | `CVSS:4.0/AV:L/AC:H/AT:P/PR:L/UI:R/S:C/C:N/I:H/A:N` — **Medium** | `enabled` defaults to the stored value (`mcp_connections_router.py:201`) and `manifest_sha256` is overwritten unconditionally (`:210-216`) *before* `apply()` re-gates (`runtime.py:207-220`): a `name`-only PUT on an enabled connection whose manifest changed on disk + boot approves the new bytes and spawns. Needs a local write to the extensions tree plus one authenticated non-consent write; a token holder could already `enabled:true`, so no privilege gain — consent integrity only. Boot path is protected (`runtime.py:195-198`), which is the operator-visible "pending opt-in" state. | refuse `409 manifest_changed` (or force `enabled=false`) when `digest != current["manifest_sha256"]`, and actually compare the body `manifest` as `:208` already claims | backend (guard) + solution-designer (L18 wording) |
| M18-7 | B4 loader→response | spawn exception text stored where L29 allows the class name only (CWE-209) | `CVSS:4.0/AV:L/AC:H/AT:P/PR:L/UI:R/S:U/C:L/I:N/A:N` — **Low** | `runtime.py:222` stores `f"{type(exc).__name__}: {exc}"`; reachable only through `_item` for a record whose id is literally `"spawn"` (`mcp_connections_router.py:105`) — an id a local manifest writer chooses. Message can carry `argv[0]`/a ref name, never a resolved value (`secrets.py:117-122`); `/healthz` never exposes it. | store `type(exc).__name__`; key per connection id or namespace the key | backend |
## Hunt areas (the six the brief named) — measured
- **Secret leakage** (response/row/audit/log/`last_error`): clean except M18-7 — results and previews pass `mask_value` (`gateway.py:34,39`, recursive + secret-named keys `secret_masker.py:130-151`); a literal env value is 422 at parse and never echoed (`manifest.py:269-273`); audit rows carry plugin id/event/decision/attempt counter, no argv/env/ref value (`registry.py:435-443`); the UI renders `last_error` as a React text node, no HTML sink (`McpConnections.tsx:370-376`).
- **TM-1 bearer on every `/mcp` route**: both routers are mounted with one `Depends(_require_settings_token)` (`server.py:316-317`); the complete `/mcp` path set lives in those two routers (`mcp_policy_router.py:83,95,133,151,200`; `mcp_connections_router.py:122,162,175,250`); the dependency runs before the body, constant-time compare, fails closed without a configured secret (`server.py:160-190`).
- **Scope/ladder** (project scope raising a global opt-in): impossible — the spawn set and the gate's policy are read at `global` only (`runtime.py:230-242`), so a project/workspace `enabled=true` writes a record that never spawns; the write then reports `applied` from the global re-gate (`mcp_connections_router.py:235-247`). Fail-closed; the residual is that such a write silently no-ops.
- **Path/ref resolution** (`process.child_env`/`resolve_child_ref`): no `os.environ` inheritance — allowlist only (`process.py:21-32,66-71`); every declared ref goes through `resolve_secret`, which gates `env://` to `QA_`/`TEST_`/`E2E_` and denies host/token/provider prefixes, and fails closed on an unresolvable or literal name (`process.py:55-63`; `secrets.py:22,117-122`); `spawn` takes an argv list with no shell (`process.py:92-97`).
- **Unbounded child spawn** (incl. the D-1 duplicate fix): cap 2 (`registry.py:29,179-183`), restart ceiling 3 (`process.py:39-44`), crash backoff floored at 500 ms. The fix is measured: a repeat id is refused from the call-local `declared` set **before** `normalised`, so it reaches no capacity slot, no `_spawn`, no `_records` entry and no `live` (`registry.py:165-174`), while the `unknown_server` sweep is `wanted - declared` so a declared id is not double-reported (`:176-177`); the oracle asserts one refusal row, one record, one spawned child (`test_mcp_connections.py:448-452`). No new path opened.
- **`/healthz` `mcp` block**: `health_rows` guards the catalog itself and returns `[]` when the keys are absent (`mcp_connections_router.py:287-290`), then projects exactly five keys — id/state/restarts/reason/enabled (`:319-327`): no digest, no name, no argv, no `last_error`. An anonymous probe opens no secret.
## Dismissed candidates
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| Manifest body becoming argv / conjuring an id into existence | parsed for its 422 surface only, then discarded; an id the loader never reported is 404 | `mcp_connections_router.py:183-193,210-216` |
| Duplicate id spawning twice; sweep readmitting an undeclared id | refused before `normalised`; sweep is `wanted - declared` | `registry.py:161-177`; `test_mcp_connections.py:449-452` |
| A stored row carrying `command`/`args`/`env` reaching `spawn` | gate reads only id/enabled/digest, and argv comes from `spec_of(loaded[id])` | `runtime.py:183-220`; `connection_keys.py:85-91` |
| Tool name reaching a child unvalidated (`/tools/call`) | refused 422 before `evaluate`, so no `tools/call` frame is built | `mcp_policy_router.py:210-214` |
| Project-scope policy authorising a globally-gated call | same bearer principal on both layers, and the evaluator still requires a matching allow rule; deny-first holds over all rules | `policy.py:172-192`; `mcp_policy_router.py:216-226` |
| `/healthz` leaking spawn state to an anonymous caller | guarded + 5-field projection (above) | `mcp_connections_router.py:287-290,319-327` |
## Must-fix items (closure oracles owed by the owner — neither blocks this gate)
| ID | Owner | Closure oracle |
|---|---|---|
| M18-5 | backend + solution-designer | new test: pin digest A, loader reports B, `PUT {name, if_revision, enabled:true}` ⇒ 409 `manifest_changed` (or record `enabled=false`) and the id has 0 children; `test_changed_manifest_requires_new_opt_in` stays green |
| M18-7 | backend | after a spawn failure, `last_error` matches `^[A-Za-z_][A-Za-z0-9_]*$` and no connection id can collide with the error key |
## Notes for the orchestrator
- **(note) design drift, no untrusted path:** `connection_condition_met` spawns when *no* allow rule covers the id (`runtime.py:102-108`) whereas design L25 reads "∃ allow rule satisfiable"; the call path still default-denies (`policy.py:187-188`). Owner: solution-designer (wording or code), not a security gate.
- **(note) `when.role` is inert over HTTP:** `begin_run` has no `app/` caller, so every role-scoped rule yields `when_unmet` — fail-closed, but the UI cannot bind a run. Owner: design/backend follow-up.
- **(note) pre-existing, unchanged:** `token=None` ⇒ `auth_required` false ⇒ the gate is open (`server.py:176-178`); the desktop launcher supplies the token. Not introduced by M-018.
- **(verdict basis)** no Critical or High open, all four boundaries reviewed, M18-5/M18-7 carry owner + oracle; intel-drift: none (no canonical intel listed for this module).
