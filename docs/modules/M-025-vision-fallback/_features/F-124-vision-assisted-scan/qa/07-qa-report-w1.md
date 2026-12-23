---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
generated-at: 2026-12-23T04:05:00Z
inputs:
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/ba/00-lean-spec.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/design/00-design-plan.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/dev/05-dev-w1-F-124-vision-assisted-scan.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/acceptance-map.json
  - services/agent-orchestrator/tests/test/test_vision_scan_assist.py
  - services/agent-orchestrator/app/vision/scan_assist.py
  - services/agent-orchestrator/app/targets/desktop.py
  - services/agent-orchestrator/tests/test/vision_oracle_support.py
---

# F-124 — QA Wave 1 (engineering-qa-engineer-wave-1) — Acceptance Oracle

Work order: `WO-f124-oracles` (test-first oracle) + oracle rework round 1 after dev
wave 1. The acceptance oracle encodes AC-21..AC-27 against the design plan's
`#seams-and-contracts` NEW contracts (`app.vision.scan_assist`, additively re-exported
from `app.vision`) and the desktop hook contract
`app.targets.desktop.scan_desktop_app(..., vision_assist=...)`.

## 1. Verdict

**Pass** — the 7 named oracles (AC-21..AC-27) are authored, mapped, and execute green on
the delivered build (`7 passed, 7 total`, exit 0); `python -m ruff check tests` is clean
(exit 0). Test-first RED at authoring was expected and recorded below; the rework round
fixed the 4+1 oracle defects reported by dev wave 1 without touching `app/**`.

## 2. AC → oracle map

| AC | Oracle (exact test name) | File | Final result |
|---|---|---|---|
| AC-21 | `test_ac21_disabled_no_capture_no_row_same_model` | `services/agent-orchestrator/tests/test/test_vision_scan_assist.py` | PASS |
| AC-22 | `test_ac22_trigger_once_row_identity_and_redacted_payload` | same | PASS |
| AC-23 | `test_ac23_accept_region_adds_element_after_a11y_and_in_suite` | same | PASS |
| AC-24 | `test_ac24_rejections_leave_page_unchanged` | same | PASS |
| AC-25 | `test_ac25_model_reply_is_data` | same | PASS |
| AC-26 | `test_ac26_failure_outcomes_one_row_no_raise` | same | PASS |
| AC-27 | `test_ac27_zero_leak_scan_assist` | same | PASS |

`qa/acceptance-map.json` is a top-level JSON array of `{ac_id, file, test_name}` entries:
the 7 new oracles above + 13 reused existing tests that AC-21/AC-22/AC-25/AC-26/AC-27
require to stay green — `test_f086_ac1/ac2/ac3/ac5/ac6/ac7` (policy/budget/settings),
`test_f087_ac9/ac11/ac13` (redaction / no-image persistence / pre-call order),
`test_f088_ac17/ac19/ac20` (healing/diff, model reply as data, end-to-end trace
contract), `test_ac19_*` in `test_target_desktop_scan.py` (F-123 frozen result shape /
no new deps). Map unchanged in the rework round (no test names changed).

### Fixtures and seams used by the oracles (no device, no network)

- Envelopes: desktop fixture `_desktop_envelopes()` (home: window + named "Settings"
  button + unnamed enabled clickable icon button `[10,20,80,40]`; settings: window +
  "About" button), plus android-shaped `_android_envelope()` (`target_kind="android"`,
  `device_ref="emulator-5554"`, corner bounds `[l,t,r,b]` `[10,20,90,60]`).
- Desktop hook exercised via a fake F-123 core (`_FakeDesktopCore`, implementing
  `snapshot(project_id, profile_id=...)` and `act(snapshot_id, ref, {"type": "tap"|"launch",
  ...}, project_id=...)` with one home→settings tap transition) + real temp SQLite
  (`open_connection` + `initialize_schema` + `migrate`, `Repository`, `SiteModelStore`,
  `SettingsStore`, `VisionTraceStore`) + `artifact_root` under `tmp_path`.
- Vision seams: `_Capture` returning `RawCapture(png, ScreenMeta(viewport=(300,200),
  elements=...))` with `make_png(300,200)` fixture PNGs, `_BrokenCapture` (always raises),
  `_ExplodingClient`/`_ExplodingReply` (hostile reply object), `ScriptedLLM` from
  `app.llm.adapter`; `secret_fixture()` / `raw_secret_needles()` / `scan_conn_for()` /
  `text_part()` / `image_part()` / `png_decode()` from `vision_oracle_support.py`.
