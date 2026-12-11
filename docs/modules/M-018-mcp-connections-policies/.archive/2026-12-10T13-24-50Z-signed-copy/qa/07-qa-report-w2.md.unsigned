# M-018 — QA wave 2: independent verification report

**Verdict:** Pass (high) — **18/21 Must ACs verified, 3 partial** (all oracle-strength, no product defect), 0 gap.
**Validation revision:** `f465a823aab24a5b77f0338213f525265ef6154e` (supersedes the `437101fdc` pass this report carried before the boot-guard fix).
**Seat:** fresh verification seat — no product code written or edited. One **test** file edited (this seat's scope): `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py`, +1 oracle, uncommitted at the time of writing.
**Scope of this certification:** establishes acceptance coverage, **not** a release. M-018's `_evidence.json` keeps `white_box: false` until the two cross-module reds R1/R2 are cleared by their owners (audit §C9/R1–R2); a filtered run may lower a half but never certify it.

---

## 0. Response to the evidence audit (`evidence-audit/09-evidence-audit-report.md`)

The audit returned Changes-requested with one recommendation and one carried blocker. Every item is answered here; none is silently skipped.

| # | Audit item | Action taken | Evidence |
|---|---|---|---|
| **C1** | Boot guard real: `server.py:260` `if keys_registered(_app): … mcp_connections.start()`; `health_rows` returns `[]`; both `/mcp` routers 503 | **Confirmed on my side and now owned by an M-018 oracle** — see the recommendation row. Re-read the code at the new revision: `services/agent-orchestrator/app/api/server.py:257-261` (guard + comment) and `:265` (stop still unconditional) | `test_boot_is_inert_without_the_mcp_settings_keys` green (row 6); counterfactual probe §5.3 |
| **C2** | Developer's 18 = auditor's 10+5+3 in one full gate run | Informational; no claim of mine depended on it | — |
| **C3** | 38-node receipt; the M-016 command is not red (the full-run entry was the gate call killed mid-command) | Informational; I ran no M-016 command and make no claim about it | — |
| **C4** | M-018 58 = 36 (lifecycle+policy) + 22 (connections) | **Corroborated** by my own run on `437101fdc` (58 passed) and again on `f465a823a` (58, before the new oracle; **59** after it) | §1 row 1 and note |
| **C5** | `node --test apps/desktop-ui/tests/mcp_connections.test.ts` → 4 pass; oracle class is **source-contract regexes**, not a rendered check | **Corroborated** (4/4, `run_call_01_IjRpyakHLcSfLQ1K0seG4613`). Because the oracle class is source-contract, F-064-AC-7 stays **partial** in my table — the audit's class description is the reason, and my earlier grade already said so | §4 F-064-AC-7 |
| **C6** | Acceptance map carries 50 rows; the four AC-7 names and `test_bundled_not_counted_single_spawn` are real functions | **Corroborated**; re-measured as 50 rows / 46 Python rows resolving (now 45 distinct defs because I added one — §3) | §3 |
| **C9** | Ladder reds predate M-018 (`git diff 437101fdc f465a823a` on `migrations.py`, `db.py` and the three test files is empty) | **Confirmed, not re-run by me** — the differential is the audit's receipt; I did confirm the fix commit touches only 4 files, none of them migrations (`git show --stat f465a823a`: `_gates.json` + the two `/mcp` routers + `server.py`) | §1 note |
| **R1/R2** | Remaining reds are cross-module (`no such table: main.projects` via the v6 trigger) | **Not mine, not re-run**: they are the M-015/explorer owners' reds; they keep M-018's white-box half `false` | §7 |
| **Recommendation** | No M-018-owned test asserts the new guard; add one that builds `create_app()` without `settings_keys` and checks `/healthz` 200 + `/mcp` 503 `not_registered` | **Done.** `test_boot_is_inert_without_the_mcp_settings_keys` added to `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py` (this seat's write scope), asserting all three faces plus an empty `mcp.connections` block. Made **two-sided** by a scratch counterfactual that bypasses the guard and shows the boot then dies (`UnknownSettingKey` / `mcp.connections`) | §1 row 6, §5.3 |
| **Blocker** | `acceptance-receipts.json` append: `write_artifact` denied by `*evidence-audit/acceptance-receipts.json`; array staged at `docs/intel/_work/evidence-auditor/m018-f064-ac7-acceptance-receipts.md` | **NOT actioned — and deliberately not worked around.** My `write` to that path was refused by the dispatch guard: *"this session was dispatched to produce docs/modules/M-018-mcp-connections-policies/qa/07-qa-report-w2.md. Those are different directories… Write the artifact you were dispatched for… only [the dispatcher] can re-declare the output."* Writing it anyway would settle my own contract as failed (declared output missing) and certify nothing. **Routed to the dispatcher:** re-dispatch with `evidence-audit/acceptance-receipts.json` in the write surface, or grant the audit seat that path. The array itself is verified and staged; its content is not in dispute | quoted refusal, §8.1 |

---

## 1. Battery — every command, its cwd, its exit code and its result (executed in this dispatch, on `f465a823a` unless marked)

| # | Command (cwd) | Exit | Result | Receipt |
|---|---|---|---|---|
| 1 | `python -m pytest tests/test/test_mcp_connections.py tests/test/test_mcp_policy.py tests/test/test_mcp_lifecycle.py -q` (`services/agent-orchestrator`) | **0** | **59 passed / 59** in 101.08s after the new oracle (the same command was **58 passed / 58** in 101.06s on the same revision before it) | bash output quoted; 59 dots, `100%` |
| 2 | `node --test ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | **0** | **4 passed / 4** (`tests 4, pass 4, fail 0, skipped 0, todo 0`) | `run_call_01_IjRpyakHLcSfLQ1K0seG4613` |
| 3 | `node --test ./tests/app_shell.test.ts ./tests/providers.test.ts ./tests/mcp_connections.test.ts` (`apps/desktop-ui`) | **0** | **18 passed / 18** (`tests 18, pass 18, fail 0, cancelled 0, skipped 0, todo 0`) | `run_call_02_pOafaqdiMn1fpx7UG3WI6575` |
| 4 | `npm run typecheck --prefix apps/desktop-ui` → `tsc --noEmit` | **0** | No diagnostics (empty output after the npm banner) | bash output quoted |
| 5 | `python -m ruff check app tests` (`services/agent-orchestrator`) | **0** | `All checks passed!` | bash output quoted |
| 6 | `python scripts/check_layers.py` (workspace root) | **0** | `check_layers: OK — 121 file(s) scanned, imports clean` | bash output quoted |
| 7 | `python -m pytest "tests/test/test_mcp_lifecycle.py::test_boot_is_inert_without_the_mcp_settings_keys" -q` (`services/agent-orchestrator`) | **0** | **1 passed in 0.79s** — the new oracle alone | bash output quoted |
| 8 | Named closure nodes (five security oracles + `test_env_literal_zero_leak` + `test_persisted_opt_in_resumes_on_boot`) | **0** | **7 passed in 3.87s** (measured on `437101fdc`; all seven are inside the 59 on `f465a823a`) | bash output quoted |
| 9 | Scratch probe: `python -m pytest test_m018_w2_probe.py -q` | **0** | **3 passed in 0.93s** (2 pre-existing + the new counterfactual) | bash output quoted |
| 10 | Map integrity | **0** | 50 rows; **46/46** Python rows resolve to `def test_<name>` in exactly the named file; 4/4 TS rows resolve; **45** distinct defs now, 44 mapped (the new oracle is unmapped — §8.2) | `grep '^def test_'` × 3, `grep '^test('` × 1, map read |
| — | `write` → `evidence-audit/acceptance-receipts.json` | **refused** | Dispatch guard: outside the declared output (§0 blocker row) | quoted in §0 |

Not dropped: an earlier attempt in this seat ran `python -m ruff check app tests & python scripts/check_layers.py` with cwd `services/agent-orchestrator`, where `check_layers.py` exited **2** (`can't open file …\services\agent-orchestrator\scripts\check_layers.py`) — a cwd error in my invocation; from the workspace root it is green (row 6).

The developer's originally quoted receipts (52/52, 3/3, 17/17) are stale for any revision after the closure nodes landed; this seat's runs are the receipts for `f465a823a`.

---

## 2. Invariants

| Invariant | Measured | Evidence |
|---|---|---|
| `PRAGMA user_version` = 6 | **6** | Probe reads it on the first boot and again after a reboot → 6 both times; committed assert inside row 1 (`services/agent-orchestrator/tests/test/test_mcp_policy.py:107`); static `services/agent-orchestrator/app/storage/migrations.py:36` |
| `WS_EVENT_NAMES` length 8 | **8** | `services/agent-orchestrator/app/api/events.py:31-40` (counted); `test_no_new_event_name` green; read-only corroboration at `services/agent-orchestrator/tests/test/test_settings_api.py:660-661` |
| `DEFAULT_SETTING_KEYS` = `()` | **`()`** | `services/agent-orchestrator/app/settings/registry.py:339-340` |
| No migration file added | **none** | `git log --diff-filter=A -- services/agent-orchestrator/app/storage` → only `b7d38d094` (M-008) and `7f3e79038`; `git show --stat f465a823a` touches no migration; `user_version` still 6 |
| No raw secret in any response / row / audit | **0 findings** | Probe test 1: 10 refused literal writes → 422 each, literal absent from every body; **shipped** `scan_db` (`services/agent-orchestrator/app/security/secrets.py:165`) and `scan_paths` (`:192`) both clean with `scanned > 0`, each proven sensitive first by a positive control |
| **MCP surface inert without its keys** (new, from `f465a823a`) | **holds** | `create_app(settings_keys=())` boots, `/healthz` 200 with `mcp.connections == []`, both `/mcp` routers 503 `not_registered` — `test_boot_is_inert_without_the_mcp_settings_keys` (row 7); counterfactual proves the guard is load-bearing (§5.3) |

---

## 3. Acceptance-map integrity and the five security closure oracles

**Map:** `docs/modules/M-018-mcp-connections-policies/qa/acceptance-map.json` — **50 rows** (52 lines). **46 Python rows** all resolve to a `def test_<name>` in exactly the file they name (`services/agent-orchestrator/tests/test/test_mcp_connections.py` 14, `…/test_mcp_lifecycle.py` **15** after my addition, `…/test_mcp_policy.py` 16 = **45** distinct definitions). **44 of the 45 are mapped**; the new guard oracle is not yet in the map — the map is outside this seat's write grant (§8.2). **4 TS rows** match the 4 `test("…")` names at `apps/desktop-ui/tests/mcp_connections.test.ts:26,32,41,51`, each carrying `due_stage: utility-evidence-auditor`.

**Five security closure oracles — all exist and all pass** (inside the 59, and re-confirmed as named nodes on `437101fdc`): `test_record_rejects_argv_fields` (`services/agent-orchestrator/tests/test/test_mcp_connections.py:291`), `test_changed_manifest_requires_new_opt_in` (`…/test_mcp_lifecycle.py:192`), `test_role_and_run_id_bound_server_side` (`…/test_mcp_policy.py:146`), `test_simulate_dispatch_count_zero` (`…:251`), `test_child_error_text_not_forwarded` (`…:277`).

---

## 4. Coverage over the 21 Must criteria

Legend — **verified**: an executed oracle observes the criterion's own observable on this revision. **partial**: part of the criterion has no oracle at that strength (named). **gap**: no oracle. Basis — **body**: I line-read the body this dispatch/previous dispatch of this seat; **row**: mapped row green, body not line-read.

| AC | Criterion (abridged) | Status | Basis | Evidence |
|---|---|---|---|---|
| F-064-AC-1 | `/settings/schema` lists the MCP keys (`list`/`object`, `secret=false`, 3 scopes); every `/mcp/connections*` route 401 without a token, before any statement | verified | row | `test_schema_lists_mcp_keys`, `test_routes_401_before_any_statement` (`services/agent-orchestrator/tests/test/test_mcp_connections.py:184,196`) |
| F-064-AC-2 | bad manifest ⇒ 422 closed-set `reason_code` + exact `field`, 0 row / 0 audit; boundary values accepted; YAML refused; `PUT` manifest is never a declaration source | verified | body | `…/test_mcp_connections.py:227,238,247,263,272-279,334,291-296`; `…/test_mcp_lifecycle.py:420` |
| F-064-AC-3 | `env` literal ⇒ 422; literal absent from response, **log**, `app_settings`, `app_settings_audit`, `plugin_audit`; after 10 attempts `scan_db`/`scan_paths` → 0 findings | **verified** | body + probe | `…/test_mcp_connections.py:282-288` + probe test 1 (shipped scanners, with controls). *Note:* the **log** channel has no `caplog` assertion — sub-clause, not the criterion |
| F-064-AC-4 | repo enable-file ⇒ 0 spawn + `opt_in_required`; only after `PUT` **and restart**; changed manifest needs new opt-in | verified | body | `…/test_mcp_connections.py:305-316`; `…/test_mcp_lifecycle.py:178,192,454,496-521`. *S4 nit:* `test_opt_in_then_restart_spawns` never restarts — the boot oracle carries that half |
| F-064-AC-5 | duplicate id → `duplicate_id`, third id → `over_capacity` (cap 2), no child for either | **partial** | body | `…/test_mcp_connections.py:367-395` (two running, third refused, substring `over_capacity`); `duplicate_id` emitted at `services/agent-orchestrator/app/extensions/mcp/registry.py:163-166` but unasserted |
| F-064-AC-6 | `restarts` equals the `plugin_audit` restart rows; healthy server over 10 probe cycles keeps `restarts=0` with 0 restart rows | **partial** | body | `…/test_mcp_connections.py:341-364` asserts the equality; **no oracle covers the healthy-10-cycles half** |
| F-064-AC-7 | `tools` tab lists the connections with every named field, one start/stop control per row, only existing `src/ui` primitives | **partial** | body | 4/4 green (`apps/desktop-ui/tests/mcp_connections.test.ts`) as a **source-contract** oracle; rendered rung deferred (`due_stage: utility-evidence-auditor`); receipts verified but staged (§0 blocker) |
| F-065-AC-1 | policy round-trips across restart, `user_version` 6, `migrations.py` unchanged, `settings.changed` after commit + 1 audit row; 422 `unknown_field`/`invalid_rule` | **verified** | body + probe | `…/test_mcp_policy.py:105-107,110-133,135`; probe test 2 (restart round-trip, 1 audit row, `user_version` 6 twice). Publish-after-commit read-only from `…/test_settings_api.py:650-679` |
| F-065-AC-2 | deny beats allow, `rule_id` named, no call reaches the server | verified | row | `…/test_mcp_policy.py:169` |
| F-065-AC-3 | `when` unmet ⇒ tool absent from runtime list and `simulate`; present when met | verified | row | `…:179` |
| F-065-AC-4 | `simulate` == runtime gate on `decision`/`reason`/`rule_id`; simulate dispatches nothing | verified | row | `…:209,251` |
| F-065-AC-5 | `max_calls: 3` — 1/2/3 allowed, 4th denied `reason="max_calls"` + `rule_id`, tool listed; new `run_id` restores | verified | body | `…:231-245,314-323` |
| F-065-AC-6 | no policy ⇒ empty list + `no_policy`; only explicit `"*"` allow opens everything | verified | row | `…:195,326` |
| F-065-AC-7 | secret-like payload masked before the LLM; originals absent from request/log/evidence on `simulate` and the real path | verified | row | `…:146,264,277,292` |
| F-066-AC-1 | `enabled=false` or `when` unmet ⇒ 0 children + `/healthz` `declared`/reason; both met ⇒ exactly 1 | verified | body | `…/test_mcp_lifecycle.py:157,178,496-521`; boot edge now guarded — §6a |
| F-066-AC-2 | crash loop at the cap ⇒ `failed`, durable `enabled=false`, 1 audit row, no tools, next boot 0 spawn; at cap-1 still running | verified | row | `…:260` |
| F-066-AC-3 | stop kills parent **and** grandchild within 3.0s, no orphans, restart succeeds | verified | row | `…:227` |
| F-066-AC-4 | `/healthz` 200; `mcp` block per custom connection; `degraded` only when an enabled connection failed | verified | row | `…:315-327,330` |
| F-066-AC-5 | `max_restarts=9` → 3; ordinals increase; backoff 500–30000 non-decreasing | verified | body | `…:287-308` |
| F-066-AC-6 | `WS_EVENT_NAMES` stays 8; operator changes publish only `settings.changed`; health transitions publish nothing | verified | body | `…:372,379-395`; invariant §2 |
| F-066-AC-7 | both bundled + 2 custom run; bundled need no opt-in and are not counted; each spawns once | verified | row | `…:397` |

**Tally: 18 verified · 3 partial · 0 gap** — unchanged from the `437101fdc` pass, because the `f465a823a` fix adds a regression guard rather than acceptance behaviour; it moved from "guarded by other modules' suites" to "owned by an M-018 oracle".

---

## 5. Probe (uncommitted, session scratch) — 3 passed

Path: `…\Temp\ai-studio\sessions\d8262d4e…\test_m018_w2_probe.py`.

1. `test_ten_refusals_leave_zero_findings_with_shipped_scanners` — positive controls first, then 10 × `PUT /mcp/connections/MCP-X` with a literal in `env` → 422 each, no echo, `scan_db`/`scan_paths` clean with `scanned > 0`.
2. `test_policy_survives_restart_byte_identical` — PUT `/mcp/policy`, teardown, `hooks.deactivate()`, `create_app` on the same DB → same rule set, row and revision byte-identical, 1 audit row, `user_version` 6 twice.
3. **`test_guard_is_load_bearing`** (new) — monkeypatches `app.api.server.keys_registered` to `lambda _app: True` in-process and asserts the otherwise-identical unregistered app **fails at boot** (`UnknownSettingKey` / `mcp.connections`). No product file is edited. This is what makes the new oracle two-sided rather than a green that would pass with the guard deleted.

Probe iterations, reported for honesty: run 1 → `1 failed / 1 passed` (my probe's `when.role` shape); run 2 → raw-dict equality vs the route's canonical `max_calls: null`; run 3 → 2 passed; run 4 → **3 passed**. The failures were oracle errors, not product findings.

---

## 6. Adjudication of the two declared risks

**(a) F-066-AC-1 — met at boot, or only at apply? → MET AT BOOT, and only when the MCP keys are registered (which is the M-018 deployment).**
`services/agent-orchestrator/app/api/server.py:260-261` calls `mcp_connections.start()` inside the lifespan before `yield`, now inside `if keys_registered(_app):` — the same probe the `/healthz` block and both `_settings()` doors use — with `stop()` still unconditional at `:265`. The boot oracle (`…/test_mcp_lifecycle.py:496-521`) passes `settings_keys=MCP_SETTING_KEYS`, so it exercises exactly the guarded branch: opt-in written against app #1, teardown, `hooks.deactivate()`, app #2 on the same connection with **no PUT**, ledger `before → before+1` and stable after `sleep(0.6)` (real spawned processes, not logs), `/healthz` `state="running"`. The unregistered branch is the new oracle (row 7) and its counterfactual (§5.3). **So: apply-time and boot-time both hold; the guard narrows "boot" to "boot with the M-018 catalog installed", which is the only configuration in which a persisted opt-in can exist.**

**(b) F-064-AC-5 — `reason="not_started"` with `over_capacity` only in `rejected`: satisfied? → YES as written.**
The criterion requires the third id to be *refused* `over_capacity` with no child. Observed: two custom children running (cap 2), third refused, `over_capacity` present in the `GET /mcp/connections` body (`services/agent-orchestrator/app/extensions/mcp/registry.py:176`), `reason` projected to `not_started` (`services/agent-orchestrator/app/mcp/runtime.py:22-32`) so it stays the closed five-value set. Residual debt: the oracle uses a whole-body substring, and `duplicate_id` is unasserted (§8.3).

---

## 7. Defects

**None attributable to M-018.** No red gate among the checks this stage owns. The two remaining reds the audit names (`test_f035_ac4_ladder_*` and its `tests/explorer/` twin, `no such table: main.projects` at `migrations.py:366`) are **cross-module and predate M-018**; they are the reason M-018's white-box half stays `false` and are routed to their owners (M-015 / explorer), not to this seat.

---

## 8. Debt and carried items (recorded, not blocking)

1. **Receipts not applied (dispatcher action).** The four F-064-AC-7 receipts are verified and staged at `docs/intel/_work/evidence-auditor/m018-f064-ac7-acceptance-receipts.md`; my write to `docs/modules/M-018-mcp-connections-policies/evidence-audit/acceptance-receipts.json` was refused by the dispatch guard (declared output is the QA report). **Route to dispatcher:** widen this stage's write surface to that path, or hand it to the audit seat. Owner: orchestrator.
2. **Acceptance map missing the new oracle.** `test_boot_is_inert_without_the_mcp_settings_keys` has no row (map still 50 rows / 44 of 45 defs mapped). The map is outside this seat's write grant. Suggested row: `F-066-AC-1` → `services/agent-orchestrator/tests/test/test_mcp_lifecycle.py` → that name. Owner: map owner (qa-engineer with the map write grant).
3. **F-064-AC-5 oracle strength** — pin `rejected[*].decision == "over_capacity"` per id; add a `duplicate_id` assertion. Owner: qa-engineer.
4. **F-064-AC-6 missing sub-clause** — no oracle drives 10 healthy probe cycles (`restarts=0`, 0 restart rows); the row lives in `test_mcp_connections.py`, outside this seat's scope. Owner: qa-engineer.
5. **F-064-AC-7 rendered rung** — needs a serve/build target M-007 keeps out of scope. Owner: utility-evidence-auditor.
6. **F-064-AC-3 committed oracle** — fold the 10-attempt scanner clause into `test_env_literal_zero_leak`; drop the stale docstring at `services/agent-orchestrator/tests/test/test_mcp_connections.py:12` (`scan_db` *is* shipped, at `services/agent-orchestrator/app/security/secrets.py:165`). Owner: qa-engineer.
7. **S4 nit** — `test_opt_in_then_restart_spawns` never restarts. Owner: qa-engineer.
8. **Journal (outside this seat's write grant)** — `docs/JOURNAL.md` entry:
   `2026-12-10 — M-018 wave 2 re-attested on f465a823a: boot guard keys_registered() keeps the MCP surface inert without its settings keys; added the M-018-owned guard oracle (battery 59) plus a counterfactual; 18/21 verified, 3 oracle-strength partials, 0 product defects; F-064-AC-7 receipts staged, blocked on the dispatch write surface.`
