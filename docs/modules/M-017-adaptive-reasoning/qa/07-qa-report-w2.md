# Wave 2 — verification battery, M-017 candidate `cff7cf7f6`

Revision `cff7cf7f6f8ba4478d3ab99471165445e4a43ae6`, working tree equal on every M-017 path. Verify only: no production or test source edited by this seat.
**Result: Changes-requested** — 15 of 19 Must ACs green, 4 pending with a named proof gap; 2 acceptance-oracle gate findings red independently of my grading.

## 1. Battery (all on this revision)

| Command | cwd | Result |
|---|---|---|
| `pytest tests/test/test_reasoning_{complexity,signals,policy,runtime}.py -q` | `services/agent-orchestrator` | exit 0 · **46 passed** 4.05 s · 0 fail/skip/xfail (46 collected = 46 `def test_`) |
| `pytest test_agent_runtime_contracts test_llm_factory test_settings_api test_settings_registry test_settings_resolve test_model_bindings api/test_f026_hardening acceptance/test_f006_sqlite_schema -q` | idem | exit 0 · **70 passed**, 1 pre-existing collection warning, 9.08 s |
| `python -m ruff check app tests` | idem | exit 0 · **All checks passed!** |
| `python scripts/check_layers.py` | repo root | exit 0 · **OK — 123 file(s) scanned, imports clean** |
| `node --test tests/reasoning_status.test.ts` | `apps/desktop-ui` | exit 0 · **tests 4, pass 4, fail 0, skipped 0** (receipt `run_call_00_KxvKvnIFUootqJrnUC3N6951`) |
| `node --test tests/reasoning_settings.test.ts` | idem | exit 0 · **tests 5, pass 4, fail 0, skipped 1** — `F-062-AC-5 the dialog passes the winning override row` (reused receipt, no writes since) |
| `npm run typecheck` | idem | exit 0 · `tsc --noEmit`, no diagnostics |
| secret scan: `git grep` token-shapes over the candidate tree | repo root | 6 hits, all pre-existing synthetic fixtures in `test_secret_{masker,ref_scan}.py` / `test_generator_*`; **none in an M-017 path**; `secret_scan` gate 0 |
| `ai-kit verify --as-gate --module M-017` | repo root | `would_pass:false`, 4 blockers (§6) |

Regression files chosen because they pin the seams M-017 changes: `run_step` contract, `runtime_for(settings=)`, the 422 mapping + `WS_EVENT_NAMES==8`, registry merge, override ladder, M-016 binding, sixth mounted router, `SCHEMA_VERSION`.

## 2. Criterion grading (19 Must)

