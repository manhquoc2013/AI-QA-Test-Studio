---
module: M-030
feature-name: Work Evaluation & Reasoning Policy
stage: engineering-qa-engineer-wave-2
wave: 2
verdict: Pass
date: 2026-12-21
revision: dde0be967e4a01b35b2a011fcdc39385815a7a4a
working-tree: "QA wave-2 oracle fixes only: services/agent-orchestrator/tests/test/test_eval_harness.py, services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py (no app source)"
criteria: 13
passed: 13
failed: 0
security_closure_verified: 6
security_closure_failed: 0
security_closure_oracle_gaps: 5
---

# QA Wave 2 Validation Report — M-030 "Work Evaluation & Reasoning Policy"

## Verdict

**Pass.** All 13 acceptance criteria (F-099 AC-1..AC-4, F-100 AC-5..AC-8,
F-101 AC-9..AC-13) are green on the handed-over validation revision
`dde0be967e4a01b35b2a011fcdc39385815a7a4a` ("fix(M-030): reviewer blockers B1-B3 and
AC-11 oracle re-baseline") with the two evidence-audit oracle fixes in the working
tree. All 4 declared `white_box_scopes.M-030` groups pass with fresh receipts
(110 passed / 110 combined), the 10-file slice passes (102 passed / 102), ruff is
clean and `check_layers.py` is clean. The 6 security closures (SEC-M030-01..05,
SEC-M030-C1) are verified against the shipped code; SEC-M030-C1's settings 422/audit
branch and shared `_esc` are oracle-covered, and the remaining named oracle-coverage
gaps are recorded below for the release note.

No application source, `docs/intel/**`, `_state.md` or other module was edited.
`qa/07-qa-report-w1.md` is signed evidence (locked in `docs/intel/_meta.json`) and is
intentionally left at its wave-1 baseline content.

## Rework after evidence audit (M1, M2, M3)

`utility-evidence-auditor` returned Changes-requested with two `UNSUPPORTED_ORACLE`
findings and one recommendation. All are addressed:

| Finding | Change made (why) | Where |
|---|---|---|
| **M1 (C5) — F-101 AC-13 calibration oracle non-discriminating** — the test seeded `eval_scorecards` with `suite='agent-baseline'` while `CALIBRATION_SUITE='reasoning_policy'` (`app/agents/reasoning_calibration.py:19,84`), so calibrated thresholds were never derived or asserted. | Reworked `test_f101_ac13_calibrated_true_deterministic_offline_and_fallback_without_eval_data`: (1) seeds the row with `suite=CALIBRATION_SUITE` (`reasoning_policy`) and asserts `CALIBRATION_SUITE == "reasoning_policy"`; (2) computes `calibrated_thresholds = thresholds_for_score(0.8)` from the shipped function (= **(20, 46, 78)** on `dde0be967`, not the auditor's `(20,46,83)`; high = `(60*130+50)//100 = 78`) and asserts they differ from `BAND_THRESHOLDS` (15, 35, 60); (3) makes the runtime step roleless with `system="x"*1600` (prompt 1601 chars → 4 points), `task_class="analysis"` (10), `context_items=1` (3) so the score is exactly 17 — "low" under default bands, "minimal" under the calibrated bands; (4) asserts `fallback.level == default_level`, `first.level == calibrated expected_level`, and `first.level != fallback.level` / `first.effort != fallback.effort`, plus determinism and zero network. If calibration were ignored or read another suite, `first.level` would be "low" and the test fails. | `services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py` |
| **M2 (C7) — F-099 AC-2 stored row variant not fully asserted** — only `suite`/`variant` + replay equality were checked; `prompt_version`, `model_key`, `policy_version` could be empty/NULL and still pass. | Reworked `test_f099_ac2_replay_byte_identical_and_compare_scorecards_deltas` to require the fixture suite declaration (`info["data"]["prompt_version"]` = `"1"`, `["model_key"]` = `"offline-fixture"`) and assert on both stored rows: `suite`, `variant == "replay"`, `prompt_version`, `model_key`, `policy_version == "m017.2"`, and non-empty `created_at`, before the byte-identical replay comparison. | `services/agent-orchestrator/tests/test/test_eval_harness.py` |
| **M3 (recommendation) — QA receipt cited parent `ec6de17a7`** | Re-ran all declared groups, the 10-file slice, focused security slice, ruff and `check_layers.py` on the reworked tree; refreshed every `qa/acceptance-map.json` row with the new receipts and recorded revision `dde0be967` here. | this report + `qa/acceptance-map.json` |

## Environment and commands (revision `dde0be967` + 2 oracle test fixes)

- Base revision: `dde0be967e4a01b35b2a011fcdc39385815a7a4a` (HEAD). Working tree carries
  only the two oracle test fixes above (`git diff --numstat`: `test_eval_harness.py`
  26+/0-, `test_reasoning_policy_v2.py` 47+/7-); `git diff` on the QA docs and M-030
  app source is empty.
- Runtime: Python 3.12.3, pytest 9.2.0, win32; fully offline (no network/model calls).
- Declared M-030 white-box commands (`docs/intel/_gates.json` `white_box_scopes.M-030`,
  cwd repo root). All 4 executed through `test_runner` with the exact declared file
  lists on the current tree:

| # | Declared command (cwd repo root) | Receipt | Result | Duration |
|---|---|---|---|---|
| 1 | `pytest services/agent-orchestrator/tests/test/test_eval_harness.py` | `run_call_00_bWsChoD1WHxyCBvD9A5w5327` | **6 passed / 6**, exit 0 | 1.18 s |
| 2 | `pytest services/agent-orchestrator/tests/test/test_work_scorecard.py` | `run_call_00_JZaihnESDVU6h4OtTf8e7910` | **5 passed / 5**, exit 0 | 1.13 s |
| 3 | `pytest services/agent-orchestrator/tests/test/test_reasoning_policy_v2.py services/agent-orchestrator/tests/test/test_reasoning_compat.py` | `run_call_00_ET_v4QkkoaG49pQ9Dbm3vwd1121` | **6 passed / 6**, exit 0 | 1.28 s |
| 4 | `pytest services/agent-orchestrator/tests/test/test_reasoning_runtime.py ... test_reasoning_complexity.py test_campaign_report.py test_settings_registry.py test_settings_api.py test_settings_resolve.py` (8 files, exact list in `_gates.json`) | `run_call_01_kvnpzZaSy8RhvQHDLzuv7849` | **93 passed / 93**, exit 0 | 3.63 s |

Combined across the 4 declared groups: **110 passed / 110, 0 failed, 0 skipped**.

- 10-file gate slice (cwd `services/agent-orchestrator`, exact file list from the brief):

```text
pytest tests/test/test_eval_harness.py tests/test/test_work_scorecard.py \
  tests/test/test_reasoning_policy_v2.py tests/test/test_reasoning_compat.py \
  tests/test/test_reasoning_runtime.py tests/test/test_reasoning_policy.py \
  tests/test/test_reasoning_signals.py tests/test/test_context_compression.py \
  tests/test/test_campaign_report.py tests/test/test_headless_cli.py -q
```

  Receipt `run_call_02_WBnOZjOAJDQJwLsgqDTY9432`: **102 passed / 102**, exit 0,
  24.46 s.

- Lint (cwd `services/agent-orchestrator`): `python -m ruff check app tests` →
  exit 0, `All checks passed!`.
- Import invariants: `python scripts/check_layers.py` (cwd repo root) → exit 0,
  `check_layers: OK - 195 file(s) scanned, imports clean`.
- Exact-file test command: no refusal occurred; every test command above was an
  exact-file `test_runner` invocation on the current tree.
- Focused security-closure slice (cwd `services/agent-orchestrator`, node-id targets):
  receipt `run_call_01_HCIpaegvKL2niEQB5Q0h3386`, **6 passed / 6**, exit 0, 1.31 s:
  - `test_eval_harness.py::test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx`
  - `test_eval_harness.py::test_f099_ac4_zero_network_zero_llm_and_schema_v8_untouched`
  - `test_work_scorecard.py::test_f100_ac7_route_gate_404_upsert_reproducible_and_offline`
  - `test_reasoning_compat.py::test_f101_ac12_status_and_preview_expose_v2_signals_factors_and_read_only`
  - `test_reasoning_compat.py::test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app`
  - `test_campaign_report.py::test_the_page_escapes_user_text_and_carries_no_external_asset`

## Acceptance criteria — AC-1..AC-13 (13/13 pass)

All 13 rows in `qa/acceptance-map.json` are `status: pass` with real collected test
names; each row's evidence carries the `dde0be967` receipts, followed by the earlier
wave-2 and wave-1 rework history.

| AC | Oracle test (file) | Wave-2 rework receipt | Result |
|---|---|---|---|
| F-099 AC-1 | `test_f099_ac1_baseline_suite_scores_ten_of_ten_exit_zero_and_one_row` + negative control `test_f099_ac1_negative_control_scores_nine_of_ten_with_row_and_exit_one` (`test_eval_harness.py`) | group 1 `run_call_00_bWsChoD1WHxyCBvD9A5w5327`; slice `run_call_02_WBnOZjOAJDQJwLsgqDTY9432` | Pass |
| F-099 AC-2 | `test_f099_ac2_replay_byte_identical_and_compare_scorecards_deltas` (`test_eval_harness.py`) — strengthened per M2: asserts stored `prompt_version` / `model_key` / `policy_version` | group 1; slice | Pass |
| F-099 AC-3 | `test_f099_ac3_broken_fixture_is_typed_error_without_partial_row` + `test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx` (`test_eval_harness.py`) | group 1; slice; focused `run_call_01_HCIpaegvKL2niEQB5Q0h3386` | Pass |
| F-099 AC-4 | `test_f099_ac4_zero_network_zero_llm_and_schema_v8_untouched` (`test_eval_harness.py`) | group 1; slice; focused | Pass |
| F-100 AC-5 | `test_f100_ac5_twenty_case_counts_pass_rate_and_verdict` (`test_work_scorecard.py`) | group 2 `run_call_00_JZaihnESDVU6h4OtTf8e7910`; slice | Pass |
| F-100 AC-6 | `test_f100_ac6_heal_retry_usage_latency_and_evidence_match_db` + `test_f100_ac6_no_usage_rows_yield_null_tokens_cost_latency` (`test_work_scorecard.py`) | group 2; slice | Pass |
| F-100 AC-7 | `test_f100_ac7_route_gate_404_upsert_reproducible_and_offline` (`test_work_scorecard.py`) | group 2; slice; focused | Pass |
| F-100 AC-8 | `test_f100_ac8_campaign_report_adds_scorecard_block_only` (`test_work_scorecard.py`) | group 2; slice | Pass |
| F-101 AC-9 | `test_f101_ac9_runtime_loads_seven_signals_and_factor_breakdown_sums_to_score` (`test_reasoning_policy_v2.py`) | group 3 `run_call_00_ET_v4QkkoaG49pQ9Dbm3vwd1121`; slice | Pass |
| F-101 AC-10 | `test_f101_ac10_default_policy_golden_matches_m017_1_and_keeps_knobs` (`test_reasoning_compat.py`) | group 3; slice | Pass |
| F-101 AC-11 | `test_f101_ac11_profile_bounds_clamp_effort_and_reason_profile_clamp` (`test_reasoning_policy_v2.py`) | group 3; slice | Pass |
| F-101 AC-12 | `test_f101_ac12_status_and_preview_expose_v2_signals_factors_and_read_only` (`test_reasoning_compat.py`) | group 3; slice; focused | Pass |
| F-101 AC-13 | `test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app` + `test_f101_ac13_calibrated_true_deterministic_offline_and_fallback_without_eval_data` — strengthened per M1: seeds `suite='reasoning_policy'` score 0.8 and asserts calibrated bands (20, 46, 78) flip the decision vs defaults | group 3; slice; focused (sets/422 branch) | Pass |

**13 / 13 pass, 0 failed.**

## Security closure verification (SEC-M030-01..05, SEC-M030-C1)

Closure sources: `security/03-threat-model.md` §Must-fix items and
`security/06-security-review.md` (all Closed, 0 Critical/High open; corroborated by the
evidence audit C6). Implementation verified at `dde0be967`. The signed oracle files
were not edited for security coverage; gaps below are named for the release note.

| ID | Shipped control (code evidence at `dde0be967`) | Oracle coverage on `dde0be967` | Disposition |
|---|---|---|---|
| **SEC-M030-01** — token gate / single mount | `app/api/server.py:223-253`: `_token_matches` (constant-time UTF-8 compare; non-ASCII/encoding error → False) and `_require_settings_token` (fail-closed when token unset; 401 + `WWW-Authenticate: Bearer`). One mount each: `reasoning_router` `server.py:424`, `eval_router` `server.py:493`, `scorecard_router` `server.py:494`, all `dependencies=[Depends(_require_settings_token)]`; grep confirms no second `include_router` for any of the three. | Missing-bearer 401 asserted on all 5 routes: `test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx` (`/eval/run`, `/eval/scorecards`: 401 + `WWW-Authenticate: Bearer` + `snapshot_counts` unchanged), `test_f100_ac7_*` (`/campaigns/{id}/scorecard`: 401 + snapshot unchanged), `test_f101_ac12_*` (`/reasoning/status`, `/reasoning/preview`: 401). Receipts: group 1/2/3 + focused `run_call_01_HCIpaegvKL2niEQB5Q0h3386`. | **Implemented; partially oracle-covered — named gap:** wrong-token and non-ASCII-bearer variants and a `set_trace_callback` 0-statement proof were not exercised on these 5 routes by the M-030 oracle; `WWW-Authenticate` is asserted only on the two `/eval/*` routes. (Shared `_require_settings_token` wrong/non-ASCII branches are covered on other routes, e.g. `test_f026_hardening.py::test_a_non_ascii_token_closes_with_1008`.) |
| **SEC-M030-02** — label secret scan / length / CLI masking | `app/evaluation/harness.py:28,97-110` `_check_label` (`contains_secret_literal` → `secret_literal`, `len > MAX_LABEL_CHARS(64)` → `label_too_long`, blank/typed → `invalid_label`), applied to `variant`, `prompt_version`, `model_key`, `policy_version` at `harness.py:152-158`; row stored only after `run_eval` succeeds. `app/api/eval_router.py:28-36`: `EvalRunRequest` `extra="forbid"`, `max_length=64` on labels; `_typed` (`eval_router.py:53-67`) maps `EvalError` → typed 422 and masks the message. CLI (`app/cli/eval_run.py`) returns exit 2 on typed error and masks output. | No M-030 oracle sends a secret-shaped label, an over-length label, or checks CLI exit 2 / 0 rows. | **Implemented (code-verified); named gap:** no oracle coverage in the signed test files; release note must record it (422 `secret_literal` / CLI exit 2, 0 rows, no secret bytes in output). |
| **SEC-M030-03** — suite allowlist, no `fixtures_dir` over HTTP | `app/evaluation/fixtures.py:20` `SUITE_NAME_RE = ^[a-z0-9][a-z0-9_-]{0,63}$`; `resolve_suite_path` (`fixtures.py:58-69`) rejects any non-matching name before the join and confines the resolved file with `relative_to(base)`; fixture `version` validated as a positive int (`fixtures.py:163`). `EvalRunRequest` accepts only `suite/variant/prompt_version/model_key` (`extra="forbid"`; no `fixtures_dir`); `GET /eval/scorecards` rejects a bad slug with 422 `invalid_suite` (`eval_router.py:93-97`); unknown suite → typed 404 (`suite_not_found`). | `test_f099_ac3_api_eval_routes_token_gate_and_typed_4xx`: unknown slug typed 4xx, missing suite 422, 0 rows. Receipt: group 1 + focused. | **Implemented; partially oracle-covered — named gap:** traversal inputs (`../x`, `../../etc/passwd`, `C:\x`, `a/b`, `""`) and a `Path.read_text` spy are not exercised by the oracle. |
| **SEC-M030-04** — calibration NaN / out-of-range never raises | `app/agents/reasoning_calibration.py:65-71` `_valid_score` rejects `bool`, non-numeric, non-finite, `<0`, `>1`; `calibration_from_connection` (`74-105`) wraps the SQL read and threshold derivation in `try/except` → `DEFAULT_CALIBRATION` (`BAND_THRESHOLDS` = 15/35/60); `thresholds_for_score` (`48-62`) clamps `low∈[1,97]`, `medium∈[low+1,98]`, `high∈[medium+1,100]` (strict `t1<t2<t3`, all in `[1,100]`; score 0.8 → (20, 46, 78)). `calibration_for` fails open to `False`/default on settings error. | `test_f101_ac13_calibrated_true_deterministic_offline_and_fallback_without_eval_data` (now: `reasoning_policy` score 0.8 row → calibrated bands applied and decision flipped vs default; no row → default policy; offline) and `test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app`. Receipt: group 3 + slice. | **Implemented; partially oracle-covered — named gap:** rows with `score` NaN, `-1`, `2.0`, `1e309`, TEXT, and a missing table are not exercised by the oracle (code path verified never-raise → defaults). |
| **SEC-M030-05** — preview bounds / unknown role | `app/api/reasoning_router.py:46-92`: `MAX_PREVIEW_CHARS=100_000`, `MAX_SIGNAL_COUNT=100_000`, `MAX_SIGNAL_LABEL=64`; `PreviewSignals` / `PreviewRequest` `extra="forbid"`, strict ints `context_items`/`ambiguity_markers ∈ [0, 100_000]`, `required_tools ∈ [0, 10_000]`, `retry_count ∈ [0, 100]` (bool rejected by `strict=True`), `artifact_kind`/`task_type`/`role` `max_length=64`, `text` 1..100_000 → bound violations are typed 422, never 500. `preview` (`96-203`): unknown role → `read_profile` returns None → `clamp_level` gets `None` bounds (`178-188`) → no clamp, reason unchanged; flat-vs-nested precedence via `model_fields_set` (`128-147`). | `test_f101_ac12_*` covers the 401 gate and the valid 4-new-signal preview (7 factors, read-only). Receipt: focused `run_call_01_HCIpaegvKL2niEQB5Q0h3386`. | **Implemented; partially oracle-covered — named gap:** `retry_count=10**6`, negative ints, 10k-char `artifact_kind`, `role="nope"`, `retry_count=true` are not exercised by the oracle; response shape is enforced by the Pydantic model (422 on bounds), code-verified. |
| **SEC-M030-C1** — boundary hygiene (details/summary whitelist, report `_esc`, settings 422/audit) | `harness.py:113-131`: `details_json` whitelists `{case_id, agent, metrics, passed}` (no fixture `input`/`output`/`expected`); `evaluate_suite` copies nothing else; fixture errors name field/case only. `app/campaigns/scorecard.py:174-204`: `compute_scorecard` returns the fixed summary (counts/rates/nullable numbers) and `store_scorecard` adds `campaign_id`. `app/evidence/campaign_report.py:44,206-208`: scorecard table renders `_esc(key)` and `_esc(_scorecard_text(value))`. Settings: `reasoning.calibrated` invalid type → 422 with 0 `app_settings` + 0 audit rows; valid → 1 row + 1 audit row. | Settings branch oracle-covered: `test_f101_ac13_calibrated_setting_registry_ladder_audit_422_and_bare_app` (`row_counts` `(0,0)` on 422, `(1,1)` then `(2,2)` on valid writes; receipt group 3 + focused). `_esc` on the same renderer proven by `test_campaign_report.py::test_the_page_escapes_user_text_and_carries_no_external_asset` (`&lt;script&gt;`; receipt group 4 + focused). | **Implemented; settings and shared `_esc` oracle-covered; named gaps:** a scorecard-cell `<script>` injection case and an explicit `input`/`output`/`expected` sentinel leak-scan over `details_json`/`summary_json`/`/eval/scorecards` are not asserted in the M-030 oracle (whitelist construction verified in code). |

Security closure verdict: **6/6 controls verified in shipped code; 0 failed controls;**
1 closure branch (SEC-M030-C1 settings 422/audit) plus shared `_esc` fully oracle-covered;
5 closures carry named oracle-coverage gaps above (all "should-fix, non-blocking" in
the threat model; no Critical/High open).

## Wave-1 rework reconciliation

`qa/07-qa-report-w1.md` is signed evidence (locked in `docs/intel/_meta.json`) and stays
at its wave-1 baseline content: it records the earlier **Blocked** verdict (3 QA-owned
blockers, red suite). That baseline is historical; the post-rework receipts live in
`qa/acceptance-map.json` and `dev/05-dev-w1-work-evaluation.md`:

| Origin | Receipt | Scope | Result |
|---|---|---|---|
| QA wave-1 rework | `run_call_00_NSoAR7T499vDuz6JAa7x3916` | 4 oracle files (test_eval_harness 6, test_work_scorecard 5, test_reasoning_policy_v2 3, test_reasoning_compat 3) | 17 passed / 17, 2.08 s, exit 0 |
| QA wave-1 rework | `run_call_00_bn7UvXarCp1bMUGkBtnu2938` | 10-file slice | 102 passed / 102, 24.08 s, exit 0 |
| Developer wave-1 | `run_call_00_D98bhaOy5MdVzihOMkP25623` | 10-file slice (cwd `services/agent-orchestrator`) | 102 passed / 102, 24.35 s, exit 0 |
| QA wave-2 first pass (`ec6de17a7`) | `run_call_00_lVkZKy77y3GU24yAjxPX6199` | 10-file slice | 102 passed / 102, 25.86 s, exit 0 |
| QA wave-2 rework (`dde0be967`) | `run_call_02_WBnOZjOAJDQJwLsgqDTY9432` | 10-file slice | 102 passed / 102, 24.46 s, exit 0 |
| QA wave-2 rework (`dde0be967`) | 4 group receipts in the table above | declared `white_box_scopes.M-030` groups | 110 passed / 110, exit 0 |

Reconciliation: the wave-1 blockers (AC-3 empty snapshot/extensions root, AC-11 partial
profile fixture, 2 QA lint findings) were fixed in the oracle files before the wave-1
rework receipts; the signed `07-qa-report-w1.md` baseline was not rewritten. The first
wave-2 pass on `ec6de17a7` was superseded by `dde0be967` (reviewer blockers B1-B3 +
AC-11 oracle re-baseline) and the evidence-audit rework (M1/M2); the current receipts
above are on the reworked tree. The upstream figures agree (17 = 6+5+3+3; 102 = 10-file
slice; 110 = 4 declared groups).

## Residual gaps (for the release note)

1. **Security oracle coverage gaps (named above)** — SEC-M030-01 wrong/non-ASCII bearer
   and `set_trace_callback` 0-statement proof on the 5 M-030 routes; SEC-M030-02 label
   secret-scan/length/CLI exit-2; SEC-M030-03 traversal inputs + `read_text` spy;
   SEC-M030-04 invalid score rows (NaN/-1/2.0/1e309/TEXT/missing table); SEC-M030-05
   preview bound/bool/unknown-role cases; SEC-M030-C1 scorecard `<script>` cell and
   details/summary sentinel leak-scan. All controls are implemented and code-verified;
   the signed test files are outside this seat's security-write scope, so these remain
   follow-up oracles for the test owner (not release-blocking: threat model marks them
   should-fix / non-blocking, 0 Critical/High open).
2. **Closed in this rework:** evidence-audit M1 (AC-13 calibration oracle now seeds
   `suite='reasoning_policy'` score 0.8 and discriminates calibrated (20, 46, 78)
   banding from default (15, 35, 60)) and M2 (AC-2 oracle now asserts stored
   `prompt_version` / `model_key` / `policy_version`).
3. **Designer-chosen constants** (OD-3 `HEAL_BANDS`, OD-5 `profile_clamp`,
   OD-6 calibration formula / `CALIBRATION_SUITE="reasoning_policy"`) carry no spec
   value; product-owner disposition (R3) remains open per the threat model.
4. **Residual acceptances** (single local operator token, shared loopback token across
   `/eval/*`, `/campaigns/{id}/scorecard`, `/reasoning/*`; same-OS-user fixture/DB/report
   ownership) remain product-owner disposition (R4).
5. **No rendered-UI evidence** is owed: M-030 is an offline API/CLI/library feature with
   0 UI in scope.
6. `qa/07-qa-report-w1.md` intentionally retains its signed wave-1 baseline; readers
   must take post-rework evidence from this report and `qa/acceptance-map.json`.
