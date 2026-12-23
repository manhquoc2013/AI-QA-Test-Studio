---
module: M-020
feature: F-121
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-23
validation-revision: f549365b8f64ce779a9e57f08ee19349d8cc14b0
candidates: 7f7d8c172 (impl) + add29b57b + f65d833fc (AC-31 rework) — all ancestors of HEAD
reads: feature-brief.md; design/00-design-plan.md; qa/07-qa-report-w1.md; qa/acceptance-map.json; dev/05-dev-w1-f-121-suite-assertion-ui.md; reviewer/08-review-report.md; ModelRecommendations.tsx; tests/model_recommendations.test.ts
---

# QA Wave-2 — M-020 / F-121 Suite & Assertion UI

**Pass.** Fresh battery on `HEAD = f549365b8` (= validation revision; F-121 source/oracle files matched HEAD before this stage's test augmentation): F-121 oracles **21/21**, frozen M-020 baseline **27/27**, `check-tokens` exit 0 (57 files, 0 colour literals, contrast OK light+dark), `tsc --noEmit` exit 0. All 21 rows of `qa/acceptance-map.json` are green. No production source, acceptance map, design/BA artifact or wave-1 report edited; only `apps/desktop-ui/tests/model_recommendations.test.ts` (+90 lines, 0 deletions, QA-owned AC-31 rework assertions, uncommitted) and this report were written. Other lanes' working-tree files untouched.
Revision check: `git merge-base --is-ancestor` exit 0 for `7f7d8c172`/`add29b57b`/`f65d833fc`; `git diff 7f7d8c172~1..HEAD` on `apps/desktop-ui` touches only the 9 delivered F-121 source files (+849/−42; `package.json`, `src/ui/**` unchanged).

## Receipts (final tree, cwd `apps/desktop-ui`)
| # | Check | Command | Outcome | Receipt |
|---|---|---|---|---|
| 1 | F-121 oracles (3 files) | `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts tests/model_recommendations.test.ts` (`test_runner`) | exit 0, **21 passed / 21** | `run_call_00_KiyfddJb9BYzeI454ILS4619` |
| 1a | suite_workbench | `node --test tests/suite_workbench.test.ts` | exit 0, **11/11** | `run_call_00_6uS69pNHMxzrNGzD8VYF4076` |
| 1b | assertion_badge | `node --test tests/assertion_badge.test.ts` | exit 0, **4/4** | `run_call_01_oN9wPMnRw4fBJipv6WYz0491` |
| 1c | model_recommendations | `node --test tests/model_recommendations.test.ts` | exit 0, **6/6** | `run_call_00_c2GOVDAoBGIiHBGo7jzG0682` |
| 2 | Frozen M-020 baseline | `node --test tests/workbench_states.test.ts tests/workbench_a11y.test.ts tests/workbench_data_paths.test.ts tests/app_shell.test.ts` (`test_runner`) | exit 0, **27/27** | `run_call_01_kouQoKIBE7B8vVsaFNRj5696` |
| 3 | Token gate | `node scripts/check-tokens.mjs` (`bash`) | exit 0, 0 colour literals, contrast ≥ 4.5:1 both themes | inline shell |
| 4 | Typecheck | `npm run typecheck` = `tsc --noEmit` (`lint`) | exit 0, no violations | lint tool |

Pre-edit confirmation on the untouched tree: oracles 21/21 (`run_call_01_9S9eWozN787l7u5nY2Pw3454`), baseline 27/27 (`run_call_02_aj3taQsTi40NeX5NhMdO7607`), gate + typecheck exit 0 — same outcomes, no regression from the augmentation. One intermediate red in the *new* assertion (`run_call_00_wxw4d2t4tbRkU7hVRjqb6719`, 5 pass/1 fail) was an oracle slice-window bug (`Tải lại` label follows `onClick={reload}`), not product; fixed and 6/6 on re-run.

## AC-31 rework verification (`ModelRecommendations.tsx`, `f65d833fc`)
- `ApproveNote = { key, tone, text }` with `suggestionKey = ${role}:${from_model}:${to_model}` (`:36-41`); `approve` awaits `saveBindings`, sets `setApproveNote({ key, tone:"ok", … })`, then `setReloadKey` (`:96-101`) so the note survives the post-approve refetch; 409/422 catch sets `tone:"error"`, never "Đã cập nhật" (`:102-111`).
- Note renders as its own `<p key={approveNote.key} role="alert|status">{approveNote.text}</p>` **above** the `{loading ? (…)}` branch and outside the suggestions `<ul>` (`:144-152`, `:177-213`); `useEffect` on `reloadKey` never calls `setApproveNote` (`:55-68`); `reload()` clears the note and bumps the key (`:117-121`), bound to "Tải lại" (`:138`) and error "Thử lại" (`:166`); `approve` does not call `reload`.
- Oracle augmentation (in the existing AC-31 test, keeping the 21-row map exact; source-contract/brace-block style): keyed identity, `saveBindings` → ok note → `setReloadKey` ordering, no later `setApproveNote(null)`, no effect clearing, note block closes before the loading branch, list slice has no `approveNote`, `reload` contains `setApproveNote(null)` + `setReloadKey`, "Tải lại"/"Thử lại" bind `onClick={reload}`. Re-run 6/6 (`run_call_00_c2GOVDAoBGIiHBGo7jzG0682`).

## AC outcomes (`qa/acceptance-map.json`, 21 rows; names confirmed at declared files via grep)
| AC | Rows | File | Outcome | Receipt |
|---|---|---|---|---|
| AC-26 | 4 | `tests/suite_workbench.test.ts` | PASS | 1 / 1a |
| AC-27 | 3 | `tests/suite_workbench.test.ts` | PASS | 1 / 1a |
| AC-28 | 2 | `tests/suite_workbench.test.ts` | PASS | 1 / 1a |
| AC-29 | 4 | `tests/assertion_badge.test.ts` | PASS | 1 / 1b |
| AC-30 | 3 | `tests/model_recommendations.test.ts` | PASS | 1 / 1c |
| AC-31 | 3 | `tests/model_recommendations.test.ts` | PASS | 1 / 1c |
| AC-32 | 2 | `tests/suite_workbench.test.ts` + `check-tokens.mjs` | PASS | 1 / 1a / 3 |

Total 21/21 PASS (11 + 4 + 6). Baseline 27/27 PASS, no regression; `package.json` and `src/ui/**` unchanged.

## Gaps and notes
- **Gap — rendered DOM/visual proof owed by UAT.** All 21 oracles are mock-fetch / pure-module or source-contract checks (no JSX transform or DOM runner in `apps/desktop-ui`); rendered layout, keyboard focus, drag/drop events and contrast of new controls have no governed browser receipt (AC-26..AC-32).
- **Gap — AC-31 rendered persistence.** Source-contract only; a browser receipt or delayed-second-`GET /models/recommendations` render test showing the success note stays visible after the post-approve refetch settles is owed by UAT.
- **note — backend seams.** `/projects/{id}/suites`, `/suites/{id}/cases`, `/suites/{id}/run`, `/models/recommendations` belong to M-032/F-108 and M-034/F-113 NEW contracts; verified against design OD-2/OD-4 + mock fetch, not a live service.
- **note — non-blocking reviewer items (owner: F-121 developer).** Drop during in-flight add is silently ignored (no disabled/`aria-busy` on drop target); redundant `Array.isArray(result.suggestions)` normalisation.
- **assumption:** one acceptance row per test; rework assertions were added inside the existing AC-31 test rather than a 22nd `test()` (QA can revise the map if a separate test is preferred).
- **note:** `docs/JOURNAL.md` is outside this seat's ticket paths; exact line below for its author.

## Journal line for `docs/JOURNAL.md`
"M-020/F-121 QA wave-2: Pass at `f549365b8` (candidate `7f7d8c172` + `add29b57b` + `f65d833fc`) — F-121 oracles 21/21, frozen M-020 baseline 27/27, `check-tokens` 0 colour literals, `tsc --noEmit` exit 0; AC-31 success-note rework verified (keyed `role:from_model:to_model`, set after `saveBindings` before reload, rendered above loading/empty/error/list, cleared only on manual reload) with focused source-contract assertions added to `tests/model_recommendations.test.ts`; rendered DOM/visual proof remains owed to UAT."
