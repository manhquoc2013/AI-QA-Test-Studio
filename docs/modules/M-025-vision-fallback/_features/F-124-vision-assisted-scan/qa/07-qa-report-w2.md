---
feature: F-124-vision-assisted-scan
module: M-025-vision-fallback
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
validation-revision: be6304418e97061f659cf876edfa7ee154fa16e9
generated-at: 2026-12-23T10:15:00Z
inputs:
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/feature-brief.md (AC-21..AC-27)
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/design/00-design-plan.md (D1..D6)
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/07-qa-report-w1.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/qa/acceptance-map.json (21 entries)
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/dev/05-dev-w1-F-124-vision-assisted-scan.md
  - docs/modules/M-025-vision-fallback/_features/F-124-vision-assisted-scan/reviewer/08-review-report.md
  - services/agent-orchestrator/app/vision/scan_assist.py
  - services/agent-orchestrator/app/vision/__init__.py
  - services/agent-orchestrator/app/targets/desktop.py
  - services/agent-orchestrator/tests/test/test_vision_scan_assist.py
  - docs/intel/_intake/TRI-1797929801218-4563.json
---

# F-124 — QA Wave 2 (engineering-qa-engineer-wave-2) — Verification Battery

Work order `WO-f124-verify`. Verification battery executed against the delivered F-124 build
at validation revision `be6304418e97061f659cf876edfa7ee154fa16e9` (`HEAD` moved during the
run to `4b4babbe` via other lanes' docs commits; `git diff <candidate> --` over
`app/vision/`, `app/targets/desktop.py`, the oracle test, `app/storage/migrations.py`,
`app/settings/registry.py` is empty, so the executed bytes equal the candidate revision).

## 1. Verdict

**Pass** — every F-124 oracle (8/8) and every reused F-086/F-087/F-088 suite (21/21) is
green on the handed-over revision, `test_target_desktop_scan.py` is 7/7 green, ruff is
clean, `check_layers.py` is OK, and the frozen surfaces hold (`SCHEMA_VERSION == 10`, no
IPC/registry/V2_KINDS/Rust change). The reviewer blocker `VISION_ENVELOPE_REDACTION_DROPPED`
is closed by the delivered fix and its new AC-27 oracle
`test_ac27_envelope_only_redaction_raw_capture_seam`.

## 2. Executed receipts

All commands executed fresh in this stage; cwd as stated.

| # | Command (cwd) | Result | Exit |
|---|---|---|---|
| R1 | `python -m pytest tests/test/test_vision_scan_assist.py -q` (`services/agent-orchestrator`) | **8 passed** in 5.95s (8 total, 0 failed) | 0 |
| R2 | `python -m pytest tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py -q` (`services/agent-orchestrator`) | **21 passed** in 5.77s (21 total, 0 failed) | 0 |
| R3 | `python -m pytest tests/test/test_target_desktop_scan.py -q` (`services/agent-orchestrator`) | **7 passed** in 3.36s (7 total, 0 failed) | 0 |
| R4 | `python -m ruff check app tests` (`services/agent-orchestrator`) | `All checks passed!` (0 violations) | 0 |
| R5 | `python scripts/check_layers.py` (repo root) | `check_layers: OK — 235 file(s) scanned, imports clean` | 0 |

Receipts R1–R3 ran against the revision pinned in frontmatter; R4/R5 ran in the same pass.
`scripts/test-all.ps1` (the full-repo gate named in the WO) was **not** executed by this
seat: it is the orchestrator's whole-project gate across all lanes in the shared worktree
and the dispatch-scoped battery above covers F-124. See §5 gap.

### Frozen surface checks

- `SCHEMA_VERSION == 10`: `services/agent-orchestrator/app/storage/migrations.py:39` =
  `SCHEMA_VERSION = 10`, and the AC-21 oracle asserts it at
  `tests/test/test_vision_scan_assist.py:539` (green in R1).
- Setting keys: oracle asserts `targets.enabled` + the 6 existing `vision.*` keys
  (`test_vision_scan_assist.py:540-542`); `app/settings/registry.py` has 0 `vision` matches
  and no diff against the candidate.
- `V2_KINDS` unchanged (`app/evidence/store.py:127` = `("screenshot", "trace", "video", "log")`),
  `ipc.schema.json`, `crates/**` and `app/storage/migrations.py` not in the F-124 change set
  (`git diff --name-only be6304418` over those paths is empty; last commit touching
  migrations/registry/ipc.schema is prior to F-124).

## 3. AC → verification table (AC-21..AC-27)

`qa/acceptance-map.json` (21 entries; unchanged this wave) maps each AC to its F-124 oracle
plus reused F-086/F-087/F-088/F-123 tests. All mapped files executed green in R1–R3.

