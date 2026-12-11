# Wave 2 — verification battery, M-017 candidate `d907e5391`

Revision `d907e5391185d07ceb8ebe6c179ade565df1a8c2`, tree holds it for every M-017 path (working changes below are mine, in `qa/**` and the oracle tests).
**Result: Changes-requested — 17 of 19 green, 2 pending from one root cause.** `F-063-AC-2` and `F-063-AC-3` are red on the scaled-ceiling path; everything the developer changed otherwise verifies.

## 1. Battery (all executed on this revision)

| Command | Where | Result |
|---|---|---|
| `pytest test_reasoning_{complexity,signals,policy,runtime}.py -q` | `services/agent-orchestrator` | exit 1 · **48 passed, 3 failed** in 2.46 s — the three failures are the new F-063-AC-2/AC-3 acceptance cases that prove §2.1; every other case is green |
| 8-file regression: `test_agent_runtime_contracts`, `test_llm_factory`, `test_settings_api`, `test_settings_registry`, `test_settings_resolve`, `test_model_bindings`, `api/test_f026_hardening`, `acceptance/test_f006_sqlite_schema` | idem | exit 0 · **70 passed**, 1 pre-existing collection warning, 13.95 s |
| `python -m ruff check app tests` | idem | exit 0 · **All checks passed!** |
| `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` | `apps/desktop-ui` | exit 0 · **10 tests, 10 pass, 0 fail, 0 skipped** (receipt `run_call_00_QDLG0fGwc0k8WdeUbcPT7314`) — the override case I unskipped now executes |
| `ai-kit verify --as-gate --module M-017` | root | **`would_pass: true`**, 0 blocking findings; `acceptance_oracle 0`, `no_tautological_acceptance 0`, `secret_scan 0`, `report_counts_match_map 0`; `white_box_suite` deferred to Pass |
| `ai-kit verify --scopes no_tautological_acceptance --module M-017` | root | **0 findings**, 0 failed, 0 warnings |
| `pytest test_m017_w2_probe.py -q` (probe, since folded into the suite) | idem | **3 failed, 4 passed** — first sighting of §2.1; the three reds are now permanent cases in `test_reasoning_runtime.py`, the four passes became durable tests |

## 2. Grading — 19 Must ACs

**G** = executing assertion on this revision · **P** = pending, with the proof gap named.

