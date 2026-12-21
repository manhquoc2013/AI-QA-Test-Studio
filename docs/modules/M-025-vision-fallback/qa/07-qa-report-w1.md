---
module-id: M-025
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
verdict: Pass
generated-at: 2026-12-21T12:45:00Z
acceptance-map: docs/modules/M-025-vision-fallback/qa/acceptance-map.json
oracle-corrections: OA-1..OA-5
sources:
  - docs/modules/M-025-vision-fallback/ba/00-lean-spec.md
  - docs/modules/M-025-vision-fallback/_features/F-086-vision-policy-budget/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-087-redacted-capture-multimodal/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-088-vision-grounding-guard/feature-brief.md
  - docs/modules/M-025-vision-fallback/module-brief.md
  - docs/modules/M-025-vision-fallback/design/00-design-plan.md
  - docs/modules/M-025-vision-fallback/dev/05-dev-w1-vision-fallback.md
  - docs/adr/ADR-019-vision-image-exception.md
  - docs/adr/ADR-020-pre-call-order.md
---

# M-025 Vision Locator Fallback — QA Wave 1 (acceptance oracle)

## Verdict

**Pass** — fresh wave-1 report after the orchestrator archived the prior signed copy. The
20 acceptance oracles (one exact test per AC-1..AC-20) plus 1 supporting oracle are authored,
corrected during the developer wave (OA-1..OA-5, oracle-side only, no assertion weakened), and
**all pass on the current working tree**: 21 passed / 21 total, exit 0. `qa/acceptance-map.json`
has 20 rows `F-086-AC-1`..`F-088-AC-20`, every row `status: pass`, bound to exact test
names/files. No production source, `_state.md`, `docs/intel/**`, M-023 or M-024 was edited by
this seat.

## Artifacts

- `docs/modules/M-025-vision-fallback/qa/acceptance-map.json` — 20 rows, one per AC (`status: pass`).
- `services/agent-orchestrator/tests/test/test_vision_policy_budget.py` — F-086 AC-1..AC-7
  (+ supporting `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors`).
- `services/agent-orchestrator/tests/test/test_vision_redacted_capture.py` — AC-8, AC-10, AC-12, AC-13.
- `services/agent-orchestrator/tests/test/test_vision_zero_leak.py` — AC-9, AC-11 (pixel oracle + DB leak-scan).
- `services/agent-orchestrator/tests/test/test_vision_grounding_guard.py` — AC-14..AC-20.
- `services/agent-orchestrator/tests/test/vision_oracle_support.py` — shared helpers (stdlib PNG codec,
  temp v7 DB/app, settings client, symbol discovery, runtime-built secret/PII fixture).

## Acceptance-map coverage (verified against test files this attempt)

| Feature | ACs | Test file |
|---|---|---|
| F-086 Vision Policy & Budget | AC-1..AC-7 | `test_vision_policy_budget.py` (7 tests + 1 supporting) |
| F-087 Redacted Capture & Multimodal | AC-8, AC-10, AC-12, AC-13 | `test_vision_redacted_capture.py` (4) |
| F-087 Redaction & Zero-Leak | AC-9, AC-11 | `test_vision_zero_leak.py` (2) |
| F-088 Vision Grounding Guard | AC-14..AC-20 | `test_vision_grounding_guard.py` (7) |

Grep of `^def test_` across the four oracle files returns exactly the 20 AC test names declared
in the map plus the supporting oracle; all map rows are `status: pass` and the paths/names match.

## Oracle contract pinned for implementation (OD defaults; landed by developer wave)

Package **`app.vision`** exporting:

- `VISION_SETTING_KEYS` — 6 `SettingKey` rows merged into `app.api.server.SHIPPED_SETTING_KEYS`:
  `vision.enabled` bool False; `vision.max_calls_per_step` int 1; `vision.max_calls_per_run` int 5;
  `vision.max_image_bytes` int 262144; `vision.close_after_fail` int 2; `vision.model_binding`
  string "". Non-secret; negative ints → 422 `out_of_range`, wrong type → 422 `invalid_type` with
  0 `app_settings`/audit rows; bare `create_app()` keeps `DEFAULT_SETTING_KEYS == ()`.
- `OUTCOMES` closed tuple: `RESOLVED, REJECTED, BUDGET_EXHAUSTED, CIRCUIT_OPEN, CAPTURE_FAILED,
  REDACTION_FAILED, IMAGE_TOO_LARGE, MODEL_UNAVAILABLE, ADAPTER_ERROR, GUARD_ERROR`; failure group
  `CAPTURE_FAILED, REDACTION_FAILED, IMAGE_TOO_LARGE, ADAPTER_ERROR, GUARD_ERROR`; `RESOLVED`/
  `REJECTED` reset the consecutive counter.
