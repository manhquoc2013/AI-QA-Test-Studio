---
feature-id: M-018
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
tree: 6b1f1218ed35f01f2448df61f959ea0e6a5027b5 (= HEAD; `git diff --ignore-space-at-eol --numstat HEAD -- services/agent-orchestrator/{app,tests} apps/desktop-ui/{src,tests}` → no stat lines; only docs/intel state files modified)
last-updated: 2026-12-11T01:15:00Z
---

# M-018 evidence audit — second pass
Sampling rule: all three M-018-scope commands re-run in full; every release-critical or changed-behaviour claim re-run; the boot guard judged at its code anchors plus the suite that exercises it; cross-module reds attributed from history rather than re-run at another revision.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "guards every automatic edge" (`health_rows()`→`[]`, `_settings()`→503 `not_registered`, boot start gated) | dispatch; `app/api/mcp_connections_router.py:41,59-61,289-290`; `app/api/server.py:260` | F-066-AC-1 | `test_boot_is_inert_without_the_mcp_settings_keys`: boots a default `create_app()`, `/healthz` carries an empty `mcp.connections`, both `/mcp` routers answer 503 | the 41 previously-red cross-module assertions are green; a default `create_app()` no longer raises `UnknownSettingKey` | any automatic edge resolved an unregistered key | reproduced |
| C2 | "pytest tests/test/api/test_ws_bridge.py tests/test/api/test_f026_hardening.py tests/test/api/test_f026_oracle_gaps.py -q → 18 passed" (`…5tMGiD052OWLSAZKE3vl6872`) | ticket log | F-026 regression | the three suites ran as declared commands in the sweep: 10 + 5 + 3 passed, exit 0 each | boot no longer breaks the M-009/M-016 suites | any of the three red | reproduced |
| C3 | "pytest tests/test/test_settings_api.py tests/test/test_settings_registry.py tests/test/test_llm_factory.py -q → 38 passed" (`…8D8VFvPizdsTGL1mySIu3362`) | ticket log | M-015/M-016 surfaces | every named file green inside declared commands (`35 passed`; `69 passed`); the exact 3-file aggregate is undeclared, so it was not re-run | settings API, registry and LLM factory unaffected | any named file red | corroborated |
| C4 | "M-018 battery → 58 passed" (`run_call_00_I1J1QTFIBlNaUdCg0mKG4880`) | ticket log | F-064/65/66 | `37 passed` (lifecycle+policy) + `22 passed` (connections), 0 skip, 0 todo | module scope green | a node reds | reproduced (59 nodes — the receipt predates the 37th node) |
| C5 | four F-064-AC-7 rows "now executable" | `qa/acceptance-map.json:18-21` | F-064-AC-7 | `node --test …`: 4/4; each row's `assert.match` names its field, route or primitives import | panel source carries every field the criterion names | a field, a route or `if_revision` left the panel | reproduced (source-contract oracle) |
| C6 | "`test_f035_ac4_*`/`test_data_contract` … predate M-018 and belong to another owner" | dispatch; `qa/07-qa-report-w2.md:82-85` | — | no M-018 commit touches `app/storage` (`git show --name-only 437101fdc f465a823a 6b1f1218e -- …/app/storage` → empty); `migrations.py` and both test files are byte-identical since `50e046e72` (M-015 candidate) | the reds sit in the v6 settings ladder and the v3 data contract | an M-018 commit touched storage or those tests | corroborated |
| C7 | the F-066-AC-6 row certified by `test_health_transition_emits_nothing` | `qa/acceptance-map.json:43`; `qa/07-qa-report-w2.md` | F-066-AC-6 | `assert _wait(lambda: _entry(_health(client), "MCP-X")["state"] == "failed", timeout=30.0)` at `test_mcp_lifecycle.py:391` | red on the first run, green on the next two, same revision | the 30 s wall-clock expires before the crash loop reports `failed` | unsupported (flaky-suspected) |

## Re-runs

