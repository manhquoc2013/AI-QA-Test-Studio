---
module-id: M-020
module: M-020
feature-id: F-121
feature: F-121
stage: engineering-backend-developer-wave-1
wave: 1
output: dev-summary
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
date: 2026-12-23
---

# F-121 Wave-1 Dev Report — Test Suite & Assertion Workbench UI

## Work orders delivered
- WO-F121-suite → `implemented` (AC-26, AC-27, AC-28, AC-32)
- WO-F121-badge → `implemented` (AC-29, AC-32)
- WO-F121-rec → `implemented` (AC-30, AC-31, AC-32)
- Method: design plan rung 1 (`design/00-design-plan.md`, OD-2/OD-3/OD-4); typed fetch over existing `requestJson` + React composition over `src/ui` primitives. No new dependency, no backend/schema change, `src/ui/**` untouched.

## Files changed (paths relative to `apps/desktop-ui/src`)
| File | Change |
|---|---|
| `api/suites.ts` (NEW) | `SuiteRow`, `SuiteCaseMember`, `SuiteCasesResult`, `RunSuiteResult`; `listProjectSuites` GET `/projects/{id}/suites` returns `body.items ?? []` (line 60), `addSuiteCases` POST `/suites/{id}/cases` body `{project_id, case_ids}`, `runSuite` POST `/suites/{id}/run` (OD-2) |
| `components/workbench/SuiteTree.tsx` (NEW) | `<nav aria-label="Bộ test">`, StateView loading/empty/error+retry, suite name + `{n} case`, expanded members by server order, drag (`draggable`/`onDragStart`/`onDragOver`/`onDrop`) + keyboard `Select aria-label="Chọn bộ test"` + `Button Thêm vào bộ test`, Run Suite disabled when empty/pending, `role="alert"` + retry; `addingKey` in-flight guard, `aria-busy` on suite list, `dropEffect="none"` + no-op drop while pending, member Button opens case via `onSelectCase`, `onDragEnd` clears drag state; empty copy aligned to design plan ("hoặc dùng nút Thêm vào bộ test", line 127) |
| `components/workbench/TestTree.tsx` | optional suite props forwarded to `<SuiteTree>` (lines 217-233, incl. `onSelectCase` mapping `caseId` → `rows` row); frozen baseline stays green |
| `App.tsx` | suite state + effect keyed on `suitesReloadKey`; `addCaseToSuite` awaits POST then bumps reload key (BR-17); `runSuiteForProject` sets `selectedRunId=run_ids[0]`, `selectedCampaignId=campaign_id`, `section="runs"`; `selectProjectCase` stores `payload_json` → `IsoCaseForm payloadJson=`; `RunsPanel campaignId` highlights `row.campaign_id === campaignId` |
| `components/workspace/assertions.ts` (NEW) | `AssertionSummary`, open `Record<string,string>` label map + `assertionKindLabel` raw fallback, `parseAssertionSummaries` (text/object, first-seen order, corrupt/missing → `[]`), no closed kind union (OD-3) |
| `components/workspace/IsoCaseForm.tsx` | `payloadJson?: unknown`; `useMemo(() => parseAssertionSummaries(payloadJson), [payloadJson])`; `<ul className="ui-row" aria-label="Assertion của test case">` of `<Badge size="sm" tone="neutral">label ×count</Badge>` or "Chưa có assertion" |
| `components/settings/ModelRecommendations.tsx` (NEW) | mount fetch of `fetchModelRecommendations` (`setSuggestions(result.suggestions)`, line 60), sentence + reason label, StateView loading/empty/error+retry, Duyệt → `fetchBindings` → stale `from_model` client check → `saveBindings({...bindings, [role]: {...existing, model: to_model}}, revision)`; 409/422 error note never "Đã cập nhật"; success note (`{key: role:from_model:to_model, tone, text}`) rendered above the StateView branch so it survives the post-approve reload, cleared only by manual `reload`; one approval in flight (OD-4) |
| `components/settings/SettingsDialog.tsx` | `SETTINGS_TABS` entry `{id:"recommendations", label:"Gợi ý model"}`, mounted only when selected |
| `api/models.ts` | `Suggestion`, `ModelRecommendations`, `fetchModelRecommendations()` GET `/models/recommendations` |

## Work-order → AC map
| WO | AC-26 | AC-27 | AC-28 | AC-29 | AC-30 | AC-31 | AC-32 |
|---|---|---|---|---|---|---|---|
| WO-F121-suite | api/suites GET + SuiteTree + App | POST + drag/keyboard + no local insert + retry | runSuite + disabled guards + Runs open/highlight | — | — | — | StateView/src-ui/tokens/labels |
| WO-F121-badge | — | — | — | assertions.ts + IsoCaseForm + App payloadJson | — | — | open label map, Badge |
| WO-F121-rec | — | — | — | — | fetchModelRecommendations + tab + sentence + states | CAS approve + 409/422 handling | StateView/src-ui/tokens/labels |

## Deviations from design plan
- None functional. Empty-state copy aligned to the design's "hoặc dùng nút Thêm vào bộ test" clause (`SuiteTree.tsx:127`).
- Reused the existing M-020 oracle only; no QA test, acceptance map, `_state.md`, `docs/intel/**`, `src/ui/**`, `package.json` or backend file edited.