- `VisionPolicy(connection, settings).evaluate(project_id=..., run_id=..., case_id=..., step_no=...)`
  → decision `.allowed`/`.code` in `OK | VISION_DISABLED | MODEL_UNAVAILABLE | BUDGET_EXHAUSTED |
  CIRCUIT_OPEN`. Order: enabled (missing/non-bool/read error ⇒ `VISION_DISABLED`, 0 rows) →
  non-empty `model_binding` (else `MODEL_UNAVAILABLE`, 1 row) → budget counted from
  `vision_traces` call rows (refusal rows never consume budget) → circuit from consecutive
  failure-group rows in the run. Refusal rows carry `image_hash` NULL and `redacted = 1`.
- `resolve_locator(a11y_matches, vision=callable)` → `.source` (`a11y|vision|none`), `.selector`,
  `.candidate`; unique a11y match never calls `vision`.
- `capture_redacted(capture, *, elements=(), text="", max_image_bytes=262144, viewport=(w,h))`
  → `CapturedImage` (`.data` PNG bytes, `.mime`, `.width`, `.height`, `.sha256`, `.redacted`).
  `elements`: `{"bbox": [x,y,w,h] px, "kind": "password"|"sensitive_input"|"pii_text"}`;
  out-of-bounds sensitive bbox ⇒ fail-closed `REDACTION_FAILED` (0 outbound bytes, trace
  `redacted=0`, `image_hash` NULL). PNG-in ⇒ PNG-out; deterministic downscale ≤ cap; impossible
  cap ⇒ `IMAGE_TOO_LARGE`; corrupt bytes ⇒ `CAPTURE_FAILED`.
- `GroundingGuard(hit_test=callable(x_px, y_px), viewport=(w,h)).evaluate(response,
  expected_role=..., expected_name=...)` → verdict (`outcome` `RESOLVED|REJECTED`, `reason`,
  `candidate`). JSON `bbox_norm` only, centre → pixel hit-test (unique element), candidate
  validated through `app.browser.self_healing.selector_matches`; raw HTML/DOM selector rejected;
  extra model fields/instructions ignored and never echoed.
- `run_vision_fallback(connection, settings, *, project_id, run_id, case_id, step_no, capture,
  elements=(), text="", system="", viewport, expected_role, expected_name, hit_test, client,
  provider, model, compressor=None, budget_gate=None)` → `.outcome`, `.reason`, `.image_hash`,
  `.redacted`, `.candidate`, `.payload`, `.trace_id`. One `vision_traces` row per attempt that
  passed the enabled gate, 0 rows when disabled. Order per ADR-020: mask (SecretMasker + PII) →
  optional `compressor(str)->str` on the text part → optional `budget_gate(messages)->bool` →
  `client.chat(messages=..., model=...)`. Never writes `healing_patches`, returns no diff,
  persists no images/DOM.
- `app.llm.adapter.build_vision_messages(text=..., image=bytes, system="", mime="image/png")` →
  messages whose user content is `[{"type":"text","text": masked},
  {"type":"image_url","image_url":{"url":"data:image/png;base64,..."}}]`; `mask_value` leaves the
  data URI byte-intact; text-only `complete()`/`chat()` payloads unchanged; raw HTML/DOM refused
  or stripped; `ScriptedLLM.chat_calls` records the content-list.

## Assumptions (OD defaults)

- `assumption:` package `app.vision` symbol names above (lean-spec OD-1 default); tests resolve
  symbols from `app.vision` root or its submodules.
- `assumption:` `vision.model_binding` string resolves the model; trace `model` equals the model
  passed to `client.chat` (provider supplied by caller).
- `assumption:` PNG output for PNG input (stdlib-only encoder) so the pixel oracle can decode
  redaction regions; JPEG input not asserted by the pixel oracle.
- `assumption:` `MODEL_UNAVAILABLE` writes one trace row; `VISION_DISABLED` writes none.
- `assumption:` the "budget gate" in AC-13 is the caller's payload gate evaluated after
  mask+compression, distinct from the F-086 pre-capture call-budget gate.
- `assumption:` raw DOM tags inside screen text are stripped (developer chose strip over refuse;
  AC-8 permits "refused or stripped" and AC-19 requires RESOLVED for text containing `<div>`).

