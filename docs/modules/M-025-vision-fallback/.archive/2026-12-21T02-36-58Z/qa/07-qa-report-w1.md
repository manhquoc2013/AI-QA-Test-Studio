---
module-id: M-025
stage: engineering-qa-engineer-wave-1
output: qa-report-w1
verdict: Pass
generated-at: 2026-12-21T12:00:00Z
acceptance-map: docs/modules/M-025-vision-fallback/qa/acceptance-map.json
sources:
  - docs/modules/M-025-vision-fallback/ba/00-lean-spec.md
  - docs/modules/M-025-vision-fallback/_features/F-086-vision-policy-budget/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-087-redacted-capture-multimodal/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-088-vision-grounding-guard/feature-brief.md
  - docs/modules/M-025-vision-fallback/module-brief.md
  - docs/modules/M-025-vision-fallback/_state.md
  - docs/adr/ADR-019-vision-image-exception.md
  - docs/adr/ADR-020-pre-call-order.md
---

# M-025 Vision Locator Fallback — QA Wave 1 (acceptance oracle, test-first)

## Verdict

**Pass** — wave-1 QA deliverables are complete: 20 acceptance oracles (one exact test per
AC-1..AC-20) plus 1 supporting oracle, the acceptance map, and the three feature-brief
`## Testing Strategy` sections. The suite is **red for the missing vision capability**
(no import/collection/syntax errors), as required before development. No production
source, other module, `_state.md`, `docs/intel/**`, or migration file was edited.

## Artifacts

- `docs/modules/M-025-vision-fallback/qa/acceptance-map.json` — 20 rows, one per AC.
- `services/agent-orchestrator/tests/test/test_vision_policy_budget.py` — F-086 AC-1..AC-7
  (+ supporting `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors`).
- `services/agent-orchestrator/tests/test/test_vision_redacted_capture.py` — AC-8, AC-10, AC-12, AC-13.
- `services/agent-orchestrator/tests/test/test_vision_zero_leak.py` — AC-9, AC-11 (pixel oracle + DB leak-scan).
- `services/agent-orchestrator/tests/test/test_vision_grounding_guard.py` — AC-14..AC-20.
- `services/agent-orchestrator/tests/test/vision_oracle_support.py` — shared helpers (stdlib PNG codec,
  temp v7 DB/app, settings client, symbol discovery, secret/PII fixture built at runtime).

## Acceptance-map coverage

| Feature | ACs | Tests | File |
|---|---|---|---|
| F-086 Vision Policy & Budget | AC-1..AC-7 | 7 (+1 supporting) | `test_vision_policy_budget.py` |
| F-087 Redacted Capture & Multimodal | AC-8..AC-13 | AC-8, AC-10, AC-12, AC-13 + AC-9, AC-11 | `test_vision_redacted_capture.py`, `test_vision_zero_leak.py` |
| F-088 Vision Grounding Guard | AC-14..AC-20 | 7 | `test_vision_grounding_guard.py` |

All 20 ACs have one named oracle each; every row is `status: expected_red` on this revision.
Map layers: `acceptance`.

## Test-first baseline run (executed)

- Command: `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`
- Working directory: `services/agent-orchestrator`
- Receipt: `run_call_06_obTfDbdFro1myzsRSFm30947` — **21 failed, 21 total (exit 1)**; 0 collection
  errors, 0 skipped, 0 passed.
- Failure classification (all = missing capability, none = setup/syntax/import):
  - AC-1: `/settings/schema` lacks `vision.enabled` (and the other five keys).
  - AC-2 / AC-14 / AC-15 / AC-16: `No module named 'app.vision'` (`_need` fails at test body).
  - AC-8: `app.llm.adapter.build_vision_messages(...) is missing`.
  - AC-3, AC-4, AC-5, AC-6, AC-7, AC-9, AC-10, AC-11, AC-12, AC-13, AC-17, AC-18, AC-19, AC-20
    and the supporting oracle: `PUT /settings/vision.enabled -> 422 {"detail":{"code":"unknown_key"}}`
    (vision keys not yet registered in `SHIPPED_SETTING_KEYS`); after the keys land each test
    advances to the next missing seam (`app.vision.*`).
- Lint: `python -m ruff check` on the 5 new files — clean after removing 8 unused imports/vars
  (see Run log below).

## Oracle contract pinned for implementation (OD defaults, overturnable by designer/PM)

Package **`app.vision`** (OD-1 default) exporting:

