---
module: M-023
stage: engineering-qa-engineer-wave-2
verdict: Pass
candidate: 20ef33b747d84b59be18a300a29bff72efb7f442
criteria: 7
passed: 7
failed: 0
---

# QA Wave 2 — M-023 F-080 Context Compression (P7.1)

Validation of the delivered build at `20ef33b747d84b59be18a300a29bff72efb7f442`
(HEAD, after fix commit `fix(M-023/F-080): close security review blockers and declare module
gate scope` on top of candidate `f2fc70d8dd956f0e8cad92c9e7a327dc0720d4bb`). The fix closes the
two security-review blockers (`SR2_VERIFY_MASK_STABILITY`, `SR4_RESTORE_BOUNDS`) at
`services/agent-orchestrator/app/agents/context_compression.py:46, :143-148, :267-276` and
adds the M-023 suite entry to `docs/intel/_gates.json`. This wave adds the permanent QA-owned
negative controls for those fixes to the oracle, re-runs every gate on the new revision, and
re-binds `qa/acceptance-map.json`.

Working-tree delta written by this QA seat (no product source):
`services/agent-orchestrator/tests/test/test_context_compression.py` (4 new tests, QA-owned
oracle), `docs/modules/M-023-context-memory/qa/acceptance-map.json` (+4 rows → 32 rows),
`docs/modules/M-023-context-memory/qa/07-qa-report-w2.md` (this report).
`git status --porcelain -- services/agent-orchestrator/app` is empty: **no product source was
modified by QA**.

## Executed receipts (revision `20ef33b74`)

All commands below were run by this test seat on the working tree at
`20ef33b747d84b59be18a300a29bff72efb7f442` with the QA-owned test and map edits in place.

| # | Command (cwd) | Exit | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q` (`services/agent-orchestrator`) | 0 | **33 passed in 22.28s** (33 collected, 0 failed/skipped) |
| 1r | `test_runner` op `run` — `pytest tests/test/test_context_compression.py tests/test/test_compression_zero_leak.py -q` (`services/agent-orchestrator`) | 0 | receipt `run_call_00_gKg6FaEgETIlyAgOKuFs6033`: **33 passed, 33 total**, 28.24s |
| 2 | `python -m pytest tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py tests/test/test_settings_api.py tests/test/test_settings_registry.py tests/test/test_gap_runtime_skill_mask.py tests/test/test_agent_runtime_contracts.py tests/test/test_settings_ui_theme.py -q` (`services/agent-orchestrator`) | 0 | **76 passed in 4.97s** (7-file design-plan regression slice) |
| 2r | `test_runner` op `run` — same 7 files, `pytest ... -q` (`services/agent-orchestrator`) | 0 | receipt `run_call_00_qBFMEtD2MjGfBUpFpt1A9525`: **76 passed, 76 total**, 4.81s |
| 3 | `python -m ruff check app tests` (`services/agent-orchestrator`) | 0 | `All checks passed!` |
| 4 | `python scripts/check_layers.py` (repo root) | 0 | `check_layers: OK — 138 file(s) scanned, imports clean` |
| 5 | `ai-kit verify --as-gate --module M-023 --stage engineering-qa-engineer-wave-2` | 0 | `ok: true`, `would_pass: true`, `blocking_findings: []` (preview; white-box suite deferred to `sdlc_stage_done`) |

Test-file inventory: 31 `def test_` functions across the two oracle files (26 in
`tests/test/test_context_compression.py`, 5 in `tests/test/test_compression_zero_leak.py`);
the two AC-5 fallback/invalid-output functions are parametrized ×2, giving **33 executed
cases**. No `skip`, `xfail`, `TODO` or `FIXME` markers. `qa/acceptance-map.json` now holds
**32 rows** across all 7 AC ids, every row `status: "pass"`, every mapped `test_name` present
as a `def test_` in its declared file.

Design-plan verify gate 1 and 2 are both also declared for M-023 in
`docs/intel/_gates.json` (added by the fix commit), so the orchestrator's `sdlc_stage_done`
runs the same two commands.

