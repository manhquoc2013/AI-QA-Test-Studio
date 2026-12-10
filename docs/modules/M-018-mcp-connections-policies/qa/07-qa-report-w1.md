# M-018 QA — Wave 1 acceptance report

**Stage** engineering-qa-engineer-wave-1 · **Module** M-018 MCP Connections & Policies · **Date** 2026-12-10
**Verdict** Pass (wave-1 red suite in place; three criteria carry a named gap)

## Delta

Wave 1 owns the acceptance map and the executable acceptance tests, written before development
(TDD red). No product file was touched.

| Artifact | Change |
|---|---|
| `services/agent-orchestrator/tests/test/test_mcp_policy.py` | **new**, 11 cases — F-065-AC-1..7 |
| `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py` | **new**, 4 cases — F-066-AC-1, AC-2, AC-6, plus F-064-AC-1/AC-4 halves |
| `docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json` | **new**, top-level array of `{ac_id, file, test_name}`, 25 rows over 18 criteria |
| `apps/desktop-ui/tests/app_shell.test.ts` | **not modified** — frozen by `_features/F-064/feature-brief.md:86` ("không sửa") and `_features/F-066/feature-brief.md:52` |

## Decisions

- **Criteria text source** is the three feature briefs (21 Must criteria, `F-06x-AC-1..7`), not the
  lean spec's index — the briefs carry the verbatim sentences the analyst traced.
- **Route-level isolation for F-065.** `_keys()` uses `app.mcp.keys:MCP_SETTING_KEYS` when the
  product declares it and otherwise declares `mcp.connections`/`mcp.policy` locally, so the policy
  routes stay testable before F-064 lands. The *product's* declaration is asserted separately in
  `test_declared_connection_without_opt_in_spawns_no_child` via `GET /settings/schema` (F-064-AC-1).
- **Provisional seams documented, not hidden.** Route strings, key names and the evaluator interface
  are OD-1 defaults; each suite names them in its header and in one adapter (`_policy_module`,
  `_keys`, `_mcp_block`). A designer rename is a one-line edit, and the suite then fails with
  "seam missing" rather than silently passing.
- **Real oracles.** PID ledger (`STUB_SPAWN_LEDGER`), the `plugin_audit` row count in SQLite, the
  persisted settings row, and `PRAGMA user_version` — never a log line, per the F-066 business intent.
- **Shapes stay additive-tolerant.** `/healthz`'s `mcp` block is accepted as a list, a keyed map or a
  nested `connections` list, so F-066-AC-4's "additive, bundled keys unchanged" holds whichever
  representation the designer picks.

## Evidence (executed this session)

| Command (cwd `services/agent-orchestrator`) | Result |
|---|---|
| `python -m pytest tests/test/test_mcp_policy.py -q` | **11 failed, 11 collected**, exit 1, 1.35 s |
| `python -m pytest tests/test/test_mcp_lifecycle.py -q` | **1 passed, 3 failed, 4 collected**, exit 1, 1.03 s |
| `python -m pytest tests/test/api/test_ws_bridge.py -q` | **10 passed**, exit 0, 1.02 s |
| `bun test ./tests/f070_f071_contract.test.ts` (cwd `apps/desktop-ui`) | **not executed** — target missing |

Every red is the intended pre-development red, collected (not an import/collection error) and
diagnosable from its own message:

- `test_mcp_policy.py` — 8 cases fail on `PUT /mcp/policy` → `404 {"detail":"Not Found"}`; 3 fail on
  `F-065 seam missing: app/mcp/policy.py must expose the single evaluator …` (`ModuleNotFoundError:
  No module named 'app.mcp.policy'`).
- `test_mcp_lifecycle.py` — 3 cases fail on `GET /mcp/connections` → `404`; the AC-6 case
  (`test_no_new_event_name_is_introduced`) is **green**, confirming `WS_EVENT_NAMES` still has 8
  names today.

The `f070_f071_contract.test.ts` target does not exist in this checkout. It is one of the two M-020
paths the triage record's `verification_commands` carries (also flagged by the business analyst);
the F-064/F-065/F-066 briefs each name their own pytest gate instead. Treat that command as stale.

