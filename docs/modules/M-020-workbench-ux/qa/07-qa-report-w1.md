---
verdict: Pass
stage: engineering-qa-engineer-wave-1
module: M-020
claim_key: M-020
revision: e7fe41f44
wave: 1
date: 2026-12-11
---

# M-020 Workbench UX — QA wave 1 report (acceptance oracle)

Scope: author the executable acceptance oracle for `ba/00-lean-spec.md` (AC-1..AC-25) and run it.
No product source was written. `apps/desktop-ui/tests/app_shell.test.ts` and
`apps/desktop-ui/tests/f070_f071_contract.test.ts` were not modified.

## Deliverables

| Artifact | Purpose |
|---|---|
| `qa/acceptance-map.json` | Top-level array binding every AC-1..AC-25 to `{ac_id, file, test_name}`, with the run status per entry |
| `apps/desktop-ui/tests/design_tokens_contract.test.ts` | AC-1, AC-2, AC-4, AC-5 (DOM-order clause the frozen files leave open), AC-24 |
| `apps/desktop-ui/tests/configuration_center.test.ts` | AC-11..AC-18 |
| `apps/desktop-ui/tests/workbench_states.test.ts` | AC-19..AC-25 |

## Run 1 — the owed baseline (verbatim)

```
cwd: apps/desktop-ui
$ node --test tests/app_shell.test.ts tests/f070_f071_contract.test.ts
exit: 0
tests 17 | pass 17 | fail 0 | cancelled 0 | skipped 0 | todo 0 | duration_ms 490
```

First execution of this baseline on this lane; it is green as delivered. Receipt
`run_call_00_USzwp7bqSnhCUwgOrsT22912`.

## Run 2 — the new oracle (verbatim)

```
cwd: apps/desktop-ui
$ node --test tests/design_tokens_contract.test.ts tests/configuration_center.test.ts tests/workbench_states.test.ts
exit: 1
tests 19 | pass 7 | fail 12 | cancelled 0 | skipped 0 | todo 0 | duration_ms 556
```

Receipt `run_call_00_EpuyCHVQOLJogtQ7HxKd9536`. Both runs are on revision `e7fe41f44`
with the module's BA artifacts present. Run 2 is expected to be red at this wave; the split
below is what the developer wave must turn green.

### Passing (7)

AC-1, AC-4, AC-5 (DOM order), AC-20, AC-21, AC-23, AC-24 — the delivered F-070 primitive
layer and F-071 shell already satisfy these; the oracle confirms them rather than re-deriving
them by inspection.

### Expected-red — F-072 not built (8)

| AC | First failing assertion |
|---|---|
| AC-11 | no `"/settings/schema"` call in executables (only in a comment today) |
| AC-12 | no `Nâng cao` fallback section |
| AC-13 | no `$secret` body builder |
| AC-14 | no settings write path (`"/settings/..."`) at all |
| AC-15 | no `/settings/validate` call |
| AC-16 | `theme.ts` still calls `localStorage`; no `ui.theme` key |
| AC-17 | 4 section entries declared, five required |
| AC-18 | no `/settings/audit` call |

### Expected-red — F-073 not built (3)

| AC | First failing assertion |
|---|---|
| AC-19 | `App.tsx` does not import or render `StateView`; `app-empty__*` markup still hand-written |
| AC-22 | `StateView` gives the empty state no `aria-live` (BR-12); no `state="empty"` guidance audit can pass until adoption |
| AC-25 | measure (b) — 3 hand-written state blocks in `App.tsx` |

### Unexpected red (1) — delivered F-070 gap, not F-072/F-073

**AC-2** — `IconButton` and `Card` are exported by `apps/desktop-ui/src/ui/index.ts` but have
**no consumer in `src/`** outside `src/ui`. Criterion text: "đủ đúng 12 primitive kể trên và mỗi
primitive có ít nhất một consumer trong `src/`". Owner: the developer wave of M-020 (F-070
already-delivered baseline). Fix is either adopting the two primitives where the workbench
needs an icon-only control / card surface, or a spec amendment by the analyst if F-070 only
ever intended the barrel to expose them.

Every test in the three new files executes. Nothing was weakened to make a criterion pass; the
expected-red entries fail on their criterion's own observation.

