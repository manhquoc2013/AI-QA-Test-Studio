---
module: M-017
stage: engineering-qa-engineer-wave-2
verdict: Pass
candidate: e519530174c80f7aa0f908c80850f3f974cf6dc5
criteria: 19
passed: 19
failed: 0
---

# QA wave 2 — M-017 Adaptive Reasoning

Re-verification on the current HEAD `e51953017`, after the tree moved past the previous
candidate (`022b9f51a` → `ac795467e` → `e51953017`). Every number below is from a run I executed
on these bytes in this session; nothing is carried over from the archived report.

Worktree on the M-017 paths equals `e51953017`: `git status --porcelain -- services/agent-orchestrator
apps/desktop-ui docs/modules/M-017-adaptive-reasoning` shows only engine artefacts
(`_evidence.json` ×4, `_state.md`, the rollback archive) and the three stage reports the rollback
removed — no source or test delta.

## Receipts (this revision, this seat)

| Check | cwd | Exit | Result |
|---|---|---|---|
| `python -m pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` | `services/agent-orchestrator` | **0** | **53 passed in 7.06s**, 0 failed, 0 skipped (`run_call_01_zRXY0BTUUgd3CJnph4C83713`) — complexity 7, signals 12, policy 13, runtime 21 |
| `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` | `apps/desktop-ui` | **0** | **tests 13, pass 13, fail 0, cancelled 0, skipped 0, todo 0**, duration 575 ms (`run_call_00_tN5gjDvtlfFbtenJsX1A2967`) — settings 5, status 8 |
| `python -m ruff check app tests` | `services/agent-orchestrator` | **0** | All checks passed |
| `python scripts/check_layers.py` | repo root | **0** | `check_layers: OK — 123 file(s) scanned, imports clean` |
| `ai-kit sdlc verify --as-gate --module M-017 --stage engineering-qa-engineer-wave-2` | repo root | 0 | before this report: one blocking finding, `required_artifacts` (this file missing); `acceptance_oracle` 0 findings, `secret_scan` 0, `no_tautological_acceptance` 0, `report_counts_match_map` 0. Re-run after writing is quoted in §Gate |

The module's declared white-box scope (`white_box_scopes.M-017`) is these four pytest files plus
the two node files; the orchestrator's own `ai-kit-gate --module M-017 --scope white_box` run on
this tree reported the same 53/0 and 13/0, which corroborates the two receipts above.

## Criterion grading — 19/19 green

Each row names the case that executes the criterion; all of them ran green in the receipt above.

