---
module-id: M-025
stage: engineering-qa-engineer-wave-2
output: qa-report-w2
verdict: Pass
confidence: high
generated-at: 2026-12-21T06:10:00Z
acceptance-map: docs/modules/M-025-vision-fallback/qa/acceptance-map.json
revision: 14cff0b8ce31e6a487f133b248dfd0d5241f64cb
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
`14cff0b8ce31e6a487f133b248dfd0d5241f64cb` (`chore(M-025): dev wave-1 B-1 rework,
M-025 white-box scope, QA/review reports`), which sits on top of candidate `717ac38d7`.
All 20 acceptance cases in `qa/acceptance-map.json` (F-086: 7, F-087: 6, F-088: 7), the
new runner-healer vision hook tests, all named neighbouring regression suites, ruff and
`check_layers.py` were executed against this revision. Verdict: **Pass** — every executed
command is green, and both code-review blockers (B-1, B-2) are resolved.

## Code-review blocker resolution

- **B-1 (runner_healer vision hook, fixed in `14cff0b8c`)** — `app/agents/runner_healer.py`
  now reads `a11y_text` with the legacy `text` fallback and normalizes `viewport` from
  either `{"width", "height"}` or a 2-item sequence to `(w, h)` (`runner_healer.py:340-374`).
  New `tests/test/test_runner_healer_vision_hook.py` (3 tests) covers the D2 payload
  (RESOLVED → HEALED, proposal None, existing heal loop not entered), refusal → fall
  through to existing heal loop, `a11y_matches == 1` skip and the legacy shapes.
  Executed green in battery 1 below.
- **B-2 (`M023_ORACLE_RED_ON_MERGE`, fixed in this wave)** —
  `services/agent-orchestrator/tests/test/test_context_compression.py`
  (`test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`,
  ~line 976) now imports `VISION_SETTING_KEYS` from `app.vision.settings` and appends
  `*VISION_SETTING_KEYS` to the hard-coded `existing` union, mirroring the additive
  two-line update M-024 commit `5110e450e` made for `SECURITY_SETTING_KEYS`. The equality
  assertion `set(keys) == {spec.key for spec in existing} | {MODE_KEY}` is intact. No
  product code was changed. This is the only file outside the M-025 tree touched in this
  wave; it is the oracle update the orchestrator dispatch assigned.

## Executed commands and results (all on revision `14cff0b8c`, working tree = HEAD + B-2 edit)

All pytest commands run with working directory `services/agent-orchestrator` through
`test_runner` (`pytest -q <exact files>`).

### 1. Acceptance suite — 20 AC oracles + supporting oracles + hook tests (5 exact files)

```text
pytest -q tests/test/test_vision_policy_budget.py \
  tests/test/test_vision_redacted_capture.py \
  tests/test/test_vision_zero_leak.py \
  tests/test/test_vision_grounding_guard.py \
  tests/test/test_runner_healer_vision_hook.py
```

Result: **exit 0 — 24 passed / 24 total** (3.21s).
Receipt: `run_call_00_EYTGVeJi2mrOwjK5klHz9505`.
(21 = 20 AC tests + 1 supporting budget oracle; 3 = runner_healer vision hook tests.)

### 2. Regression — context compression (M-023 / F-080) + compression zero-leak

```text
pytest -q tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py
```

