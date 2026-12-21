---
module-id: M-025
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
verdict: Pass
confidence: high
generated-at: 2026-12-21T05:10:00Z
acceptance-map: docs/modules/M-025-vision-fallback/qa/acceptance-map.json
revision: 717ac38d70e76a29093a913480b51e64c33c1fb6
sources:
  - docs/modules/M-025-vision-fallback/ba/00-lean-spec.md
  - docs/modules/M-025-vision-fallback/_features/F-086-vision-policy-budget/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-087-redacted-capture-multimodal/feature-brief.md
  - docs/modules/M-025-vision-fallback/_features/F-088-vision-grounding-guard/feature-brief.md
  - docs/modules/M-025-vision-fallback/design/00-design-plan.md
  - docs/modules/M-025-vision-fallback/dev/05-dev-w1-vision-fallback.md
  - docs/modules/M-025-vision-fallback/qa/07-qa-report-w1.md
  - docs/modules/M-025-vision-fallback/qa/acceptance-map.json
---

# M-025 — QA Wave 2 Validation Report: Vision Locator Fallback

Wave-2 validation of the handed-over candidate revision
`717ac38d70e76a29093a913480b51e64c33c1fb6` (`chore(candidate): M-025 validation candidate`).
All 20 acceptance cases in `qa/acceptance-map.json` (F-086: 7, F-087: 6, F-088: 7), the
neighbouring regression suites, ruff and `check_layers.py` were executed against this revision.
Verdict: **Pass**; the single non-green file is a stale exact-set oracle in M-023's
`test_context_compression.py` (out of this seat's write boundary), stated explicitly in
"Explicit non-green finding" below.

Working tree note: `services/agent-orchestrator/app` and `services/agent-orchestrator/tests` are
clean against HEAD (`git status --porcelain` empty for both); only engine-managed `docs/intel/**`
and `_state.md` are modified/untracked.

## Executed commands and results (all on revision `717ac38d7`)

### 1. Acceptance suite — 20 AC oracles + 1 supporting oracle (4 exact files)

Working directory: `services/agent-orchestrator`

```text
python -m pytest -q tests/test/test_vision_policy_budget.py \
  tests/test/test_vision_redacted_capture.py \
  tests/test/test_vision_zero_leak.py \
  tests/test/test_vision_grounding_guard.py
```

Result: **exit 0 — 21 passed / 21 total** (3.18s; 0 failed, 0 skipped, 0 errors).
Receipt: `run_call_00_2ngK9GAKYDUPNIAddoaF8784` (current; reused by test_runner in this wave —
no session wrote a file since it ran on this revision).

### 2. Regression — settings registry / API / resolve

Working directory: `services/agent-orchestrator`

```text
python -m pytest -q tests/test/test_settings_registry.py \
  tests/test/test_settings_api.py tests/test/test_settings_resolve.py
```

Result: **exit 0 — 35 passed / 35 total** (2.46s).
Receipt: `run_call_00_po0CwE0u0FFuygS9CU9F0092`.

### 3. Regression — context compression (M-023 / F-080)

Working directory: `services/agent-orchestrator`

```text
python -m pytest -q tests/test/test_context_compression.py \
  tests/test/test_compression_zero_leak.py
```

Result: **exit 1 — 32 passed, 1 failed / 33 total** (19.25s).
Receipt: `run_call_01_l9fuJVnZz5MoD0yepefB4822`.
Failure: `tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
at `tests/test/test_context_compression.py:976` — exact set comparison of shipped keys reports
the six `vision.*` keys as extra. See "Explicit non-green finding".

### 4. Regression — browser / self-healing

Working directory: `services/agent-orchestrator`

```text
python -m pytest -q tests/test_self_healing.py tests/test_healing_patch_persistence.py
```

Result: **exit 0 — 29 passed / 29 total** (0.52s).
Receipt: `run_call_02_UQAbCLck1sf7GXmtFu349048`.

### 5. Regression — llm / tool-calling

Working directory: `services/agent-orchestrator`

```text
python -m pytest -q tests/test/test_mcp_tool_calling.py tests/test/test_tool_call_wiring.py \
  tests/test/test_llm_factory.py tests/test/test_review_llm_agent_fixes.py
```

Result: **exit 0 — 63 passed / 63 total** (1.84s).
Receipt: `run_call_03_APfSckIOusG3Jl1jHByB7557`.

### 6. Lint (ruff)

Working directory: `services/agent-orchestrator`

```text
python -m ruff check app tests
```

Result: **exit 0 — `All checks passed!`**

### 7. Layer invariants

Working directory: workspace root

```text
python scripts/check_layers.py
```

Result: **exit 0 — `check_layers: OK — 178 file(s) scanned, imports clean`**

## Explicit non-green finding (cross-module, not hidden)

**CROSS-MODULE-1 (owner: M-023 context-memory / orchestrator) — stale exact-set oracle in M-023's
`test_context_compression.py`.**
`tests/test/test_context_compression.py::test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
asserts `set(keys) == {spec.key for spec in existing} | {MODE_KEY}` where `existing` is a hard-coded
union of module key tuples (lines 956-976). M-025's commit `717ac38d7` adds
`VISION_SETTING_KEYS` (six `vision.*` keys) to `SHIPPED_SETTING_KEYS` in
`app/api/server.py:133`; the test's `existing` list omits that tuple, so the assertion fails with
extra items `vision.enabled`, `vision.max_image_bytes`, `vision.max_calls_per_run`,
`vision.model_binding`, `vision.max_calls_per_step`, `vision.close_after_fail`.
Evidence: the product still satisfies F-080-AC-7's intent — `MODE_KEY` occurs once, no
pre-existing keys were dropped, and all 35 settings registry/API/resolve tests pass. The same
cross-module delta occurred when M-024 added `SECURITY_SETTING_KEYS` and was reconciled by the
additive two-line update to this test in commit `5110e450e`
(`from app.security_scan.settings import SECURITY_SETTING_KEYS` + `*SECURITY_SETTING_KEYS`);
M-025's candidate did not carry the analogous update for `VISION_SETTING_KEYS`.
This seat's brief forbids editing M-023/M-024 artifacts or production source, so the file was
left untouched. Recovery: M-023 owner (or the orchestrator) applies the equivalent additive
update to `services/agent-orchestrator/tests/test/test_context_compression.py` — import
`VISION_SETTING_KEYS` from `app.vision.settings` and append `*VISION_SETTING_KEYS` to `existing`;
no product code change is required. Until then, this one test in the M-023 file is red.
Classification: oracle staleness (M-023 test), not a product behaviour failure in M-025.

## Frozen constraints verified

| Constraint | Evidence on `717ac38d7` |
|---|---|
| `vision.enabled` default false | `services/agent-orchestrator/app/vision/settings.py:15-18` `default=False`; AC-2 and AC-5 pass (default-off → zero capture/outbound/trace rows; kill switch live). |
| No `healing_patches` from images | No `INSERT INTO healing_patches` in `app/vision/*.py`; `runner_healer.py` sets `status="HEALED"`, `proposal=None` on a `RESOLVED` vision candidate; AC-17/AC-18 pass (0 healing_patches rows, `build_patch` spy never called); `tests/test_self_healing.py` + `tests/test_healing_patch_persistence.py` 29/29 pass. |
| No image/DOM persistence | Vision writes only closed-outcome `vision_traces` rows (`image_hash` sha256, never bytes); AC-11 and AC-20 pass (no base64/data URI/DOM in DB, no evidence bundle). |
| ADR-003 scope (no raw HTML to LLM) | Adapter sends text + redacted image content list only; AC-11 (no raw DOM in payload) and AC-19 (HTML selector rejected) pass. |
| No new migration; `SCHEMA_VERSION 7` | `app/storage/migrations.py:36` `SCHEMA_VERSION = 7`; `git diff 0b6e57f6a..717ac38d7` shows no changes under `app/storage` or `tests/test/acceptance`; AC-6 and AC-20 assert version 7 / ladder 1..7 / frozen kinds. |
| No Rust IPC change | `git show 717ac38d7 --stat` touches no `crates/**`, `apps/desktop-ui/**` or IPC schema; AC-6 and AC-20 assert `ipc.schema.json` unchanged. |

## Acceptance-map reconciliation

- `qa/acceptance-map.json` holds **20 rows** `F-086-AC-1`..`F-088-AC-20` (kept at 20, unchanged):
  F-086-AC-1..7 → `test_vision_policy_budget.py`; F-087-AC-8..13 →
  `test_vision_redacted_capture.py` / `test_vision_zero_leak.py`; F-088-AC-14..20 →
  `test_vision_grounding_guard.py`.
- All 20 mapped test names exist and were collected in the 21-test acceptance run (the 21st is the
  supporting oracle `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors`).
- Every mapped test passed on `717ac38d7`; all 20 rows remain `status: pass` with this wave's
  executed receipt. No map edit was needed.

## AC pass table

| AC | Test | Status |
|---|---|---|
| F-086-AC-1 | `test_f086_ac1_settings_keys_defaults_validation_and_shipped_composition` | pass |
| F-086-AC-2 | `test_f086_ac2_default_off_kill_switch_zero_capture_outbound_and_rows` | pass |
| F-086-AC-3 | `test_f086_ac3_budget_step_run_and_live_ceiling_change` | pass |
| F-086-AC-4 | `test_f086_ac4_circuit_breaker_consecutive_failures_reset_and_new_run` | pass |
| F-086-AC-5 | `test_f086_ac5_ladder_kill_switch_and_fail_closed_settings` | pass |
| F-086-AC-6 | `test_f086_ac6_trace_contract_closed_outcomes_cascade_and_frozen_schema` | pass |
| F-086-AC-7 | `test_f086_ac7_missing_binding_and_internal_errors_fail_closed_without_raising` | pass |
| F-087-AC-8 | `test_f087_ac8_adapter_content_list_masks_text_keeps_image_and_text_only_unchanged` | pass |
| F-087-AC-9 | `test_f087_ac9_redaction_pixels_text_mask_leak_scan_and_fail_closed` | pass |
| F-087-AC-10 | `test_f087_ac10_bytes_cap_downscale_determinism_hash_and_impossible_cap` | pass |
| F-087-AC-11 | `test_f087_ac11_no_dom_no_image_persistence_and_frozen_artifacts` | pass |
| F-087-AC-12 | `test_f087_ac12_adapter_error_row_no_retry_storm_and_a11y_fallback_intact` | pass |
| F-087-AC-13 | `test_f087_ac13_pre_call_order_mask_compress_budget_gate_then_adapter` | pass |
| F-088-AC-14 | `test_f088_ac14_vision_only_runs_on_a11y_failure_and_never_replaces_a11y` | pass |
| F-088-AC-15 | `test_f088_ac15_grounding_chain_bbox_hit_test_selector_matches_and_rejections` | pass |
| F-088-AC-16 | `test_f088_ac16_mismatched_role_or_name_is_rejected_with_reason_and_no_action` | pass |
| F-088-AC-17 | `test_f088_ac17_no_healing_patches_no_diff_no_source_change` | pass |
| F-088-AC-18 | `test_f088_ac18_resolved_locator_is_run_scoped_and_never_persisted` | pass |
| F-088-AC-19 | `test_f088_ac19_model_output_is_data_not_authority_and_raw_html_rejected` | pass |
| F-088-AC-20 | `test_f088_ac20_end_to_end_trace_contract_and_frozen_surfaces` | pass |

## Residual notes

- **note:** `tests/test/test_context_compression.py::test_f080_ac7_...` is the only red test in the
  executed battery (32 passed / 1 failed). Owner M-023 / orchestrator; additive 2-line test update
  described above; no product weakness.
- **note:** No separate typecheck gate is declared for the Python service; ruff + `check_layers.py`
  cover lint/import invariants, and the Rust workspace is untouched by this candidate.
- **note:** Wave-1 and dev-wave-1 reports remain as written; this report supplies the wave-2
  executed receipts for revision `717ac38d7`.

## Verdict

**Pass** — 21/21 acceptance tests green (20/20 ACs), settings 35/35, self-healing 29/29,
llm/tool-calling 63/63, ruff exit 0, `check_layers.py` exit 0 (178 files) on revision
`717ac38d70e76a29093a913480b51e64c33c1fb6`; the lone red test is the stale M-023 exact-set
oracle for shipped settings keys, outside this seat's write boundary, routed to M-023 / orchestrator.