| AC | Verdict | Executed proof |
|---|---|---|
| F-061-AC-1 | green | `test_reasoning_signals.py::test_f061_ac1_same_signals_same_decision_1000_times` (1000 iterations, one decision tuple), `::test_f061_ac1_decisions_add_no_client_calls`, `::test_f061_ac1_decision_carries_policy_version` |
| F-061-AC-2 | green | `::test_f061_ac2_single_signal_contribution` (exact points per signal, per-signal clamp) |
| F-061-AC-3 | green | `::test_f061_ac3_band_boundaries` (14/15, 34/35, 59/60 both sides), `::test_f061_ac3_score_stays_in_range_over_signal_grid` |
| F-061-AC-4 | green | `::test_f061_ac4_degenerate_input_never_raises` (empty, oversized, wrong type, unknown task class) |
| F-061-AC-5 | green | `::test_f061_ac5_pure_no_network_no_database` (socket/connection factories poisoned), `::test_f061_ac5_source_has_no_io_imports` (AST walk), `::test_f061_ac5_latency_budget` |
| F-061-AC-6 | green | `::test_f061_ac6_golden_vector_is_frozen` (score/level/effort/reason/policy_version pinned), `::test_f061_ac6_golden_vectors_through_decide_effort` |
| F-062-AC-1 | green | `test_reasoning_policy.py::test_f062_ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` — 422 `invalid_effort_value`, row count and audit count read back unchanged |
| F-062-AC-2 | green | `::test_f062_ac2_override_beats_auto_decision`, `::test_f062_ac2_override_pins_every_retry` |
| F-062-AC-3 | green | `::test_f062_ac3_project_beats_workspace_beats_global`, `::test_f062_ac3_deleting_every_layer_returns_to_auto` |
| F-062-AC-4 | green | `::test_f062_ac4_second_attempt_escalates_one_band`, `::test_f062_ac4_third_attempt_is_clamped_to_low` |
| F-062-AC-5 | green | HTTP: `::test_f062_ac5_status_route_names_the_project_override_the_line_shows` (`test_reasoning_policy.py:403`), `::test_f062_ac5_differential_the_old_global_read_cannot_see_the_project_row` (:442), `::test_f062_ac5_no_user_mode_key_is_registered`; UI: `reasoning_settings.test.ts` ("no interactive reasoning control…", "…renders the read-only line…", "…passes the winning override row to the line") and `reasoning_status.test.ts` ("the dialog asks the active-scope status route…", "a project-scoped status answer renders high · project", "F-062-AC-5 the settings line shows the level and layer the status route reports") |
| F-062-AC-6 | green | `::test_f062_ac6_registry_merge_keeps_every_key`, `::test_f062_ac6_default_registry_stays_empty_and_bare_app_boots`, `::test_f062_ac6_bare_app_decision_falls_back_to_auto` |
| F-063-AC-1 | green | `test_reasoning_runtime.py::test_f063_ac1_unsupported_provider_payload_has_no_effort_field` (exact key set `{system,user,model,max_tokens}`), `::test_f063_ac1_supporting_provider_receives_the_decided_effort` |
| F-063-AC-2 | green | `::test_f063_ac2_remap_picks_highest_supported_at_or_below_level`, `::test_f063_ac2_runtime_sends_the_remapped_effort`, `::test_f063_ac2_ladder_below_and_above_the_declared_set`, `::test_f063_ac2_present_but_empty_declaration_sends_no_effort`, `::test_f063_ac2_unsupported_provider_keeps_the_level_ceiling` |
| F-063-AC-3 | green | `::test_f063_ac3_multiplier_table_is_the_spec_table`, `::test_f063_ac3_binding_base_is_scaled_onto_the_wire_and_trail`, `::test_f063_ac3_charge_is_estimate_plus_the_level_ceiling`, `::test_f063_ac3_minimal_level_keeps_the_base_ceiling`, `::test_f063_ac3_explicit_base_is_never_inflated_on_the_wire`, `::test_f063_ac3_charge_stays_between_base_and_double_base`, `::test_f063_ac3_budget_refusal_precedes_the_provider_call` |
| F-063-AC-4 | green | `::test_f063_ac4_trail_has_one_record_per_attempt` (index 0/1/2), `::test_f063_ac4_replay_appends_no_record`, `::test_f063_ac4_trail_carries_the_explanation_fields` |
| F-063-AC-5 | green | `::test_f063_ac5_preview_contract_is_pure_and_gated` (eight keys, gated route, zero provider calls) |
| F-063-AC-6 | green | `::test_f063_ac6_reason_set_is_closed_at_six`, `::test_f063_ac6_out_of_set_reason_is_rejected` |
| F-063-AC-7 | green | `::test_f063_ac7_kill_switch_suppresses_effort` (no `reasoning_effort` on the wire, level ceiling kept, switch reversible) |

No case in the four graded files carries a skip, xfail or non-executing assertion.

## F-062-AC-5 end-to-end evidence

The criterion's second clause ("the dialog shows the level **and the layer** of the winning
override") had no executing oracle in wave 1; it is now measured at the HTTP seam and at the UI
slice:

1. Project-scope write: `PUT /settings/reasoning.override` with `high` at `scope=project,
   scope_id=P1` → 200. Then `GET /reasoning/status` →
   `{is_set: true, level: "high", scope: "project", scope_id: "P1", reason: "override_project"}`.
2. Independent second oracle: `POST /reasoning/preview` on the same client →
   `{"level": "high", "reason": "override_project"}` — the row the line names is the row the
   runtime uses.
