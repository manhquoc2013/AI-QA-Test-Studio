---
feature-id: M-020-workbench-ux (F-072, F-073)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-11T13:36:00Z
revision-audited: 0db62e3cbdf31b5cd36c71d7f8bb20ebe0e1a699 — `apps/desktop-ui` differs from ea8734915 only by the added `tests/acceptance/workbench-ux/ac13_secret_negative.test.ts` (+45)
---

# 09 — Evidence audit (M-020 F-072/F-073)

**Sampling rule.** All nine claims the QA wave-2 `Pass` rests on were graded, including the Must AC on the secret path (AC-13); nothing sampled out.
**Tally (decision 2026-12-11).** 21 ACs pass · 4 deferred with owner (AC-16, AC-20, AC-23, AC-25) · 0 failed. No receipt was filed under `docs/intel/_captures/` or `reviewer/`: the four are release-time UAT items by decision.

## Claim trace
| ID | Claim (verbatim) | Source | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "(1) node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts → exit 0, tests 17 / pass 17 / fail 0" | qa/07-qa-report-w2.md §4; declared `_gates.json:68` | AC-1..AC-10 | 17 `node:test` cases incl. the focus-trap and settings-popup literals | 17/17, exit 0 on 0db62e3cb (267 ms) | any case red, or 0 collected | **reproduced** (executed 13:35:53Z) |
| C2 | "(2) design_tokens_contract · configuration_center · workbench_states · workbench_a11y → exit 0, 25/25" | §4; declared `_gates.json:69` | AC-11..AC-25 | 25 source-text contracts (`configuration_center.test.ts:7` "`.tsx` cannot be executed here") | 25/25, exit 0 on 0db62e3cb (477 ms) | a case red, or the command undeclared | **reproduced** (executed 13:35:53Z) |
| C3 | "AC-2 … **green** — IconButton `SettingsDialog.tsx:195`, Card `AuditLog.tsx:76`" | §2; `acceptance-map.json:3` | AC-2 | consumer check in `design_tokens_contract` | `IconButton` at `:21,195`; `Card` at `AuditLog.tsx:2,76` | a primitive with no consumer | **corroborated** (my grep) |
| C4 | "AC-13 secrets are `$secret` refs, allow-listed and masked; negative: no literal in input or body" | §8 M4 | AC-13 | `configuration_center.test.ts:70-78` + `ac13_secret_negative.test.ts` | `SchemaField.tsx:84-87`; no `type="password"` under `settings/**` | a literal reaching body/DOM | **corroborated** (source read; the negative file is still undeclared — M3) |

## Deferrals (decision 2026-12-11)
| AC | Item | Owner | due_stage | Reason / named oracle |
|---|---|---|---|---|
| AC-16 | theme preference moves to the settings store | M-015 / backend | release | M-015 does not register `ui.theme`. Shipped seam: `themeStore.persistThemeChoice` PUTs `ui.theme` with `if_revision` and resolves `"local"` while the key is absent, so the store path activates with no source edit. **Never a pass.** |
| AC-20 | loading is a polite status with `aria-busy` and a hidden spinner | qa-engineer | release | needs a rendered-DOM assert no seat in this lane can run; oracle `apps/desktop-ui/tests/workbench_states.test.ts`. `StateView.tsx:37-41` carries the attributes (source read only). |
| AC-23 | Esc closes and restores focus; ring token-driven in both themes | qa-engineer | release | needs a live `focus_walk` (390×760 + 1440×900, light and dark) on the packaged webview; oracle `apps/desktop-ui/tests/workbench_a11y.test.ts`. |
| AC-25 | the four UX measures hold | qa-engineer + person | release | the pre-P6 "before" baseline is absent from this checkout; only the after column exists (OD-4). **Never a pass.** |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-020` | 0db62e3cb | 13:35:53.183Z | **executed**: frozen pair `exit_code 0, pass 17, fail 0, skip 0, duration_ms 267`; four-file battery `exit_code 0, pass 25, fail 0, skip 0, duration_ms 477`; `tsc` → `exit_code -1, spawn_error: runner not found on PATH: tsc`; overall `"white_box": false` | no | yes for both node suites; tsc = environment fault (M1) |
| `git diff --stat ea8734915 0db62e3cb -- apps/desktop-ui` | — | 13:44Z | `.../workbench-ux/ac13_secret_negative.test.ts | 45 ++++++++++++++++++++++`, `1 file changed, 45 insertions(+)` | — | batteries' files untouched → earlier receipts carry |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | the `tsc --noEmit -p apps/desktop-ui/tsconfig.json` row (`_gates.json:70`) certifies AC-5 | the gate could not start it: `exit -1, spawn_error: runner not found on PATH: tsc` — "an environment fault, not test evidence … No code change is owed". The run therefore records `"white_box": false` for M-020's 5 subjects | root session | row removed in `836e4f228`, merging at its turn end; the root session re-runs `ai-kit-gate --scope white_box --module M-020` after the merge, which restores `true` |
| M2 | `acceptance-map.json` rows AC-20 (`:25`) and AC-23 (`:28`) still read `"status": "pass"`, `due_stage: utility-evidence-auditor` | the decision defers both to release-time UAT | qa-engineer | set both to `"status": "deferred", "due_stage": "release"` before the release stage reads the map (not edited here) |
| M3 | M4 closed — AC-13's negative is asserted | `ac13_secret_negative.test.ts` is in neither the M-020 declaration nor the four-file battery | qa-engineer | append it to `white_box_scopes["M-020"]` so the negative is a recorded check |
| M4 | design plan §Acceptance mapping | AC-13↔AC-14 and AC-21↔AC-22 are swapped versus `ba/00-lean-spec.md` and the oracles (secret=13, 409=14, error=21, empty=22) | solution-designer | correct the table — traceability only, no behaviour change |

Re-settled after the receipts file landed and the unstartable tsc row was removed; release receipts present for AC-16, AC-20, AC-23, AC-25.
