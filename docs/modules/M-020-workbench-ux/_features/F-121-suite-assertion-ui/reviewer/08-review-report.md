---
module: M-020
feature: F-121
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
round: 2
date: 2026-12-23
last-updated: 2026-12-23
---

# F-121 Review Report — Suite & Assertion Workbench UI (round 2, rework `f65d833fc`)

**Checks run.** Delivered files are byte-identical at `f65d833fc`, validation revision `f549365b8` and the working tree (`git diff` empty). Reviewer-scoped on that content (cwd `apps/desktop-ui`): `npm run typecheck` (`tsc --noEmit`) exit 0; `node scripts/check-tokens.mjs` exit 0 (57 files, 0 colour literals, contrast OK both themes). Dev receipts on the rework: F-121 oracle 21/21 (`run_call_01_uEwh732jc9rqUsTL4HC30751`), frozen baseline 27/27 (`run_call_00_Chk6eXBZwGe8OHlSq4OE7181`). QA wave-2 execution is pending at release. `7f7d8c172~1..f65d833fc` touches only the 9 delivered source files; `package.json` and `src/ui/**` unchanged.
**Scope inspected.** Full rework diff `add29b57b..f65d833fc` (4 files: `ModelRecommendations.tsx`, `SuiteTree.tsx`, `TestTree.tsx`, `api/suites.ts`) plus the current bodies of all 9 delivered source files and the 3 oracle test files' relevant assertions.

**Prior blocker re-assessed — AC-31 success confirmation (RESOLVED).** `apps/desktop-ui/src/components/settings/ModelRecommendations.tsx:36-41, 96-101, 144-152, 117-121`. `approveNote` is now keyed to `suggestionKey` (`role:from_model:to_model`), set after `await saveBindings` resolves (`:96-100`) before `setReloadKey` (`:101`), and rendered at `:144-152` as its own `<p role="status|alert">` ABOVE the loading/error/empty/list branch, so the post-approve refetch (which replaces the list with the loading `StateView` and returns suggestions no longer containing the approved row) no longer hides or drops the note; a stale note cannot attach to another suggestion (React `key`). Manual "Tải lại" and error "Thử lại" call `reload` (`:117-121, 138, 166`) which clears the note. 409/422 catch (`:102-111`) sets `tone:"error"` with "Chưa áp dụng" text, never "Đã cập nhật"; `SettingsConflictError`/`SettingsValidationError` unchanged.

**Findings (no blockers remain).**
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| Drop while another add is in flight is ignored silently | low × rare (suggestion) | `apps/desktop-ui/src/components/workbench/SuiteTree.tsx:66-78, 141-145` | Dragging a case onto a suite during an in-flight add returns early from `addCase` with no error and no pending cue on the suite row (keyboard button is disabled, drop target is not). | `addingKey !== null` guard at `:67`; no disabled/aria-busy on suite `<li>` at `:137-146`. | Optional: expose `add` pending state on the drop target (e.g. `aria-busy`) so a blocked drop is observable. | F-121 developer |
| Redundant `suggestions` array normalisation | low × rare (nit) | `apps/desktop-ui/src/components/settings/ModelRecommendations.tsx:60` | `Array.isArray(result.suggestions) ? … : []` guards a shape F-113 AC-11 already guarantees; harmless. | line 60. | Optional: drop once F-113 route is mounted. | F-121 developer |
| AC-31 oracle is still a source regex, no render proof of the note surviving reload | low × possible (note) | `apps/desktop-ui/tests/model_recommendations.test.ts:428-453` | A future refactor of `ModelRecommendations.tsx` could regress the rendered order (note inside branch) without failing the regex oracle. | Oracle asserts presence of strings/blocks, not DOM output. | QA wave-2 owns a render/behavior check that the success note is present after the post-approve refetch settles. | qa-engineer (wave 2) |

**Round-1 non-blocking items re-checked — all resolved.** Double-click add: `addingKey` guard + disabled button (`SuiteTree.tsx:59, 67-77, 243`), cleared in `finally` so retry works. Stale drag/member activation: `onDragEnd` clears `draggingCaseId` (`:187`), member case `Button` opens the case via `onClick` (`:182`) with aria-label "Mở case … (kéo để thêm sang bộ test khác)" (`:188`), wired through `TestTree.tsx:226-229` (`TestCaseRow.id` exists, `api/runs.ts:21`). `api/suites.ts:60` returns `body.items ?? []` with no per-suite reshaping; contract (OD-2) supplies `cases`.

**Earlier conformances re-verified.** Route/verb/body exactness (`GET /projects/{id}/suites`, `POST /suites/{id}/cases` `{project_id, case_ids}`, `POST /suites/{id}/run`, `GET /models/recommendations`, `PUT /models/bindings` via existing `saveBindings(…, revision)`), all through `requestJson` (`redirect:"error"`, bearer, typed 409/422); `addCaseToSuite` (`App.tsx:481-488`) awaits POST then bumps reload key — no optimistic insert; no write before Duyệt click (mount effect fetches only); no `setInterval`/`setTimeout`/auto-retry in `SuiteTree.tsx` or `ModelRecommendations.tsx`; `StateView` for loading/empty/error everywhere, controls from `src/ui`, Vietnamese labels/aria; assertion-kind map stays open with raw-kind fallback (`assertions.ts:15-25`); `SettingsDialog.tsx:1104` mounts the tab body only when selected; no new dependency.

**Verdict.** Pass — the AC-31 blocker is resolved and no new blocking finding remains across AC-26..AC-32; the three observations above are non-blocking.

**Journal line (`docs/JOURNAL.md`).** "M-020/F-121 reviewer round 2: Pass at `f65d833fc` — AC-31 success note now keyed to suggestion identity and rendered outside the loading/empty/error/list branch (survives post-approve refetch, cleared on manual reload, 409/422 never applied); round-1 non-blocking items resolved; `tsc` + `check-tokens` exit 0, dev oracle 21/21, frozen baseline 27/27."

**Untested edges.** No rendered-DOM/browser receipt for F-121 (oracle tests are source-contract + mock-fetch; header cites dev receipts rather than a fresh `node --test` run — QA wave-2 owns executed acceptance). The `/suites*` and `/models/recommendations` backend routes remain M-032/F-108 and M-034/F-113 NEW contracts, reviewed against the design plan OD-2/OD-4, not a running service.
