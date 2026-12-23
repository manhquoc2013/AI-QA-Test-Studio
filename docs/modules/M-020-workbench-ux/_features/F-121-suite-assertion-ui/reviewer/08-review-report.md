---
module: M-020
feature: F-121
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
round: 2
date: 2026-12-23
revision: 3895ea426650622dbea3b7283feadadcc841a472
last-updated: 2026-12-23
---

# F-121 Review Report — Suite & Assertion Workbench UI (round 2, revision `3895ea426`)

**Checks run (revision `3895ea426`; working tree == HEAD on the 12 delivered paths).** `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → "All checks passed!", exit 0 (no Python in this UI-only diff). `npm run typecheck` (`tsc --noEmit`, cwd `apps/desktop-ui`) → exit 0. `node scripts/check-tokens.mjs` → exit 0 (57 files, 0 colour literals, contrast ≥ 4.5:1 both themes). Dev receipts at `3895ea426`: oracle 21/21 (`run_call_00_DwCzzZQfCDJb7uB1R3qi7346`), baseline 27/27 (`run_call_01_UOK9hMxuKHDmJB8dPS0o0636`). QA wave-2 at source-identical `f672924b0`: oracle 21/21 (`run_call_00_APrHdlLyLFCkraCescxP8082`), baseline 27/27 (`run_call_01_C36viTUxOZov3Ls8tWgh7717`). `f672924b0..3895ea426` touches only `ModelRecommendations.tsx` (1 line), `SuiteTree.tsx` (10 lines), `_state.md`, dev report; `package.json`, `src/ui/**`, tests unchanged.
**Scope inspected.** Delta `f672924b0..3895ea426` in full; current bodies of `ModelRecommendations.tsx` and `SuiteTree.tsx`; the prior round's delivered set (9 source files, rework diff `add29b57b..f65d833fc`, QA oracle `tests/model_recommendations.test.ts:453-543`) carried forward unchanged.

**Prior blocker re-assessed — AC-31 success confirmation (RESOLVED at `3895ea426`).** `ModelRecommendations.tsx:36-41, 96-101, 144-152, 117-121`: `approveNote` keyed to `suggestionKey` (`:39-41`), set after `await saveBindings` (`:96-100`) before `setReloadKey` (`:101`), rendered at `:144-152` as its own `<p role="status|alert">` above the loading/error/empty/list branch (`:154` onward, list `:177`), so the post-approve refetch no longer drops it; the fetch effect (`:51-72`) never calls `setApproveNote`; "Tải lại" (`:138`) and "Thử lại" (`:166`) route through `reload` (`:118-121`) which clears the note; 409/422 catch (`:102-111`) says "Chưa áp dụng", never "Đã cập nhật". QA oracle `model_recommendations.test.ts:453-543` pins this and is green.

**Round-2 non-blocking observations — both addressed.** (1) `SuiteTree.tsx`: `:130` `aria-busy` on suite list while `addingKey !== null`, `:140-143` `onDragOver` sets `dropEffect="none"` while pending, `:144-149` `onDrop` early-returns while pending, `:247, 250` keyboard add button disabled and labelled "Đang thêm…" (the silent no-op drop is now a visible refusal). (2) `ModelRecommendations.tsx:60` is `setSuggestions(result.suggestions)` per the declared `Suggestion[]` contract; null/empty rendering unchanged (`:171`).

**Findings (no blockers).**
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| No rendered-DOM proof of the AC-31 note surviving the refetch | low × possible (note) | `apps/desktop-ui/tests/model_recommendations.test.ts:453-543` | Oracle pins source order/keying, not DOM output; a structural refactor could move the note into a branch without a DOM test catching it. | Source-block assertions only. | Optional: rendered/behaviour check that the note is visible after the second `GET /models/recommendations` resolves. | qa-engineer (wave 2) / UAT |

**Earlier conformances re-verified.** Round-1 items still resolved: `addingKey` guard (`SuiteTree.tsx:59, 66-78`); `onDragEnd` clears `draggingCaseId` (`:191`), member `onClick` opens the case (`:186`, aria-label `:192`) wired `TestTree.tsx:226-229`; `api/suites.ts:60` `body.items ?? []`. Contracts: five routes/verbs/bodies exact via `requestJson` (`redirect:"error"`, bearer, typed 409/422); no optimistic insert (`App.tsx:481-488`), no write before Duyệt click, no `setInterval`/`setTimeout`/auto-retry, `StateView` for loading/empty/error, `src/ui` controls, Vietnamese labels/aria, open assertion-kind map with raw fallback (`assertions.ts:15-25`), `SettingsDialog.tsx:1104` mounts the tab body only when selected, no new dependency.

**Verdict.** Pass — AC-31 resolved and both round-2 observations addressed at validation revision `3895ea426`; no blocking finding remains across AC-26..AC-32.

**Journal line (`docs/JOURNAL.md`).** "M-020/F-121 reviewer round 2: Pass at validation revision `3895ea426` — AC-31 success note keyed to suggestion identity and rendered outside the loading/empty/error/list branch; pending-drop cue and redundant suggestions normalization fixed; `ruff` + `tsc` + `check-tokens` exit 0, dev oracle 21/21, baseline 27/27; QA wave-2 oracle 21/21 at `f672924b0`."

**Untested edges.** No rendered-DOM/browser receipt for F-121 (oracle is source-contract + mock-fetch; cites dev receipts at `3895ea426` and QA wave-2 receipts at `f672924b0`, no fresh `node --test` run by this seat). `/suites*` and `/models/recommendations` remain M-032/F-108 and M-034/F-113 NEW contracts, reviewed against design OD-2/OD-4, not a running service.
