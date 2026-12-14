---
feature-id: M-020-workbench-ux (F-070, F-071, F-072, F-073)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-14
revision-audited: d21ecafd39673114a1423e759d6cd843c088ae6c (HEAD; `apps/**` clean — the tree is dirty only in docs: `docs/intel/_meta.json`, `_state.md`, four `_evidence.json` files this gate run rewrote, and the two archived deliverables this dispatch re-emits)
---

**Re-audited at the current tree.** The 2026-12-12 pair in `.archive/2026-12-14T01-01-10Z/evidence-audit/` audited `8466d553` and asserted `apps/desktop-ui` clean; that is stale. At `d21ecafd`, `git diff --stat 8466d553..HEAD -- apps/desktop-ui` = **13 files, 772 insertions(+), 7 deletions(-)** (SettingsDialog.tsx, McpConnections.tsx, new SkillsPanel.tsx + catalog.ts, two new node suites, installer/sidecar scripts). No grade below is carried from that memo; every row was decided at `d21ecafd`.

**Sampling rule** — all three declared `white_box_scopes["M-020"]` commands re-run in full (43 tests); each AC's deciding assertion read at HEAD; the five deferred receipts re-judged only against the files their live oracles read, via `git diff b89104e0d..HEAD` on exactly those files.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "token gate passes with zero colour literals and text contrast >= 4.5 in both themes" | `design_tokens_contract.test.ts:48` | AC-1,4,5,24 | spawns `scripts/check-tokens.mjs`, asserts exit 0, `colour literals : 0`, >= 28 ratios each >= 4.5 (read at HEAD) | gate command 2 green | one literal or ratio < 4.5 | reproduced |
| C2 | "theme control lives in Settings and is applied at boot"; shell geometry/breakpoints stay in the token file | `app_shell.test.ts` (9) + `f070_f071_contract.test.ts` (8) | AC-2..12 | 17 source-contract tests: 1440x900 floor, rail 56/topbar 48/3 panes, Ctrl+K, real switcher, trap | 17/17, exit 0 | a seam leaves the file its test pins | reproduced |
| C3 | "secrets are written as `$secret` refs with scheme allow-list and shown masked"; negative: "a stored or typed secret literal never reaches an input or a `$secret` body" | `configuration_center.test.ts:70`; `ac13_secret_negative.test.ts:14` | AC-13 | `$secret` body + keyring/env allow-list + mask; negatives reject a bound literal and raw wrap | green in the 25 battery **and** the ac13 command 1/1 (now declared, M1 of the old memo closed) | a plaintext path or literal leak | reproduced |
| C4 | "a save carries if_revision and surfaces 409 ... 422 per field"; "Save is gated by the dry-run endpoint" | `configuration_center.test.ts:70-99` | AC-14..18 | PUT+`if_revision`, `role=alert` banner, `disabled` on invalid draft, audit row | green in the 25 battery | a save skips CAS or validation | reproduced |
| C5 | "App and SettingsDialog render loading/empty/error through StateView"; AC-21 alert, AC-22 live region | `workbench_states.test.ts:32-89`, `workbench_a11y.test.ts:22` | AC-19,21,22 | StateView call sites, `error: "alert"`, empty polite | green in 25 | hand-written state markup | reproduced |
| C6 | "loading is announced as a polite status with aria-busy and a hidden spinner" | `workbench_states.test.ts:42`, `workbench_a11y.test.ts:22` | AC-20 | role=status, aria-live polite, aria-busy, aria-hidden spinner | source green; rendered read on `b89104e0d`, and McpConnections' loading branch is byte-unchanged at HEAD | any of the five attributes missing | reproduced (source) / corroborated (rendered) |
| C7 | "Esc closes and restores focus through the Dialog primitive; the ring is token-driven in both themes" | `workbench_a11y.test.ts:44-76`, `workbench_states.test.ts:91` | AC-23 | `/Escape/`, `previous?.focus()`, Tab wrap, token outline | source green; live Esc walk on `b89104e0d`; Dialog.tsx, tokens.css, App.tsx diff since = empty | focus lost to body | reproduced (source) / corroborated (live) |
| C8 | "the configuration center stays a modal and its sections are focusable controls"; theme in the store, localStorage gone | `configuration_center.test.ts:101-119` | AC-16,17 | no `localStorage` in theme.ts, `ui.theme` named; section buttons + `aria-current` | source green; live PUT 200/GET light-dark r24/25 and 8/8 Tab | localStorage kept or a fourth column | reproduced (source) / corroborated (live, drift-note) |
| C9 | "the four UX measures hold on the measured scenarios" | `workbench_states.test.ts:102-129` | AC-25 | (a) one action, (b) 0 `empty__/state__` blocks, (c) single track <760, (d) spawns check-tokens (read at :123) | green; (d) is the script, not a constant | any measure regresses | reproduced / corroborated (before column) |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit gate --scope white_box --module M-020` (3 declared commands) | d21ecafd, `apps/` clean | 2026-12-14T01:04:10.650Z | `exit 0 · white_box true · subjects 5 · gateFindings [] · 17/17 · 25/25 · 1/1 · fail 0 · skip 0 · todo 0 (486/572/255 ms)`; `_evidence.json` `ran true, pass true` | no — fresh (`diagnostics.white_box.at` 2026-12-14T01:04:10.650Z) | yes |
| `git diff --stat 8466d553..HEAD -- apps/desktop-ui`; `… efecaf256..HEAD -- apps/desktop-ui`; `… 4fa3fe1d..HEAD -- apps/desktop-ui/src`; `git diff --numstat b89104e0d..HEAD --` the six closure files | d21ecafd | 2026-12-14 (audit session) | `13 files, 772+/7-`; efecaf256 delta = `src-tauri/Cargo.lock 1+/1-`; 4fa3fe1d delta = `McpConnections.tsx 184+`; six closure files = empty | n/a | yes — drift basis for the receipts below |

## Deferred receipts re-judged (all five stay `closed`)

| AC | Closure claim (qa/07-qa-report-release-uat.md) | Oracle level | Drift at d21ecafd | Grade |
|---|---|---|---|---|
| AC-16 | PUT `ui.theme` 200/23 ms, fresh GET `"light"` r24, back `"dark"` r25 (`b89104e0d`) | rendered + source-contract | `themeStore.ts`, `theme.ts`, `ConfigurationCenter.tsx`, `App.tsx` diff since `b89104e0d` empty; AC-16 test green at HEAD | corroborated |
| AC-17 | 8/8 Tab landings inside `[role=dialog]` at 1280x720 and 390x760 | rendered + source-contract | **surface moved**: skills pane now renders `SkillsPanel` (table) not ConfigurationCenter; nav, Dialog trap and Esc handler untouched (SettingsDialog diff = 1 import + 1 line), so containment holds but "8/8" no longer enumerates every focusable | corroborated (drift noted) |
| AC-20 | rendered loading block: role=status, polite, busy, hidden spinner | rendered + source-contract | McpConnections' loading branch byte-unchanged at HEAD (+205/-0 since `b89104e0d`); the second cited rendering ("Đang tải MCP…", ConfigurationCenter) remains mounted at `SettingsDialog.tsx:559`, beside McpConnections at :558 in the same `tab === "tools"` block, so AC-20 rests on two reachable instances and the only drift is render order | corroborated |
| AC-23 | Esc → rail opener focus; ring #7aa2ff/#2563eb, offset 2px | rendered + source-contract | `Dialog.tsx`, `tokens.css`, `App.tsx` diff empty; SettingsDialog's Esc/Tab hunks untouched | corroborated |
| AC-25 | (a) 1 action, (b) 0 screens, (c) 0 scrollbars @390x760, (d) 0 violations | source-contract + rendered | App.tsx diff empty; scanned files still 0 hand-written blocks and the new panels use StateView; `tokens.css` unchanged; 0.2.6 (`efecaf256`) measured 390x844 no horizontal overflow on src byte-identical to HEAD (only Cargo.lock differs); (c) not re-taken at 390x760 | corroborated |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | archived memo: "revision-audited 8466d553, apps/desktop-ui clean" | at d21ecafd desktop-ui moved 13 files / 772+ / 7- | evidence-auditor | closed by this re-emit |
| M2 | archived receipts cite `1591140c4` runs / "byte-identical to HEAD" | false at d21ecafd | evidence-auditor | closed — receipts re-bound to the d21ecafd gate receipt |
| M3 | prior note: AC-20's ConfigurationCenter loading block was reported retired at HEAD | false — `SettingsDialog.tsx:559` still mounts `<ConfigurationCenter section="mcp" />` inside `tab === "tools"` after `<McpConnections />` at :558; `ConfigurationCenter.tsx:174-175` plus `sections.ts:46-48` resolve its title to "Đang tải MCP…", so nothing was retired and only the render order changed | evidence-auditor | closed by this correction; no change is owed to qa-engineer |
| M4 | `tests/mcp_provision.test.ts`, `tests/skills_panel.test.ts` are new | neither is in any `white_box` scope — unrecorded evidence for the F-048/F-069 work | qa-engineer (M-018/M-019 lane) | declare both in `docs/intel/_gates.json` or route to their owner |
| M5 | section-8 campaign build `4fa3fe1d` is treated as the five ACs' closure | §8 is the J1-J5 journey record; the AC closures rest on §1-§3 live reads + §9. Since `4fa3fe1d`, src moved only by the +184-line provisioning block, so the journey oracles still bind — but J4's `{role: list}` scope would gain a second list once `/mcp/provision` returns steps | qa-engineer | re-scope J4's list assertion before the next campaign run |

**Verdict: Pass** — 43/43 declared M-020 tests green at d21ecafd with a fresh (not reused) receipt, white_box true; C1-C9 reproduced or corroborated; all five deferrals re-checked against their evidence and stay `closed`, with AC-17/AC-20 carrying a named drift. M3/M4/M5 are outside this seat's write surface and do not block M-020.