- `VISION_SETTING_KEYS` — 6 `SettingKey` rows, merged into `app.api.server.SHIPPED_SETTING_KEYS`:
  `vision.enabled` bool False; `vision.max_calls_per_step` int 1; `vision.max_calls_per_run` int 5;
  `vision.max_image_bytes` int 262144; `vision.close_after_fail` int 2; `vision.model_binding`
  string "". All non-secret. Negative ints → 422 `out_of_range`; wrong type → 422 `invalid_type`
  with 0 `app_settings`/audit rows. Bare `create_app()` keeps `DEFAULT_SETTING_KEYS == ()`.
- `OUTCOMES` — closed tuple: `RESOLVED, REJECTED, BUDGET_EXHAUSTED, CIRCUIT_OPEN, CAPTURE_FAILED,
  REDACTION_FAILED, IMAGE_TOO_LARGE, MODEL_UNAVAILABLE, ADAPTER_ERROR, GUARD_ERROR`.
  Failure group for the breaker: `CAPTURE_FAILED, REDACTION_FAILED, IMAGE_TOO_LARGE,
  ADAPTER_ERROR, GUARD_ERROR`; `RESOLVED`/`REJECTED` reset the consecutive counter.
- `VisionPolicy(connection, settings).evaluate(project_id=..., run_id=..., case_id=..., step_no=...)`
  → decision with `.allowed` and `.code` in `OK | VISION_DISABLED | MODEL_UNAVAILABLE |
  BUDGET_EXHAUSTED | CIRCUIT_OPEN`. Evaluation order: enabled (missing key/non-bool/read error
  ⇒ `VISION_DISABLED`, 0 rows) → non-empty `model_binding` (else `MODEL_UNAVAILABLE`, 1 row) →
  budget counted from `vision_traces` rows of outcomes that actually called (fixtures seed
  `RESOLVED`; refusal rows never consume budget) → circuit from consecutive failure-group rows in
  the run. Refusal rows are written at the gate with `image_hash` NULL and `redacted = 1`.
- `resolve_locator(a11y_matches, vision=callable)` → result with `.source` (`a11y|vision|none`),
  `.selector`, `.candidate`. Unique a11y match returns a11y and never calls `vision`;
  0 or >1 matches call `vision()`.
- `capture_redacted(capture, *, elements=(), text="", max_image_bytes=262144, viewport=(w,h))`
  → `CapturedImage` (`.data` PNG bytes, `.mime`, `.width`, `.height`, `.sha256`, `.redacted`).
  `elements` are `{"bbox": [x,y,w,h] px, "kind": "password"|"sensitive_input"|"pii_text"}`;
  out-of-bounds/malformed sensitive bbox ⇒ fail-closed `REDACTION_FAILED` (0 outbound bytes,
  trace `redacted=0`, `image_hash` NULL). PNG in ⇒ PNG out (stdlib-only encoder, oracle decodes
  pixels). Downscale deterministic to `len(data) <= max_image_bytes`; impossible cap ⇒
  `IMAGE_TOO_LARGE`; corrupt bytes ⇒ `CAPTURE_FAILED`.
- `GroundingGuard(hit_test=callable(x_px, y_px), viewport=(w,h)).evaluate(response,
  expected_role=..., expected_name=...)` → verdict (`outcome` `RESOLVED|REJECTED`, `reason`,
  `candidate`). `response` is JSON text with `bbox_norm` (4 floats, w/h > 0, x+w ≤ 1, y+h ≤ 1);
  centre maps to pixels and calls `hit_test`; hit-test must return exactly one element; the
  candidate is validated through **`app.browser.self_healing.selector_matches`** (oracle spies
  it and also proves a `False` return rejects); raw HTML/DOM selector is rejected; extra model
  fields/instructions are ignored and never echoed.
- `run_vision_fallback(connection, settings, *, project_id, run_id, case_id, step_no, capture,
  elements=(), text="", system="", viewport, expected_role, expected_name, hit_test, client,
  provider, model, compressor=None, budget_gate=None)` → result (`.outcome`, `.reason`,
  `.image_hash`, `.redacted`, `.candidate`, `.payload`, `.trace_id`). Exactly one `vision_traces`
  row per attempt that passed the enabled gate; 0 rows when disabled. Text order per ADR-020:
  mask (SecretMasker + PII) → optional `compressor(str)->str` on the text part → optional
  `budget_gate(messages)->bool` → `client.chat(messages=..., model=...)`. `budget_gate` sees the
  exact payload sent; `False` ⇒ `BUDGET_EXHAUSTED` row, `image_hash` NULL, 0 adapter calls.
  Never writes `healing_patches`, never returns a diff, never persists images/DOM.
