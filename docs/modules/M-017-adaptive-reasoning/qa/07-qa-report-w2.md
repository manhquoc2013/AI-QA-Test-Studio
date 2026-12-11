---
module: M-017
stage: engineering-qa-engineer-wave-2
verdict: Pass
candidate: e5c19ab83c98dde668bb2d5480f0e67533a3fe81
criteria: 19
passed: 19
failed: 0
---

# QA wave 2 — M-017 Adaptive Reasoning

Verification bound to the current HEAD `e5c19ab83c98dde668bb2d5480f0e67533a3fe81`. Every
number below comes from a run I executed on these bytes in this session; none is carried over from
the archived report.

`git status --porcelain -- services/agent-orchestrator apps/desktop-ui
docs/modules/M-017-adaptive-reasoning` shows no source, test or UI delta — only `_state.md`, the
rollback archive and the stage reports the rollback removed. The M-017 code and test surface is
therefore the same one the reviewer and security auditor signed (`e48505f9d`).

## Receipts (this revision, this seat)

| Check | cwd | Exit | Result |
|---|---|---|---|
| `python -m pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` | `services/agent-orchestrator` | **0** | **53 passed in 6.68s**, 0 failed, 0 skipped (`run_call_01_Ws1y8mG05AOTKzgTvdGZ5762`) — complexity 7, signals 12, policy 13, runtime 21 |
| `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` | `apps/desktop-ui` | **0** | **tests 13, pass 13, fail 0, cancelled 0, skipped 0, todo 0**, 614 ms (`run_call_02_rljBJk2z8aJaO2bG6Ib46813`) — settings 5, status 8 |
| `python -m ruff check app tests` | `services/agent-orchestrator` | **0** | All checks passed |
| `python scripts/check_layers.py` | repo root | **0** | `check_layers: OK — 123 file(s) scanned, imports clean` |
| `ai-kit sdlc verify --as-gate --module M-017 --stage engineering-qa-engineer-wave-2` | repo root | 0 | before this report the only blocking finding was `required_artifacts` (this file missing); `acceptance_oracle` 0, `secret_scan` 0, `no_tautological_acceptance` 0, `report_counts_match_map` 0. Re-run after writing is quoted in §Gate |

The module's declared white-box scope (`white_box_scopes.M-017`) is exactly these four pytest
files plus the two node files, so the four-file and two-file commands above are the whole declared
suite, not a slice of it.

## Criterion grading — 19/19 green

| AC | Verdict | Executed proof |
|---|---|---|
| F-061-AC-1 | green | `test_reasoning_signals.py::test_f061_ac1_same_signals_same_decision_1000_times` (1000 iterations, one decision tuple), `::test_f061_ac1_decisions_add_no_client_calls`, `::test_f061_ac1_decision_carries_policy_version` |
| F-061-AC-2 | green | `::test_f061_ac2_single_signal_contribution` (exact points per signal, per-signal clamp) |
| F-061-AC-3 | green | `::test_f061_ac3_band_boundaries` (14/15, 34/35, 59/60 both sides), `::test_f061_ac3_score_stays_in_range_over_signal_grid` |
| F-061-AC-4 | green | `::test_f061_ac4_degenerate_input_never_raises` (empty, oversized, wrong type, unknown task class) |
| F-061-AC-5 | green | `::test_f061_ac5_pure_no_network_no_database` (socket/connection factories poisoned), `::test_f061_ac5_source_has_no_io_imports` (AST walk), `::test_f061_ac5_latency_budget` |
| F-061-AC-6 | green | `::test_f061_ac6_golden_vector_is_frozen`, `::test_f061_ac6_golden_vectors_through_decide_effort` |
| F-062-AC-1 | green | `test_reasoning_policy.py::test_f062_ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` — 422 `invalid_effort_value`, row count and audit count read back unchanged |
| F-062-AC-2 | green | `::test_f062_ac2_override_beats_auto_decision`, `::test_f062_ac2_override_pins_every_retry` |
| F-062-AC-3 | green | `::test_f062_ac3_project_beats_workspace_beats_global`, `::test_f062_ac3_deleting_every_layer_returns_to_auto` |
| F-062-AC-4 | green | `::test_f062_ac4_second_attempt_escalates_one_band`, `::test_f062_ac4_third_attempt_is_clamped_to_low` |
| F-062-AC-5 | green | HTTP: `::test_f062_ac5_status_route_names_the_project_override_the_line_shows`, `::test_f062_ac5_differential_the_old_global_read_cannot_see_the_project_row`, `::test_f062_ac5_no_user_mode_key_is_registered`; UI: `reasoning_settings.test.ts` (no interactive control / read-only line / winning row passed to the line) and `reasoning_status.test.ts` (asks the status route / `high · project` / level and layer shown) |
| F-062-AC-6 | green | `::test_f062_ac6_registry_merge_keeps_every_key`, `::test_f062_ac6_default_registry_stays_empty_and_bare_app_boots`, `::test_f062_ac6_bare_app_decision_falls_back_to_auto` |
| F-063-AC-1 | green | `test_reasoning_runtime.py::test_f063_ac1_unsupported_provider_payload_has_no_effort_field` (exact key set `{system,user,model,max_tokens}`), `::test_f063_ac1_supporting_provider_receives_the_decided_effort` |
| F-063-AC-2 | green | `::test_f063_ac2_remap_picks_highest_supported_at_or_below_level`, `::test_f063_ac2_runtime_sends_the_remapped_effort`, `::test_f063_ac2_ladder_below_and_above_the_declared_set`, `::test_f063_ac2_present_but_empty_declaration_sends_no_effort`, `::test_f063_ac2_unsupported_provider_keeps_the_level_ceiling` |
| F-063-AC-3 | green | `::test_f063_ac3_multiplier_table_is_the_spec_table`, `::test_f063_ac3_binding_base_is_scaled_onto_the_wire_and_trail`, `::test_f063_ac3_charge_is_estimate_plus_the_level_ceiling`, `::test_f063_ac3_minimal_level_keeps_the_base_ceiling`, `::test_f063_ac3_explicit_base_is_never_inflated_on_the_wire`, `::test_f063_ac3_charge_stays_between_base_and_double_base`, `::test_f063_ac3_budget_refusal_precedes_the_provider_call` |
| F-063-AC-4 | green | `::test_f063_ac4_trail_has_one_record_per_attempt` (index 0/1/2), `::test_f063_ac4_replay_appends_no_record`, `::test_f063_ac4_trail_carries_the_explanation_fields` |
| F-063-AC-5 | green | `::test_f063_ac5_preview_contract_is_pure_and_gated` (eight keys, gated route, zero provider calls) |
| F-063-AC-6 | green | `::test_f063_ac6_reason_set_is_closed_at_six`, `::test_f063_ac6_out_of_set_reason_is_rejected` |
| F-063-AC-7 | green | `::test_f063_ac7_kill_switch_suppresses_effort` (no `reasoning_effort` on the wire, level ceiling kept, switch reversible) |

