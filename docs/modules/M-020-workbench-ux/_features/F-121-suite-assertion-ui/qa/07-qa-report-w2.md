---
module: M-020
feature: F-121
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
revision: f672924b0f9197192f1c8c849fbf69fd2d1278a8
validation-revision: f672924b0f9197192f1c8c849fbf69fd2d1278a8
candidates: 7f7d8c172 (impl) + add29b57b + f65d833fc (AC-31 rework) — all ancestors of HEAD
reads: feature-brief.md (AC-26..AC-32, BR-16..BR-21); design/00-design-plan.md; qa/07-qa-report-w1.md; qa/acceptance-map.json; dev/05-dev-w1-f-121-suite-assertion-ui.md; reviewer/08-review-report.md; .archive/2026-12-23T06-28-32Z/qa/07-qa-report-w2.md; apps/desktop-ui/tests/model_recommendations.test.ts
---

# QA Wave-2 Report — M-020 / F-121 Suite & Assertion UI

**Pass.** Fresh wave-2 battery executed at `HEAD = f672924b0` (= `validation_candidate.revision`): F-121 oracles **21/21**, frozen M-020 baseline **27/27**, `node scripts/check-tokens.mjs` exit 0 (57 files, 0 colour literals, contrast OK light+dark), `npx tsc --noEmit` exit 0. All 21 rows of `qa/acceptance-map.json` are green. No production source, test file, acceptance map, design/BA artifact or wave-1 report edited by this seat; only this report written. Other lanes' working-tree files untouched.

Revision check: `git rev-parse --short HEAD` → `f672924b0`, `git rev-parse HEAD` → `f672924b0f9197192f1c8c849fbf69fd2d1278a8` (= validation revision). `git diff --ignore-cr-at-eol --stat HEAD` on the 12 delivered/oracle paths (`tests/{suite_workbench,assertion_badge,model_recommendations}.test.ts`, `src/api/{suites,models}.ts`, `src/components/workbench/{SuiteTree,TestTree}.tsx`, `src/components/workspace/{assertions.ts,IsoCaseForm.tsx}`, `src/components/settings/{ModelRecommendations.tsx,SettingsDialog.tsx}`, `src/App.tsx`) is empty — the verified tree is byte-equivalent (modulo CRLF checkout) to HEAD. The AC-31 rework assertions (`type ApproveNote`, `suggestionKey`, `setReloadKey`) are present in `tests/model_recommendations.test.ts` at HEAD (re-confirmed via `git show HEAD:…`); nothing was lost by the rollback and no test re-application was needed.

