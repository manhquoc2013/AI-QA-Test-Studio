---
feature-id: M-020-workbench-ux (F-070, F-071, F-072, F-073)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-12T06:29:00Z
revision-audited: 8466d55328bca03fdddf5fe310f097534c529d4c — `git diff --quiet HEAD -- apps/desktop-ui` exit 0; the uncommitted changes are docs only.
---
**Sampling rule** — every AC's deciding oracle is the two declared `white_box_scopes["M-020"]` commands, re-run in full; the live half of AC-16/17/20/23/25 is corroborated from the QA seat's receipts after I re-checked their revision identity; AC-13's supplementary negative comes from its QA run because no gate entry declares it.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "token gate passes with zero colour literals and text contrast >= 4.5 in both themes" | `design_tokens_contract.test.ts:48` | AC-1, AC-4, AC-5, AC-24 | spawns `scripts/check-tokens.mjs`; asserts exit 0, `colour literals : 0`, >= 28 printed ratios each >= 4.5 | gate exit + parsed stdout | one literal, one ratio < 4.5 | reproduced |
| C2 | "theme control lives in Settings and is applied at boot"; "shell geometry and responsive breakpoints stay in the token file" | `app_shell.test.ts` (9) + `f070_f071_contract.test.ts` (8) | AC-2..AC-12 | 17 source-contract tests: 1440x900/1100x720 floor, rail 56/topbar 48/3 panes, Ctrl+K palette, real switcher, Dialog trap | 17/17, exit 0 | a seam leaves the file its test pins | reproduced |
| C3 | "AC-13 secrets are written as `$secret` refs with scheme allow-list and shown masked"; negative: "a stored or typed secret literal never reaches an input or a `$secret` body" | `configuration_center.test.ts:70`; `tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` | AC-13 | `$secret` body + allow-list + masked render; negative rejects a literal at the UI and in the body | green in the 25 battery; QA run #5 1/1 (`run_call_00_FUPY0hltVbykjwBrWpsQ8011`) | a plaintext path or a literal leak | reproduced (declared) / corroborated (negative, M1 undeclared) |
| C4 | "AC-14 a save carries if_revision and surfaces 409 ... 422 per field"; "AC-15 Save is gated by the dry-run endpoint" | `configuration_center.test.ts:70-140` | AC-14..AC-18 | PUT+`if_revision`, `role=alert` reload banner, `disabled` on invalid draft, audit `next_before` | green inside the 25-test battery | a save skips CAS or validation | reproduced |
| C5 | "App and SettingsDialog render loading/empty/error through StateView"; AC-21 alert, AC-22 live region | `workbench_states.test.ts:32-89`, `workbench_a11y.test.ts` | AC-19, AC-21, AC-22 | StateView call sites, `error: "alert"`, empty polite live region | green inside 25 | hand-written state markup | reproduced |
| C6 | "loading is announced as a polite status with aria-busy and a hidden spinner" | `workbench_states.test.ts:42` | AC-20 | role=status, aria-live, "polite", aria-busy, aria-hidden spinner | source text + live MutationObserver read (map row 25) | any of the five attributes missing | reproduced (source) / corroborated (rendered) |
| C7 | "Esc closes and restores focus through the Dialog primitive; the ring is token-driven in both themes" | `workbench_a11y.test.ts:44-71`, `workbench_states.test.ts:91` | AC-23 | `/Escape/`, `previouslyFocused|returnFocus|activeElement`, token outline | source text + live Esc walk 8/8 (map row 28) | focus lost to body | reproduced (source) / corroborated (live) |
| C8 | "the configuration center stays a modal and its sections are focusable controls"; "theme preference moves to the settings store and localStorage leaves the theme module" | `configuration_center.test.ts:101-110` | AC-16, AC-17 | no `localStorage` in theme.ts + `ui.theme` named; modal + five focusable sections | source + live PUT 200/GET light-dark rev 24/25 and 8/8 Tab both widths (map rows 21-22); key at `registry.py:377-381` | localStorage retained, key unregistered, or a fourth column | reproduced (source) / corroborated (live) |
| C9 | "the four UX measures hold on the measured scenarios" | `workbench_states.test.ts:102` | AC-25 | (a) one action, (b) zero `empty__/state__` blocks, (c) one column ≤760px, (d) spawns check-tokens exit 0 | green; before column from `c3b46c56e`/`4fba74078` (map row 30) | any measure regresses | reproduced / corroborated (before column) |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-020` | 8466d553 (apps/ clean) | 06:28:46Z | `exit 0 · white_box true · white_box_reused true (memo 1,589,304 ms) · subjects 5 · gateFindings [] · 17/17 + 25/25, fail 0, skip 0` | yes — memo from 06:15:15Z | yes |
| `… --command "node --test …/design_tokens_contract.test.ts …/configuration_center.test.ts …/workbench_states.test.ts …/workbench_a11y.test.ts"` | 8466d553 | 06:28:39Z | `exit_code 0 · pass 25 · fail 0 · skip 0 · todo 0 · duration_ms 382`; tail `✔ AC-25 … (89.4897ms) … ℹ tests 25 … ℹ pass 25` | no — executed | yes |
| `… --command "node --test …/app_shell.test.ts …/f070_f071_contract.test.ts"` | 8466d553 | 06:28:43Z | `exit_code 0 · pass 17 · fail 0 · skip 0 · duration_ms 274`; tail `✔ shell geometry … (0.8487ms) … ℹ tests 17 … ℹ pass 17` | no — executed | yes |
| `git diff --numstat b89104e0d HEAD -- apps/desktop-ui/src`; `git diff --numstat 40514b131 HEAD -- apps/desktop-ui`; `git diff --quiet HEAD -- apps/desktop-ui`; `git grep -n "app-empty" c3b46c56e -- …/App.tsx`; `git grep -n "settings-empty" c3b46c56e -- …/SettingsDialog.tsx`; `git diff --stat c3b46c56e HEAD -- …/check-tokens.mjs` | 8466d553 | 06:24-06:25Z | all diffs empty (CRLF warnings only), exit 0; 4 hits `App.tsx:321-329`; 2 hits `:340`, `:350`; instrument unchanged | n/a | yes — live receipts bind; AC-25 before column |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | map row 18 names `ac13_secret_negative.test.ts` as AC-13's oracle | the file is in no `white_box_scopes` entry; only QA run #5 (1/1) records it, and a filtered gate run for it is refused as undeclared | qa-engineer | add `node --test apps/desktop-ui/tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` to `docs/intel/_gates.json` |
| M2 | the five receipts in `evidence-audit/acceptance-receipts.json` said "deferred … Not met on this checkout" | all five are measured and pass (map rows 21-30) on `b89104e0d`/`40514b131`, whose src is byte-identical to HEAD; the file still carries the old text | evidence-auditor (next dispatch) | rewrite the five entries as `status: closed` + the QA receipt — this dispatch's write surface is the report path only, so the file was not writable here |
| M3 | "capture `net_32bc6a2d`" cited for AC-16 | no `docs/intel/_captures/` entry exists in the tree; the live half rests on the QA receipt alone | qa-engineer | persist the capture under `docs/intel/_captures/` or drop the id from the map note |
| M4 | `_state.md owner-hold-reason` quotes the tsc environment fault and five deferrals | the tsc row is retired (`_gates.json`, 836e4f228) and the deferrals are closed; the text is stale (last-updated 06:24:29Z) | software-project-manager | replace the hold text when advancing to release |

**Resolution (2026-12-12, this session).** M1 closed: `docs/intel/_gates.json:75` declares `node --test …/ac13_secret_negative.test.ts`. M2 closed: the five entries in `acceptance-receipts.json` now read `"status": "closed"` with their QA receipt. M3 closed the way this report allowed: the `net_32bc6a2d` id is dropped from `07-qa-report-release-uat.md`'s AC-16 row, because no artifact for it exists in the tree. **M4 stays open**: `_state.md` `owner-hold-reason` is CLI-owned; `op=field` and `op=owner_hold` both refuse a write from an assistant seat, and the explanation is journalled in `b9a8df681` — an operator must clear it with the ai-kit state tool.

**Residuals (non-blocking, owners named)** — SEC-R1/TM-1 Medium open: generic `PUT /settings/{key}` runs only `validate_value`, so it skips `providers.validate_provider` (backend, M-015/M-016); security/06 declares no executed command (read/grep, medium confidence). QA §4 U-1 (rendered 390x760 scrollbar) and U-3 (AC-11 unknown-key render) remain with qa-engineer + a browser/DOM runner.
**Verdict: Pass** — 25/25 AC pass, map 29 rows / 0 deferred; both declared M-020 batteries executed green on 8466d553 and the five live halves corroborate against byte-identical `src`. M1 is a manifest-completeness recommendation (AC-13 also has the declared `configuration_center` oracle, reproduced), M2 is the one correction this dispatch could not write, M3-M4 are paperwork owned outside this seat.