## Added permanent negative controls (this wave)

Four QA-owned tests added to `services/agent-orchestrator/tests/test/test_context_compression.py`;
each asserts its preconditions so it is a discriminating oracle, not a tautology.

1. `test_f080_ac5_verify_rejects_mask_unstable_output` — direct pin of the
   `SR2_VERIFY_MASK_STABILITY` / B1 fix (`context_compression.py:46, :271-276`).
   With `S = " abcdefghijklmnopqrstuvwxyz0123456789"` (leading space on purpose), the input
   `user = S + "postgres://" + S` is mask-stable, while the candidate
   `S + "postgres://[[CTX:B:0:37]]"` is otherwise valid: `restore(candidate) == original`,
   `len(candidate) <= len(original)`, equal placeholder counts — yet
   `mask(candidate) != candidate` (the masker rewrites `postgres://[[CTX:B:0:37]]`). Asserts
   `verify(original_system, original_user, original_system, candidate) is False`, then drives
   the runtime under `mode=lossless` with `compress_pair` patched to return that candidate:
   step succeeds, adapter payload is the masked originals byte-for-byte, trace has
   `event == "compression.failed"`, `outcome == "fallback"`, `tokens_before == tokens_after ==
   baseline`, `tokens_saved == 0`, and `runtime.tokens_used == StepRecord.tokens_charged ==
   baseline`.
2. `test_f080_ac5_restore_rejects_out_of_range_and_huge_expansion` — direct pin of the
   `SR4_RESTORE_BOUNDS` fix (`context_compression.py:47-50, :188-189, :210-221`).
   Asserts `restore("a[[CTX:B:0:999999999]]")` and `restore("ab[[CTX:B:0:50]]")` each raise
   `ValueError` immediately (no expansion, no hang); asserts `verify(...) is False` for both
   hostile candidates (lengths keep them past the length gate so the exception guard in
   `verify` is what rejects them: `context_compression.py:282-283`); then runs the runtime with
   `compress_pair` patched to return the huge-expansion candidate and asserts fallback trace
   (`compression.failed`, `outcome=fallback`, baseline `tokens_before`/`tokens_after`,
   `tokens_saved == 0`) plus baseline `tokens_charged`, with the adapter receiving the masked
   original.
3. `test_f080_ac5_restore_mismatch_equal_length_tamper_falls_back` (reviewer R3) — isolates the
   round-trip branch `context_compression.py:277-281`: equal-length, equal-placeholder-count,
   mask-stable candidate that restores to different text; `verify(...) is False`; runtime
   fallback trace + baseline `tokens_charged`.
4. `test_f080_ac1_read_mode_bogus_value_and_raising_resolve_return_off` (reviewer R4) — pins
   `read_mode` fail-safe (`context_compression.py:286-320`): `settings=None`, a stored
   out-of-enum value (`"gzip"`, `source={"scope": "global"}`) and a `resolve` that raises
   `RuntimeError` all resolve to `"off"`.

## Criterion grading — 7/7 Pass (all 32 map rows green on `20ef33b74`)

