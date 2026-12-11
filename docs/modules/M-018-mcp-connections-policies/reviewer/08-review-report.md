---
feature-id: M-018
stage: code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-11
---
**Gates** — revision `9efbd860e` (HEAD; product worktree clean, only `docs/intel/**` and archived docs dirty). Ran here: `python -m ruff check app tests` → `All checks passed!`; `npm run typecheck --prefix apps/desktop-ui` → `tsc --noEmit`, exit 0, no diagnostics; `python scripts/check_layers.py` → `check_layers: OK — 121 file(s) scanned, imports clean`. Out of grant (`bash` refuses test commands, no `test_runner`): pytest/`node --test` are cited from `qa/07-qa-report-w2.md` at this revision — cmd 1 `run_call_00_UvmWTYh5j9pPZfmAQXAQ0737` → **62 passed, 62 total, exit 0**; cmd 2 `run_call_00_Ovty6HPJuVhJJFUyrHrS5466` → 4/4.
**Scope** — full reads: `app/mcp/{runtime,policy,gateway,connection_keys}.py`, `app/api/mcp_{connections,policy}_router.py`, `app/extensions/mcp/registry.py:140-250`, `api/server.py:230-360`, `McpConnections.tsx:150-210`, `SettingsDialog.tsx`, the three test files' defs/imports. Sampled: the other 130 files of `77501d300..HEAD` by directory (docs/state only, no product hunks).

**Work orders** (done-when measured in code and the named oracle, not the summary)

| WO | measured verdict |
|---|---|
| spine | ✓ — boot 0 PIDs + `opt_in_required` (`test_no_spawn_when_unmet`), opt-in 1 (`test_one_process_when_met`), swapped manifest → `manifest_changed` (`:192`), argv record 422 (`test_record_rejects_argv_fields`), stop kills parent+grandchild (`:227`) |
| conn-api | ✓ — 404 before write for an undeclared id (`mcp_connections_router.py:189-193`), 422 `{code=reason_code,field}`, 409 CAS, digest always `runtime.digest_of(entry)` (`:210`) |
| policy | ✓ — `evaluate` → `decide` is the one precedence path (`policy.py`), deny loop precedes allow, budget never in `decide`, simulate holds no registry/ledger |
| crashloop | ✓ — cap disables durably, `failed`/`restart_cap` row, `degraded` only when `state=="failed" and enabled is True` (`server.py:340`) |
| ui | ✓ — typecheck 0, 4/4 source-contract, imports only `../../ui/index` (`McpConnections.tsx:21-23`), reachable from the `tools` tab (`SettingsDialog.tsx:343`), PUT carries the list's `if_revision` (`:197`) |

**Judged dimensions** — invariants: deny-beats-allow ✓ (one evaluator, `rule_id` of the deny rule carried) · no plaintext secret ✓ (record closed to `{id,name,enabled,manifest_sha256}`, env literals 422, child env never stored) · `user_version` 6 ✓ (`migrations.py` absent from the diff) · `WS_EVENT_NAMES` 8 ✓ (`api/events.py:31-40`, untouched) · `DEFAULT_SETTING_KEYS = ()` ✓ (untouched). M-014 seams **extended, not re-scaffolded** ✓ — `extensions/loader.py` +25, `extensions/mcp/process.py` +13/−1, `registry.py` +10/−4; no second registry/spec normaliser under `app/mcp/`. Duplicate-id fix verified (`registry.py:161-176`): `declared` is call-local, `:171` refuses a repeat before any spawn, `:176` sweeps `wanted - declared`. The cross-call change is **correct**: a second `start()` reports `duplicate_id` alone — the id *was* declared, so `unknown_server` was factually wrong, and single-use-per-boot is the contract (`runtime.apply` builds a new registry; design L26 says a stopped registry refuses every id as `duplicate_id`).

| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| S1 | low × possible | `app/mcp/runtime.py:41`, `:36` | an unmapped `detail.reason` reaches the wire verbatim (open `reason` set); `BUNDLED_IDS` hard-codes the two ids, so a manifest id change lists a bundled server as an opt-in connection | `get(decision, decision)` fallback; literals vs `lifecycle.py`/loader manifests | map explicitly and import one constant | backend-dev |
| Q1 | none | `mcp_connections_router.py:237`; `:208`, `:194-197,256-259` | F-064-AC-4 says spawn "only after … and restart" while the PUT spawns hot; a comment claims the body `manifest` "is compared" (only validated); `try/except HTTPException: raise exc` is a no-op wrapper | `runtime.apply(...)` on the PUT path; `:207-210` vs `:183-188` | reconcile AC wording with design NFR-5; drop "and is compared" and the wrapper | business-analyst / backend-dev |

**Verdict** — Pass on `9efbd860e`. All five work orders' done-when hold in the code; every invariant holds; the one red the wave-2 review raised (D-1) is fixed at its stated cause and pinned by a green oracle; no blocking finding remains. QA's 62/62 receipt is the current revision's.
**Untested edges** — F-064-AC-7 has no rendered-browser receipt (source-contract rung only, stated in the QA report); the restart-cap retry path under a durable-write failure has no oracle; the two recommendation rows above (5 items) are unreproduced by any test.
