# M-020 Workbench UX — black-box UAT campaign (assessment snapshot + report)

Campaign key: `m020-blackbox` (scope name; the brief carries no `campaign_key:` line).
Written at intake of the black-box UAT campaign the M-020 release gate is missing.
Sources of truth: suite `docs/intel/_tests/suite.json`, stamped latest results
`docs/intel/_tests/_results/suite.json`, run history `docs/intel/_tests/_results/suite/`,
leases `docs/intel/_tests/_claims/suite.json`.

## 1. Intake state

| Fact | Value |
|---|---|
| Suite revision | 7, `ready: true` |
| Cases | 20 — 12 M-020 (AC-17 / AC-20 / AC-23 × 390/1440 × Sáng/Tối) + 8 M-002; all `origin: agent` |
| UAT set (existing) | the 12 M-020 cases are `test_type: uat` |
| Coverage items | 3 — `F-072.journey.1`, `F-073.state.1`, `F-073.gui.1` (all claimed) |
| Latest stamped run | `blocked-classification-ac20-390d` — 12 recorded, 4 pass / 7 fail / 1 skip, agent `test-manager`, session `ses_a7b1273…5c3e`, `base_url` redacted |
| Live claims | none (`{"claims": {}}`) |
| Target | UI `http://localhost:1420` (Vite, this checkout); API `http://127.0.0.1:8791`, bearer `dev-local-token` (`.env.local`) |
| Managed environment | none declared (`docs/intel/_tests/environments.json` absent) — explicit HTTP link stays the target, no lease |
| Release gate | M-020 `release-gates` carries `white_box {ran: true, pass: true}` and no `black_box` entry — the gap this campaign fills |

The previous campaign measured AC-17 / AC-20 / AC-23 only. It is not this campaign's scope and its
stamped rows stay untouched; this campaign adds M-020's own end-to-end surface (F-071 / F-072 / F-057
through the UI) as five user journeys fixed by the dispatch brief.

## 2. Risk-based strategy for the five journeys

Impact = money, data, security/legal duty or core flow if it fails. Likelihood = changed, complex,
failed before.

| Journey | Feature | Impact | Likelihood | Tier | Priority | Reason |
|---|---|---|---|---|---|---|
| J1 Configuration Center opens, seven sections, Esc closes + focus returns | F-072 | high (only entry to all configuration; a broken close traps the user in a modal) | high (focus trap and seven-section rail rewritten this wave; Esc/focus failed before) | High | Critical | core flow + changed + failed before |
| J2 Theme round-trip through the store (`ui.theme`) | F-072 | medium (no data or money; a wrong theme hides contrast defects) | medium (store seam replaced the `localStorage` fallback this wave) | Medium | Major | changed seam, cosmetic blast radius |
| J3 Provider save / list / reload / remove with a credential **reference** | F-057 | high (credential handling + persisted records; a literal-key path would be a leak) | high (M-016 write path behind a new F-072 form, CAS revision + reload persistence) | High | Critical | secret handling + persisted data + complex |
| J4 MCP tab lists the built-in servers with their opt-in state | F-072 | medium (read-only listing; the enable write path is F-064 white-box, not exercised here) | medium (new opt-in table over `GET /mcp/connections`) | Medium | Major | permission *display* only; no state change in scope |
| J5 Narrow 390×760: horizontal rail, no horizontal overflow, dialog open/close | F-071 | medium (layout only) | high (breakpoint rewritten this wave; 390×760 failed before) | Medium | Major | changed + failed before on this width |

Case depth follows the tier: J1 and J3 are Critical with every observable fact asserted (each status,
each store value, focus after Esc, reload persistence); J2, J4, J5 are Major, happy path plus the one
state each journey names. No negative case is authored here: the dispatch fixes five journeys and the
invalid classes of these features are already held by the white-box half (`ui.theme` enum 422,
provider draft validation, MCP opt-in gate tests) — recorded as residual risk in §5.

## 3. Coverage axes for this campaign

- **Item coverage** — each journey gets one `ci:` case: `F-072.journey.2` (J1), `F-072.rule.1` (J2),
  `F-057.journey.1` (J3), `F-072.permission.1` (J4), `F-071.gui.1` (J5). No item is left open.