| AC | Verdict | Mapped tests (all pass on `20ef33b74`) | Key evidence on this revision |
|---|---|---|---|
| F-080-AC-1 | Pass | `test_f080_ac1_mode_off_sends_masked_bytes_and_reports_zero_delta`, `test_f080_ac1_default_off_without_row_is_zero_delta` (unit + API), `test_f080_ac1_unregistered_key_and_empty_catalog_are_zero_delta`, `test_f080_ac1_read_mode_bogus_value_and_raising_resolve_return_off`, `test_f080_ac1_mode_off_retry_attempts_match_baseline_and_zero_delta` | `mode=off` delta 0: adapter payload equals masked original byte-for-byte, `tokens_before == tokens_after`, `tokens_saved == 0`, retry attempts equal pre-feature baseline; absent / empty-catalog / bogus stored value / raising resolve all resolve to `"off"` |
| F-080-AC-2 | Pass | `test_f080_ac2_repeated_log_json_fixture_reduces_at_least_20_percent_with_three_metric_numbers`, `test_f080_ac2_compression_trace_type_exposes_required_fields_and_alias`, `test_f080_ac2_retry_records_one_metric_trace_per_attempt`, `test_f080_ac2_non_repetitive_prompt_is_not_changed_or_inflated` | Repeated-log fixture reduces ≥20% with three metric numbers; trace type/alias exposes required fields; one trace per attempt; non-repetitive prompt never inflated |
| F-080-AC-3 | Pass | `test_f080_ac3_roundtrip_restores_masked_text_byte_for_byte`, `test_f080_ac3_compression_is_deterministic`, `test_f080_ac3_marker_like_literals_and_repeat_boundaries_roundtrip_unchanged` | Lossless round-trip byte-for-byte; deterministic across two runs; marker-like literals, escape and repeat boundaries unchanged; non-overlap bound (`:148`) keeps restore valid |
| F-080-AC-4 | Pass | `test_f080_ac4_all_five_placeholder_types_preserved_byte_for_byte_and_count_exact`, `test_f080_ac4_repeated_placeholder_only_text_keeps_exact_placeholder_counts`, `test_f080_ac4_leak_scan_compressed_output_has_zero_raw_secrets_and_is_mask_stable`, `test_f080_ac4_outbound_llm_payload_in_lossless_mode_carries_placeholders_and_zero_raw_secret`, `test_f080_ac4_fallback_payload_and_compression_trace_remain_leak_free` | All five placeholder types preserved with exact counts; zero raw secret in compressed output, outbound payload, fallback payload and trace; compressed output is mask-stable |
| F-080-AC-5 | Pass | `test_f080_ac5_compressor_exception_falls_back_to_masked_original_with_trace_and_baseline_charge` (×2: `compress_pair`, `compress`), `test_f080_ac5_invalid_compressed_output_falls_back_when_placeholder_or_roundtrip_check_fails` (×2: `placeholder_count`, `roundtrip`), `test_f080_ac5_verify_rejects_mask_unstable_output`, `test_f080_ac5_restore_rejects_out_of_range_and_huge_expansion`, `test_f080_ac5_restore_mismatch_equal_length_tamper_falls_back` | Every fallback path emits `compression.failed` with `outcome=fallback`, sends masked original and charges baseline `tokens_charged`; now also mask-unstable output, restore out-of-range/huge-expansion markers and equal-length restore-mismatch tamper (see above) |
| F-080-AC-6 | Pass | `test_f080_ac6_compressor_receives_only_masked_text_never_raw_secret`, `test_f080_ac6_budget_gate_and_charge_use_post_compression_tokens`, `test_f080_ac6_adapter_receives_exact_compressed_text`, `test_f080_ac6_mode_off_preserves_m017_level_effort_charge_and_trail` | Compressor receives only masked text; budget/charge use post-compression tokens; adapter receives exact compressed text; M-017 level/effort/charge/trail unchanged under off |
| F-080-AC-7 | Pass | `test_f080_ac7_schema_declares_context_compression_mode_enum_off_lossless_default_off`, `test_f080_ac7_put_lossless_persists_and_invalid_value_is_422_enum_violation_with_zero_rows`, `test_f080_ac7_shipped_composition_keeps_existing_keys_and_adds_context_compression`, `test_f080_ac7_default_catalog_empty_bare_app_boots_and_runs_mode_off`, `test_f080_ac7_http_write_of_lossless_takes_effect_for_next_run_step` | Registry enum `off|lossless`, default `off`; invalid PUT → 422 `enum_violation` with zero stored rows; shipped composition adds only `context_compression.mode`; empty-catalog boot runs mode off; HTTP PUT lossless takes effect on next step |

## Constraints verified against Oracle + read source (`20ef33b74`)

- **Order `mask → compress → verify → budget → adapter`:** `runtime.py:680-681` masks before
  compression; `:751-784` compress/verify/fallback block sits before `attempt_charge` at `:787`
  and the extension gate; `:806-811` budget check; `:825-846` adapter call receives the
  compressed (or fallback masked) text. Covered by AC-6 order/budget/adapter tests and the
  mode-off baseline tests.
