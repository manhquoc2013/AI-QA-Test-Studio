---
module: M-020
feature: F-121
stage: engineering-code-reviewer
verdict: Pass
round: 2
date: 2026-12-23
revision: a8d344f7d
---

# F-121 Review Report — Suite & Assertion Workbench UI (round 2, validation candidate `a8d344f7d`, HEAD `dd589b630`)

**Checks run & scope (validation candidate `a8d344f7d`).** Delivered source and oracle bytes are identical between last reviewed `3895ea426` and the validation candidate `a8d344f7d` (HEAD `dd589b630`; `git diff --stat` empty on the 12 delivered paths; working tree clean on them); the prior `Changes-requested` was a seat-mutation charge (`docs/intel/_run-claim.json`), not a code finding. Fresh at HEAD (cwd `apps/desktop-ui`): `npm run typecheck` (`tsc --noEmit`) exit 0; `node scripts/check-tokens.mjs` exit 0 (57 files, 0 colour literals, contrast ≥ 4.5:1 both themes). Receipts: dev oracle 21/21 (`run_call_00_DwCzzZQfCDJb7uB1R3qi7346`) and baseline 27/27 (`run_call_01_UOK9hMxuKHDmJB8dPS0o0636`) at `3895ea426`; QA wave-2 oracle 21/21 (`run_call_00_APrHdlLyLFCkraCescxP8082`) and baseline 27/27 (`run_call_01_C36viTUxOZov3Ls8tWgh7717`) at `f672924b0`. Scope: all 9 delivered source files, rework diff `add29b57b..f65d833fc`, delta `f672924b0..3895ea426`, QA AC-31 oracle `tests/model_recommendations.test.ts:453-543`; `package.json`, `src/ui/**`, tests unchanged since `3895ea426`.

**Prior blocker re-assessed — AC-31 success confirmation (RESOLVED at `3895ea426`, carried to `a8d344f7d`).** `ModelRecommendations.tsx:36-41, 96-101, 144-152, 117-121`: `approveNote` keyed to `suggestionKey` (`:39-41`), set after `await saveBindings` (`:96-100`) before `setReloadKey` (`:101`), rendered at `:144-152` as its own `<p role="status|alert">` above the loading/error/empty/list branch (`:154` onward, list `:177`), so the post-approve refetch never drops it; the fetch effect (`:51-72`) never calls `setApproveNote`; "Tải lại" (`:138`) and "Thử lại" (`:166`) route through `reload` (`:118-121`) which clears the note; 409/422 catch (`:102-111`) says "Chưa áp dụng", never "Đã cập nhật". QA oracle `model_recommendations.test.ts:453-543` pins this and is green.

**Round-2 non-blocking observations — both addressed at `3895ea426` and present at `a8d344f7d`.** `SuiteTree.tsx:130` `aria-busy` on the suite list while `addingKey !== null`, `:140-143` `onDragOver` sets `dropEffect="none"` while pending, `:144-149` `onDrop` early-returns while pending, `:247, 250` keyboard add button disabled and labelled "Đang thêm…". `ModelRecommendations.tsx:60` is `setSuggestions(result.suggestions)` without the redundant `Array.isArray` guard; null/empty rendering unchanged (`:171`).

**Findings (verdict: Pass — no blockers).**
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| No rendered-DOM proof of the AC-31 note surviving the refetch | low × possible (note) | `apps/desktop-ui/tests/model_recommendations.test.ts:453-543` | Oracle pins source order/keying, not DOM output; a structural refactor could move the note into a branch unnoticed. | Source-block assertions only. | Optional: rendered/behaviour check that the note is visible after the second `GET /models/recommendations` resolves. | qa-engineer (wave 2) / UAT |

**Earlier conformances re-verified.** Round-1 items still resolved (`SuiteTree.tsx:59, 66-78, 186-195`; `TestTree.tsx:226-229`; `api/suites.ts:60`). Contracts: five routes/verbs/bodies exact via `requestJson` (`redirect:"error"`, bearer, typed 409/422); no optimistic insert (`App.tsx:481-488`), no write before Duyệt click, no `setInterval`/`setTimeout`/auto-retry, `StateView` for loading/empty/error, `src/ui` controls, Vietnamese labels/aria, open assertion-kind map with raw fallback (`assertions.ts:15-25`), `SettingsDialog.tsx:1104` mounts the tab body only when selected, no new dependency.

**Journal line (`docs/JOURNAL.md`).** "M-020/F-121 reviewer round 2: Pass at validation candidate `a8d344f7d` (HEAD `dd589b630`; delivered source/oracle bytes identical to `3895ea426`; prior Changes-requested was a seat-mutation charge on `docs/intel/_run-claim.json`, not code) — AC-31 success note resolved, round-2 observations fixed; `tsc` + `check-tokens` exit 0 at HEAD, dev oracle 21/21, baseline 27/27."

**Untested edges.** No rendered-DOM/browser receipt for F-121 (oracle is source-contract + mock-fetch; this report cites dev/QA receipts rather than a fresh `node --test` by this seat). `/suites*` and `/models/recommendations` remain M-032/F-108 and M-034/F-113 NEW contracts, reviewed against design OD-2/OD-4, not a running service.
