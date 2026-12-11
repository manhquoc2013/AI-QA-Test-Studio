---
feature-id: M-020-workbench-ux (F-072, F-073)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-11T13:29:00Z
revision-audited: ea87349156665dcfaeeaab0196fef9b7ed804ecb — `apps/desktop-ui` clean; dirty paths are `docs/intel/*` + `*_evidence.json` only
---

# 09 — Evidence audit (M-020 F-072/F-073)

**Sampling rule.** All nine claims the QA wave-2 `Pass` rests on were graded, including the Must AC on the secret path (AC-13); nothing sampled out.

## Claim trace
| ID | Claim (verbatim) | Source | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts → exit 0, tests 17 / pass 17 / fail 0" | qa/07-qa-report-w2.md §4; declared in `_gates.json` | AC-1..AC-10 | 17 `node:test` cases incl. `settings_popup_and_provider_catalog`, `Dialog primitive owns the focus trap` | shell geometry, palette, theme control, trap literals hold on ea8734915 | any case red, or 0 collected | **reproduced** |
| C2 | "node --test tests/design_tokens_contract… tests/configuration_center… workbench_states… workbench_a11y → exit 0, 25/25"; typecheck and check-tokens "exit 0" | §4–§5; **none** of the three declared | AC-5, AC-11..AC-25 | 25 source-text contracts (`configuration_center.test.ts:7` "`.tsx` cannot be executed here"); `tsc --noEmit`; contrast pairs ≥ 4.88 | each AC's named oracle exists and passes; 14 pairs 4.88–17.63 | command undeclared → gate cannot run or record it | **unsupported** |
| C3 | "AC-2 … **green** (was unexpected-red) — IconButton `SettingsDialog.tsx:195`, Card `AuditLog.tsx:76`" | §2 vs `acceptance-map.json` row AC-2 = `unexpected-red` | AC-2 | `design_tokens_contract` consumer check | `IconButton` imported+used at `SettingsDialog.tsx:21,195`; `Card` at `AuditLog.tsx:2,76` | a primitive with no consumer | **corroborated** (grep, not executed) |
| C4 | "AC-13 secrets are `$secret` refs with scheme allow-list and shown masked" | §3 AC-13 | AC-13 | `configuration_center.test.ts:70-78` asserts only that the `$secret` path exists | `SchemaField.tsx:84-87` builds `{"$secret"}`; no `type="password"` under `settings/**` | a literal reaching body/DOM — **never asserted** | **unsupported** |
| C5 | "AC-25 … P\* — four measures with before+after" | §3; §2 "green (after column), before = U-4" | AC-25 | no artifact carries before values | after: 1 action, 0 hand-written blocks, 0 violations | the AC requires before **and** after per measure | **unsupported** |
| C6 | "AC-16 theme written via settings store — **U**, OD-1, owner M-015" | §3 AC-16 | AC-16 | `f070_f071_contract.test.ts:105-113` pins `readTheme(window.localStorage)` / `writeTheme(window.localStorage, choice)` | theme still localStorage-sourced; store path unexercised | `ui.theme` registered, store path exercised | **unsupported** (disclosed by QA) |
| C7 | "AC-20 / AC-23 … `due_stage: utility-evidence-auditor`" — no receipt from any seat | `acceptance-map.json` rows AC-20, AC-23 | AC-20, AC-23 | AC-20 names a **render** assert; AC-23 names `app_shell.test.ts` **+ a live `focus_walk`** | `StateView.tsx:37-41` carries `role`/`aria-live`/`aria-busy`/hidden spinner; no executed render, no live walk | a criterion deferred here ends with no receipt | **unsupported** → M3 |
| C8 | "Verdict: Pass — every AC … passing on its own observation or explicitly unverifiable with a named owner"; "24 pass (15 P, 9 P\*), 1 unverifiable" | §1, §3 tally | AC-1..AC-25 | the 9 `P*` rows are source-contract only (C2); AC-25 lacks its before column (C5) | 6 ACs rest on an undeclared command; 2 Must ACs undecided | those rows counted as passing | **unsupported** for the tally; its U-1..U-5 disclosure is accurate |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-020` | ea8734915 | 13:27:27.258Z | `"white_box": true`, `exit_code 0`, `pass 17, fail 0, skip 0, duration_ms 343`, `"white_box_reused": true`, memo `490873` | **yes** (reused) | yes, but not an execution |
| `ai-kit-gate --scope white_box --command "node --test apps/desktop-ui/tests/app_shell.test.ts apps/desktop-ui/tests/f070_f071_contract.test.ts"` | ea8734915 | 13:27:33.095Z | **executed**: `exit_code 0`, `ℹ tests 17 / ℹ pass 17 / ℹ fail 0 / ℹ skipped 0 / ℹ duration_ms 225.128`, `"filtered": true`, `"white_box_certified": false` | no | yes |
| `ai-kit-gate --scope white_box --module M-020` (restore the value the filtered run lowered) | ea8734915 | 13:28:31.950Z | `"white_box": true`, `"white_box_reused": true`, memo `555575` | yes | M-020's 5 subjects re-certified |
| `git diff --stat 68d3b252f ea8734915 -- apps/desktop-ui` | — | 13:27Z | empty output | — | confirms the reviewer's byte-equivalence claim |

**Repair outside this module.** The filtered run merges `white_box: null` into **44 subjects**. M-020 is restored above; M-001..M-019 need their own `--scope white_box --module <id>` run — nothing else raises the value.

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | C2 — battery #2, typecheck, check-tokens certify AC-11..AC-25 | unrecorded: `_gates.json` declares only the `app_shell`+`f070_f071` pair for M-020; `acceptance-map.json` still shows wave-1 reds on AC-2, AC-11..AC-19, AC-22, AC-25 | qa-engineer | declare `node --test apps/desktop-ui/tests/design_tokens_contract.test.ts apps/desktop-ui/tests/configuration_center.test.ts apps/desktop-ui/tests/workbench_states.test.ts apps/desktop-ui/tests/workbench_a11y.test.ts`, `npm run typecheck --prefix apps/desktop-ui`, `npm run check:tokens --prefix apps/desktop-ui` in `white_box_scopes["M-020"]`; re-run the module gate; flip the map |
| M2 | C5/C8 — "24 pass", AC-25 P\* | AC-25 (Must) has no before column (U-4/OD-4 → not met); AC-16 (Must) is U pending M-015 | qa-engineer + user; M-015 | produce the before baseline, or record AC-25 open and drop it from the pass tally; carry AC-16 to release |
| M3 | C7 — AC-20/AC-23 deferred to this stage | no receipt possible: AC-20's observation is a render assert, AC-23's is a live `focus_walk`; this lane has no DOM/browser runner (U-2/U-3) and both oracle files are undeclared (M1) | qa-engineer (browser); user/tech-lead for the DOM runner | run `focus_walk` on the packaged webview (390×760 + 1440×900, light+dark) and a render assert for the loading root; file receipts in `reviewer/acceptance-receipts.json` |
| M4 | C4 — AC-13 decided by its oracle | oracle asserts the `$secret` path exists, never that a literal is absent from body/DOM | qa-engineer | add `assert.doesNotMatch` for a plaintext value; the negative is now only a manual sweep (QA R-3) |
| M5 | design plan §Acceptance mapping | AC-13↔AC-14 and AC-21↔AC-22 are swapped versus `ba/00-lean-spec.md` and the oracles (secret=13, 409=14, error=21, empty=22) | solution-designer | correct the table — traceability only, no behaviour change |

**Not closed at this stage.** No `acceptance-receipts.json` entry was written for AC-20/AC-23: their deciding checks could not run here (M3), and a receipt without an executed or directly observed effect would launder unrecorded evidence.
