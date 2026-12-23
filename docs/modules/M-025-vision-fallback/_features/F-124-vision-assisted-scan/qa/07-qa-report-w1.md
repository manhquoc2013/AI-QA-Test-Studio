---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
generated-at: 2026-12-23T00:00:00Z
inputs:
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/ba/00-lean-spec.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/design/00-design-plan.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/acceptance-map.json
  - services/agent-orchestrator/tests/test/test_vision_scan_assist.py
  - services/agent-orchestrator/app/targets/desktop.py
  - services/agent-orchestrator/app/vision/*
  - services/agent-orchestrator/tests/test/vision_oracle_support.py
---

# F-124 — QA Wave 1 (engineering-qa-engineer-wave-1) — Acceptance Oracle (test-first, expected RED)

Work order: `WO-f124-oracles`. The acceptance oracle encodes AC-21..AC-27 against the
design plan's `#seams-and-contracts` NEW contracts (`app.vision.scan_assist`, additively
re-exported from `app.vision`) and the desktop hook contract on
`app.targets.desktop.scan_desktop_app(..., vision_assist=...)`. The suite is **expected
RED** until the developer wave ships the module and the hook.

## 1. Verdict

**Pass** — wave-1 deliverables authored, no collection/syntax errors, oracle file ruff
clean, and the suite fails **only** on the not-yet-implemented seam
(`No module named 'app.vision.scan_assist'`). The latent second red (missing
`vision_assist` keyword on the on-disk F-123 signature) is confirmed by static
diagnostics at the four hook call sites and will surface once the module exists.

## 2. AC → oracle map

| AC | Oracle (exact test name) | File |
|---|---|---|
| AC-21 | `test_ac21_disabled_no_capture_no_row_same_model` | `services/agent-orchestrator/tests/test/test_vision_scan_assist.py` |
| AC-22 | `test_ac22_trigger_once_row_identity_and_redacted_payload` | same |
| AC-23 | `test_ac23_accept_region_adds_element_after_a11y_and_in_suite` | same |
| AC-24 | `test_ac24_rejections_leave_page_unchanged` | same |
| AC-25 | `test_ac25_model_reply_is_data` | same |
| AC-26 | `test_ac26_failure_outcomes_one_row_no_raise` | same |
| AC-27 | `test_ac27_zero_leak_scan_assist` | same |

Reused existing coverage declared in `qa/acceptance-map.json` (F-086/F-087/F-088/F-123
must stay green; AC-21 requires it and cross-checks the same seams):
`test_f086_ac1/ac2/ac3/ac5/ac6/ac7` (policy/budget/settings), `test_f087_ac9/ac11/ac13`
(redaction / no-image persistence / pre-call order), `test_f088_ac17/ac19/ac20`
(healing/diff, model reply as data, end-to-end trace contract), `test_ac19_*` in
`test_target_desktop_scan.py` (F-123 frozen result shape / no new deps).

### What each oracle pins (falsifiable observations)

- **AC-21** — constants `SCAN_ASSIST_STEP_NO=1`, `MAX_REGIONS_PER_REPLY=20`,
  `MAX_LABEL_CHARS=80`, `NOT_APPLICABLE`, `NAME_SOURCE=SOURCE="vision_assist"`,
  `REJECT_REASONS` (7 closed reasons), `new_scan_run_id` shape `scan:<profile>:<12hex>`;
  trigger predicate `has_unnamed_interactive_node` (true only for enabled/clickable/blank-name/area>0);
  default `vision.enabled=false` and missing store ⇒ `VISION_DISABLED`, 0 capture, 0 outbound,
  0 `vision_traces` rows; desktop hook with a default-disabled assist produces the identical
  `site_hash`/counts/SiteModel as a pure-a11y scan; frozen surfaces (schema v10,
  `targets.enabled` + 6 vision keys, 3 runtime deps). The baseline pure-a11y scan runs on the
  real on-disk `scan_desktop_app` + fake core + real temp SQLite before the missing seam is hit
  (it passed in this run — the fixture is valid).
- **AC-22** — one triggering state ⇒ exactly 1 capture, 1 adapter call, 1 trace row with
  `run_id=scan:<profile>:<12hex>`, `case_id=page url`, `step_no=1`, `redacted=1`, `image_hash`
  = sha256 of the bytes actually sent; summary keys contract; outbound text has masked
  a11y + no raw HTML/bounds coordinates; outbound image is a redacted PNG (password box
  black, differs from raw); a state with no unnamed interactive node ⇒ `NOT_APPLICABLE`,
  0 capture/0 call/0 rows; android-shaped envelope also triggers.
- **AC-23** — accepted region ⇒ one `AssistedElement` with `page_url/ref/role/name_source/
  source/review_flag/bbox_px` (`[x,y,w,h]` desktop), `ordinal == len(a11y)`, masked label
  ≤ 80 chars, locator ladder `role > label > testid > id > css`; desktop hook adds it after
  the page's a11y elements, `element_count` = a11y + 1, `review_flag` set, persisted in
  SiteModel, recorded in `hooked.vision_assist.outcomes[url]="RESOLVED"`, and present in the
  generated page-object artifacts; android-shaped envelope accepts corner bounds `[l,t,r,b]`.
- **AC-24** — each closed rejection reason (`invalid_bbox` incl. zero width, `empty_label`,
  `html_label`, `hit_test_empty`, `hit_test_ambiguous`, `name_present`, `duplicate_target`)
  yields `REJECTED`/rejected entry, no elements, one `REJECTED` trace row; duplicate
  target first-wins; 25 regions truncated to `MAX_REGIONS_PER_REPLY=20`; mixed reply keeps
  only the valid element and never mutates the envelope or the a11y list.
- **AC-25** — extra `selector/html/action/role` keys are data (envelope role kept, ladder
  intact); prose-wrapped JSON, broken JSON, instruction-shaped text and HTML-wrapped JSON are
  `REJECTED` (never repaired, one closed-outcome row); a reply carrying `"settings":
  {"vision.enabled": false}` changes no setting, creates no schema table, leaves no
  `%healing%` rows.
- **AC-26** — one typed outcome per failure with exactly one trace row and no exception:
  `MODEL_UNAVAILABLE`, `BUDGET_EXHAUSTED` (seeded step-budget row), `CIRCUIT_OPEN` (seeded
  failure with `close_after_fail=1`), `CAPTURE_FAILED` (raising capture), `REDACTION_FAILED`
  (out-of-viewport sensitive box), `IMAGE_TOO_LARGE` (`max_image_bytes=1`), `ADAPTER_ERROR`
  (exhausted adapter), hostile reply (no escape; `GUARD_ERROR` carries `image_hash=None`),
  kill switch = 0 rows; desktop hook with a failing assist still returns the 2-page/2-element
  a11y scan, `error_count=0`, no assisted element, one `CAPTURE_FAILED` row, summary
  recorded in the result aggregate.
- **AC-27** — secret fixture in a11y names, envelope, reply label and a password box: raw
  needles absent from outbound messages, summary, assisted element, `caplog` output, every
  DB cell, the hooked SiteModel and every generated artifact; only `image_hash` persisted,
  no `data:image/png;base64,` and no base64 slice of the sent image anywhere; no
  `knowledges` import in the module source.

## 3. Executed evidence (this revision, shared worktree)

Working directory: `services/agent-orchestrator`

1. Oracle suite (expected RED):
   `python -m pytest tests/test/test_vision_scan_assist.py -q`
   → **7 failed, 7 total** (exit 1), collection OK (0 collection errors), 0.98s.
   Every failure is the single expected-red cause:
   `app.vision.scan_assist is not importable yet (expected-red pre-implementation):
   No module named 'app.vision.scan_assist'` (raised via `pytest.fail` from `_scan_assist()`).
   In AC-21 the baseline pure-a11y scan on the on-disk F-123 seam + real temp SQLite
   executed and passed its assertions (`page_count==2`, `element_count==2`,
   `error_count==0`) before the missing `app.vision.scan_assist` import was reached.
   Runner receipt: `run_call_00_Zgsc785sTfa557s5v6ZO8100`.
2. Lint: `python -m ruff check tests`
   → **All checks passed!** (exit 0, 0 violations; new file included in `tests`).
3. Static diagnostics on the new oracle file (Pyright via editor): 7 diagnostics, all on
   the intended RED seams — `No parameter named "vision_assist"` at the 4 hook call sites
   (lines 516, 736, 1105, 1208) and `Optional` subscript on the result aggregate/row lookups
   guarded by the `aggregate is not None` assert pattern (lines 745, 751, 1114). No syntax
   or import errors in the oracle itself.

### Red reasons (named, both accepted by WO-f124-oracles)

- **R1 (observed, all 7 tests):** `app.vision.scan_assist` does not exist yet
  (`services/agent-orchestrator/app/vision/scan_assist.py` missing; `app/vision/__init__.py`
  does not re-export it).
- **R2 (latent, surfaces once R1 clears):** the on-disk F-123
  `scan_desktop_app(conn=None, project_id="", profile_id="", *, core=None, repository=None,
  settings=None, enabled_reader=None, artifact_root=None, max_states=..., max_depth=...,
  max_errors=...)` has no `vision_assist` keyword; the oracle calls it with
  `vision_assist=...` (4 sites) and expects `DesktopScanResult.vision_assist` aggregate.
  These are the additive F-124 hook extensions, not oracle defects.

## 4. Assumptions and notes

- **assumption (signature divergence, design vs disk):** the design plan's sibling contract
  text writes `scan_desktop_app(project_id, profile_id, *, ...)` while the delivered F-123
  signature on disk is `scan_desktop_app(conn=None, project_id="", profile_id="", *, core=None,
  repository=None, settings=None, enabled_reader=None, artifact_root=None, max_states=...,
  max_depth=..., max_errors=...) -> DesktopScanResult(..., error_code=None)`. The oracle pins
  the **on-disk** signature (positional `conn`, keyword `project_id`/`profile_id`, `core=`,
  `settings=`, `artifact_root=`) and adds the additive `vision_assist=` keyword plus
  `DesktopScanResult.vision_assist` aggregate. Owner: F-124 developer / engineering-solution-designer
  can overturn.
- **assumption (desktop fixture):** desktop envelopes use `target_kind="desktop"`, `app_ref`
  set, bounds `[x,y,w,h]`; the fake F-123 core implements only the two methods the on-disk scan
  calls — `snapshot(project_id, profile_id=...)` and
  `act(snapshot_id, ref, {"type": "tap"|"launch", ...}, project_id=...)` — with one tap
  transition home→settings; all persistence through real temp SQLite
  (`open_connection`+`initialize_schema`+`migrate`, `Repository`, `SiteModelStore`,
  `SettingsStore`, `VisionTraceStore`); no device, no network.
- **assumption (guarded unverified keys):** the oracle reads the result aggregate and model
  elements through tolerant getters (`_get`, `_strategy`) so that an additive field naming
  detail (e.g. locator `strategy` key) does not produce a false red; the ladder values and
  business assertions themselves are strict. `GUARD_ERROR` is asserted via the design's
  "unexpected error ⇒ GUARD_ERROR, image_hash=None" rule only when that outcome is produced by
  a hostile reply object; a malformed-reply rejection may legitimately resolve to `REJECTED`
  instead.
- **note:** `qa/acceptance-map.json` is a top-level JSON array of
  `{ac_id, file, test_name}` entries (7 new oracles + 13 reused F-086/F-087/F-088/F-123
  tests), per the QA acceptance-map shape.
- **note:** only the three assigned paths were written
  (`tests/test/test_vision_scan_assist.py`, `qa/acceptance-map.json`,
  `qa/07-qa-report-w1.md`); no file under `services/agent-orchestrator/app/`, no
  `feature-brief.md`, no `_state.md`, no F-123 files were touched; no git commit was run.