- **Feature coverage** — F-072 (J1, J2, J4), F-057 (J3), F-071 (J5): all three in-scope features get
  stamped cases in this campaign.
- **Risk coverage** — both High-tier journeys (J1, J3) run first (Critical priority). Their negative
  and boundary classes are **not** in this campaign (see §2, §5).
- **Change coverage** — not a regression objective: the brief names five journeys, not a diff.

## 4. Progress

- [x] intake: suite / results / claims / target read once
- [ ] authoring: 5 cases + 5 coverage items from the five journeys
- [ ] execution: governed campaign on `http://localhost:1420`
- [ ] verdict: per-journey PASS / FAIL / BLOCKED with measured facts

## 5. Execution ledger

Target `http://localhost:1420` (Vite dev of this checkout), host browser Chromium, API `http://127.0.0.1:8791` bearer
`dev-local-token`. Campaign build fingerprint on every stamped row: `external-a920ec4b12be`
(`build_content_sha256` a920ec4b…6036). Suite revision at run time: 12–14. Five UAT cases, one session each.

| # | Run id | Case | Stamped | Measured facts |
|---|---|---|---|---|
| 1 | `agent-105d4b73-0135-41a3-a6de-7dae61b135c9` | J1–J5 in one session | J1 error, J2–J5 skip | J1 stopped on a step-gate refusal (a criterion stated four facts, its check could settle one); the session's time allowance was then exhausted, so J2–J5 were never evaluated. Pre-observations: 5 builtin MCP rows, all off |
| 2 | `agent-e32e92b0-a3eb-4675-a8ed-a2185edf3b71` | M020-BB-J1 | **pass** | Real rail click opened modal titled `Cấu hình`; 7 nav labels present; each of 7 sections rendered its text; after Escape the dialog node and its heading were gone, the rail `Cấu hình` button carried the a11y active state, screenshot recorded (observation, not machine check) |
| 3 | `agent-27a8aae3-1976-41d6-bd2f-46ef13a71726` | M020-BB-J2 | error | `request`-kind checks are not stampable and a direct `127.0.0.1:8791` call is outside the case URL. Still measured: PUT /settings/ui.theme 200 ×3, GET /settings 200 ×19, select `light` then `dark`, reopen read the stored value each time, final `ui.theme="dark"` rev 42 = baseline |
| 4 | `agent-28c3d5f1-a6ec-4bb8-a58e-765555f98a74` | M020-BB-J2 (rerun 3) | error | Same measurements repeated and correct (PUT 200 ×3, GET 200 ×19, rev 42); the `value` checks carried no selector, so the checkpoint did not bind after the dialog re-rendered |
| 5 | `agent-e3cf2520-2162-4b50-84fa-a4f73e175723` | M020-BB-J3 | **pass** | Provider form saved with reference `env://QA_UAT_KEY` (no literal key), status note `Đã lưu "UAT Reference" vào cấu hình.`, row in list `Đã thêm`; after page reload + reopen the row was still listed (store persistence); remove produced `Đã gỡ "UAT Reference" khỏi cấu hình.`; final GET /models/providers 200 |
| 6 | `agent-f35f521c-0bfb-4368-b9a2-fc28aeb763c0` | M020-BB-J4 | **fail** (`needs_confirmation`) | 5 builtin rows rendered; all 5 switches visible and enabled (10/10 direct checks passed). Badge text `Chưa chấp thuận` was on screen but inside the gate block beside MCP-CONTEXT7, not inside the storage region the check named. Baseline drifted from the analyst's read: 2 rows show `Lỗi`, 4/5 switches are ON, the store holds 5 records (analyst measured all off / `mcp.connections=[]`) |
| 7 | `agent-07abe9e4-d942-495f-8413-9e0f5f5dc7d3` | M020-BB-J5 | error | All expectations observed true at 390×760: rail bar x 0, y 48, 390×44; five 40×40 buttons in one row (Dự án / Lượt chạy / Hiện vật / Tiện ích / Cấu hình, right edge 311 < 390); no horizontal scroll; `Cấu hình` enabled and a real click opened the dialog (`navigation "Mục cấu hình"` carries `Giao diện`); Escape closed it and the rail button was active. The state checks named no element, so the verdict could not bind |

