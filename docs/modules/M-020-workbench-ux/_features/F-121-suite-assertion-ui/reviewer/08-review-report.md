---
module: M-020
feature: F-121
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Changes-requested
date: 2026-12-23
last-updated: 2026-12-23
---

# F-121 Review Report — Suite & Assertion Workbench UI (wave 1)

**Gates cited.** `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts tests/model_recommendations.test.ts` (cwd `apps/desktop-ui`): 21 passed / 0 failed, dev receipt `run_call_00_TT0N3xo8QYUkYrOKBKB55636` at `add29b57b`; frozen baseline 27/27 (`run_call_01_ufKz1ep6uoxpbHhblPYv3502`); QA wave-2 pending at release. Reviewer-scoped re-runs on `add29b57b` (identical to HEAD on these paths): `tsc --noEmit` exit 0; `node scripts/check-tokens.mjs` exit 0 (0 colour literals, contrast OK). Seat lacks `test_runner` and `bash` refuses `node --test`, so the oracle run is cited, not repeated.
**Scope inspected.** `git diff 7f7d8c172~1..add29b57b` on the 9 delivered source files + 3 oracle test files (full diff, all hunks).
**Findings.**
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| AC-31 success confirmation never visible | medium × likely (blocking) | `apps/desktop-ui/src/components/settings/ModelRecommendations.tsx:90-95, 132-137, 160, 189-196` | Operator clicks "Duyệt"; `saveBindings` succeeds, `setApproveNote(ok)` and `setReloadKey` batch; the effect sets `loading=true`, replacing the list with the loading `StateView`; the refetch returns suggestions whose `from_model` is the role's *current* binding (F-113 AC-8), so the approved row disappears and the "Đã cập nhật …" note (rendered only inside that row, line 160) is never shown after refresh. The note flashes for at most one frame. | Code trace above; `grep approveNote` shows the note only in the row list; oracle AC-31 is a source-regex (`model_recommendations.test.ts`), so green. | Render the success/error note outside the suggestion list (e.g. above it, or after reload completes) and key it to `${role}:${from_model}:${to_model}` so a stale note cannot attach to a new suggestion; add an oracle assertion that the success text is present after the reload settles. | F-121 developer (backend-developer) |

**Non-blocking recommendations.**
- `SuiteTree.tsx:62-71, 234`: `addCase` has no in-flight guard (unlike `runOne:74`); the button is disabled only on `runningSuiteId`, so a double-click sends two POSTs and the duplicate 409 surfaces as an error after the first add succeeded (medium × possible, suggestion).
- `SuiteTree.tsx:174-181`: `draggingCaseId` is set on `dragStart` and never cleared on `dragEnd`; the member-case `Button` is draggable but has no click/keyboard action (low, suggestion).
- `api/suites.ts:60-64`: `Array.isArray(suite.cases) ? … : []` normalises a shape the OD-2 contract already guarantees (low, nit).
- `ModelRecommendations.tsx:160`: note keyed by `role` only; fixed together with the blocker correction (low).

**Verdict.** Changes-requested — one blocking finding on AC-31 (`thành công thì báo đã cập nhật và làm mới mục gợi ý`). Everything else on AC-26..AC-32 checks out: exact routes/verbs/bodies (`GET /projects/{id}/suites`, `POST /suites/{id}/cases`, `POST /suites/{id}/run`, `GET /models/recommendations`, `PUT /models/bindings` with `if_revision`) all through `requestJson` (`redirect:"error"`, bearer, typed 409/422 errors), no optimistic insert, no write before click, no timers/`setInterval`/auto-retry, `StateView` for loading/empty/error, `src/ui` controls, tokens and Vietnamese labels, open assertion-kind map with raw-kind fallback, 409/422 never shown as applied, no new dependency.

**Journal line (`docs/JOURNAL.md`).** "M-020/F-121 reviewer wave 1: Changes-requested — AC-31 success note in `ModelRecommendations.tsx` is hidden by the reload `StateView` and disappears with the approved suggestion; suite workbench, assertion badges and API contracts otherwise conform (`tsc` + check-tokens exit 0, dev oracle 21/21)."

**Untested edges.** No live browser/rendered-UI check was run (seat has no browser receipt for F-121); oracle tests for SuiteTree/ModelRecommendations are source-contract regex plus mock-fetch module tests, with no DOM render of either component — the AC-31 defect is exactly the gap. Real backend routes (`/projects/{id}/suites`, `/suites/{id}/cases`, `/suites/{id}/run`, `/models/recommendations`) are the sibling wave's NEW contract and were reviewed against the design plan, not a running service.