## Receipts (cwd `apps/desktop-ui`)
| # | Check | Command | Outcome | Receipt |
|---|---|---|---|---|
| 1 | F-121 oracles (3 files) | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts tests/model_recommendations.test.ts` (`test_runner`) | exit 0, **21 passed / 0 failed / 21 total** (1.07 s) | `run_call_00_APrHdlLyLFCkraCescxP8082` |
| 2 | Frozen M-020 baseline | `node --test tests/workbench_states.test.ts tests/workbench_a11y.test.ts tests/workbench_data_paths.test.ts tests/app_shell.test.ts` (`test_runner`) | exit 0, **27 passed / 0 failed / 27 total** (1.18 s) | `run_call_01_C36viTUxOZov3Ls8tWgh7717` |
| 3 | Token gate | `node scripts/check-tokens.mjs` (`bash`) | exit 0 — `src scanned: 57 files`, `colour literals : 0 outside tokens.css`, contrast ≥ 4.5:1 in both themes | inline shell, 2026-12-23 |
| 4 | Typecheck | `npx tsc --noEmit` (= `npm run typecheck`, `bash`, queued on host memory then ran in verifier-isolated copy of `apps/desktop-ui`) | exit 0, no output / no violations | bash job `job_2a2245b60001SbjZeOSQHhK551` (380.8 s incl. queue wait) |

Per-file test counts (`^test(` in file; match executed totals):
- `tests/suite_workbench.test.ts` — 11 tests
- `tests/assertion_badge.test.ts` — 4 tests
- `tests/model_recommendations.test.ts` — 6 tests (includes AC-31 rework source-contract assertions at lines 428-520)
- Frozen baseline: `workbench_states` 6 + `workbench_a11y` 6 + `workbench_data_paths` 6 + `app_shell` 9 = 27

Note on the typecheck path: the `lint` tool and initial `npm run typecheck` were refused/queued by the host-memory admission bound (free host memory 0.86 GiB vs 1.9 GiB floor). The command was run via `bash` and settled with exit 0 in the engine's verifier-isolation copy of `apps/desktop-ui`; no file was modified between test run and typecheck (no diff vs HEAD).

## Per-AC outcomes (`qa/acceptance-map.json`, 21 rows, test names confirmed present at declared files)
| AC | Rows | File | Outcome | Receipt |
|---|---|---|---|---|
| AC-26 | 4 | `tests/suite_workbench.test.ts` | PASS | 1 |
| AC-27 | 3 | `tests/suite_workbench.test.ts` | PASS | 1 |
| AC-28 | 2 | `tests/suite_workbench.test.ts` | PASS | 1 |
| AC-29 | 4 | `tests/assertion_badge.test.ts` | PASS | 1 |
| AC-30 | 3 | `tests/model_recommendations.test.ts` | PASS | 1 |
| AC-31 | 3 | `tests/model_recommendations.test.ts` | PASS | 1 |
| AC-32 | 2 | `tests/suite_workbench.test.ts` + `check-tokens.mjs` | PASS | 1, 3 |

Total 21/21 PASS (11 + 4 + 6). Baseline 27/27 PASS, no regression; `package.json` and `src/ui/**` unchanged (per delivered scope).

## AC-31 rework verification (`ModelRecommendations.tsx`, `f65d833fc`)
- `ApproveNote = { key, tone, text }`; `suggestionKey = ${role}:${from_model}:${to_model}`; `approve` awaits `saveBindings`, sets `setApproveNote({ key, tone:"ok", … })`, then bumps `setReloadKey`; 409/422 catch sets `tone:"error"` and never "Đã cập nhật".
- Note renders as its own `<p>` above the loading/empty/error/list branch and outside the suggestions list; the `reloadKey` effect never clears it; manual `reload` ("Tải lại"/"Thử lại") clears it and bumps the key.
- Focused source-contract assertions for these invariants exist in `tests/model_recommendations.test.ts` (committed at HEAD) and the file is green as part of receipt 1.

## Gaps and notes
- **Gap — rendered DOM/visual proof owed by UAT (AC-26..AC-32).** All 21 oracles are executable mock-fetch / pure-module checks or source-contract checks (no JSX transform, DOM runner or browser in `apps/desktop-ui/tests`). Real rendered layout, keyboard focus traversal, drag-and-drop events, computed contrast of new controls and rendered ARIA labels have no governed browser receipt yet.
- **Gap — AC-31 rendered persistence.** Source-contract only; a browser receipt (or a render test with a delayed second `GET /models/recommendations`) showing the "Đã cập nhật" note stays visible after the post-approve refetch settles is owed by UAT.
- **note — backend seams.** `/projects/{id}/suites`, `/suites/{id}/cases`, `/suites/{id}/run`, `/models/recommendations` are NEW contracts owned by M-032/F-108 and M-034/F-113; verified against design OD-2/OD-4 and mock fetch, not a live service.
- **note — non-blocking reviewer items (owner: F-121 developer).** Drop during an in-flight add is silently ignored (no disabled/`aria-busy` on the drop target); redundant `Array.isArray(result.suggestions)` normalisation.
- **note:** `docs/JOURNAL.md` is outside this seat's ticket paths; exact line below for its author.

## Journal line for `docs/JOURNAL.md`
"M-020/F-121 QA wave-2: Pass at `f672924b0` (candidate `7f7d8c172` + `add29b57b` + `f65d833fc`) — F-121 oracles 21/21, frozen M-020 baseline 27/27, `check-tokens` 0 colour literals (57 files, contrast OK both themes), `tsc --noEmit` exit 0; AC-31 rework assertions present and green; rendered DOM/visual proof remains owed to UAT."