- `app.llm.adapter.build_vision_messages(text=..., image=bytes, system="", mime="image/png")` →
  OpenAI-style messages whose user content is `[{"type":"text","text": masked},
  {"type":"image_url","image_url":{"url":"data:image/png;base64,..."}}]`. `mask_value` leaves the
  data URI byte-intact; text-only `complete()`/`chat()` payloads unchanged; raw HTML/DOM either
  refused with `LLMError` or stripped; `ScriptedLLM.chat_calls` records the content-list.

## Assumptions (OD defaults; designer/PM may overturn within the ACs)

- `assumption:` package `app.vision` with `policy/capture/grounding/pipeline` submodules and the
  symbol names above (lean spec OD-1 default). Tests resolve symbols from `app.vision` root or
  those submodules.
- `assumption:` `vision.model_binding` string is passed through as the model with `provider`
  supplied by the caller; trace `model` equals the model used on `client.chat` (AC-12/AC-20).
- `assumption:` PNG output for PNG input (stdlib-only downscale/redaction encoder); JPEG input is
  not asserted by the pixel oracle.
- `assumption:` `MODEL_UNAVAILABLE` writes one trace row (closed outcome set includes it) and
  `VISION_DISABLED` writes none (AC-2/BR-1).
- `assumption:` "budget gate" in AC-13 is the caller's payload/token gate hook evaluated after
  mask+compression, distinct from the F-086 call-budget gate that runs before capture.

## Notes for wave 2 / developer (not blockers)

- `note:` `services/agent-orchestrator/tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
  (M-023 tree) asserts the exact shipped key set. Merging `VISION_SETTING_KEYS` into
  `SHIPPED_SETTING_KEYS` will make it red until its expected set includes the vision tuple —
  same cross-module delta M-024 recorded as OA-4. Out of this seat's write boundary ("do not
  touch M-023"); owner to reconcile in the development wave.
- `note:` `vision_traces` already exists in v7 (`migrations.py:485-497`); oracles assert no new
  migration (`SCHEMA_VERSION == 7`, ladder `{1..7}`), unchanged `ipc.schema.json`, `V2_KINDS`,
  `PROCESS_EVIDENCE_KINDS`, and unchanged `pyproject.toml` runtime dependencies.
- `note:` runtime `pyproject.toml` deps baseline asserted: pydantic, fastapi, uvicorn only.
- `note:` the pixel oracle reads the PNG from the outbound payload data URI, so it fails on an
  unredacted screenshot even if the trace looks clean.
- `deferred:` visual/secret-masking tests for real Playwright screenshots are not part of wave 1;
  capture is injected through the seam (OD-3) and the oracle decodes the PNG it receives.

## Run log

| # | Action | Command | Result |
|---|---|---|---|
| 1 | pytest (4 oracle files) | `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py` (cwd `services/agent-orchestrator`) | exit 1 — 21 failed / 21 total; all failures = missing vision capability (`run_call_06_obTfDbdFro1myzsRSFm30947`) |
| 2 | ruff (5 new files) | `python -m ruff check <5 files>` (cwd `services/agent-orchestrator`) | first pass: 8 F401/F841 (unused imports/var) — fixed; second pass **All checks passed!** (exit 0) |

## Feature brief `## Testing Strategy` — resolved

The permission boundary recorded on the first pass was cleared by `business-analyst`: all three
`_features/*/feature-brief.md` files now carry the `## Testing Strategy` section (oracle path,
exact pytest command, wave-1 baseline receipt `run_call_06_obTfDbdFro1myzsRSFm30947`).
Verification after the owner's edit: grep for `(populated by qa stage)` across
`docs/modules/M-025-vision-fallback/_features/*/feature-brief.md` → **0 matches**; each brief's
`## Testing Strategy` matches the applied text below. No test or map edit was needed; the
wave-1 baseline receipt `run_call_06_obTfDbdFro1myzsRSFm30947` remains the current oracle run.
Record of the applied text:

**F-086 (`_features/F-086-vision-policy-budget/feature-brief.md`):**