- **Placeholder counts / round-trip / mask stability:** `context_compression.py:240-284` —
  ordered redacted-tag equality and `mask(out) == out` for both sides at `:271-276`, then
  `restore` equality at `:277-280`; any exception → `False` at `:282-283`.
- **Restore bounds:** `context_compression.py:47-50` cap and `:188-189, :210-221` immediate
  `ValueError` on out-of-range length before appending; non-overlapping match limit at `:148`.
- **Zero raw secret outbound:** AC-4 leak-scan, outbound-payload and fallback tests on
  `test_compression_zero_leak.py`; compressor receives only masked text (AC-6).
- **Fallback trace:** `compression.failed` with baseline `tokens_before == tokens_after`,
  `tokens_saved == 0`, `StepRecord.tokens_charged == baseline` asserted in all AC-5 paths
  including the three new negative controls.
- **Settings key:** `context_compression.mode`, enum `off|lossless`, default `off`
  (`context_compression.py:30-32`, `:286-320`; registry enum AC-7 tests).

## Scope / invariants

- **No migration, no new table:** `SCHEMA_VERSION = 6` unchanged
  (`app/storage/migrations.py:36`); `migrations.py` not in `git diff --name-only
  03b07b0f5..HEAD`; no storage module touched at all.
- **Forbidden paths untouched:** `git diff --name-only 03b07b0f5..HEAD --` for
  `app/storage/migrations.py`, `app/agents/complexity.py`, `app/agents/reasoning_settings.py`,
  `app/cli`, `app/ingestion`, `app/extensions/skills`, `app/evidence/report.py`,
  `app/evidence/campaign_report.py`, `app/api/events.py` → **empty output** (exit 0).
  `WS_EVENT_NAMES` in `app/api/events.py:31-40` unchanged (8 frozen names).
- **Changed paths `03b07b0f5..HEAD` (19):** ADR-020; M-023 docs (`_state.md`, BA lean spec,
  design plan, threat model, security review, reviewer report, dev report, QA w1/w2 reports,
  acceptance map, F-080/F-081 briefs); `docs/intel/_gates.json` (fix commit adds the M-023
  declared suite entry — gate declaration, no product behaviour); product
  `app/agents/context_compression.py`, `app/agents/runtime.py`, `app/api/server.py`; tests
  `test_context_compression.py`, `test_compression_zero_leak.py`.
- **F-081 out of scope:** `_features/F-081-project-memory/feature-brief.md:6` still
  `status: proposed`; no design/code rows for F-081.
- **No `knowledges/` dependency:** `context_compression.py` imports only `re`, `typing`,
  `app.security.secret_masker` and `app.settings.registry`; `check_layers.py` clean (138 files).
- **Test seat boundary:** QA modified only the QA-owned oracle test file and QA docs; product
  source was read, never edited (`git status --porcelain -- services/agent-orchestrator/app`
  empty).

## Findings, notes, residual risk

- **No blocking defect** on `20ef33b74`. Both security-review closure oracles
  (`SR2_VERIFY_MASK_STABILITY`, `SR4_RESTORE_BOUNDS`) now have permanent, executed negative
  controls, and every F-080 AC-1..AC-7 has a green mapped test.
- `note:` the two `tests_call_production` gate advisories (the oracle imports production
  modules by design) are advisory only; `secret_scan` 0, `no_tautological_acceptance` 0,
  `report_counts_match_map` 0.
- `risk:` R1 (LLM answer quality when repeated content is back-referenced) and R3 (no ms-latency
  target fixed by the analyst) remain design-plan product risks outside this gate; no
  regression observed in the 7-file slice.
- `note:` the two new AC-5 runtime fallback tests and the restore-bound test assert their
  preconditions (`restore(candidate) == original`, `mask(candidate) != candidate`, etc.) so
  they fail red if either fix is reverted.