| AC | F-124 oracle (in `tests/test/test_vision_scan_assist.py`, green in R1) | Reused coverage (green in R2/R3) | Verdict |
|---|---|---|---|
| AC-21 | `test_ac21_disabled_no_capture_no_row_same_model` | `test_f086_ac1`, `test_f086_ac2`, `test_f086_ac6`, `test_f087_ac11`, `test_f088_ac20`, `test_ac19_frozen_contracts_result_shape_no_new_deps_offline_and_secret_masking` | **PASS** |
| AC-22 | `test_ac22_trigger_once_row_identity_and_redacted_payload` | `test_f086_ac3_budget_step_run_and_live_ceiling_change`, `test_f087_ac9_redaction_pixels_text_mask_leak_scan_and_fail_closed` | **PASS** |
| AC-23 | `test_ac23_accept_region_adds_element_after_a11y_and_in_suite` | — | **PASS** |
| AC-24 | `test_ac24_rejections_leave_page_unchanged` | — | **PASS** |
| AC-25 | `test_ac25_model_reply_is_data` | `test_f088_ac19_model_output_is_data_not_authority_and_raw_html_rejected`, `test_f088_ac17_no_healing_patches_no_diff_no_source_change` | **PASS** |
| AC-26 | `test_ac26_failure_outcomes_one_row_no_raise` | `test_f086_ac7_missing_binding_and_internal_errors_fail_closed_without_raising`, `test_f086_ac5_ladder_kill_switch_and_fail_closed_settings` | **PASS** |
| AC-27 | `test_ac27_zero_leak_scan_assist`, `test_ac27_envelope_only_redaction_raw_capture_seam` | `test_f087_ac13_pre_call_order_mask_compress_budget_gate_then_adapter` | **PASS** |

Notes per AC:
- **AC-21**: default `vision.enabled=false` / empty binding / broken store ⇒ `VISION_DISABLED`,
  0 capture, 0 outbound, 0 rows; default-disabled desktop hook yields identical
  `site_hash`/counts/SiteModel body; schema v10, 3 runtime deps, shipped setting keys asserted.
- **AC-22**: exactly 1 capture/1 call/1 trace row with `run_id`/`case_id`/`step_no=1`,
  `redacted=1`, `image_hash` = sha256 of sent bytes; outbound payload PNG redacted, masked
  a11y summary, no raw HTML/bounds; android-shaped envelope triggers.
- **AC-23**: accepted region adds one `AssistedElement` after a11y (`ref`, `role`, masked
  label ≤ 80, `name_source="vision_assist"`, `review_flag=true`, locators, `bbox_px`),
  persisted to SiteModel and emitted in generated suite.
- **AC-24**: all 7 closed rejection reasons + duplicate-target first-wins + 20-region cap;
  named nodes untouched; page a11y unchanged on full rejection.
- **AC-25**: strict JSON/regions-only data; selector/HTML/prose/instruction broken replies
  are data, never authority; 0 `healing_patches`/diff/settings change; no exception escapes.
- **AC-26**: each of budget/circuit/model/capture/redact/image-too-large/adapter/guard yields
  exactly 1 typed-outcome row, 0 elements, no raise, scan completes a11y-equivalent; kill
  switch 0 rows; failing assist hook still returns the 2-page a11y scan.
- **AC-27**: raw secret needles absent from outbound, summary, assisted element, logs, DB
  cells, SiteModel and generated artifacts; only `image_hash` persisted; no `knowledges`
  import (`test_vision_scan_assist.py:1239-1242`); envelope-only redaction for `RawCapture`
  seams covered by the new oracle (reviewer blocker closure).

## 4. Cross-lane notes

- **F-123 oracle relaxation:** `tests/test/test_target_desktop_scan.py:783` previously
  asserted `"app.vision" not in source`; that F-123-owned assertion was relaxed in the
  F-123 lane (F-123 brief AC-18(c)/AC-19 amended). On this revision `test_target_desktop_scan.py`
  runs **7 passed** (R3); no F-123 file was edited by this seat. AC-16/AC-18 relocation
  oracles remain F-123-owned.
- **Shared worktree:** other lanes committed docs (`HEAD` `4b4babbe`, previously the
  candidate `be6304418`) during this run; no F-124 source, test or frozen file changed.

## 5. Residual risks / gaps

- **Gap (test-all.ps1):** `powershell -NoProfile -File scripts/test-all.ps1` was not run in
  this stage (whole-repo gate across all lanes; belongs to the orchestrator's typed project
  gate). F-124's scope is covered by R1–R5; the orchestrator should record the project gate
  receipt separately.
- **Residual risk (non-blocking reviewer suggestions, dev left as-is):**
  `app/vision/scan_assist.py:361-371` locator `unique` counts same role+name only against
  a11y elements (two assisted elements with identical role+name both report unique on the
  role rung); `scan_assist.py:437` `_insert` return value unchecked on
  refusal/capture/adapter failure branches (a failed trace insert there yields no row and no
  `GUARD_ERROR trace_insert_failed`). Owner: code-reviewer release-note recommendations /
  backend-developer.
- **Residual risk (design R2/R3):** persisted page-level assist summary is only in-memory
  (`DesktopScanResult.vision_assist`); persisted evidence is the `elements` row +
  `vision_traces` row (a stored summary needs an M-010/migration change, owner: product
  owner / M-010). `source`/`bbox_px` on assisted elements are not persisted; label truncation
  at 80 chars has no ellipsis. Android-parity hook is proven at the seam with android-shaped
  envelopes only (F-122 scan hook still open, OD-2).
- **Scope:** only `qa/07-qa-report-w2.md` was written this stage; `qa/acceptance-map.json`,
  `app/**`, oracle tests, F-123 files, `feature-brief.md` and `_state.md` were not edited;
  no git commit was run.