Evidence images: `docs/intel/_tests/_evidence/_frames/79c5e766…e94.jpg` (J4), `…/0ec24512…515.jpg` (J5),
`…/3ef24d0d…d40.jpg` (J2). Diagnosis: `docs/intel/_work/test-failure-analyst/m020-blackbox.md`.

## 6. Verdict per journey

1. **Configuration Center opens and navigates — PASS (stamped).** Modal, seven sections, Esc close and focus
   return observed; the last two are observation-only because the campaign channel cannot assert absence or focus
   (no check kind; a `hidden` check on a removed node is a definitive FAIL).
2. **Theme round-trip through the store — NOT STAMPED (error; all four criteria observed true).** `ui.theme` was
   written (PUT 200 ×3), read back (GET 200 ×19), `light` then `dark`, and the reopened dialog read the stored
   value each time, ending on `ui.theme="dark"` rev 42. The stamp is blocked by case/check formulation, not the app.
3. **Provider save / list / reload / remove — PASS (stamped).** Reference-only credential, save note, list row,
   reload persistence, remove note, final 200.
4. **MCP tab lists built-in servers — FAIL, needs confirmation (stamped).** The listing and toggles are right; the
   stored expectation ("badge inside region MCP") is mis-scoped, and the live store no longer matches the
   precondition (4/5 switches ON, 2 `Lỗi` rows, 5 records).
5. **Narrow 390×760 — NOT STAMPED (error; every expectation observed true).** Horizontal icon rail under the
   topbar, no horizontal overflow, dialog open/close and keyboard close all observed; blocked by check-target
   naming.

Stamped tally for the five cases: **2 pass, 1 fail, 2 error, 0 skip**. Coverage: 5/5 coverage items claimed
(`F-072.journey.2`, `F-072.rule.1`, `F-057.journey.1`, `F-072.permission.1`, `F-071.gui.1`), suite reports
`coverage: 8/8 items have a case (open: 0)`.

## 8. Convergence update (supersedes §5–§7 wherever they say J2/J5 are unstamped)

Two further one-session runs closed the two error rows after the checks were given their targets
(`value` on `select#settings-theme`, `state` on each named rail element):

| Run | Case | Stamped | Evidence |
|---|---|---|---|
| `agent-7c7de824-2bdf-471e-8e45-80f18a48bf27` | M020-BB-J2 | **pass** | `select#settings-theme` = `light` after Sáng, still `light` after close/reopen, = `dark` after Tối, still `dark` after close/reopen (baseline). Store round-trip proven through the reopened dialog; PUT/GET statuses remain network-log observations |
| `agent-1c97b52e-cd53-4336-b01a-8541568b6243` | M020-BB-J5 | **pass** | `nav[aria-label='Điều hướng chính']` visible at 390×760, all five rail buttons visible (Dự án / Lượt chạy / Hiện vật / Tiện ích / Cấu hình), `Cấu hình` enabled, real click opened the dialog with `Giao diện` in `navigation "Mục cấu hình"`; Escape close observed (screenshot) |

**Final stamped tally for the five journeys: 4 pass (J1, J2, J3, J5), 1 fail (J4, needs_confirmation),
0 error, 0 skip.** Build fingerprint `external-a920ec4b12be` on every row. Suite revision 15, 25 cases,
8/8 coverage items claimed.

M020-BB-J4 stays a stamped **FAIL** on the current instance: the listing and its ten per-switch
visible/enabled checks pass, but the stored expectation (all switches off, `opt_in_required` badge inside the
storage region) does not match the live state — 2 rows `Lỗi`, 4/5 switches ON, 5 stored records — and the
badge renders in the gate block beside MCP-CONTEXT7. That is a `needs_confirmation` departure for the person
and an owner action (reset `mcp.connections` to `[]`, freeze the tree, re-run J4 alone), not a product-defect
finding: the state was changed outside this campaign while two commits touched the same surface.


## 7. What this campaign does not cover

