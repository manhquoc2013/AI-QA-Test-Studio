---
module: M-020
feature: F-121
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
confidence: high
date: 2026-12-23
revision: c465dc0ad528fd0fd2cd4cd8fcc5b074648721a4
validation-revision: c465dc0ad528fd0fd2cd4cd8fcc5b074648721a4
candidates: 7f7d8c172 (impl) + add29b57b + f65d833fc + 3895ea426 (rework) — all ancestors of HEAD
reads: feature-brief.md (AC-26..AC-32, BR-16..BR-21); design/00-design-plan.md; qa/07-qa-report-w1.md; qa/acceptance-map.json; dev/05-dev-w1-f-121-suite-assertion-ui.md; qa/07-qa-report-w2.md (prior pass)
---

# QA Wave-2 Report — M-020 / F-121 Suite & Assertion UI

**Pass.** Wave-2 battery re-verified at `HEAD = c465dc0ad` (= validation revision `c465dc0ad528fd0fd2cd4cd8fcc5b074648721a4`): F-121 oracles **21/21**, frozen M-020 baseline **27/27**, token gate exit 0 (57 files, 0 colour literals, contrast OK both themes), typecheck exit 0. All 21 rows of `qa/acceptance-map.json` are green on this candidate. No production source, test file, acceptance map, design/BA artifact or dev/reviewer report was edited by this seat; only this report was written.

## Revision and scope checks
- `git rev-parse --short HEAD` → `c465dc0ad` (full `c465dc0ad528fd0fd2cd4cd8fcc5b074648721a4`, matches the handed-over validation revision).
- Ancestry: `git merge-base --is-ancestor` exits 0 for `7f7d8c172`, `add29b57b`, `f65d833fc`, `3895ea426` against `HEAD` — the whole F-121 chain is contained in the verified revision.
- `git diff --ignore-cr-at-eol --name-only HEAD -- apps/desktop-ui/src apps/desktop-ui/tests` is **empty** (exit 0, no paths) — the executed working tree is content-identical (modulo LF→CRLF checkout noise) to `HEAD`. Working-tree `M` entries on desktop-ui files are line-ending differences only; other lanes' files were not touched.
- File content matches the verified candidate: `suite_workbench.test.ts` 11 tests, `assertion_badge.test.ts` 4 tests, `model_recommendations.test.ts` 6 tests = 21.

## Receipts (cwd `apps/desktop-ui`)
| # | Check | Command | Outcome | Receipt |
|---|---|---|---|---|
| 1 | F-121 oracles (3 files) | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts tests/model_recommendations.test.ts` (`test_runner`) | exit 0, **21 passed / 0 failed / 21 total** | `run_call_01_IXP4FmXWV6ruMQo5lGP25618` |
| 2 | Frozen M-020 baseline | `node --test tests/workbench_states.test.ts tests/workbench_a11y.test.ts tests/workbench_data_paths.test.ts tests/app_shell.test.ts` (`test_runner`) | exit 0, **27 passed / 0 failed / 27 total** | `run_call_00_EAMioiYTeFXJhTwjIsDf9072` |
| 3 | Token gate | `node scripts/check-tokens.mjs` (`bash`) | exit 0 — `src scanned: 57 files`, `colour literals : 0 outside tokens.css`, contrast ≥ 4.5:1 both themes | inline shell, 2026-12-23 |
| 4 | Typecheck | `npm run typecheck` = `tsc --noEmit` (`lint`) | exit 0, no violations | typed `lint` tool, 2026-12-23 |

Per-file test counts (`^test(` in file; match executed totals from receipt 1):
- `tests/suite_workbench.test.ts` — 11 tests (AC-26 ×4, AC-27 ×3, AC-28 ×2, AC-32 ×2)
- `tests/assertion_badge.test.ts` — 4 tests (AC-29 ×4)
- `tests/model_recommendations.test.ts` — 6 tests (AC-30 ×3, AC-31 ×3)
- Frozen baseline: `workbench_states` 6 + `workbench_a11y` 6 + `workbench_data_paths` 6 + `app_shell` 9 = 27

## Per-AC outcomes (`qa/acceptance-map.json`, 21 rows, every test name present at its declared file)
| AC | Rows | File | Outcome | Receipt |
|---|---|---|---|---|
| AC-26 | 4 | `tests/suite_workbench.test.ts` | PASS | 1 |
| AC-27 | 3 | `tests/suite_workbench.test.ts` | PASS | 1 |
| AC-28 | 2 | `tests/suite_workbench.test.ts` | PASS | 1 |
| AC-29 | 4 | `tests/assertion_badge.test.ts` | PASS | 1 |
| AC-30 | 3 | `tests/model_recommendations.test.ts` | PASS | 1 |
| AC-31 | 3 | `tests/model_recommendations.test.ts` | PASS | 1 |
| AC-32 | 2 | `tests/suite_workbench.test.ts` + `scripts/check-tokens.mjs` | PASS | 1, 3 |

Total 21/21 PASS (11 + 4 + 6). Frozen baseline 27/27 PASS, no regression.

## Gaps and notes
- **Gap — rendered DOM/visual proof owed by UAT (AC-26..AC-32).** All 21 oracles are executable mock-fetch / pure-module checks or source-contract checks (no JSX transform, DOM runner or browser in `apps/desktop-ui/tests`). Real rendered layout, keyboard focus traversal, drag-and-drop events, computed contrast of new controls and rendered ARIA labels have no governed browser receipt yet.
- **Gap — AC-31 rendered persistence.** Source-contract only; a browser receipt (or a render test with a delayed second `GET /models/recommendations`) showing the "Đã cập nhật" note stays visible after the post-approve refetch settles is owed by UAT.
- **note — backend seams.** `/projects/{id}/suites`, `/suites/{id}/cases`, `/suites/{id}/run`, `/models/recommendations` are NEW contracts owned by M-032/F-108 and M-034/F-113; verified against design OD-2/OD-4 and mock fetch, not a live service.
- **note — code-reviewer.** Recorded Pass at `c9c66df6a`; `reviewer/08-review-report.md` unchanged by this seat.
- **note:** `docs/JOURNAL.md` is outside this seat's ticket paths; exact line below for its author.

## Journal line for `docs/JOURNAL.md`
"M-020/F-121 QA wave-2: Pass at `c465dc0ad` (candidate `7f7d8c172` + `add29b57b` + `f65d833fc` + `3895ea426`, zero content diff in `apps/desktop-ui/{src,tests}` vs HEAD) — F-121 oracles 21/21 (`run_call_01_IXP4FmXWV6ruMQo5lGP25618`), frozen M-020 baseline 27/27 (`run_call_00_EAMioiYTeFXJhTwjIsDf9072`), `check-tokens` 0 colour literals (57 files, contrast OK both themes), `npm run typecheck` exit 0; all 21 acceptance-map rows AC-26..AC-32 green; rendered DOM/visual proof remains owed to UAT."