Result: **exit 0 — 33 passed / 33 total** (16.58s).
Receipt: `run_call_01_UaAdmgZcoqcefYda9yJR6780`.
With the B-2 oracle update, `test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`
now passes (previously the single red test on `717ac38d7`: the shipped catalog gained the six
`vision.*` keys and M-023's hard-coded expected union did not list `VISION_SETTING_KEYS`).

### 3. Regression — settings registry / API / resolve

```text
pytest -q tests/test/test_settings_registry.py tests/test/test_settings_api.py \
  tests/test/test_settings_resolve.py
```

Result: **exit 0 — 35 passed / 35 total** (2.38s).
Receipt: `run_call_02_IAbb8C2plLiR04yfgnBd5122`.

### 4. Regression — browser / self-healing / runner healer / llm / tool-calling

```text
pytest -q tests/test_self_healing.py tests/test_healing_patch_persistence.py \
  tests/test/test_f045_runner_healer.py tests/test/test_llm_factory.py \
  tests/test/test_mcp_tool_calling.py tests/test/test_tool_call_wiring.py
```

Result: **exit 0 — 75 passed / 75 total** (6.48s).
Receipt: `run_call_00_kVjvGhR8LF3Boko9z7Vw5157`.
Path note: the dispatch listed `services/agent-orchestrator/tests/test/test_healing_patch_persistence.py`
from cwd `services/agent-orchestrator`; the real paths are `tests/test_self_healing.py` and
`tests/test_healing_patch_persistence.py` (directly under `tests/`, not `tests/test/`). The
exact-file run above uses the files that exist.

### 5. Lint (ruff) — cwd `services/agent-orchestrator`

```text
python -m ruff check app tests
```

Result: **exit 0 — `All checks passed!`**

### 6. Layer invariants — cwd workspace root

```text
python scripts/check_layers.py
```

Result: **exit 0 — `check_layers: OK — 178 file(s) scanned, imports clean`**

## Explicit failures

None. Every command in the battery above exited 0 on the current revision with the B-2
oracle edit applied. No product code or frozen constraint is in violation.

## Frozen constraints verified (revision `14cff0b8c`)

| Constraint | Evidence |
|---|---|
| `vision.enabled` default false | `app/vision/settings.py:18` `default=False`; AC-2 and AC-5 pass (default-off → zero capture/outbound/trace rows; live kill switch). |
| No `healing_patches` from images | `grep` over `app/vision/`: no `healing_patches` write (only a docstring mention in `fallback.py:6`); sole SQL in `app/vision` is `INSERT INTO vision_traces` (`policy.py:142`). `runner_healer.py` RESOLVED path sets HEALED with `proposal=None`; AC-17/AC-18 pass (0 `healing_patches` rows, `build_patch` spy never called); hook tests pass (no diff in recorded result); `tests/test_self_healing.py` + `tests/test_healing_patch_persistence.py` pass. |
| No image/DOM persistence | Vision persists only closed-outcome `vision_traces` rows (`image_hash` sha256, never bytes); AC-11 and AC-20 pass (no base64/data URI/DOM in DB, no evidence bundle). |
| ADR-003 scope (no raw HTML to LLM) | Adapter sends text + redacted image content list only; AC-11 (no raw DOM in payload) and AC-19 (HTML selector rejected) pass. |
| No new migration; `SCHEMA_VERSION 7` | `app/storage/migrations.py:36` `SCHEMA_VERSION = 7`; `git diff --name-only c0630abd8..14cff0b8c -- services/agent-orchestrator/app/storage services/agent-orchestrator/tests/test/acceptance` is empty; AC-6 and AC-20 assert version 7 / ladder 1..7 / frozen kinds. |
| No Rust IPC change | `git diff --name-only c0630abd8..14cff0b8c -- crates apps/desktop-ui` is empty; AC-6 and AC-20 assert `ipc.schema.json` unchanged. |
| Candidate diff scope | `c0630abd8..14cff0b8c` touches only `services/agent-orchestrator/app/{agents/runner_healer.py,api/server.py,llm/adapter.py,settings/registry.py,vision/*}`, the 4 vision oracle test files + `vision_oracle_support.py` + `test_runner_healer_vision_hook.py`, and M-025 docs. |

## Acceptance-map reconciliation

- `qa/acceptance-map.json` holds **20 rows** `F-086-AC-1`..`F-088-AC-20` (kept at 20, unchanged):
  F-086-AC-1..7 → `test_vision_policy_budget.py`; F-087-AC-8..13 →
  `test_vision_redacted_capture.py` / `test_vision_zero_leak.py`; F-088-AC-14..20 →
  `test_vision_grounding_guard.py`.
- All 20 mapped test names exist and were collected in the 24-test battery-1 run (extra 4:
  supporting budget oracle `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors`
  and the 3 hook tests in `test_runner_healer_vision_hook.py`, which verify B-1's D2
  `vision_context` integration for F-088's runner-healer path rather than a separate AC row).
- Every mapped test passed on `14cff0b8c` with the B-2 edit applied; all 20 rows remain
  `status: pass`. No map edit was needed.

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

Supporting oracle (no AC row): `test_f086_budget_failures_count_toward_circuit_after_repeated_adapter_errors` — pass.
B-1 hook tests (`test_runner_healer_vision_hook.py`): `test_d2_payload_resolved_yields_healed_without_heal_provider_or_patch`,
`test_refusal_falls_through_to_existing_heal_loop`, `test_a11y_unique_match_skips_hook_and_legacy_shapes_still_parse` — 3/3 pass.

## Residual notes

- **note:** No separate typecheck gate is declared for the Python service; ruff + `check_layers.py`
  cover lint/import invariants, and the Rust workspace is untouched by this candidate.
- **note:** B-2 modified only the M-023 oracle `tests/test/test_context_compression.py` as directed
  by the orchestrator dispatch; no product source, `_state.md`, `docs/intel/**` or M-023/M-024
  feature artifact was touched by this seat.
- **note:** Wave-1 and dev-wave-1 reports remain as written; this report supplies the wave-2
  executed receipts for revision `14cff0b8c` plus the B-2 oracle edit.

## Verdict

**Pass** — 24/24 acceptance+supporting+hook tests green (20/20 ACs), context compression 33/33
(B-2 fixed), settings 35/35, self-healing/runner-healer/llm/tool-calling 75/75, ruff exit 0,
`check_layers.py` exit 0 (178 files) on revision `14cff0b8ce31e6a487f133b248dfd0d5241f64cb`
with the B-2 oracle update applied.