- **J4 carries a stamped FAIL, not a product verdict** (needs_confirmation): the live MCP state no longer matches
  the stored baseline, so "the MCP tab lists the built-ins with opt-in off" is unconfirmed on this instance until
  the store is reset and J4 reruns. J2 and J5 now carry stamped passes (see §8).
- **The MCP opt-in write path is not exercised** — no toggle was flipped, so "enabling a server starts it and is
  audited" rests on the white-box half, not this campaign.
- **No invalid-class or boundary case** for providers (`env://` vs literal key, 422s) or for `ui.theme` (enum 422);
  the brief fixed five happy-path journeys and the white-box suites hold those classes.
- **Browser (Vite) surface only**: the packaged Tauri shell, native shortcuts and desktop window chrome are not
  covered, so "black-box for the shipped desktop app" needs one more target.
- **`data-theme` bridging is an observation, not a criterion.** `apps/desktop-ui/src/shell/theme.ts` sets the
  attribute from the browser's local preference; whether `ui.theme` should drive it is an owner/design question
  (open item `ORACLE_UI_THEME_BRIDGE`), not something this run settled.
- **Build drift during the campaign.** Commits `a2cc94b38` and `b4110d121` (touching `SettingsDialog.tsx` and
  `McpConnections.tsx`) landed while runs were in flight; every row still stamped the same fingerprint
  `external-a920ec4b12be`, so the stamps do not separate the pre- and post-commit trees, and J4's state drift
  (switches ON, `Lỗi` rows) most likely reflects that concurrent work rather than the release build.
- **J4's precondition (`mcp.connections=[]`, all switches off) is no longer true on the running instance**, so a
  clean J4 verdict needs a reset of the MCP store, then one re-run of J4 alone.
- Two open discrepancies reported by the designer and left to their owners: F-072 AC-12 says five sections while
  the implementation renders seven; the F-072 group description and the four pre-existing AC-17/AC-23 390×760 cases
  still state the rail is hidden at ≤760px, which the current CSS contradicts.

## 9. J4 re-run on the reset baseline — build `4fa3fe1d` (supersedes §7's J4 and build-drift bullets)

**Build label: `4fa3fe1dbea6c482bdc06990134291359b591159`** (HEAD at the reset). Branch moved after that (`ac17368ca` → `3ca59c21f` → `0aaa076bc`); the running API process predates `3ca59c21f` (`GET /mcp/provision` → 404 vs `GET /mcp/connections` → 401) and `apps/desktop-ui/src` is identical across `4fa3fe1d..3ca59c21f`, so the app under test is the `4fa3fe1d` tree. Campaign build identity unchanged: `external-a920ec4b12be`.

**MCP store read-back.** Before: revision 8, five records, four switches ON (`MCP-CONTEXT7` off). Reset via the settings save path (`PUT /settings/mcp.connections`, `if_revision: 8`, `value: []`, scope global) — the `http` tool rejects a bearer PUT carrying body+headers, so the write went through the app's Settings > MCP editor and was read back twice. After: **revision 9, value `[]`**; `GET /mcp/connections` → five built-ins all `enabled=false`. Re-read immediately before the final start: still `[]` at revision 9.

**Case repair (suite rev 15 → 16 → 17).** Rev 16 pinned the five `visible`/`enabled` checks to `button.ui-switch[aria-label='Chạy MCP-<id>']` and moved the badge check to `within {role: list}` — the `MCP` region named by the old oracle is the ConfigurationCenter section holding `mcp.connections`/`mcp.policy`; `role=list` is unique app-wide because Agent Stream uses `role=log` (memo: `docs/intel/_work/test-failure-analyst/m020-blackbox-j4-scope.md`). Rev 17 repaired the opening step (viewport only, no device emulation) on the engine's own diagnosis of attempt 1 (`_diagnoses/agent-6b51312e-…/M020-BB-J4.json`, branch `test`).

**J4 verdict: pass, twice on the same expectation set.**
- `agent-6b51312e-e695-46ab-845c-955aacfac8b2` — attempt 1 fail (test-defect: the 1440×900 step set device size and viewport measurement together), diagnosed retry pass; screenshot ref `92875ac5-…`, frame `_evidence/_frames/8512a8d3….jpg`.
- `agent-1e8c8527-a857-41d7-ae08-4eaf4ce27982` — deterministic candidate replay of the same `expect_*` set, pass in 11.6 s, evidence_sha256 `376ee3e0…`, `definition_sha256 093a94f2…` (rev-16 assertion set; rev 17 changed only the opening-step wording, not an expected result).