## Untestable criteria and named gaps

1. **AC-23 runtime `focus_walk`.** Esc-closes-and-restores-focus and focus-containment are
   asserted at source level (`Dialog.tsx` handles `Escape`, records the opener, re-focuses it;
   tokens drive the `:focus-visible` ring). The real keyboard walk on a running app needs a
   browser-capable seat; this lane has no browser and no dev server. Gap owner: a later QA
   wave with `browser` (or a `uart`-style journey) — scenario `focus_walk`, 390×760 and 1440×900,
   light + dark.
2. **AC-1/AC-24 rendered contrast.** The numbers are the token gate's own measured output
   (spawned and parsed, exit 0); the *rendered* pixel state of the new F-072 control cannot be
   measured before that control exists. Re-run `node scripts/check-tokens.mjs` after the build.
3. **AC-25 "before" column.** OD-4: no pre-P6 baseline exists in this checkout, so only the
   "after" numbers below are measurable. The criterion stays partially testable, not waived.

## AC-25 UX measures — measured now

| Measure | Before | After (this revision) | How measured |
|---|---|---|---|
| (a) actions to open Configuration Center | OD-4 gap | 1 (rail gear or topbar button, both `aria-haspopup="dialog"`) | `workbench_states.test.ts` AC-25 |
| (b) hand-written state blocks in App.tsx + SettingsDialog.tsx | OD-4 gap | 3 (all `app-empty__*` in App.tsx) | same, currently red |
| (c) horizontal overflow at 390×760 | OD-4 gap | 0 by grid contract: `.app-shell` collapses to `minmax(0,1fr)` under 760px | same test, static |
| (d) contrast violations | OD-4 gap | 0 (`check-tokens` exit 0, every printed pair ≥ 4.5:1) | AC-1 / AC-24 |

## Inherited open decisions

- **OD-1 `ui.theme` key.** AC-16 cannot be implemented until M-015 registers `ui.theme` in the
  typed registry. AC-16's test is written against the key name and the unchanged
  `readTheme`/`writeTheme` seam; if the analyst picks a different key, only the literal in the
  test changes.
- **OD-2 fifth section label.** Not pinned by the oracle on purpose: AC-12 fixes the *prefix
  order* (`ui`, `provider`, `reasoning`, `mcp`, `skills`) and the `Nâng cao` fallback only, so a
  label decision stays with the analyst.
- **OD-4 pre-P6 before-numbers.** Unresolved; the table above records the gap per row.

## Risks the next seats must see

- **Frozen-baseline collision on AC-16.** `f070_f071_contract.test.ts` ("theme choice sets or
  clears data-theme and survives a reload") drives `readTheme`/`writeTheme` with a fake
  `localStorage`. When F-072 replaces that seam with the settings store, that frozen test goes
  red and cannot be edited by this seat. The baseline owner must re-derive it through
  `uat-reconcile`; whoever implements AC-16 should expect and report that red.
- **Wire-shape naming.** `registry.py`'s `schema()` emits `allowed_scopes`, `restart`,
  `description` — not `scopes` and not `hidden` as the F-072 brief's entity table says.
  AC-11's oracle consumes `allowed_scopes`; the brief's wording should be corrected by the
  analyst, or the UI will render a field the server never sends.
- **Source-level oracle.** `.tsx` cannot be executed under Node type-stripping (no JSX
  transform) and no DOM test runner is installed, so AC-11..AC-18 and AC-19..AC-22 are
  source-contract assertions plus the executable token gate. This is the same level the frozen
  baseline uses; it cannot catch a component that passes the string checks but behaves wrongly
  at runtime.

## Evidence appendix

- Baseline receipt: `run_call_00_USzwp7bqSnhCUwgOrsT22912` (17/17, exit 0).
- Oracle receipt: `run_call_00_EpuyCHVQOLJogtQ7HxKd9536` (7 pass / 12 fail, exit 1).
- Token gate: spawned inside AC-1 from `apps/desktop-ui`, exit 0, "colour literals : 0",
  every printed pair ≥ 4.5:1.
- Acceptance map: `docs/modules/M-020-workbench-ux/qa/acceptance-map.json` (29 bindings for 25 ACs).