| AC | St | Proof / gap |
|---|---|---|
| F-061-AC-1 | G | `ac1_same_signals_…_1000_times` (1 000 real iterations), `ac1_decisions_add_no_client_calls` (3 decisions / 3 calls), `decision_is_deterministic` |
| F-061-AC-2 | G | `ac2_single_signal_contribution`: every published point (prompt 0/400/12k/20k; context 0/7/20; tool 0/5/9; artifact; all 5 classes; retry 0/1/2). AC rows `ambiguity 6`, `retry 7` only via the saturation class (same clamped value) |
| F-061-AC-3 | G | `ac3_band_boundaries` (14/15/34/35/59/60/100 exact), `ac3_score_stays_in_range_over_signal_grid`, `score_is_clamped` |
| F-061-AC-4 | G | `ac4_degenerate_input_never_raises` (negatives→0, unknown class→0, other artifact→5, 0..100) |
| F-061-AC-5 | G | `ac5_pure_no_network_no_database` (socket+sqlite patched), `ac5_source_has_no_io_imports` (static, legitimate for the import ban), `ac5_latency_budget` (times `score()`, not `decide_effort`; mean<0.1 ms vs p50<0.5 ms) |
| F-061-AC-6 | G | `ac6_golden_vector_is_frozen`, `ac6_golden_vectors_through_decide_effort` — any weight edit reds. **But the golden rows pin `low→1.0`, contradicting AC-3 (D1b)** |
| F-062-AC-1 | G | `ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit`: 422 `invalid_effort_value`, 0 row, 0 audit, prior value re-read, two-sided |
| F-062-AC-2 | G | `ac2_override_beats_auto_decision` (+ auto counterfactual), `ac2_override_pins_every_retry` (3 attempts, all high) |
| F-062-AC-3 | G | `ac3_project_beats_workspace_beats_global` (+ `explain` winner, DELETE→workspace), `ac3_deleting_every_layer_returns_to_auto`. Its `override_scope` line is trivially true; the real proof is `is_set is False` |
| F-062-AC-4 | G | `ac4_second_attempt_escalates_one_band`, `ac4_third_attempt_is_clamped_to_low` (14→44 medium clamped low), `retry_escalates_and_caps`. **The `reason` iff is violated on non-escalating retries — D3** |
| F-062-AC-5 | **P** | API half `ac5_no_user_mode_key_is_registered`; UI default `… renders the read-only line with the automatic copy`; **override half only a `skip`** — `SettingsDialog.tsx:184` passes no `override`, though `describeReasoning` would render `"high · project"` |
| F-062-AC-6 | G | `ac6_registry_merge_keeps_every_key`, `ac6_default_registry_stays_empty_and_bare_app_boots`, `ac6_bare_app_decision_falls_back_to_auto` |
| F-063-AC-1 | G | `ac1_unsupported_provider_payload_has_no_effort_field` (exactly `system/user/max_tokens`), `ac1_supporting_provider_receives_the_decided_effort`, frozen `scripted_client_keeps_its_call_shape`. **D5** at `FallbackClient` |
| F-063-AC-2 | **P** | remap green (`ac2_remap_…`, `ac2_runtime_sends_the_remapped_effort`, `ac2_ladder_…`, `unsupported_minimal_falls_back_to_low`). **"trần token theo level vẫn áp" not realised**: no explicit base → wire `None` (`runtime.py:364`), charge prompt-only (`:292`) |
| F-063-AC-3 | **P** | explicit-base green (`ac3_explicit_base_is_never_inflated_on_the_wire`, `ac3_minimal_level_keeps_the_base_ceiling`), budget green (`ac3_budget_refusal_precedes_the_provider_call`). **Gaps**: `low` multiplier 1.0 vs 1.25 (D1); binding base absent so no scaled ceiling on the wire; charge `estimate + raw max_tokens`, and `ac3_charge_stays_between_base_and_double_base` cannot tell base from ceiling (D11) |
| F-063-AC-4 | G | `ac4_trail_has_one_record_per_attempt` (0/1/2), `ac4_replay_appends_no_record`, `ac4_trail_carries_the_explanation_fields` (10 fields). `token_ceiling` is a default-derived number while the wire is `None` (D2) |
| F-063-AC-5 | G | `ac5_preview_contract_is_pure_and_gated` (401/200, parity with `decide_effort`, no `task_steps` row), `ac2_preview_reports_the_project_override` (exact 8 keys). "0 model call"/"no secret" hold structurally (route holds no client, echoes only scalars) — not asserted. **D8** query scope/`text`≥1/`mask` absent |
| F-063-AC-6 | **P** | closed-set pin green (`ac6_reason_set_is_closed_at_six`); `ac6_out_of_set_reason_is_rejected` passes on the **native** `Enum` `ValueError` — `UnknownReasonError` is defined, exported and **never raised**; no surface takes a reason, so no 422 `unknown_reason` (D10) |
| F-063-AC-7 | G | `ac7_kill_switch_suppresses_effort` (no key, level still computed, `kill_switch`, reversible) |

G 15 / **P 4**: F-062-AC-5, F-063-AC-2, F-063-AC-3, F-063-AC-6.

## 3. Own invariant probes

`reasoning_effort` gated: `runtime.py:340-364` adds the key only when declared; both branches executed (payload sets `{system,user,max_tokens}` vs with `reasoning_effort`). Determinism: 1 000-run test executed, 3 decisions / 3 client calls, imports only `dataclasses`/`typing`. Escalation ≤ one band: `min(auto, LEVELS[base+1])` at `runtime.py:337-341`, levels `minimal/low/low`. `SCHEMA_VERSION==6` (`migrations.py:36`, schema acceptance test green, no migration in the diff). `WS_EVENT_NAMES==8` (`events.py:31-40`; `test_settings_api.py:661` asserts it, green). Secrets: clean. **Not run**: an ad-hoc `python -c` probe — refused by this seat's ruleset (no interpreter-run grant); those points rest on the executed tests plus a direct read. Out-of-set reason: partial (D10).

## 4. Work orders