- **assumption (on-disk F-123 signature):** the design's contract text writes
  `scan_desktop_app(project_id, profile_id, *, ...)`; the delivered F-123 signature is
  `scan_desktop_app(conn=None, project_id="", profile_id="", *, core=None, repository=None,
  settings=None, enabled_reader=None, artifact_root=None, max_states=..., max_depth=...,
  max_errors=...)`. The oracle pins the **on-disk** signature plus the additive
  `vision_assist=` keyword and `DesktopScanResult.vision_assist` aggregate. Owner:
  F-124 developer / engineering-solution-designer can overturn.
- **assumption (trigger + identity):** trigger = at least one node enabled + clickable +
  blank name + `bounds_px` area > 0; trace identity `run_id = scan:<profile>:<12hex>`,
  `case_id = page key`, `step_no = 1` (design BR-3/OD-3, D5). Grounding accepts only a
  region whose `bbox_norm` centre hit-tests exactly one enabled interactive snapshot node
  with a blank accessible name (D3/D4).

### What each oracle asserts (falsifiable observations)

- **AC-21** — constants `SCAN_ASSIST_STEP_NO=1`, `MAX_REGIONS_PER_REPLY=20`,
  `MAX_LABEL_CHARS=80`, `NOT_APPLICABLE`, `NAME_SOURCE=SOURCE="vision_assist"`,
  `REJECT_REASONS` (7 closed reasons), `new_scan_run_id` shape; trigger predicate true
  only for enabled/clickable/blank-name/area>0; default `vision.enabled=false` and missing
  store ⇒ `VISION_DISABLED`, 0 capture, 0 outbound, 0 `vision_traces` rows; desktop hook
  with a default-disabled assist yields the same `site_hash`, page/element/flow/case
  counts and SiteModel body as a pure-a11y scan; frozen surfaces (schema v10,
  `targets.enabled` + 6 vision keys, 3 runtime deps).
- **AC-22** — one triggering state ⇒ exactly 1 capture, 1 adapter call, 1 trace row with
  `run_id`/`case_id`/`step_no=1`, `redacted=1`, `image_hash` = sha256 of the bytes sent;
  summary key contract; outbound text has masked a11y and no raw HTML/bounds coordinates;
  outbound image is a redacted PNG (password box black, differs from raw); a state with
  no unnamed interactive node ⇒ `NOT_APPLICABLE`, 0 capture/0 call/0 rows; android
  envelope triggers.
- **AC-23** — accepted region ⇒ one `AssistedElement` (`page_url`, `ref`, `role`,
  `name_source`, `source`, `review_flag`, `bbox_px` desktop `[x,y,w,h]`, `ordinal ==
  len(a11y)`, masked label ≤ 80 chars, locator ladder `role > label > testid > id > css`);
  desktop hook appends it after the page's a11y elements (`element_count` = a11y + 1),
  persists it in SiteModel, records `hooked.vision_assist.outcomes[url]="RESOLVED"`, and
  emits it in the generated page-object artifacts; android envelope accepts corner bounds
  `[l,t,r,b]`.
- **AC-24** — each closed rejection reason (`invalid_bbox` incl. zero width, `empty_label`,
  `html_label`, `hit_test_empty`, `hit_test_ambiguous`, `name_present`, `duplicate_target`)
  ⇒ rejected entry, no elements, one `REJECTED` trace row; duplicate target first-wins; 25
  regions truncated to 20; mixed reply keeps only the valid element and never mutates the
  envelope or a11y list.
- **AC-25** — extra `selector/html/action/role` keys are data (envelope role kept, ladder
  intact); prose-wrapped JSON, broken JSON, instruction-shaped text and HTML-wrapped JSON
  ⇒ `REJECTED` (never repaired, one closed-outcome row); a reply carrying `"settings":
  {"vision.enabled": false}` changes no setting, creates no schema object, leaves no
  `%healing%` rows.
- **AC-26** — one typed outcome per failure with exactly one trace row and no exception:
  `MODEL_UNAVAILABLE`, `BUDGET_EXHAUSTED` (seeded step-budget row), `CIRCUIT_OPEN`
  (seeded failure with `close_after_fail=1`), `CAPTURE_FAILED` (raising capture),
  `REDACTION_FAILED` (out-of-viewport sensitive box), `IMAGE_TOO_LARGE`
  (`max_image_bytes=1`), `ADAPTER_ERROR` (exhausted adapter), hostile reply (no escape;
  `GUARD_ERROR` carries `image_hash=None`), kill switch = 0 rows; desktop hook with a
  failing assist still returns the 2-page/2-element a11y scan with `error_count=0`, no
  assisted element, one `CAPTURE_FAILED` row, and the summary aggregate.
- **AC-27** — keyed secret fixture in a11y name, window node name, reply label and a
  password box: raw needles absent from outbound messages, summary, assisted element,
  `caplog` output, every DB cell, the hooked SiteModel and every generated artifact; only
  `image_hash` persisted; no `data:image/png;base64,` and no base64 slice of the sent
  image anywhere; no `knowledges` import in the module source.

## 3. Executed evidence

