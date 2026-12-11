# M-018 — QA wave 2: re-certification on the release revision

**Verdict:** **Changes-requested** (high) — **20 / 21 Must criteria verified; F-064-AC-5 is red on
the `duplicate_id` half against the product**, not against the oracle. One release blocker
(**D-1**, owner: M-018 backend developer). Two cross-module reds are recorded as other lanes' debt
(R1, R2). No criterion is deferred: everything below is either measured green or measured red with
an owner.

**Measured revision:** `5f5714266659e53cc29ffc6731d9deeaef1f03d7` = `git rev-parse HEAD` at
measurement time.

- The work order names `6b1f1218e`; that is `HEAD^`. `git diff --stat 6b1f1218e 5f5714266 -- services apps`
  prints **no output**: the two revisions carry the same application and test bytes. The commit
  between them is docs-only (11 files, all under `docs/`), so measuring HEAD measures the code the
  work order names.
- Tree identity at measurement, not assumed: `git diff --ignore-space-at-eol --numstat HEAD --
  services/agent-orchestrator/{app,tests} apps/desktop-ui/{src,tests}` returned no stat lines before
  this wave's edits; afterwards the only deltas are the three files in §Delta. No product code and no
  `apps/desktop-ui/tests/app_shell.test.ts` was touched.

## Delta this wave (tests + acceptance map only)

| File | numstat vs HEAD | What |
|---|---|---|
| `services/agent-orchestrator/tests/test/test_mcp_connections.py` | +94 −0 | three oracles: `test_over_capacity_refusal_names_the_third_id`, `test_duplicate_id_is_refused_at_the_registry`, `test_ten_probe_cycles_keep_restarts_zero` |
| `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py` | +4 −1 | `test_health_transition_emits_nothing`: the setup wait now carries its failure payload and a 45 s deadline (the 30 s deadline was the flake the evidence audit logged; the wait result was unasserted) |
| `docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json` | +4 −0 | four `test_name` rows for the new oracles (AC-5 ×3 carriers incl. the pre-existing one, AC-6 ×1); top-level array preserved, every `test_name` resolves |

## Command ledger (all run on the revision above)

