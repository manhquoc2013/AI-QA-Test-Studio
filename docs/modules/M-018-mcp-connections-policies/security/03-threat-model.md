---
feature-id: M-018
stage: security-auditor-design
agent: security-auditor
verdict: Pass
last-updated: 2026-12-10
---
# Threat model — M-018 MCP Connections & Policies

## Scope
Re-reviewed against design plan rev `c4935226849a` (digest-pinned rework) and the wave-1 red suite. Surface: six loopback routes (`/mcp/connections*`, `/mcp/policy`, `POST /mcp/policy/simulate`, `GET /mcp/tools`, `POST /mcp/tools/call`), the spawn gate, the one evaluator, the `McpRegistry`/`process.py` seams it extends, the `/healthz` block, the two settings keys, the `SettingsDialog` tools tab.
Checklist: **ASVS 5.0 level 2** (no level named by the brief; loopback-only but the same DB holds provider credentials), chapters V2, V6, V8, V13, V14, V16 — chapter-level citations. Model/agent surface: OWASP GenAI LLM Top 10 **2026**, https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/ (titles per that edition; numbering not re-verified here) — Excessive Agency, Sensitive Information Disclosure, Improper Output Handling, Prompt Injection.
Boundaries, one traced path each: **TB-1** HTTP→service (`Bearer` → `_require_settings_token` `api/server.py:164` → body; 401 first); **TB-2** settings→spawn (`mcp.connections` row → `runtime.connection_condition_met` design L25 → `McpRegistry.start(enabled=…)` `extensions/mcp/registry.py:141`); **TB-3** service→child (`argv`/`env` → `child_env` `process.py:55` → `Popen` `process.py:69`); **TB-4** child→API/LLM/audit (JSON-RPC reply → `StdioClient.request` `client.py:105-113` → `/mcp/tools`, `mask()`, `plugin_audit`); **TB-5** caller context→evaluator (design L20 `begin_run` → `policy.evaluate`); **TB-6** anonymous read (`/healthz` → `mcp.connections` block, L28); **TB-7** extensions tree→declaration set (`loader.py:409-421` winner → spawn set).
Out of scope: rule/skill gate (`extensions/rules.py`, `extensions/permissions.py`), bundled servers (`McpLifecycle`), M-015 store internals, Tauri shell. Supply chain: no dependency or build-step change → no advisory review owed; secrets in git history not scanned (no shell here).

## Findings
| ID | Boundary | Finding (CWE) | CVSS v4.0 vector and severity | Path, preconditions, control | Remediation | Owner |
|---|---|---|---|---|---|---|
| F-1 | TB-2→TB-3 | Consent bound to an id, not to the bytes that will run (CWE-829, CWE-350) | `CVSS:4.0/AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H` — **High if absent → CONTROLLED, residual Low** | Was: `enabled=true` → gate → `loaded[kind=mcp]` spec (`loader.py:409-421`, `winner = chain[-1]`) → `registry.py:170` spawns, with `manifest_sha256` computed (`loader.py:114,397`) but never compared. Now design L16 pins `manifest_sha256` in the closed record `{id,name,enabled,manifest_sha256}`, L18 writes it from the loader report (never from the caller), L25 gates on `stored == loaded[id].manifest_sha256`: mismatch or missing pin spawns nothing, reports the existing `reason="opt_in_required"` plus `rejected:[{id,decision:"manifest_changed"}]` (closed sets kept). | None outstanding. F-1 changes behaviour for a swapped manifest only, which design L58 assigns to BA as an AC wording task. | solution-designer (done) |
| F-2 | TB-5 | `role`/`run_id` caller-asserted ⇒ `when.role` advisory, ledger resettable (CWE-639, CWE-863) | `…/C:L/I:H/A:N` — **Medium if absent → CONTROLLED, residual Low** | Was: body `{role, run_id}` fed `evaluate` directly, ledger keyed `(run_id, rule_id)`. Now L20: `runtime.begin_run(role) -> run_id` in-process only, **no HTTP route mints a role**; routes resolve from that binding, `403 unknown_run` on an unknown id and `403 role_mismatch` when a wire `role` disagrees; one resolver feeds `call` and `/mcp/tools`. | None outstanding; the round-trip must be asserted (oracle below). | backend-wave-2 |
| F-3 | TB-3→TB-4 | `simulate` returning `result_preview` could dispatch, bypassing `max_calls` (CWE-863) | `…/C:N/I:H/A:N` — **Medium if absent → CONTROLLED, residual Low** | Now L21: `simulate` "holds no registry or client handle (it is the pure `policy.evaluate` over the supplied corpus), so it can never write to a child's stdin and never consumes budget". `calls_used?` is a hypothetical input, not the live ledger — acceptable only while `evaluate` takes it as a parameter and never touches the process ledger. | None outstanding; purity must be proven by frame count and ledger state. | backend-wave-2 |
| F-4 | TB-4 | Child-controlled text reaches responses, logs, audit (CWE-209, CWE-532) | `…/C:L/I:N/A:N` — **Medium if absent → CONTROLLED, residual Low** | Was `client.py:111` raising `McpRpcError(f"{method!r} failed: {message['error']}")` — child-authored — and tool names passing verbatim. Now L22: a name failing `^[A-Za-z0-9_.-]{1,64}$` is dropped and 404s, `McpRpcError` becomes the closed reason set + `502 {code:"upstream_failed"}`, every child-derived string passes `mask()` before response, log or audit. L29 keeps `last_error` an exception class name only. | None outstanding. | backend-wave-2 |
| F-5 | TB-2 | "A settings write is never code execution" rests on the record validator (CWE-915) | `CVSS:4.0/AV:L/AC:H/PR:L/UI:R/S:U/C:L/I:L/A:N` — **Low if absent → CONTROLLED** | Now L16 closes the record to `{id,name,enabled,manifest_sha256}` with any other field — notably `command`/`args`/`env` — refused as 422 `unknown_field` with 0 rows, 0 audit; a `PUT` body field outside the four is likewise `unknown_field` (L18), and the gate reads argv only from the loader report (L30c). Downgraded from High earlier: L16 already names the control, so this was under-specification. | None outstanding. | backend-wave-1 |