Working directory: `services/agent-orchestrator` (shared worktree).

### Final run on the delivered build (fresh receipts, this round)

1. `python -m pytest tests/test/test_vision_scan_assist.py -q`
   → **7 passed, 7 total** (exit 0, 3.61s), 0 failures, 0 collection errors.
   Runner receipt: `run_call_00_xLlWfiZEBdhuHIaPn5ke7822`.
2. `python -m ruff check tests`
   → **All checks passed!** (exit 0, 0 violations; new file included in `tests`).

### Test-first RED at authoring (before dev wave 1)

`python -m pytest tests/test/test_vision_scan_assist.py -q`
→ **7 failed, 7 total** (exit 1, 0.98s), no syntax/collection errors; every failure was
`No module named 'app.vision.scan_assist'` (raised via `pytest.fail` in `_scan_assist()`).
Receipt: `run_call_00_Zgsc785sTfa557s5v6ZO8100`. Latent second red: the then-on-disk
F-123 `scan_desktop_app` lacked the `vision_assist` keyword (4 call sites). In AC-21 the
baseline pure-a11y scan on the on-disk F-123 seam + real temp SQLite executed and passed
its assertions (`page_count==2`, `element_count==2`, `error_count==0`) before the missing
module was reached. `python -m ruff check tests` was clean at authoring too.

### Rework round 1 (oracle-only fixes after dev wave 1 receipt `run_call_00_ET_vjKvrr5AMSW5fhZiDIUN4505`: 3 passed / 4 failed)

Only `tests/test/test_vision_scan_assist.py` was edited; the app side was design-faithful
and untouched. Defects fixed:

1. **AC-21** — `SiteModelStore.latest()` JSON was compared including `created_at`
   (`03:38:19.075132Z` vs `03:38:19.432517Z`) across two independent saves, so it could
   never be equal. Added `_model_snapshot(conn)` which drops `created_at`/`updated_at`/
   `saved_at` before the JSON compare; `site_hash`, counts, pages, elements and flows are
   still compared in full.
2. **AC-22 / AC-23 / AC-27** — `secret_text = " ".join(fix.values())` embedded the bare
   `fix["password"]` with no key context; `SecretMasker.mask` / `mask_vision_text` only
   mask keyed secrets. Changed to `secret_text = fix["text"]` (keyed context covering every
   needle).
3. **AC-26** — `attempt("adapter", ...)` passed no capture seam; design D4/OD-1 pins
   missing capture ⇒ `CAPTURE_FAILED` before the adapter runs. Added
   `capture=_Capture(make_png(300, 200))`. On the first re-run the same-class gap appeared in
   the hostile-reply `attempt("guard", ...)` call (`CAPTURE_FAILED`,
   `reason='capture_missing'`); that attempt now also passes a capture seam.
4. **AC-27 hook** — `_FakeDesktopCore.act` matches transitions on `(state, node["name"])`;
   mutating the tapped `"Settings"` node name to `"Settings " + secret_text` broke the
   home→settings transition (`page_count` stayed 1). The secret now lives on the non-tapped
   window node (`nodes[0]`, `"Vision Home " + secret_text`) and the a11y summary uses the
   same window node, so the transition fires (`page_count == 2`).

Rework receipts: first re-run `6 passed, 1 failed` (the AC-26 `guard` attempt above),
receipt `run_call_00_Njqb3Ix5l6eEiI7TYru68210`; after that fix `7 passed, 7 total`, receipt
`run_call_00_93nlb6tAMdiogouRtJCG4677`; and the fresh re-run recorded in §3 above,
receipt `run_call_00_xLlWfiZEBdhuHIaPn5ke7822`. Ruff clean after each edit.

## 4. Cross-lane item and notes

- **Cross-lane (F-123, not edited here):** the F-123 AC-19 oracle assertion at
  `services/agent-orchestrator/tests/test/test_target_desktop_scan.py:783`
  (`"app.vision" not in inspect.getsource(app.targets.desktop)`) contradicts the F-124
  desktop hook (design D6). It is being relaxed by the F-123 lane (F-123 brief AC-18(c)/
  AC-19 already amended). This seat did not edit any F-123 file. Per the dev-wave receipt
  `run_call_00_kcnSExdDv9gSavaAorgQ1542`, the remaining `test_target_desktop_scan.py`
  failures (AC-19 above; AC-16/AC-18 relocation-snapshot assertions) are F-123-lane owned.
- **note:** no deviation from the acceptance map; all 7 ACs map to the named oracles and
  reused coverage is declared in `qa/acceptance-map.json` (unchanged this round).
- **note:** only `services/agent-orchestrator/tests/test/test_vision_scan_assist.py` and
  this report were written/edited by this seat; no `app/**`, `feature-brief.md`,
  `_state.md`, or F-123 files were touched; no git commit was run.