## Coverage — 21 Must criteria

| Criterion | State | Carrier |
|---|---|---|
| F-064-AC-1 | full | lifecycle boot + `/settings/schema` + 401 on `/mcp/connections` |
| F-064-AC-2 | **gap** | manifest 422 matrix — no permitted file |
| F-064-AC-3 | **gap** | no-raw-secret on registration — no permitted file |
| F-064-AC-4 | full | reused registry opt-in cases + new `declared`/`opt_in_required` assertion |
| F-064-AC-5 | partial | duplicate-id reused; `over_capacity` uncovered |
| F-064-AC-6 | partial | restart-row arithmetic reused at registry level; route field uncovered |
| F-064-AC-7 | full | `apps/desktop-ui/tests/mcp_connections.test.ts` — 3 cases, red pre-dev |
| F-065-AC-1..6 | full | `test_mcp_policy.py` |
| F-065-AC-7 | partial | simulate path + `mask()` positive control; LLM call path is M-016's seam |
| F-066-AC-1 | full | 2 PID-ledger cases |
| F-066-AC-2 | full | cap ⇒ `failed`/`restart_cap`, one audit row, `enabled=false`, 0 spawns next boot |
| F-066-AC-3 | partial | `test_stop_leaves_no_live_child` reused; grandchild PID unasserted |
| F-066-AC-4 | partial | per-connection entry asserted; `status → degraded` transition unasserted |
| F-066-AC-5 | partial | clamp reused; backoff monotonicity unasserted |
| F-066-AC-6 | partial | 8 event names asserted; "health transitions publish nothing" unasserted |
| F-066-AC-7 | **gap** | needs both bundled binaries + two enabled customs in one boot |

## Gaps and next actions

1. **F-064-AC-2 / AC-3 — no permitted carrier.** `_features/F-064/feature-brief.md:84,86` puts the
   matrix in `tests/test/test_mcp_connections.py`, but the intake record
   `docs/intel/_intake/TRI-1796900252206-32dd.json` lists only `test_mcp_lifecycle.py` and
   `test_mcp_policy.py` among this seat's edit targets. Next action: project manager grants
   `services/agent-orchestrator/tests/test/test_mcp_connections.py` (or reassigns it), otherwise
   these two Must criteria ship without an executable oracle.
2. **F-064-AC-7 — oracle path diverges from the design plan (deliberate).** The plan
   (`design/00-design-plan.md:41`, WO-M018-ui) names `tests/mcp_connections.test.tsx`, which this
   runner cannot execute: Node type-stripping has no JSX transform (`app_shell.test.ts:3-11`). The
   oracle is therefore `apps/desktop-ui/tests/mcp_connections.test.ts` — `node --test`, source
   assertions over `SettingsDialog.tsx` (tab id `tools` wired to the panel) and `McpConnections.tsx`
   (`/mcp/connections` + `if_revision`, `state`/`reason`/`tools_count` rendered, `src/ui`-only
   imports). Measured 2026-12-10: 3 failed / 3 collected, each naming its missing product piece.
   The frontend wave and the evidence audit follow this path, not the plan's.
   `apps/desktop-ui/tests/app_shell.test.ts` stays untouched (live M-007 oracle).
3. **F-066-AC-7** needs `QA_RUNNER_MCP_BIN`/`QA_WORKSPACE_MCP_BIN` binaries; unavailable in this
   environment — wave 2 once the merged boot path exists.
4. **Wave 2 debt:** grandchild kill (AC-3), `degraded` transition (AC-4), backoff monotonicity
   (AC-5), silent health transitions (AC-6), AC-7 call path.

## Assumptions

- `assumption:` MCP setting keys are OD-1 defaults `mcp.connections` (list) and `mcp.policy` (object);
  the designer may rename and the constant block is the single edit point.
- `assumption:` extensions reach boot through the existing `QA_EXTENSIONS_ROOT` seam with
  `<root>/project/mcp/<id>.json`, since `create_app` exposes no root parameter; a different discovery
  root means editing `_environment()` in the lifecycle suite only.
- `assumption:` `if_revision` accepts the value the connection list reports as `revision`; a
  revision-less list falls back to `"0"`.