**Residual risk.** The API process is older than `3ca59c21f`, so `app/mcp/provision.py` and the changed builtin manifests have never booted — MCP attach/launch under the newest commits is unverified in black box. A service restart is required before citing this record for the release build; do not read `4fa3fe1d` as the newest tree.

## 10. Newest-tree re-run — blocked on the service restart (2026-12-12)

HEAD at the attempt: `c8e400bc9d0e4fbe0c4944220ec2b5895f1fd47d` (`docs(m020): land the black-box UAT record in the release report`). The service on `127.0.0.1:8791` is still the process started at 11:02 (`python -m app.api.server`, PID 6740 under `cmd 13508` under `AI Studio.exe --engine-service`) and answers `GET /mcp/provision` with **404 `{"detail":"Not Found"}`** — the newest code is not live. The stop was refused by the runtime process gate ("would end or signal a process this session did not start"), so the restart is the person's one step.

Positive control that the new tree works: the same entry point started from this checkout on scratch port 8792 (default `%USERPROFILE%\.ai-qa-studio\studio.db`, no `QA_DB_PATH`) returned `healthz` 200 and `GET /mcp/provision` **200 `{"job":null,"steps":[],"state":"idle"}`**; the process was stopped again and 8792 has no listener. HEAD `SCHEMA_VERSION = 6` equals the live `schema_version: 6`, so no migration is pending.

Baseline unchanged: `mcp.connections` `[]` at revision 9, scope global, scope_id `""`; `/mcp/connections` revision 9, five builtins all `enabled=false` (`MCP-BROWSER-USE` failed/`spawn_failed`, `MCP-CONTEXT7` failed/`restart_cap` ×2, the other three declared/`opt_in_required`). **No J4 run was started on the newest tree** — no stamp exists for `c8e400bc9`, and none is claimed here.

Recovery (one step, then the re-run): `taskkill /PID 6740 /F` and `taskkill /PID 13508 /F`, then from `services\agent-orchestrator` — `set "QA_ORCH_TOKEN=dev-local-token" & set "QA_ORCH_PORT=8791" & set "QA_ORCH_ORIGINS=http://localhost:1420" & python -m app.api.server` (leave `QA_DB_PATH` unset; quote each `set`, an unquoted `set X=v &&` keeps a trailing space in the token). Confirm `/mcp/provision` is 200, then start J4 alone with `tc_ids: ["M020-BB-J4"]`.

## 11. Newest-tree re-run — done on `c8e400bc9` (supersedes §10)

The person stopped PID 6740; the desktop app's engine-service then spawned a fresh orchestrator from this checkout (PID 34848, started 15:33 +0700). Identity proven rather than assumed: cwd = this worktree's `services\agent-orchestrator`, env `QA_ORCH_PORT=8791`, `QA_ORCH_ORIGINS=http://localhost:1420`, `QA_DB_PATH` unset, `%USERPROFILE%\.ai-qa-test-studio\studio.db` open, bearer `dev-local-token` enforced (401 without / with a wrong token), `access-control-allow-origin: http://localhost:1420`.

**Build label: `c8e400bc9d0e4fbe0c4944220ec2b5895f1fd47d`.** Newest code is live: `GET /mcp/provision` → **200 `{"job":null,"steps":[],"state":"idle"}`** (was 404 on the old process), and the `manifest_sha256` of all five MCP built-ins equals the sha256 of `app/extensions/builtin/mcp/*.json` at HEAD (`browser-use c6d5cacd…`, `context7 729280ae…`, `local-fixture 3f6d0bb1…`, `markitdown 4aeb3b66…`, `playwright b147a340…`) — the `@bin/uv/uvx.exe` / `@bin/node/node.exe` manifests are the ones being served. `SCHEMA_VERSION 6` == live `schema_version 6`.