`b1-score` **partial** — bands/caps/remap/ceiling green; `factors[]` is `{factor, points}` not `{signal, points, capped}` (D6), `POLICY_VERSION="m017-v1"` vs design `"m017.1"` (D7), declared-empty set collapsed (D4). `b1-settings` **yes** — pre-transaction refusal then `super().put` (TM-2 intact, `:154-166`), ladder, DELETE-inherit, merge, bare app. `b2-enforce` **partial** — trail/remap/refusal/8-key preview/kill switch green; charge+ceiling (D2), `low` multiplier (D1), preview request contract (D8), FallbackClient (D5); `adapter.py` listed but untouched (behaviour already shipped in `932e325d3`). `f1-line` **partial** — component/no-control/default green and typechecked; its own done-when "`high · project` when an override wins" is unmet (D9).

## 5. Defects — reported, not edited

| ID | Sev | Where | Expected → actual | Owner |
|---|---|---|---|---|
| D1 | Maj | `complexity.py:35` | `1.0/1.25/1.5/2.0` → `low=1.0` (4096 not 5120) | backend-developer |
| D1b | Maj | `test_reasoning_signals.py` golden | AC values → pins `low=1.0`, so it reds on the correct fix | qa-engineer |
| D2 | Maj | `runtime.py:292,364` | charge=estimate+ceiling, binding base scales the wire → raw `max_tokens`, no binding lookup, ceiling only decorates the trail | backend-developer (dev `assumption:`, owner "orchestrator") |
| D3 | Min | `runtime.py:343` | `retry_escalation` iff level rose → set for every `attempt>1`; `ac3_explicit_base…:219-223` runs that shape and never checks `reason` | backend-developer |
| D4 | Min | `complexity.declared_efforts` | empty set ⇒ `effort_sent=None` → falls through to all four | backend-developer |
| D5 | Min | `factory.py:31,82-86` | FallbackClient = primary-conditioned + intersection → unconditional `True`, silently dropped downstream | backend-developer |
| D6 | Min | `reasoning_router.py:61-64` | `{signal, points, capped}` → `{factor, points}` | backend-developer + designer |
| D7 | Min | `complexity.POLICY_VERSION` | `"m017.1"` → `"m017-v1"` (AC only needs non-empty) | backend-developer / designer |
| D8 | Min | `reasoning_router.py:30-53` | query `scope`/`scope_id`, `text` 1..100k, `mask(text)` → none; `text` defaults `""` | backend-developer |
| **D9** | **Maj** | `SettingsDialog.tsx:184` | F-062-AC-5 `high · project` → no `override` prop; only proof is a skip | backend-developer |
| **D10** | **Maj** | `reasoning_settings.py:48-52` | 422 `unknown_reason`/`UnknownReasonError` → dead class, no surface | designer + business-analyst (design §line 57) |
| D11 | Maj (oracle) | `test_reasoning_runtime.py:226-249` | distinguish base vs ceiling → both satisfy the bounds | qa-engineer |
| D12 | Min | `dev/05-dev-w1…:7` | claims the line shows `<level> · <scope>` → false for the dialog | backend-developer |

## 6. Module gate — `would_pass:false`

Before this report landed the gate listed 4 blockers; re-running it now leaves exactly 2: `acceptance_case_test_missing`, F-062-AC-5 — the map names `…in the settings dialog` and `read-only line shows the automatic copy`, the file holds `…in the settings surface` and `…the dialog renders the read-only line with the automatic copy`, so nothing executes the mapped cases (owner engineering-qa-engineer-wave-1; a `test_name` correction or a matching test). The `acceptance_criterion_deferred` blocker is gone with this report, but note `qa/07-qa-report-w1.md` still records F-063-AC-2/3/4 from the xfail era (50 pass + 16 xfail + 1 todo vs 46 pass, 0 xfail now): AC-4 is fully green, only AC-2/AC-3 are genuinely partial.

## 7. Deferred, with owner

`_gates.json` has **no M-017 entry** (M-011..M-018 declared, M-017 absent) so the battery runs outside the gate — project-manager. AC-3 vs recorded `reasoning-effort-ceiling` (charge half only) — business-analyst. `mcp.policies` vs released `mcp.policy` — business-analyst. No rendered capture for the Settings line (no bundler/browser in this lane) — qa-engineer release wave. Latency oracle is machine-sensitive — re-measure before calling red. `tests_call_production` advisory is by design.