| AC | St | Proof / gap |
|---|---|---|
| F-061-AC-1 | G | `ac1_same_signals_…_1000_times`, `ac1_decisions_add_no_client_calls`, `decision_is_deterministic` |
| F-061-AC-2 | G | `ac2_single_signal_contribution` — every published point; `ambiguity 6`/`retry 7` via the saturation class |
| F-061-AC-3 | G | `ac3_band_boundaries`, `ac3_score_stays_in_range_over_signal_grid`, `score_is_clamped` |
| F-061-AC-4 | G | `ac4_degenerate_input_never_raises` |
| F-061-AC-5 | G | `ac5_pure_no_network_no_database`, `ac5_source_has_no_io_imports`, `ac5_latency_budget` |
| F-061-AC-6 | G | `ac6_golden_vector_is_frozen`, `ac6_golden_vectors_through_decide_effort`. **I retract my earlier D1b**: the golden table has six rows (minimal/medium/high ×2) and **no `low` row**, so nothing pinned the wrong multiplier — the wave-1 refutation is correct |
| F-062-AC-1 | G | `ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` |
| F-062-AC-2 | G | `ac2_override_beats_auto_decision`, `ac2_override_pins_every_retry` |
| F-062-AC-3 | G | `ac3_project_beats_workspace_beats_global`, `ac3_deleting_every_layer_returns_to_auto` |
| F-062-AC-4 | G | `ac4_second_attempt_escalates_one_band`, `ac4_third_attempt_is_clamped_to_low`, `retry_escalates_and_caps`, `test_reasoning_policy.py:305` (see §3) |
| F-062-AC-5 | **G** | `ac5_no_user_mode_key_is_registered`; UI `…no interactive reasoning control in the settings surface`, `…renders the read-only line with the automatic copy`, and **`…passes the winning override row to the line` — unskipped, green**: `SettingsDialog` now resolves `reasoning.override` via `useReasoningOverride()` (`is_set === true`, `source.scope`) and passes `override={reasoningOverride}` |
| F-062-AC-6 | G | `ac6_registry_merge_keeps_every_key`, `ac6_default_registry_stays_empty_and_bare_app_boots`, `ac6_bare_app_decision_falls_back_to_auto` |
| F-063-AC-1 | G | `ac1_unsupported_provider_payload_has_no_effort_field`, `ac1_supporting_provider_receives_the_decided_effort`, frozen `scripted_client_keeps_its_call_shape`. `FallbackClient` now conditions on the primary and intersects both declared sets (`factory.py:36-48`) — my D5 closed |
| F-063-AC-2 | **P** | remap half green + **new** `ac2_present_but_empty_declaration_sends_no_effort` (green). **Ceiling half red**: `ac2_unsupported_provider_keeps_the_level_ceiling` — with `base_max_tokens=1024` the unsupported branch sends `max_tokens=1024` where the level ceiling is 1536 (§2.1) |
| F-063-AC-3 | **P** | green: `ac3_multiplier_table_is_the_spec_table` (new — 1.0/1.25/1.5/2.0 now correct), `ac3_explicit_base_is_never_inflated_on_the_wire`, `ac3_minimal_level_keeps_the_base_ceiling`, `ac3_budget_refusal_precedes_the_provider_call`. **Red**: `ac3_binding_base_is_scaled_onto_the_wire_and_trail` (1024 ≠ 1536, trail too) and `ac3_charge_is_estimate_plus_the_level_ceiling` (budget `estimate+1535` is admitted, `StepFailed` never raised) |
| F-063-AC-4 | G | `ac4_trail_has_one_record_per_attempt`, `ac4_replay_appends_no_record`, `ac4_trail_carries_the_explanation_fields` |
| F-063-AC-5 | G | `ac5_preview_contract_is_pure_and_gated` — extended in place: exactly the 8 BR-7 keys, `factors[]` is 7 × `{signal, points, capped}`, `policy_version == "m017.1"`, no `task_steps` row; plus `ac2_preview_reports_the_project_override` |
| F-063-AC-6 | **G** | `ac6_reason_set_is_closed_at_six` + **`ac6_out_of_set_reason_is_rejected` rewritten to the real surface**: `parse_reason("because")` raises `UnknownReasonError` with `code == "unknown_reason"`, and `POST /reasoning/preview {"reason":"because"}` → **422 `unknown_reason`** while `auto_complexity` → 200 |
| F-063-AC-7 | G | `ac7_kill_switch_suppresses_effort` |

### 2.1 The one root cause behind both P rows

`app/agents/complexity.py:221-240` infers `is_explicit = max_tokens is not None` when `explicit` is not passed, and `runtime.py:331` calls `ceiling_for(base, level)` with the binding base as an int — so `is_explicit` becomes `True` and the multiplier is skipped.

Executed evidence (temporary probe, `analysis.design`, 16 000-char prompt, `base_max_tokens=1024`, level `medium`):

| Assertion | Expected (AC-3) | Observed |
|---|---|---|
| wire `max_tokens` | 1536 | **1024** |
| trail `token_ceiling` | 1536 | **1024** |
| charge vs budget `estimate + 1535` | refused | **admitted** (charge is `estimate + 1024`) |
| unsupported branch payload (`healing.plan`, base 1024) | no `reasoning_effort`, `max_tokens=1536` | no effort ✓, `max_tokens=1024` ✗ |

Fix is one line at `runtime.py:331`: `ceiling_for(base, level, explicit=False)`. The three failing cases above are now permanent and mapped in `qa/acceptance-map.json`, so the red is executable for the next seat rather than described: `test_f063_ac3_binding_base_is_scaled_onto_the_wire_and_trail`, `test_f063_ac3_charge_is_estimate_plus_the_level_ceiling`, `test_f063_ac2_unsupported_provider_keeps_the_level_ceiling`. They turn green with that one line and no oracle change.

## 3. Decision on the BR-062-3 conflict (as the oracle author)

**Keep `test_reasoning_policy.py:305` at `reason == "retry_escalation"`; the developer's conditional must not land in the form that compared consecutive attempts.**