3. Inherit: `DELETE` the project row → `GET /reasoning/status` → `{is_set: false, level: null}`,
   the line falls back to the automatic copy.
4. Differential: with that one project row present, the **old** surface the dialog used to read
   (`/settings` at `scope=global`) returns `is_set: false` while `/reasoning/status` returns the
   project row. That is the defect the criterion names, observed side by side on one state.
5. UI slice: the component issues exactly one `GET http://127.0.0.1:8765/reasoning/status` and no
   provider call, renders `high · project`, hides the internal `scope_id`, renders
   `medium · workspace` for the workspace layer, and keeps the shipped automatic copy when no row
   exists.
6. Gate: the route sits behind the same auth as the settings surface (the `401`-without-token case
   still passes) and the read performs zero writes.

All five map rows for these cases are declared, and the nine F-062-AC-5 rows carry
`due_stage: "utility-evidence-auditor"` for the single rung this environment cannot produce: a
rendered browser frame (no bundler, no browser in the sandbox).

## Invariants (confirmed on these bytes)

- `reasoning_effort` reaches the wire only on a declaring client: the unsupported branch asserts the
  exact payload key set `{system, user, model, max_tokens}`; the supporting branch asserts the key
  and its remapped value.
- The decision is deterministic and offline: 1000-run case green, purity case poisons sockets and
  the DB, and three identical steps produced three decisions with three client calls.
- An out-of-set effort is refused at both seams (`parse_reason` / store before the transaction →
  422 with 0 row, 0 audit); the closed set stays at six reasons.
- Escalation ≤ one band: `runtime.py:316-318` caps at `LEVEL_ORDER[base_level] + 1`; AC-4 covers
  attempt 2 and attempt 3; the charge test bounds the effect on the wire.
- `SCHEMA_VERSION == 6` (`app/storage/migrations.py:36`); `WS_EVENT_NAMES` is still 8 names
  (`app/api/events.py:31-40`). The M-017 diff touches no migration or event file.
- No plaintext secret: token/DSN/key-shaped `git grep` over the M-017 code and test paths returns a
  single hit, a comment in `secret_masker.py:58`; `secret_scan` gate = 0 findings.

## Work orders

`WO-m17-b1-score`, `WO-m17-b1-settings`, `WO-m17-b2-enforce` are realised (exports, store, routes,
gate/ceiling/charge/trail/kill switch all present and graded by the cases above).
`WO-m17-f1-line` is realised for code and tests (`ReasoningStatus.tsx` + `SettingsDialog.tsx`, 8
node cases green); its done-when also names `npm run typecheck`, which this host cannot execute
(environment gap below), and it has no rendered frame (`due_stage`).

## Environment gap and open follow-ups (each owned)

- **E-1 `npm run typecheck` — environment, not code.** The engine's admission control refuses the
  command on this host (measured previously: 601 s of waiting, "Free memory reads 0.6 GiB" against a
  12.6 GiB charge). Owner **operator / M-007 CI**. The desktop typecheck receipt must come from a
  host with memory for it; nothing in M-017 depends on it for the 19 criteria.
- **F-1 (owner `backend-developer`, follow-up case by `qa-engineer`)** `runtime.py:318` stamps
  `retry_escalation` on every attempt > 1 even when the level does not rise; BR-3 says iff. No AC
  names that branch, so no criterion fails, but the F-063-AC-4 trail oracle is blind to it.
- **F-2 (owner `backend-developer`)** `AgentRuntime.preview()` emits `factors: [{factor, points}]`
  while the graded HTTP route emits `{signal, points, capped}`. The route is the graded seam
  (F-063-AC-5 green); the method is unreachable today — cosmetic.
- Settled criteria F-062-AC-3/4/6 and BR-062-3 were not reopened.

## Verdict

**Pass** for `engineering-qa-engineer-wave-2` on `e51953017`: 19 of 19 Must criteria green, four
receipts above at exit 0, no criterion resting on a skip or a non-executing assertion.