## Oracle corrections applied during the developer wave (OA-1..OA-5)

Oracle-side defects only; no product assertion weakened, no production source touched.

- **OA-1 (AC-6, `test_vision_policy_budget.py`)** — IPC schema path used
  `Path(__file__).resolve().parents[3]` (resolved to `services/crates/...`); corrected to
  `parents[4]` so the frozen-contract check reads `crates/qa-core-py/contracts/ipc.schema.json`.
- **OA-2 (AC-20, `test_vision_grounding_guard.py`)** — same `parents[3]` → `parents[4]` fix for
  the frozen IPC check.
- **OA-3 (AC-11, `test_vision_zero_leak.py`)** — asserted frozen `flatten_snapshot` returned a
  string; `app/browser/a11y_snapshot.py:70` returns a dict. Now asserts
  `flat["nodes"][0]["role"] == "button"` and `flat["nodes"][0]["name"] == "Save"`; intent
  (a11y snapshot behaviour unchanged) kept.
- **OA-4 (AC-11, `test_vision_zero_leak.py`)** — dependency-block parser split on the first `]`,
  truncating `uvicorn[standard]>=0.30,<1`; now splits on the closing `\n]` of the
  `dependencies = [` list. Expected baseline (pydantic, fastapi, uvicorn) unchanged.
- **OA-5 (AC-12, `test_vision_redacted_capture.py`)** — circuit-breaker sub-check seeded the
  first adapter failure under `run_id="run-adapt"` but called steps 2 and 3 with the default
  `RUN_ID`; added `run_id="run-adapt"` to both so the per-run circuit is exercised in one run,
  matching the final assertion on `run_id="run-adapt"`.

Post-fix result: **21 passed / 21 total** (20 AC oracles + 1 supporting oracle), 0 failed,
0 skipped; ruff clean. No real product defect remained after the corrections.

## Test-first baseline history (first pass, kept for audit)

- Command: `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`
  in `services/agent-orchestrator`.
- Baseline receipt `run_call_06_obTfDbdFro1myzsRSFm30947` — 21 failed / 21 total (exit 1);
  all failures were the missing vision capability (`/settings/schema` lacked `vision.*` ⇒ PUT 422
  `unknown_key`; `app.vision` absent; `app.llm.adapter.build_vision_messages` missing); 0
  collection/import/syntax errors. After the developer wave: 17 passed / 4 failed
  (`run_call_01_c8KHnYTgOw2aj7GdVT2z5953`), all 4 failures were oracle defects OA-1..OA-5.

## Run log (current working tree)

| # | Action | Command (cwd `services/agent-orchestrator`) | Result |
|---|---|---|---|
| 1 | pytest (4 oracle files) | `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py` | exit 0 — **21 passed / 21 total** (receipt `run_call_01_SobJ1BRupq0CyCG4BnZa8093`; reused on unchanged tree this attempt) |
| 2 | ruff (5 files) | `python -m ruff check tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py tests/test/vision_oracle_support.py` | **All checks passed!** (exit 0) |
| 3 | acceptance-map ↔ tests | grep `^def test_` on the 4 oracle files vs `qa/acceptance-map.json` | 20/20 AC rows `status: pass`; paths and test names match; 1 supporting oracle listed in report only |

## Notes

- `note:` merging `VISION_SETTING_KEYS` into `SHIPPED_SETTING_KEYS` makes M-023's exact-set
  assertion `test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
  stale until its expected set includes the vision tuple (same cross-module delta as M-024's
  OA-4). Out of this seat's write boundary (M-023 not touched); development wave to reconcile.
- `note:` `vision_traces` already existed in v7 (`migrations.py:485-497`); oracles assert no new
  migration (`SCHEMA_VERSION == 7`, ladder `{1..7}`), unchanged `ipc.schema.json`, `V2_KINDS`,
  `PROCESS_EVIDENCE_KINDS`, and unchanged `pyproject.toml` runtime dependencies.
- `note:` the pixel oracle decodes the PNG from the outbound payload data URI, so an unredacted
  screenshot fails even when the trace row looks clean.
- `note:` feature brief `## Testing Strategy` sections (F-086/F-087/F-088) were populated by
  `business-analyst` on the earlier pass and verified: 0 `(populated by qa stage)` placeholders;
  each brief carries the oracle path, exact pytest command and baseline receipt.
- `deferred:` real-Playwright screenshot captures are not part of wave 1; capture is injected
  through the seam (OD-3) and the oracle decodes the PNG it receives.