```markdown
- **Acceptance oracles (test-first, wave 1):** `services/agent-orchestrator/tests/test/test_vision_policy_budget.py` — `test_f086_ac1_...` .. `test_f086_ac7_...` plus supporting `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors`; shared helpers in `tests/test/vision_oracle_support.py`. One oracle per AC in `qa/acceptance-map.json` (rows `F-086-AC-1`..`F-086-AC-7`, `status: expected_red` on the wave-1 baseline).
- **Run command (exact files, cwd `services/agent-orchestrator`):** `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`.
- **Oracle shape:** HTTP/registry oracle for AC-1 (6 `vision.*` keys/defaults, 422 `invalid_type`/`out_of_range` with 0 rows, `SHIPPED_SETTING_KEYS` merge, `DEFAULT_SETTING_KEYS == ()`); negative-control spies for AC-2/AC-7 (0 capture/LLM/hit-test/network, 0 rows on disabled, typed refusal never raises); trace-seeded decision table for AC-3/AC-4 (step/run ceilings, refusal rows do not consume budget, consecutive failure-group threshold, RESOLVED resets, new-run reset, configurable `close_after_fail`); ladder oracle for AC-5 (project > workspace > global, live kill switch, bad/absent/raising settings fail closed); schema/IPC oracle for AC-6 (v7 columns, closed outcomes, cascade delete, frozen `SCHEMA_VERSION`/`V2_KINDS`/`ipc.schema.json`).
- **Wave-1 baseline:** 7 AC tests red for the missing vision capability — `run_call_06_obTfDbdFro1myzsRSFm30947` in `qa/07-qa-report-w1.md`.
- **Cross-module note:** merging `VISION_SETTING_KEYS` into `SHIPPED_SETTING_KEYS` requires reconciling M-023's exact-set test `test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression` (owner: development wave; M-023 not touched here).
```

**F-087 (`_features/F-087-redacted-capture-multimodal/feature-brief.md`):**

```markdown
- **Acceptance oracles (test-first, wave 1):** `services/agent-orchestrator/tests/test/test_vision_redacted_capture.py` (AC-8, AC-10, AC-12, AC-13) and `services/agent-orchestrator/tests/test/test_vision_zero_leak.py` (AC-9, AC-11); shared stdlib PNG codec and temp v7 DB helpers in `tests/test/vision_oracle_support.py`. One oracle per AC in `qa/acceptance-map.json` (rows `F-087-AC-8`..`F-087-AC-13`, `status: expected_red` on wave 1).
- **Run command (exact files, cwd `services/agent-orchestrator`):** `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`.
- **Oracle shape:** AC-8 drives `build_vision_messages` + `OpenAICompatibleClient` transport capture + `ScriptedLLM.chat_calls` (content-list `[text, image_url]`, 5 `[REDACTED_*]` placeholders, data URI byte-identical through `mask_value`, raw DOM refused/stripped, text-only payload unchanged); AC-9/AC-11 decode the outbound PNG and require every sensitive region uniform-black, then leak-scan payload/trace/whole DB for raw secret/PII/image/DOM; AC-10 uses 600×600 noise PNG > 262144 bytes (deterministic downscale, trace hash = sha256 of sent bytes, 10-byte cap ⇒ `IMAGE_TOO_LARGE`, corrupt ⇒ `CAPTURE_FAILED`); AC-12 injects `LLMTimeoutError` (1 call, `ADAPTER_ERROR` row, source none); AC-13 records compress → budget_gate → adapter order with placeholders and image URL preserved and gate False ⇒ `BUDGET_EXHAUSTED` + 0 adapter calls.
- **Wave-1 baseline:** 6 AC tests red for the missing capability — `run_call_06_obTfDbdFro1myzsRSFm30947` in `qa/07-qa-report-w1.md`.
```

**F-088 (`_features/F-088-vision-grounding-guard/feature-brief.md`):**

```markdown
- **Acceptance oracles (test-first, wave 1):** `services/agent-orchestrator/tests/test/test_vision_grounding_guard.py` — `test_f088_ac14_...` .. `test_f088_ac20_...`, one per AC; shared helpers in `tests/test/vision_oracle_support.py`. Mapped in `qa/acceptance-map.json` (rows `F-088-AC-14`..`F-088-AC-20`, `status: expected_red` on wave 1).
- **Run command (exact files, cwd `services/agent-orchestrator`):** `pytest -q tests/test/test_vision_policy_budget.py tests/test/test_vision_redacted_capture.py tests/test/test_vision_zero_leak.py tests/test/test_vision_grounding_guard.py`.
- **Oracle shape:** AC-14 spy proves unique a11y match wins with 0 vision calls and ambiguous matches fall through; AC-15 drives `GroundingGuard` (valid `bbox_norm` → centre (69,94) → element → selector via monkeypatched `app.browser.self_healing.selector_matches`; invalid-bbox table rejected before hit-test; empty/ambiguous hit-test rejected; `selector_matches` False rejects); AC-16 mismatch rejects with reason naming the field; AC-17/AC-18 assert 0 `healing_patches`, no diff, frozen-file hashes, binding/locator tables untouched, a11y still first; AC-19 injection + malformed JSON + HTML selector are data not authority; AC-20 end-to-end trace contract and frozen IPC/`V2_KINDS`/`SCHEMA_VERSION`.
- **Wave-1 baseline:** 7 AC tests red for the missing capability — `run_call_06_obTfDbdFro1myzsRSFm30947` in `qa/07-qa-report-w1.md`.
```