**Store read-back:** `mcp.connections` `[]` at **revision 9**, scope global, scope_id `''` — already empty, no PUT needed, read back before the run; `/mcp/connections` revision 9, capacity 2, five builtins all `enabled=false`, `state: declared`, `reason: opt_in_required`, `tools_count 0`, `restarts 0` (the pre-restart `spawn_failed`/`restart_cap` rows are gone with the process).

**J4 verdict on the newest tree: pass.** `agent-30e9a7db-45cb-4494-8879-86e45421f808` — candidate replay, 11.66 s, `evidence_sha256 780d0a87…`, `definition_sha256 093a94f2…` (same assertion set), build identity `external-a920ec4b12be`. Suite revision 18 only refreshed this case's precondition for `c8e400bc9` and the post-restart rows; no expected result changed.

**Defects exposed by the new manifests: none observed, and none is claimable from this run.** J4 lists the built-ins and reads the gate badge; it never enables a server, and `command_missing` is produced only when a connection is started, so the `@bin/` launchers are untested until someone turns a switch on. The observable wire state is five `declared`/`opt_in_required` rows with `tools_count 0` and null `last_error`/`message`.

## 12. Repaired-environment re-run and the builtin launcher probe (2026-12-12, later)

**J4 on the repaired environment: pass.** `agent-545f52d4-0742-4a61-bc06-01950852ef6b`, candidate replay, 11.56 s, `evidence_sha256 3eb82a0a…`, `definition_sha256 093a94f2…`, build identity `external-a920ec4b12be`, on commit **`c8e400bc9d0e4fbe0c4944220ec2b5895f1fd47d`** (`GET /mcp/provision` 200, store `[]` at revision 9 before the run). Stamped into `_results/suite.json`.

**The `@bin/` launchers resolve; the servers still never attach.** Authorized probe (toggles through the real UI switches, one at a time, capacity 2):

| target | enabled | state | reason | last_error | message | tools_count | restarts | revision |
|---|---|---|---|---|---|---|---|---|
| MCP-BROWSER-USE (`@bin/uv/uvx.exe … browser-use --cli-mcp`) | true | `unhealthy` | `null` | `null` | `null` | 0 | 0 | 10 |
| MCP-CONTEXT7 (`@bin/node/node.exe … context7-mcp/dist/index.js`) | true | `unhealthy` | `null` | `null` | `null` | 0 | 0 | 12 |
| MCP-MARKITDOWN (`@bin/uv/uvx.exe … markitdown-mcp`) | true | `starting` ~25 s → `unhealthy` | `null` | `null` | `null` | 0 | 0 | 14 |
| MCP-PLAYWRIGHT (`@bin/node/node.exe … playwright/mcp/cli.js`) | true | `unhealthy` | `null` | `null` | `null` | 0 | 0 | 16 |
| MCP-LOCAL-FIXTURE *(control, no `@bin/`)* | true | `failed` | `spawn_failed` | `UnresolvableSecretRefError` | "không đọc được giá trị tham chiếu khóa của server này — kiểm tra biến môi trường hoặc kho credential" | 0 | 0 | 18 |

Launcher paths exist on disk under `apps/desktop-ui/src-tauri/binaries` (`uv/uvx.exe` 338 736 B, `node/node.exe` 92 279 112 B, `@playwright/mcp/cli.js`, `@upstash/context7-mcp/dist/index.js`); the missing-command gate never fired, so `reason` was never `command_missing` for any of the four. All ten toggle `PUT /mcp/connections/{id}` returned 200.

**Finding (product, not a case repair):** the four packaged built-ins spawn but never answer the `initialize` handshake, landing in `unhealthy` with `reason`/`last_error`/`message` all `null` and `tools_count 0` — they are unusable, and the API gives no diagnostic that separates "binary missing" from "spawned but mute". The control row proves the diagnostic channel works for `spawn_failed`, so the nulls on the four `@bin/` servers are a real observability gap on top of the attach failure. Severity high (MCP attach is the module's purpose); no `tc_id` failed — this comes from the wire probe, not from J4.

**Store left clean:** the toggles persist records, so `mcp.connections` was restored to `[]` (revision 19 → **20**) and all five rows re-read `enabled:false` / `declared` / `opt_in_required`, which keeps J4's baseline valid for the next run.
