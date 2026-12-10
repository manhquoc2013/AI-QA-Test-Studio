---
feature-id: M-018 (F-064, F-065, F-066)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-10T13:25:00Z
---

# Evidence Audit — M-018 MCP Connections & Policies

Audited revision `f465a823aab24a5b77f0338213f525265ef6154e` (= the validation revision; the four fix files are committed, the worktree is dirty only in gate-written `_evidence.json` / `docs/intel` and the untracked `evidence-audit/`, `_features/*/_evidence.json`). The first pass measured `437101fdc` and raised `REGRESSION_BOOT_UNGUARDED_KEY`; this pass re-ran the evidence on the fix itself. Sampling rule: every release-deciding claim re-run (the boot fix, M-018's three declared commands, the four F-064-AC-7 rows); security code anchors read, not re-run; other seats' receipts reused.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`health_rows()` returns `[]` without the keys, `_settings()` answers 503 `not_registered` … `server.py` starts `mcp_connections` only when registered" | fix `f465a823a` | F-066-AC-1, F-064-AC-4 | `if keys_registered(_app): _app.state.mcp_connections.start()` (`server.py:260`); `health_rows` early return (`mcp_connections_router.py:287-290`); `_settings` 503 in both routers | default `create_app()` boots; `/healthz` 200 with `mcp.connections: []`; `/mcp/*` 503 `not_registered` | guard removed → the 41 reds of `437101fdc` return | reproduced |
| C2 | "`pytest tests/test/api/test_ws_bridge.py …test_f026_hardening.py …test_f026_oracle_gaps.py -q` → 18 passed" (dev receipt `run_call_00_ET_5tMGiD052OWLSAZKE3vl6872`) | developer receipt | F-026 | 10 + 5 + 3 nodes green, re-run per file this pass | 18 = 18, 0 skip | any node red | reproduced |
| C3 | "`pytest …test_settings_api.py …test_settings_registry.py …test_llm_factory.py -q` → 38 passed" (`run_call_00_ET_8D8VFvPizdsTGL1mySIu3362`) | developer receipt | F-054, F-060-AC-3 | M-015 command `test_settings_registry + test_settings_resolve + test_settings_api` → 35 passed; M-016 command → 69 passed incl. `test_llm_factory` 11 and `test_settings_api` 16 | all three named files green; only the bundling differs from the receipt | any named file red | reproduced |
| C4 | "M-018 battery → 58 passed" (`run_call_00_I1J1QTFIBlNaUdCg0mKG4880`) | developer receipt | F-064/65/66 | 36 (lifecycle+policy) + 22 (connections), re-run this pass | 58 = 58, 0 skip | any M-018 node red | reproduced |
| C5 | four F-064-AC-7 rows "now executable" | `qa/acceptance-map.json:18-21` | F-064-AC-7 | `node --test` asserts tab id `tools` + `<McpConnections/>`, `/mcp/connections` + `if_revision`, `row.{name,level,state,tools_count,restarts,reason,last_error}`, `<Switch … ariaLabel=` | 4/4 pass; dropping any named field turns it red | oracle is source-contract (regex over `.tsx`), not a render | reproduced |
| C6 | "42 rows, 21/21 criteria covered … F-066-AC-7 now has a row" | `qa/07-qa-report-w1.md` | acceptance map | `grep -c '"ac_id"'` = 50 | 50 rows; the four AC-7 names and `test_bundled_not_counted_single_spawn` exist as real functions | a row names no real test | corroborated |
| C7 | PUT body is exactly `{enabled, if_revision}` | `dev/05-fe-dev-w1-ui.md` | F-064-AC-7 | `body: JSON.stringify({ enabled, if_revision: ifRevision })` (`McpConnections.tsx:197`) | matches `BODY_FIELDS` | body field renamed | corroborated |
| C8 | "F-1…F-5 all REALISED, not prose" | `security/06-security-review.md` | TM-1…TM-5 | anchors cited (`connection_keys.py:19-27`, `runtime.py:189-198`, `mcp_policy_router.py:37-49`) | untouched by the fix (diff = 4 files) | anchor absent | corroborated |
| C9 | ladder reds "predate M-018" | prior report | — | see R1-R2 | `git diff 437101fdc f465a823a` on `migrations.py`, `db.py` and the three test files is empty; `migrations.py` last changed at `50e046e72` (M-015), before M-018's `4ffae0113` | — | corroborated (confirmed) |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` (all 33 declared commands) | f465a823a | 13:12:41Z | `"commands": 33 … "pass": false, "partial": true, "full_run": true`; failed entries = R1 ×2 + R2 + M-016 cut by the call timeout | no | half uncertifiable — 2 cross-module reds, 0 M-018 reds |
| `pytest …/test/test_mcp_connections.py` | f465a823a | 13:21:36Z | `22 passed in 18.39s` | no | yes |
| `pytest …/test/test_mcp_lifecycle.py …/test/test_mcp_policy.py` | f465a823a | 13:23:07Z | `36 passed in 83.63s (0:01:23)` | no | yes |
| `node --test apps/desktop-ui/tests/mcp_connections.test.ts` | f465a823a | 13:21:41Z | `pass 4, fail 0, skip 0, todo 0`, 220 ms, exit 0 | no | yes |
| `pytest …/test/api/test_ws_bridge.py` / `…test_f026_hardening.py` / `…test_f026_oracle_gaps.py` | f465a823a | 13:23:52-57Z | `10 passed in 1.09s` / `5 passed in 0.81s` / `3 passed in 0.89s` | no | yes (18) |
| `pytest …/test/test_data_contract.py … test_scan_chunks.py` (M-012) | f465a823a | ~13:15Z | `1 failed, 43 passed in 4.65s` | no | cross-module red R2 |
| `pytest …/test/test_model_providers.py … test_settings_api.py` (M-016) | f465a823a | 13:19:14Z | `69 passed in 45.37s` | no | green — the full-run `unparsed` was the gate call being killed |

Restamp note: the dispatch's literal spellings are not runnable from this seat — `pytest`, `node`, `python -m ruff` and `python scripts/check_layers.py` are outside the bash grant, and the bundled `-q` / `./tests/…` forms are not declared in `_gates.json`. Each group was therefore executed as its declared per-file equivalent through `ai-kit-gate` (rows above, receipts `13:21:36Z`, `13:23:07Z`, `13:21:41Z`, `13:23:52-57Z`). Ruff and `check_layers.py` are cited from the backend-developer's receipt on `437101fdc` ("All checks passed", "121 file(s) scanned, imports clean") — no Python file changed since.
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| R1 | white-box bundles `…test_mcp_binding.py … test_explorer_site_model_store.py …` and `…tests/explorer/test_site_model_store.py` green | 40/1 and 26/1 — `test_f035_ac4_ladder_reaches_two_from_v0_and_v1_and_v2_step_is_not_if_not_exists` and `test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips` → `sqlite3.OperationalError: no such table: main.projects` at `migrations.py:366` (v6 trigger `projects_clear_app_settings ON projects`) | M-015 lane (F-054 v6 step); test owner M-010 (F-035) | guard the v6 trigger when `projects` is absent, or build the v0/v1 fixtures from the base schema |
| R2 | M-012 bundle green (prior report pinned its red to `test_data_contract`) | 43/1 — `test_account_lease.py::test_migration_three_extends_the_ladder_without_if_not_exists` → `assert not ["CREATE TABLE IF NOT EXISTS campaigns (…)"…]`: v4 delegates to the idempotent base DDL. The `OperationalError` nodes are R1's, not this bundle's | M-012 (F-043 test owner); introduced by M-013/F-052 v4 | scope the assertion to the v3 step, or amend the ladder contract to allow IF NOT EXISTS |
| R3 | M-016 bundle red in the full run | **not red**: alone it is `69 passed in 45.37s` (13:19:14Z). The full-run entry `runner: unparsed, exit_code 1, duration_ms 32402` is the gate call itself being killed mid-command — no per-command budget exists (M-018's 83.6 s run passes the same harness) | gate invocation window (no module) | run the white-box half in a window that outlives the longest declared command |

R1 and R2 predate M-018 and belong to the M-015 and M-012 lanes respectively: they live in `migrations.py` / `test_account_lease.py` / the explorer ladder tests, none of which any M-018 commit touched (`git diff 437101fdc f465a823a` over them is empty). No M-018-attributable red remains — M-018's own three declared commands (22 + 36 + 4 nodes) and the four F-064-AC-7 rows are reproduced green on this revision. The four receipts are verified and **applied** — `evidence-audit/acceptance-receipts.json` holds them (see the append below). The white-box half stays `false` in `_evidence.json` until R1/R2 are cleared by their owners — a filtered run may lower it but never certify it.

**Applied 2026-12-10:** `evidence-audit/acceptance-receipts.json` now exists — the four F-064-AC-7 receipts above are written verbatim to it, closing F-064-AC-7's measured rung at `f465a823a`.

### Re-run on the moved lane head `73dc5cf3dace32c61651e0263449146fc2d6936b`

HEAD moved past `f465a823a`; `git diff f465a823a 73dc5cf3d` over `services/agent-orchestrator/{app,tests}` + `apps/desktop-ui/{src,tests}` is one file, `tests/test/test_mcp_lifecycle.py` (+28 = QA's `test_boot_is_inert_without_the_mcp_settings_keys`) — no product file. The worktree `M` entries over M-018 product files are CRLF-only (`--ignore-cr-at-eol` diff empty).

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest …/test_mcp_lifecycle.py …/test_mcp_policy.py` | 73dc5cf3d | 13:33:36Z | `37 passed in 83.43s (0:01:23)` | no | yes (36 at `f465a823a` + the new oracle) |
| `pytest …/test_mcp_connections.py` | 73dc5cf3d | 13:33:58Z | `22 passed in 18.68s` | no | yes |
| `node --test apps/desktop-ui/tests/mcp_connections.test.ts` | 73dc5cf3d | 13:34:02Z | `pass 4, fail 0, skip 0, todo 0` | no | yes |

M-018's evidence on the current head: **59 passed / 0 failed / 0 skipped** (pytest) + **4 passed / 0 failed** (node). The new oracle checks the effect — boots `create_app()` without the keys, `/healthz` 200 with `mcp.connections: []`, both `/mcp` routers 503 `not_registered` — so it discriminates the unguarded-lifespan regression of `437101fdc` rather than watching a mock.

R1 (`test_f035_ac4_*`, `no such table: main.projects`) and R2 (M-012 `test_migration_three_extends_the_ladder`) remain other lanes' debt; no M-018-attributable red exists.