| Command | Scope | Revision | Time (Z) | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` | both halves | 6b1f1218e | 2026-12-10T13:45:42 | `white_box: false`, 30 commands, 3 red; my tool call was killed during command 31, so M-018's 3 scope commands never ran in the sweep | no | partial — M-018 scope re-run below |
| `pytest …/test_ws_bridge.py`, `…/test_f026_hardening.py`, `…/test_f026_oracle_gaps.py` (three declared rows) | cross-module | 6b1f1218e | 13:45:42 | `10 passed` / `5 passed` / `3 passed`, each exit 0 | no | yes (C2) |
| `pytest …/test_settings_registry.py …/test_settings_resolve.py …/test_settings_api.py` | cross-module (M-015) | 6b1f1218e | 13:45:42 | `35 passed`, exit 0 | no | yes (C3 rows) |
| `pytest …/test_model_providers.py …/test_model_connection_test.py …/test_model_bindings.py …/test_llm_factory.py …/test_settings_api.py` | cross-module (M-016) | 6b1f1218e | 2026-12-11T01:08:11 | `69 passed in 46.93s` — a re-run: the sweep killed it at 31 486 ms (my tool timeout, not a test failure) | no | yes (C3 rows) |
| `pytest …/test_mcp_connections.py` | M-018 | 6b1f1218e | 2026-12-10T13:46:15 | `22 passed in 18.76s`, exit 0 | no | yes (C4) |
| `pytest …/test_mcp_lifecycle.py …/test_mcp_policy.py` | M-018 | 6b1f1218e | 01:05:51, then 01:07:06 and 01:10:30 | `1 failed, 36 passed in 112.12s (0:01:52)` — `AssertionError` at `test_mcp_lifecycle.py:391`, node `test_health_transition_emits_nothing`; re-run twice: `37 passed in 87.61s (0:01:27)` and `37 passed in 87.73s (0:01:27)`, and a third green after my edits at 01:14:48Z: `37 passed in 83.54s (0:01:23)` | no | no on run 1, yes on runs 2–3 — flaky-suspected (C7) |
| `node --test apps/desktop-ui/tests/mcp_connections.test.ts` | M-018 | 6b1f1218e | 2026-12-10T13:45:55 | `pass 4, fail 0, skip 0, todo 0 (216 ms)`, exit 0 | no | yes (C5) |
| `pytest …/test_mcp_binding.py …/test_explorer_crawler.py …/test_explorer_element_model.py …/test_explorer_api_capture.py …/test_explorer_flow_graph.py …/test_explorer_site_model_store.py …/browser/test_mcp_binding_adapter.py` | cross-module red R-A | 6b1f1218e | 13:45:42 | `1 failed, 40 passed in 5.52s` — `sqlite3.OperationalError: no such table: main.projects` in `test_f035_ac4_ladder_reaches_two_…` — owner **M-015** | no | pre-existing (C6) |
| `pytest …/tests/explorer/test_api_capture_har.py …/test_crawler_fixture.py …/test_element_form_fixture.py …/test_flow_graph_samples.py …/test_site_model_store.py` | cross-module red R-B | 6b1f1218e | 13:45:42 | `1 failed, 26 passed in 4.10s` — `sqlite3.OperationalError: no such table: main.projects` in `test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips` — owner **M-015** | no | pre-existing (C6) |
| `pytest …/test_data_contract.py …/test_data_providers.py …/test_account_lease.py …/test_secret_ref_scan.py …/test_account_revoke.py …/test_evidence_store.py …/test_scan_chunks.py` | cross-module red R-C | 6b1f1218e | 13:45:42 | `1 failed, 43 passed in 4.21s` — `AssertionError` in `test_migration_three_extends_the_ladder_without_if_not_exists` (v3 emits `CREATE TABLE IF NOT EXISTS`) — owner **M-012** | no | pre-existing (C6) |

## Mismatches (recommendations for the release note; no blocker — the rows below are not anchored to a criterion the runtime accepts)

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| C7 | M-018's lifecycle+policy suite is green | 1 red of 3 runs on `6b1f1218e`: the setup wait `_wait(… "failed", timeout=30.0)` expired before the AC-6 assertion on `published` even ran | qa-engineer (wave 2 owns the suite) | poll a deterministic signal (spawn ledger / `enabled=false`) or raise the deadline, then re-run the declared command; if the state genuinely races, route to the developer |
| receipts | F-064-AC-7 receipts applied | the dispatch write surface denies `evidence-audit/acceptance-receipts.json`; the four receipts are staged verbatim at `docs/intel/_work/evidence-auditor/m018-f064-ac7-acceptance-receipts-v2.md` | orchestrator / dispatcher | apply the staged array (revision 6b1f1218e, run 13:45:55.370Z) |