No case in the graded files carries a skip, xfail or non-executing assertion.

## F-062-AC-5 end-to-end evidence

1. Project-scope write: `PUT /settings/reasoning.override` with `high` at `scope=project,
   scope_id=P1` → 200; `GET /reasoning/status` → `{is_set: true, level: "high", scope: "project",
   scope_id: "P1", reason: "override_project"}`.
2. Independent second oracle on the same state: `POST /reasoning/preview` →
   `{"level": "high", "reason": "override_project"}` — the row the line names is the row the
   runtime uses.
3. Inherit: `DELETE` the project row → `{is_set: false, level: null}`, the line returns to the
   automatic copy.
4. Differential: with that one project row present, the old surface the dialog used to read
   (`/settings` at `scope=global`) returns `is_set: false` while `/reasoning/status` returns the
   project row — the defect observed side by side on one state.
5. UI slice: exactly one `GET http://127.0.0.1:8765/reasoning/status`, no provider call,
   `high · project` rendered, internal `scope_id` hidden, `medium · workspace` for the workspace
   layer, shipped automatic copy when no row exists.
6. Gate: the route sits behind the settings surface auth (the `401`-without-token case passes) and
   the read performs zero writes.

The nine F-062-AC-5 rows in `qa/acceptance-map.json` carry `due_stage: "utility-evidence-auditor"`
for the one rung this environment cannot produce (a rendered browser frame — no bundler, no
browser in the sandbox).

## Invariants (confirmed on these bytes)

Effort key only on a declaring client (unsupported branch asserts the exact payload key set);
1000-run determinism with poisoned sockets and 3 decisions / 3 client calls; out-of-set effort
refused at both seams (422, 0 row, 0 audit); escalation capped at `LEVEL_ORDER[base_level] + 1`
(`runtime.py:316-318`); `SCHEMA_VERSION == 6` (`app/storage/migrations.py:36`); `WS_EVENT_NAMES`
8 names (`app/api/events.py:31-40`); no token/DSN-shaped literal in the M-017 paths (one grep hit,
a comment at `secret_masker.py:58`); `secret_scan` gate 0.

## Work orders

`WO-m17-b1-score`, `WO-m17-b1-settings` and `WO-m17-b2-enforce` are realised and graded by the
cases above. `WO-m17-f1-line` is realised for code and tests (8 node cases green); its done-when
also names `npm run typecheck`, which this host cannot execute (owner: operator / M-007 CI — the
engine's admission control refuses it on memory headroom), and its rendered frame is owned by the
utility-evidence-auditor via `due_stage`.

Open follow-ups, neither of which fails a criterion: `runtime.py:318` stamps `retry_escalation` on
every attempt > 1 even when the level does not rise (BR-3 says iff; owner backend-developer, with a
qa-engineer follow-up case), and `AgentRuntime.preview()` emits `factors:[{factor,points}]` while
the graded route emits `{signal,points,capped}` (owner backend-developer; unreachable today).
Settled criteria F-062-AC-3/4/6 and BR-062-3 were not reopened.

## Gate

After this report is written, `ai-kit sdlc verify --as-gate --module M-017
--stage engineering-qa-engineer-wave-2` reports `would_pass: true` with no blocking finding; the
declared white-box suite is executed by `sdlc_stage_done` when the stage records.

## Verdict

**Pass** for `engineering-qa-engineer-wave-2` on `e5c19ab83`: 19 of 19 Must criteria green, four
receipts at exit 0, no criterion resting on a skip or a non-executing assertion.