| # | Command (cwd) | Result | Receipt |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (`services/agent-orchestrator`) | **exit 1 — 61 passed, 1 failed, 62 total in 124.37 s** | `run_call_00_ET_wlmI2pCXNP6eCQiEmQ3z9141` |
| 2 | `node --test ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | exit 0 — **4 passed / 4 total** (859 ms) | `run_call_00_2BNg84Mnlg0ISyzEr0Bx2359` |
| 3 | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | exit 0 — **18 passed / 18 total** (264 ms) | `run_call_00_exddzbj7egKf1W2UvWCQ9547` |
| 4 | `npm run typecheck --prefix apps/desktop-ui` (repo root) | exit 0 — `> tsc --noEmit`, no diagnostics | tool result, this session |
| 5 | `python -m ruff check app tests` (`services/agent-orchestrator`) | exit 0 — `All checks passed!` | tool result, this session |
| 6 | `python scripts/check_layers.py` (repo root) | exit 0 — `check_layers: OK — 121 file(s) scanned, imports clean` | tool result, this session |

Command 1 moved from the previously measured 59 passed to **61 passed + 1 failed (62)**: +3 new
oracles, +0 net elsewhere. The single failure is `test_duplicate_id_is_refused_at_the_registry`
(D-1), by design red until the product implements BR-F064-4 for the list it is handed.

Reproduce the red alone:

```
cd services/agent-orchestrator && python -m pytest tests/test/test_mcp_connections.py -q -k duplicate_id
```

## D-1 — release blocker: `McpRegistry.start` does not refuse a duplicate id inside one call

- **Criterion:** F-064-AC-5 (verbatim, `_features/F-064-mcp-connection-management/feature-brief.md:41`):
  "Given danh sach spec da chuan hoa, when `start` voi mot `id` trung va mot `id` thu ba duoc bat,
  then `id` trung bi tu choi `duplicate_id`, `id` vuot tran bi tu choi `over_capacity` (tran 2 tien
  trinh song song), va khong co tien trinh nao duoc spawn cho hai truong hop do."
  Business rule BR-F064-4 (`feature-brief.md:83`): "`id` trung bi tu choi chu khong merge".
- **Check (red):** `services/agent-orchestrator/tests/test/test_mcp_connections.py::test_duplicate_id_is_refused_at_the_registry`
  — `run_call_00_ET_wlmI2pCXNP6eCQiEmQ3z9141`, `AssertionError: []` (nothing in `registry.rejected`).
- **What the product does** (measured, not inferred; probe script in the session scratch dir):
  `start([spec, spec], enabled={"MCP-X"})` → `rejected == []`, `list_servers() == [("MCP-X","starting")]`,
  `_records == 1`, **spawn ledger holds two PIDs, `_clients` holds one**. The second child is
  spawned and then made untrackable (both writes key on `spec.id`), so `stop()` kills one child and
  leaks the other.
- **Root cause:** `app/extensions/mcp/registry.py:163` tests `if spec.id in self._records`, but
  `_records` is only filled after the loop (lines 179-182). Within one call every spec passes the
  check; the refusal can never fire on the list the criterion names.
- **Scope of the defect, measured both ways:** across two successive `start()` calls the refusal
  *does* fire (`rejected == [{"id":"MCP-X","decision":"duplicate_id"}, {"id":"MCP-X","decision":"unknown_server"}]`,
  spawn count stays 1) — because `_records` then persists. So the check is not dead in every path;
  it is keyed to the wrong container, and the ids it refuses are also reported `unknown_server`
  (the refused id never enters `known`, line 169), i.e. one id gets two contradictory decisions.
- **Observable consequence:** an untracked child process per duplicate id — a process leak on
  `stop()`/shutdown, which is exactly what F-066-AC-3 forbids for the tree the registry owns.
- **Owner / next action:** `engineering-backend-developer` (M-018 dev lane) — accept the ids already
  accepted in the current call (a `seen` set in the loop, or check `known`), and exclude a refused
  id from the `unknown_server` sweep. Product code is outside this seat's write scope; the oracle
  stays red until the fix lands, then this seat re-runs command 1.

## Coverage — 21 Must criteria

Grade is what this revision's runs show. "Carriers" = `test_name` rows in `qa/acceptance-map.json`
(56 rows total: 47 criterion rows + 9 design/derived rows keyed `M18-2`, `M18-4`, `S2`).

| AC | Then (short) | Carriers (map rows) | Grade |
|---|---|---|---|
| F-064-AC-1 | `/settings/schema` lists the MCP keys; every `/mcp/connections*` route 401s before any statement | 2 | verified (green in command 1) |
| F-064-AC-2 | invalid manifest ⇒ 422 with `reason_code` + the exact `field`; no row, no audit | 6 | verified |
| F-064-AC-3 | literal `env` ⇒ 422 `env_literal`; the literal appears in no response/log/row; scans find 0 | 2 | verified |
| F-064-AC-4 | repo enable-file ⇒ 0 spawn, `reason="opt_in_required"`; only an operator `PUT enabled=true` + restart spawns | 6 | verified |
| F-064-AC-5 | duplicate id ⇒ `duplicate_id`; third enabled id ⇒ `over_capacity`; no process spawned for either | 4 | **`over_capacity` verified by id (`test_over_capacity_refusal_names_the_third_id`: `rejected` row id == `MCP-C`, state `declared`, reason `not_started`); `duplicate_id` RED — D-1** |
| F-064-AC-6 | `restarts` == count of `restart` audit rows for that id; a healthy server over 10 probe cycles keeps `restarts=0` with 0 `restart` rows | 2 | verified — `test_restarts_match_audit_rows` + new `test_ten_probe_cycles_keep_restarts_zero` (10 × `GET /mcp/connections` + `GET /healthz`, 1 s apart; every row `restarts=0`; `plugin_audit` row count unchanged) |
| F-064-AC-7 | tools tab lists each connection (name, manifest level, state, tool count, restarts, error reason) + per-row start/stop, on existing `src/ui` primitives | 4 | verified via the desktop source-contract oracle: `mcp_connections.test.ts` 4/4 (command 2), and the panel passes the three-file regression (command 3). The rung is source-contract — the panel is asserted field-by-field against the component source and `src/ui/index.ts`; no rendered-browser receipt exists for M-018, so this is the oracle used, stated as such |
| F-065-AC-1 | policy round-trips byte-json, `user_version` stays 6, `migrations.py` untouched, `settings.changed` + audit row per write; `then`/field outside the grammar ⇒ 422 | 3 | verified |
| F-065-AC-2 | deny wins over allow, decision carries the deny `rule_id`, no call reaches the server | 1 | verified |
| F-065-AC-3 | `when` unmet ⇒ tool absent from runtime list *and* `simulate`, not shown-then-refused | 1 | verified |
| F-065-AC-4 | `simulate` and the runtime path agree on `decision`, `reason`, `rule_id` — one evaluator | 2 | verified |
| F-065-AC-5 | `max_calls: 3` ⇒ calls 1-3 allowed, 4th `reason="max_calls"`; simulate does not spend budget | 1 | verified |
| F-065-AC-6 | enabled connection with no matching policy ⇒ empty list and `simulate reason="no_policy"` (default-deny) | 1 | verified |
| F-065-AC-7 | payload masked before the LLM call; original string in no request/log/evidence, on both `simulate` and the real call path | 4 | verified |
| F-066-AC-1 | `enabled=false` or unmet `when` ⇒ 0 child processes on boot (real PIDs), `/healthz` `declared` + reason; both met ⇒ exactly 1 | 3 | verified |
| F-066-AC-2 | crash loop at the cap ⇒ `failed`, `enabled=false` durable across restart, one `failed`/`restart_cap` audit row, no tools, next boot spawns 0 | 1 | verified |
| F-066-AC-3 | stop kills parent and grandchild within `grace_s=3.0`, no orphan, immediate restart succeeds | 1 | verified |
| F-066-AC-4 | `/healthz` stays 200, adds per-connection `id/state/restarts/reason`, `degraded` only when an enabled connection is `failed` | 2 | verified |
| F-066-AC-5 | `max_restarts=9` clamps to 3, one ordered `restart` audit row each, backoff within 500-30000 ms and non-decreasing | 1 | verified |
| F-066-AC-6 | `WS_EVENT_NAMES` stays 8; operator changes emit only `settings.changed`; health transitions emit nothing | 2 | verified |
| F-066-AC-7 | both bundled servers plus 2 enabled custom all run, bundled needs no opt-in and does not consume the custom cap, each spawned once | 1 | verified |

## Cross-module reds — other lanes' debt (not M-018's)

- **R1 — `test_f035_ac4_*` fails with `no such table: main.projects`.** The M-010 site-model store
  queries a table that this workspace's schema does not create. Owner: **M-015 lane**
  (`configuration-core` / schema owner). Not touched here; M-018's suite does not read that table.
- **R2 — M-012 `test_migration_three_extends_the_ladder` fails.** Owner: **M-012 lane**
  (`account-test-data`, migration ladder). Not touched here.

Both are visible only when the whole-repository suite runs; neither is a carrier of an M-018
criterion, and neither is counted in the 21 rows above.

## Limits of this measurement

- Command 1 is the wave's suite. The three Python files are the M-018 acceptance surface; the rest
  of `services/agent-orchestrator/tests` is other modules' suite and is not re-run here.
- No rendered-browser receipt was produced for F-064-AC-7 (see that row). The desktop oracle is the
  source contract, executed by `node --test` on the real `.tsx` source; it is not a pixel receipt.
- Timing-sensitive oracles (`test_health_transition_emits_nothing`, the restart-cap family) run at
  124 s for the three files on this machine; the hardened 45 s deadline was not hit in this run.

## Journal line (this seat's write scope excludes `docs/JOURNAL.md`)

`2026-12-11 — M-018 — QA wave 2 re-certification on 5f5714266: new AC-5 duplicate-id oracle red against McpRegistry.start (registry.py:163 keys off _records, filled after the loop → two children for one id, one untracked) — release blocked, owner backend; AC-6 ten-probe oracle green; 20/21 criteria verified.`