## Commands and outcomes (cwd `apps/desktop-ui`)
- `node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts tests/model_recommendations.test.ts` → exit 0, **21 passed / 0 failed / 21 total** (latest receipt `run_call_00_DwCzzZQfCDJb7uB1R3qi7346`; reused with no writes since).
- `npm run typecheck` (`tsc --noEmit`) → exit 0, no violations.
- `node scripts/check-tokens.mjs` → exit 0, 57 files scanned, `colour literals : 0 outside tokens.css`, contrast ≥ 4.5:1 both themes.
- Frozen baseline `node --test tests/workbench_states.test.ts tests/workbench_a11y.test.ts tests/workbench_data_paths.test.ts tests/app_shell.test.ts` → exit 0, **27 passed / 0 failed / 27 total** (latest receipt `run_call_01_UOK9hMxuKHDmJB8dPS0o0636`; reused with no writes since).

## Data / contract changes
None persisted. UI codes to the NEW OD-2 (`/projects/{id}/suites`, `/suites/{id}/cases`, `/suites/{id}/run`) and F-113 AC-11 (`/models/recommendations`) wire shapes owned by M-032/F-108 and M-034/F-113; rollback = revert the 9 UI files (additive, all new props optional).

## Open risks
- Executable oracle is mock-fetch + source-contract; rendered DOM/visual proof is owed to UAT (owner: qa-engineer). Live E2E waits for the F-108/F-113 routes to be mounted (owners: M-032/F-108, M-034/F-113).
- `Suggestion` carries no `provider_id`; approval changes `model` only and rejects stale `from_model` client-side (design assumption, owner: BA M-034/F-113).
- AC-31 rework source-contract assertions were added by qa-engineer in `apps/desktop-ui/tests/model_recommendations.test.ts:428-520` (QA wave-2, `f672924b0`); a rendered DOM assertion that the success note stays visible after the post-approve refetch settles (delayed second response) still needs a DOM/browser runner and remains owed to UAT.

## Review rework — attempt 4 (addresses `reviewer/08-review-report.md`, Changes-requested)
- **Blocking (AC-31 success note hidden by reload StateView and tied to the approved row)** — `ModelRecommendations.tsx`: `approveNote` is `{ key: role:from_model:to_model, tone, text }` rendered as its own `<p role="status|alert">` above the loading/error/empty/list branch (React `key` = suggestion key, so a stale note cannot attach to a new suggestion). Post-approve reload keeps the note (`setReloadKey`), manual "Tải lại"/"Thử lại" (`reload`) clears it. Per-row note markup removed.
- **Non-blocking 1 (double-click add)** — `SuiteTree.tsx`: `addingKey` in-flight guard on `addCase` (drop, keyboard button, retry) + `disabled` on the add button; cleared in `finally`.
- **Non-blocking 2 (stale drag state / member button without activation)** — `SuiteTree.tsx`: `onDragEnd` clears `draggingCaseId`; member case `Button` opens the case (`onSelectCase`), wired in `TestTree.tsx` from `rows`.
- **Non-blocking 3 (redundant `cases` normalisation)** — `api/suites.ts:60`: returns `body.items ?? []` per declared OD-2 shape.
- **Non-blocking 4 (note keyed by role only)** — folded into the blocker fix (keyed by suggestion identity).

## QA wave-2 rework — attempts 5-6 (addresses `qa/07-qa-report-w2.md` notes owned by F-121 developer)
- **Drop during an in-flight add silently ignored** — `SuiteTree.tsx`: suite list carries `aria-busy={addingKey !== null ? true : undefined}`; `onDragOver` sets `dropEffect = "none"` and `onDrop` returns while an add is in flight; the keyword add button shows "Đang thêm…" while pending. No `busy` identifier added to any `disabled={…}` expression (AC-28 pending-ident regex still resolves `runningSuiteId`).
- **Redundant suggestions normalisation** — `ModelRecommendations.tsx:60`: `setSuggestions(result.suggestions)` per the declared `Suggestion[]` contract.
- Attempt 6: changes are committed at `3895ea426` (ancestor of current HEAD `555e82505`); working tree clean for `apps/desktop-ui/src` and the F-121 docs folder; QA wave-2 report at HEAD is unchanged (`sha256 95a04084567a…`, verdict Pass). Checks re-confirmed against the current tree: oracle 21/21, frozen baseline 27/27, typecheck exit 0, check-tokens exit 0. Report re-emitted through `write_artifact` as the stage's canonical deliverable.

## Journal line for `docs/JOURNAL.md`
"M-020/F-121 wave-1 dev: shipped suite workbench (`api/suites.ts`, `SuiteTree.tsx`, TestTree/App seams), assertion badges (`assertions.ts`, IsoCaseForm `payloadJson`), model recommendations (`api/models.ts` + `ModelRecommendations.tsx` tab with CAS approve, reload-surviving success note, in-flight add `aria-busy`); 21/21 F-121 oracle tests, 27/27 frozen baseline, tsc + check-tokens exit 0."
