# M-018 — QA wave 2: independent verification (re-certification on the current HEAD)

**Verdict:** Pass (high) — **18/21 Must ACs verified, 3 partial** (all oracle-strength, no product defect), 0 gap.
**Measured revision:** `6b1f1218ed35f01f2448df61f959ea0e6a5027b5` (= `git rev-parse HEAD` at measurement time).
**Tree identity:** `git diff --ignore-space-at-eol --numstat HEAD -- services/agent-orchestrator/{app,tests} apps/desktop-ui/{src,tests}` → **no stat lines** (only git's LF/CRLF warnings). The two `M` entries `git status` reports on the owned test paths are line-ending only, so every measurement below describes the content of `6b1f1218e`.

## Why this report exists

The release gate rejected the previous wave-2 receipt: it named revision `437101fdc` and the commit moved afterwards. It was **not** a formality — the product code changed after that receipt:

```
git diff --stat 437101fdc 6b1f1218e -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests
 .../app/api/mcp_connections_router.py              | 25 +++++++++++++++++++
 .../app/api/mcp_policy_router.py                   |  4 ++++
 services/agent-orchestrator/app/api/server.py      |  8 +++++--
 .../tests/test/test_mcp_lifecycle.py               | 28 ++++++++++++++++++++++
 4 files changed, 63 insertions(+), 2 deletions(-)
```

`f465a823a` (the inert-surface fix: both `/mcp` routers answer 503 `not_registered` instead of raising `UnknownSettingKey` when the M-018 keys are not registered) landed **after** the previously measured revision, and added one oracle (58 → 59 backend tests). The old receipt is stale by construction; this report is a fresh measurement on the full delta.

## 1. Command ledger

Every command below was executed in this session against `6b1f1218e`. Receipt = the tool run that produced the quoted output (`test_runner` run ids where the call was typed; otherwise the direct invocation transcript).

| # | Command (cwd) | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (`services/agent-orchestrator`) | **0** | `59 passed in 101.26s (0:01:41)` | direct `pytest` invocation, transcript quoted |
| 2 | `node --test ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | **0** | `tests 4 / pass 4 / fail 0 / skipped 0 / todo 0` (132.6 ms) | `test_runner` `run_call_01_vizS96jXzScsc2v2S5od5577` |
| 3 | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | **0** | `tests 18 / pass 18 / fail 0 / skipped 0 / todo 0` (192.2 ms) | `test_runner` `run_call_00_Axp09WTXDQdXbiN0teye9378` |
| 4 | `npm run typecheck --prefix apps/desktop-ui` (workspace root) | **0** | `tsc --noEmit` — no diagnostics | direct invocation, transcript quoted |
| 5 | `python -m ruff check app tests` (`services/agent-orchestrator`) | **0** | `All checks passed!` | direct invocation, transcript quoted |
| 6 | `python scripts/check_layers.py` (workspace root) | **0** | `check_layers: OK — 121 file(s) scanned, imports clean` | direct invocation, transcript quoted |

Supporting runs (not part of the assigned battery; they pin the delta and the debt attribution):

| # | Command | Exit | Result | Receipt |
|---|---|---|---|---|
| 7 | `python -m pytest` on 8 named nodes: `test_mcp_lifecycle.py::test_boot_is_inert_without_the_mcp_settings_keys`, `test_mcp_connections.py::test_record_rejects_argv_fields`, `::test_env_literal_zero_leak`, `test_mcp_lifecycle.py::test_changed_manifest_requires_new_opt_in`, `::test_persisted_opt_in_resumes_on_boot`, `test_mcp_policy.py::test_role_and_run_id_bound_server_side`, `::test_simulate_dispatch_count_zero`, `::test_child_error_text_not_forwarded` | **0** | `8 passed in 4.05s` | direct `pytest` invocation, transcript quoted |
| 8 | `python -m pytest tests/explorer/test_site_model_store.py::test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips "tests/test/test_account_lease.py::test_migration_three_extends_the_ladder_without_if_not_exists" -q` | **1** | `FF` — 2 failed (other lanes' debt, §3) | direct `pytest` invocation, transcript quoted |

`n pass` read, not just the exit code: command 1 is **59 passed / 0 failed** (no skips in that file set), commands 2 and 3 report **fail 0**.

## 2. Coverage — 21 Must criteria

Oracle column names the test that carries the criterion **on this revision** and the assertion that would go red if the behaviour regressed. All rows below were executed by command 1 or 2.

| # | Criterion | Map rows | Grade | Oracle on `6b1f1218e` |
|---|---|---|---|---|
| 1 | F-064-AC-1 — schema lists the MCP keys, boot clean, `/mcp/connections*` 401 before any statement | 2 | verified | `test_schema_lists_mcp_keys`, `test_routes_401_before_any_statement`; plus the new `test_boot_is_inert_without_the_mcp_settings_keys` (`test_mcp_lifecycle.py:527`) pinning boot clean with `settings_keys=()` and both routers 503 `not_registered` |
| 2 | F-064-AC-2 — bad manifest → 422 with `reason_code` + exact `field`, 0 rows / 0 audit | 7 | verified | `test_manifest_invalid_422_field` (boundary matrix `max_restarts` −1/0/3/4, `backoff_ms` 499/500/30000/30001, literal/empty `env`, unknown field, wrong `kind`), `test_manifest_wrong_kind_is_refused`, `test_yaml_manifest_is_unsupported`, `test_manifest_boundary_values_are_accepted`, `test_refusal_writes_nothing`, `test_stale_revision_is_409`, `test_put_manifest_is_not_a_declaration_source` |
| 3 | F-064-AC-3 — literal `env` refused 422 `env_literal`; literal never lands anywhere; secret scan 0 findings | 2 | verified | `test_env_literal_zero_leak` (response, settings row, `app_settings_audit`, `plugin_audit`), `test_record_rejects_argv_fields` (security F-5 closure) |
| 4 | F-064-AC-4 — enable-file alone spawns nothing; only operator opt-in (+ restart / changed manifest) spawns | 6 | verified | `test_enable_file_never_spawns`, `test_opt_in_then_restart_spawns`, `test_changed_manifest_requires_new_opt_in`, `test_persisted_opt_in_resumes_on_boot`, `test_project_scope_cannot_resurrect_a_revoked_global_opt_in`, `test_one_process_when_met` |
| 5 | F-064-AC-5 — duplicate `id` → `duplicate_id`; third enabled → `over_capacity`; no spawn for either | 1 | **partial** | `test_over_capacity_third_connection_is_refused` asserts `{A,B,C} ⊆ known`, `len(running) == 2` and `"over_capacity" in json.dumps(body)` (`test_mcp_connections.py:379-395`). **The `duplicate_id` half has no oracle** — `duplicate` does not appear in `test_mcp_connections.py` or `test_mcp_lifecycle.py`. Gap owned by the acceptance suite, not a product defect |
| 6 | F-064-AC-6 — `restarts` equals `restart` audit rows; a healthy server across 10 probe cycles keeps `restarts=0` | 1 | **partial** | `test_restarts_match_audit_rows` asserts `restarts == select count(*) … event='restart'` (`test_mcp_connections.py:341-364`). **The 10-probe-cycle healthy half is not driven** — no `range(10)` / healthy-cycle oracle in either MCP file |
| 7 | F-064-AC-7 — `tools` tab renders the panel, per-row fields, start/stop, existing `src/ui` primitives only | 4 | **partial** | 4 oracles green (`mcp_connections.test.ts:26,32,41,51`) but they are **source-contract** oracles (`assert.match(panel, …)` over the `.tsx`). They self-declare "the `.tsx` cannot be rendered under `node --test`". No rendered receipt exists on this revision: `evidence-audit/acceptance-receipts.json` is absent live (only `.gitkeep`); the archived copy at `.archive/2026-12-10T13-35-46Z/evidence-audit/acceptance-receipts.json` is the same source-contract payload. Criterion remains short of a rendered capture |
| 8 | F-065-AC-1 — policy byte-json round-trip across restart, `user_version` 6, `migrations.py` untouched, `settings.changed` + audit, 422 `unknown_field`/`invalid_rule` | 3 | verified | `test_policy_roundtrip_and_ladder` (ladder/user_version + no migration), `test_policy_422_codes`, `test_stale_revision_is_409` |
| 9 | F-065-AC-2 — deny wins over allow, decision carries the `deny` `rule_id`, no call reaches the server | 1 | verified | `test_deny_wins_and_names_the_rule` |
| 10 | F-065-AC-3 — unmet `when` removes the tool from both the runtime list and `simulate` | 1 | verified | `test_when_unmet_is_absent_everywhere` |
| 11 | F-065-AC-4 — `simulate` == runtime evaluator on `decision`/`reason`/`rule_id`; no dispatch | 2 | verified | `test_simulate_matches_module_evaluate`, `test_simulate_dispatch_count_zero` |
| 12 | F-065-AC-5 — `max_calls: 3`: 1/2/3 allowed, 4th `reason="max_calls"`, tool still listed; `simulate` does not consume budget; new `run_id` resets | 1 | verified | `test_max_calls_boundary_is_three` |
| 13 | F-065-AC-6 — no matching policy → empty list + `reason="no_policy"`; no default-allow | 1 | verified | `test_no_policy_yields_zero_tools_and_its_reason` |
| 14 | F-065-AC-7 — payload masked before the LLM call, on `simulate` and on the real call path | 4 | verified | `test_simulate_preview_masked`, `test_child_error_text_not_forwarded`, `test_tool_names_validated`, `test_role_and_run_id_bound_server_side` |
| 15 | F-066-AC-1 — unmet condition → **0 children by real PID**, `state="declared"` + reason; met → exactly 1 | 3 | verified | `test_no_spawn_when_unmet` (`_spawns(ledger) == []` + `declared`/`condition_unmet`), `test_one_process_when_met`, `test_persisted_opt_in_resumes_on_boot`. The ledger is written by the child itself — `stub_mcp_server.py:33-38` appends `os.getpid()` per start — so this is a real-PID oracle, not a product log |
| 16 | F-066-AC-2 — crash-loop at the cap → `state="failed"`, `enabled=false` durable, 1 `failed`/`restart_cap` audit row, 0 spawn next boot; at `cap-1` still running | 1 | verified | `test_restart_cap_disables_durably` |
| 17 | F-066-AC-3 — stop kills parent **and** grandchild within `grace_s`, no orphan, immediate restart succeeds | 1 | verified | `test_stop_kills_parent_and_grandchild` |
| 18 | F-066-AC-4 — `/healthz` 200 with per-connection `id`/`state`/`restarts`/`reason`; `status="degraded"` only with an enabled `failed` connection | 2 | verified | `test_healthz_connections_block`, `test_healthz_status_degraded_only_when_failed` |
| 19 | F-066-AC-5 — clamp 3, increasing audit ordinals, backoff 500–30000 ms and monotonic non-decreasing | 1 | verified | `test_restart_cap_ordinals_and_backoff` |
| 20 | F-066-AC-6 — `WS_EVENT_NAMES` stays 8; operator changes emit only `settings.changed`; health transitions emit nothing | 2 | verified | `test_no_new_event_name`, `test_health_transition_emits_nothing` |
| 21 | F-066-AC-7 — bundled servers need no opt-in, are not counted against the custom cap of 2, and spawn exactly once | 1 | verified | `test_bundled_not_counted_single_spawn` |

**Tally: 18 verified / 3 partial / 0 red / 0 gap.** The three partials (#5, #6, #7) are all *oracle-strength* shortfalls in the acceptance suite; none of them is a failing product assertion, and no measured command is red because of them. Same three, same reasons, as the last grading — re-checked on this revision rather than carried by assertion (`grep duplicate`, `grep range(10)` empty; live `evidence-audit/` empty).

### Map integrity

`qa/acceptance-map.json` holds **50 rows**: 47 rows over the 21 criteria + 3 rows that record security closure findings rather than criteria (`M18-4`, `M18-2`, `S2`). Every row's `test_name` resolves: the 3 backend files carry 45 test definitions (14 connections + 16 policy + 15 lifecycle) and the 4 TS rows name the 4 tests at `mcp_connections.test.ts:26,32,41,51`. The column sums to the file definitions 1:1 for connections (14) and policy (16); lifecycle is 14 mapped + **1 intentionally unmapped** — `test_boot_is_inert_without_the_mcp_settings_keys`, the regression oracle for `f465a823a`, which guards a fix rather than a criterion. This is the 58 → 59 delta and it is the only unmapped test.

## 3. Cross-module reds — other lanes' debt, not M-018

Recorded so the release gate is not misread as an M-018 failure. Both were **re-measured on `6b1f1218e`** (command 8, exit 1, `FF`, 2 failed):

- **R1 — owner M-015 lane.** `tests/explorer/test_site_model_store.py::test_f035_ac4_the_ladder_reaches_two_from_v0_and_v1_and_never_skips` (and its `tests/test/test_explorer_site_model_store.py` twin): `sqlite3.OperationalError: no such table: main.projects` at `app/storage/migrations.py` — the v6 trigger `projects_clear_app_settings` references a table the earlier ladder step never created. The `_v6_app_settings` step entered `migrations.py` in `50e046e72` (`chore(candidate): M-015 validation candidate`), which is also the file's last change.
- **R2 — owner M-012 lane.** `tests/test/test_account_lease.py::test_migration_three_extends_the_ladder_without_if_not_exists`: `AssertionError` at `test_account_lease.py:380` — the v3 ladder step emits `CREATE TABLE IF NOT EXISTS` for `campaigns`/`accounts`, which the M-012 migration ladder forbids.

Attribution, measured not assumed: `git show --name-only 437101fdc f465a823a 6b1f1218e -- services/agent-orchestrator/app/storage` → **no output**, i.e. no M-018 commit touches storage or migrations. This is also why `_evidence.json` reads `white_box: false` while M-018's own declared scope is green.

## 4. What this verdict covers and what it does not

- **Covers:** the assigned battery on `6b1f1218e` — 59 backend + 4 UI + 18 three-file regression + typecheck + ruff + layer invariant, all exit 0; 21 criteria graded; 2 cross-module reds attributed.
- `note:` F-064-AC-7 stays **partial** because no *rendered* receipt exists on this revision. Closing it needs a browser capture (viewport/theme from the criterion, sidecar with page URL) under `docs/intel/_captures/…` plus the four acceptance receipts re-issued at the revision the gate finally accepts — an `evidence-auditor`/browser dispatch, outside this seat's write scope.
- `note:` Re-certification receipts have a short half-life here: any further commit that touches `services/agent-orchestrator/app` or `apps/desktop-ui/src` re-stales this report by construction. The next gate run should either accept `6b1f1218e` as the release revision or ask for one more re-measure, not both.
- `note:` At measurement time a parallel qa-engineer session had `test_mcp_lifecycle.py` / `test_mcp_policy.py` touched on disk; `git diff --ignore-space-at-eol` is empty, so those are line-endings only. If that session later adds the AC-5 / AC-6 oracles, those two rows become verified on the **next** revision and this report must not be reused for it.
- `assumption:` The release verdict for M-018 is not claimed here — this report certifies the QA half only. The release note still needs a seat holding `release/10-release-note.md` (`issues/OPEN-release-blockers.md` §1).