Evidence: `BR-062-3` says `reason = retry_escalation` **iff** `attempt > 1 and level > level(attempt 1)` — the comparison anchor is **attempt 1**, not the previous attempt. `F-062-AC-4`'s own Then clause is `attempt 3 vẫn low với reason = retry_escalation` for a step whose attempt 1 is `minimal`. In that scenario `level(3) = low > level(1) = minimal`, so `retry_escalation` is exactly what BR-062-3 requires; "low → low" compares attempts 3 and 2, which the rule never does. Re-pinning to `auto_complexity` would contradict the AC text.

Residual, **not blocking** (no AC Then clause is violated): the code still sets `retry_escalation` for *every* `attempt > 1`, so a retry that never leaves attempt 1's band is mislabelled. Executed repro — `AgentRuntime(_Recorder(['not json', '{"answer":"ok"}']), max_retries=1).run_step("analysis.design", user="x"*16000)` → `[(1,'medium','auto_complexity'), (2,'medium','retry_escalation')]`; BR-062-3 wants `auto_complexity` at attempt 2 because the level did not rise. Owner `backend-developer`; fix is to compare against the attempt-1 level, which keeps AC-4 green.

## 4. Oracle and scope changes I made (qa scope only)

`test_reasoning_runtime.py`: AC-6 test rewritten to prove the refusal surface (was proving only `Enum`'s own `ValueError`); new `ac2_present_but_empty_declaration_sends_no_effort`; new `ac3_multiplier_table_is_the_spec_table`; AC-5 extended to the 8-key/`factors[]` contract; and the three red cases of §2.1. `apps/desktop-ui/tests/reasoning_settings.test.ts`: the override case unskipped (no assertion change needed — its regex matches the new line). `qa/acceptance-map.json`: 7 rows added/aligned (the five `test_reasoning_runtime` cases, the UI override case, and the F-062-AC-5 names the wave-1 seat fixed stay). No production code touched.

## 5. Defects

| ID | Sev | Where | Expected → actual | Owner |
|---|---|---|---|---|
| **D2** | **Major (blocker)** | `runtime.py:331` + `complexity.py:233` | binding base × level multiplier on wire/trail/charge → base returned unscaled; charge `estimate + base` | backend-developer |
| R2 | Minor | `runtime.py:318` | `retry_escalation` iff level rose vs attempt 1 → set for every `attempt>1` (repro in §3) | backend-developer |
| TM-4 | Low | no `RequestValidationError` handler | a rejected preview body is echoed by FastAPI's default 422 | backend-developer (non-blocking) |
| N-1 | Low | `server.py` | design's "default stays `SettingsStore`" invariant absent | backend-developer (non-blocking) |
| N-2 | Low | `reasoning_settings.py:112` | bare `except Exception` where `UnknownSettingKey`/`ScopeError` was designed | backend-developer (non-blocking) |

Closed since wave 1: D1/D1b (multiplier correct; my D1b retracted), D3 (reason — settled in §3), D4 (empty declared set), D5 (FallbackClient), D6 (`factors[]` shape), D7 (`"m017.1"`), D8 (preview scope/`text`/`mask`), D9 (settings override), D10 (`unknown_reason`), D11 (charge oracle — superseded by the executed probe), D12 (dev report).

## 6. Gate

`ai-kit verify --as-gate --module M-017` → **would_pass: true**, 0 blockers, `acceptance_oracle` **0**, `no_tautological_acceptance` **0 findings** (and 0 in the named-scope run), `report_counts_match_map` **0**. The `white_box_suite` is `deferred-to-pass` and **will be red at `sdlc_stage_done` until §2.1 is fixed** — that refusal is the intended signal, not a defect of this report. Advisory only: `tests_call_production` 6 rows (an oracle imports the module it grades — by design).

## 7. Deferred, with owner

`_gates.json` still has **no M-017 entry** (M-011..M-018 declared) — project-manager; the battery therefore runs only from this report, not from the module gate's white-box suite. No rendered capture of the Settings line (no bundler/browser in this lane) — qa-engineer release wave. Latency oracle is machine-sensitive. `mcp.policies` vs released `mcp.policy` — business-analyst. The three Low items in §5 stay open and non-blocking.