## Dismissed candidates (carried; the first three are new surface from the rework)
| Candidate | Why it is not a finding | Evidence |
|---|---|---|
| `GET /mcp/connections` now returns `manifest_sha256` per item | A digest of operator-visible file content: no argv, no env, no ref, no path; it strengthens the audit trail instead of widening it | design L17, L18 |
| `simulate` accepts caller `calls_used` / `role` | A what-if corpus is the feature; safe only while the real ledger and registry are out of reach — which L21 states and the oracle must prove | design L21; F-3 oracle |
| `403 unknown_run` / `role_mismatch` add codes | Additive to the route's own error set; `ToolDecision` and the `reason` closed set are untouched | design L20, L29 |
| Repo-committed `.qa/extensions/enabled-mcp.json` spawns code | The registry never reads it; `enabled` is a parameter of the only spawn door, and no caller passes a repo-derived `project_root` | `registry.py:4-7,170-183`; `api/server.py:102`; `app/main.py:52-54`; `test_mcp_lifecycle.py::test_declared_connection_without_opt_in_spawns_no_child` asserts 0 spawns |
| `QA_ORCH_TOKEN` / provider keys inherited by a child | `ALLOWED_ENV` omits every `QA_*`; `env://` refs are additionally refused for `ORCH|APP|HOST|AWS|OPENAI|ANTHROPIC` | `process.py:21-32`; `secrets.py:26-27,107-108` |
| Literal `env` value echoed in the 422 | `_check_env` names the variable, never the value; design L23 forwards `code`+`field` and never `ManifestInvalid.detail` | `manifest.py:269-278`; design L23 |
| Tool-name collision or glob confusion between servers | Names namespaced `f"{spec.id}:{name}"`, ids cannot contain `:`, and L22 now bounds the name alphabet | `registry.py:300`; `manifest.py:58`; design L22 |
| Anonymous `/healthz` read | The new block is `{id,state,restarts,reason,enabled}` — no ref, argv, `base_url` or `last_error`; HTTP stays 200 | design L28; precedent `api/server.py:292-303` |
| Oversize `PUT`, lost crash-time `_disable`, `kill_tree` pid reuse | 64 KiB ceilings on value and manifest; restart cap clamped ≤3 per process bounds the loop; `kill_tree` is an unchanged M-014 seam | `settings/registry.py:38`; `manifest.py:31,320-324`; `process.py:39-44`; design L59 |

## Controls to verify at review
| ID | Design anchor | Owner | Closure oracle (re-measured 2026-12-10, this round: all ABSENT) |
|---|---|---|---|
| F-1 | L16, L18, L25 | qa-engineer-wave-2 | `test_mcp_lifecycle.py::test_changed_manifest_requires_new_opt_in` — **ABSENT** from the file's 4 tests; cited by design L47 |
| F-2 | L20 | qa-engineer-wave-2 | `test_mcp_policy.py::test_role_and_run_id_bound_server_side` — **ABSENT** from its 11 tests |
| F-3 | L21 | qa-engineer-wave-2 | `::test_simulate_dispatch_count_zero` — **ABSENT**; `::test_simulate_spends_no_budget` covers only the budget half |
| F-4 | L22, L29 | qa-engineer-wave-2 | `::test_child_error_text_not_forwarded` — **ABSENT**; `::test_key_shaped_payload_is_masked_on_the_simulate_path` covers masking only |
| F-5 | L16, L18 | backend-wave-2 | `test_mcp_connections.py::test_record_rejects_argv_fields` — carrier file does not exist yet (WO-M018-conn-api) |

## Open items
- **O-1 (owner qa-engineer-wave-2, before review closes):** all five oracles above are named in the design's acceptance mapping but none exists in the red suite; wave 1 wrote a differently-named, narrower set. With no test, F-1's digest pin and F-2's role binding are design text only — the review stage must not accept them on that basis.
- **O-2 (owners business-analyst, solution-designer):** F-1 alters behaviour only when the manifest behind an id changes — design L58 asks BA to word that AC, and WO-M018-spine's done-when claims the 422 `unknown_field` case while the mapping puts it in `test_mcp_connections.py`, so one carrier must be chosen. No other client-visible change is owed.
- **Accepted residual:** a manifest's `permissions` block is declarative for `kind="mcp"`; the child is started by `child_env`/`spawn` alone (`process.py:55-86`) and `PermissionGuard` (`permissions.py:125-136`, `kind` defaulting to `"rule"`) is defined and re-exported (`extensions/__init__.py:42,58`) but constructed by no module in `app/`. Enabling a connection IS granting local code execution; opt-in, cap 2 and default-deny are the whole control. Recommended, needs an AC: show the resolved `argv` before the enable toggle.
