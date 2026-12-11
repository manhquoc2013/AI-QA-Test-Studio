---
module: M-017
stage: engineering-qa-engineer-wave-2
verdict: Pass
candidate: 022b9f51ac1088632eab0e2e90216f2cdf472849
criteria: 19
passed: 19
failed: 0
---

# QA wave 2 — M-017 Adaptive Reasoning

Verification of the committed validation candidate `022b9f51a` ("feat(M-017): read-only
GET /reasoning/status resolves the active-scope override; Settings line consumes it"),
on top of `1fcf35bda` (binding base scaled onto wire, trail and charge). The working tree
equals that commit for every M-017 path (`git status --porcelain -- services/agent-orchestrator
apps/desktop-ui docs/modules/M-017-adaptive-reasoning` → only this wave's two test files and
`qa/**`).

Every criterion below is graded from a test body I read and a run I executed on these bytes,
not from the wave-1 report.

## Receipts (this revision, this seat)

| Check | cwd | Exit | Result |
|---|---|---|---|
| `python -m pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` | `services/agent-orchestrator` | 0 | **53 passed in 2.21s** (complexity 7, signals 12, policy 13, runtime 21), 0 failed, 0 skipped |
| same four files, before this wave's two cases were landed | `services/agent-orchestrator` | 0 | 51 passed in 3.98s (baseline of the candidate as handed over) |
| `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` | `apps/desktop-ui` | 0 | **tests 13, pass 13, fail 0, skipped 0, todo 0** (settings 5, status 8) |
| `python -m ruff check app tests` | `services/agent-orchestrator` | 0 | All checks passed |
| `python scripts/check_layers.py` | repo root | 0 | `check_layers: OK — 123 file(s) scanned, imports clean` |
| regression sweep — `pytest tests/test/test_settings_api.py test_settings_registry.py test_settings_resolve.py test_model_bindings.py test_model_providers.py test_agent_runtime_contracts.py test_storage.py test_mcp_connections.py -q` | `services/agent-orchestrator` | 1 | **98 passed, 1 failed in 79.84s** — the failure is `test_mcp_connections.py::test_duplicate_id_is_refused_at_the_registry`, classified below |
| that one test alone | `services/agent-orchestrator` | 0 | 1 passed in 3.70s |
| invariant probe set (8 selectors, listed under §Invariants) | `services/agent-orchestrator` | 0 | 8 passed in 1.40s |
| `git grep` token-shaped literals over the M-017 code/test paths | repo root | 0 | one hit, a comment (`secret_masker.py:58`, "a DSN glued to filler text"); no token literal |
| `npm run typecheck` | `apps/desktop-ui` | — | **did not start**: engine admission refused it after 601 s ("Free memory reads 0.6 GiB", command charge 12.6 GiB). Environment gap, not a code result |
| `ai-kit verify --as-gate --module M-017 --stage engineering-qa-engineer-wave-2` | repo root | 0 | `would_pass: false` — 1 blocking finding, `acceptance_oracle / acceptance_criterion_deferred` on the **dev report's** F-062-AC-5 wording; all other gates 0 findings. Action in §Defects D-2 |

Regression files added (and why): `test_settings_api.py` and `test_settings_registry.py`
(the settings seam `reasoning.override` rides and the `/settings` read the differential
case compares against), `test_settings_resolve.py` (scope resolution used by
`active_scope_ids`), `test_model_bindings.py` / `test_model_providers.py` (the
`base_max_tokens` and declared-effort contracts the ceiling reads), `test_agent_runtime_contracts.py`
(`AgentRuntime` signature and hook order), `test_storage.py` (`SCHEMA_VERSION` and migrations),
`test_mcp_connections.py` (the merged settings-key registry F-062-AC-6 composes).

## Criterion grading — 19/19 green

| AC | Verdict | Executed proof (file::test) |
|---|---|---|
| F-061-AC-1 | green | `test_reasoning_signals.py::test_f061_ac1_same_signals_same_decision_1000_times` (1000 iterations, one tuple), `::test_f061_ac1_decisions_add_no_client_calls` (`len(client.calls) == 0`), `::test_f061_ac1_decision_carries_policy_version` |
| F-061-AC-2 | green | `::test_f061_ac2_single_signal_contribution` (exact points per signal, including the per-signal clamp) |
| F-061-AC-3 | green | `::test_f061_ac3_band_boundaries` (14/15, 34/35, 59/60 both sides), `::test_f061_ac3_score_stays_in_range_over_signal_grid` |
| F-061-AC-4 | green | `::test_f061_ac4_degenerate_input_never_raises` (empty, huge, wrong type, unknown task class) |
| F-061-AC-5 | green | `::test_f061_ac5_pure_no_network_no_database` (socket + connection factories poisoned), `::test_f061_ac5_source_has_no_io_imports` (AST over the module, not a regex), `::test_f061_ac5_latency_budget` |
| F-061-AC-6 | green | `::test_f061_ac6_golden_vector_is_frozen` (score/level/effort/reason/policy_version pinned), `::test_f061_ac6_golden_vectors_through_decide_effort` (same vector through the public entry) |
| F-062-AC-1 | green | `test_reasoning_policy.py::test_f062_ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` — 422 `invalid_effort_value`, then row count and audit count read back unchanged |
| F-062-AC-2 | green | `::test_f062_ac2_override_beats_auto_decision`, `::test_f062_ac2_override_pins_every_retry` (every attempt carries the override level) |
| F-062-AC-3 | green | `::test_f062_ac3_project_beats_workspace_beats_global`, `::test_f062_ac3_deleting_every_layer_returns_to_auto` |
| F-062-AC-4 | green | `::test_f062_ac4_second_attempt_escalates_one_band`, `::test_f062_ac4_third_attempt_is_clamped_to_low` |
| F-062-AC-5 | green | HTTP: `::test_f062_ac5_status_route_names_the_project_override_the_line_shows`, `::test_f062_ac5_differential_the_old_global_read_cannot_see_the_project_row`, `::test_f062_ac5_no_user_mode_key_is_registered`; UI: `reasoning_settings.test.ts` ("no interactive reasoning control…", "…renders the read-only line…", "…passes the winning override row to the line") and `reasoning_status.test.ts` ("the dialog asks the active-scope status route…", "a project-scoped status answer renders high · project", "F-062-AC-5 the settings line shows the level and layer the status route reports") |
| F-062-AC-6 | green | `::test_f062_ac6_registry_merge_keeps_every_key`, `::test_f062_ac6_default_registry_stays_empty_and_bare_app_boots`, `::test_f062_ac6_bare_app_decision_falls_back_to_auto` |
| F-063-AC-1 | green | `test_reasoning_runtime.py::test_f063_ac1_unsupported_provider_payload_has_no_effort_field` (asserts `set(call) == {"system","user","model","max_tokens"}`), `::test_f063_ac1_supporting_provider_receives_the_decided_effort` |
| F-063-AC-2 | green | `::test_f063_ac2_remap_picks_highest_supported_at_or_below_level`, `::test_f063_ac2_runtime_sends_the_remapped_effort`, `::test_f063_ac2_ladder_below_and_above_the_declared_set` (empty set above, `{minimal}`/`{minimal,high}` below), `::test_f063_ac2_present_but_empty_declaration_sends_no_effort`, `::test_f063_ac2_unsupported_provider_keeps_the_level_ceiling` |
| F-063-AC-3 | green | `::test_f063_ac3_multiplier_table_is_the_spec_table`, `::test_f063_ac3_binding_base_is_scaled_onto_the_wire_and_trail`, `::test_f063_ac3_charge_is_estimate_plus_the_level_ceiling`, `::test_f063_ac3_minimal_level_keeps_the_base_ceiling`, `::test_f063_ac3_explicit_base_is_never_inflated_on_the_wire`, `::test_f063_ac3_charge_stays_between_base_and_double_base`, `::test_f063_ac3_budget_refusal_precedes_the_provider_call` |
| F-063-AC-4 | green | `::test_f063_ac4_trail_has_one_record_per_attempt` (index 0/1/2), `::test_f063_ac4_replay_appends_no_record`, `::test_f063_ac4_trail_carries_the_explanation_fields` |
| F-063-AC-5 | green | `::test_f063_ac5_preview_contract_is_pure_and_gated` (eight keys, gated route, 0 provider calls) |
| F-063-AC-6 | green | `::test_f063_ac6_reason_set_is_closed_at_six`, `::test_f063_ac6_out_of_set_reason_is_rejected` |
| F-063-AC-7 | green | `::test_f063_ac7_kill_switch_suppresses_effort` (no `reasoning_effort` on the wire, level ceiling kept, switch reversible) |

No case in the four graded files carries a skip, xfail or a non-executing assertion: I read
every body. The two cases this wave landed are real HTTP round trips through `TestClient`
(route, DB row, preview decision, DELETE-inherit), and the node case goes through the shipped
`loadReasoningOverride` / `describeReasoning` slice with a stubbed `fetch`.

## F-062-AC-5 end-to-end evidence (the gap wave 1 left)

Wave 1 could only prove AC-5's second clause by code reading: the dialog read the **global**
`/settings` layer, so a project-scope override never reached the line. The candidate adds
`GET /reasoning/status`; this wave proves both clauses end to end:

1. `PUT /settings/reasoning.override` at `scope=project, scope_id=P1` with `high` → 200; then
   `GET /reasoning/status` → `{is_set: true, level: "high", scope: "project", scope_id: "P1",
   reason: "override_project"}`.
2. Second, independent oracle for the same state: `POST /reasoning/preview` on the same client
   returns `{"level": "high", "reason": "override_project"}` — the row the line shows is the row
   the runtime uses.
3. `DELETE` the project row → `GET /reasoning/status` → `{is_set: false, level: null}`: the line
   returns to the automatic copy.
4. **Differential** (the case that makes the claim a measurement, not a tautology): with that one
   project row present, the old global read (`/settings` at `scope=global`) returns
   `is_set: false` while `/reasoning/status` returns the project row — the previous surface is
   blind, which is exactly the defect the criterion names.
5. UI: the component issues `GET http://127.0.0.1:8765/reasoning/status` (exactly one call, no
   provider call), renders `high · project`, hides the internal `scope_id`, renders
   `medium · workspace` for the workspace layer, and keeps the shipped automatic copy when no row
   exists.
6. Gate: the route is behind the same auth as the rest of the settings surface — the wave-1
   `401`-without-token case still passes and the read performs zero writes (row and audit counts
   unchanged across it, asserted in `test_f062_ac3_deleting_every_layer_returns_to_auto`'s
   neighbours and in the AC-1 no-write case).

`qa/acceptance-map.json` now declares all five rows for these cases (two pytest node ids, one
node id for the new case, two for the existing status-route cases), and every F-062-AC-5 row
carries `due_stage: "utility-evidence-auditor"` for the one rung this environment cannot
produce: a rendered browser frame (no bundler, no browser in the sandbox).

## Invariants — probed here, not inherited

| Invariant | Observation |
|---|---|
| `reasoning_effort` only on a declaring client | `test_f063_ac1_unsupported_provider_payload_has_no_effort_field` asserts the exact key set `{"system","user","model","max_tokens"}`; the supporting branch asserts the key and its remapped value. Read both bodies: the assertion is on the recorded call dict, not on a mock's expectation |
| Decision deterministic, no model call, no network | 1000-run selector green this wave; the purity case poisons socket/connection factories and the DB; `run_step` on the same prompt produced 3 decisions with exactly 3 client calls (the model calls, not decision calls) |
| Effort reason outside the closed set rejected | `test_f063_ac6_reason_set_is_closed_at_six` + `::test_f063_ac6_out_of_set_reason_is_rejected`, and the store refuses before any transaction (AC-1) |
| Escalation at most once | `runtime.py:316-318` caps at `LEVEL_ORDER[base_level] + 1` and takes the lower of that and the automatic level; `test_f063_ac3_charge_stays_between_base_and_double_base` bounds the effect on the wire; the AC-4 pair covers attempt 2 and attempt 3 |
| `SCHEMA_VERSION == 6` | `app/storage/migrations.py:36` reads `SCHEMA_VERSION = 6`; no migration added by the M-017 diff (`022b9f51a`, `1fcf35bda` touch no migration file) |
| `WS_EVENT_NAMES` length 8 | `app/api/events.py:31-40` lists `session.started, agent.status, sop.updated, test.progress, healing.diff_ready, session.completed, session.error, settings.changed` — 8, unchanged |
| No plaintext secret in new files | `git grep -E "(sk-…|ghp_…|AKIA…|BEGIN … PRIVATE KEY|postgres://user:pass@|eyJ….…)"` over `app`, `tests`, `apps/desktop-ui/{src,tests}`: 1 hit, `secret_masker.py:58`, a comment describing the DSN regex. No credential literal |

## Work orders — realised against the candidate

| WO | State | Evidence |
|---|---|---|
| WO-m17-b1-score | realised | `complexity.py` exports `score`, `level_for_score`, `factor_breakdown`, `decide_effort`, `remap_effort`, `declared_efforts`, `ceiling_for`, `POLICY_VERSION`; bands 15/35/60 and the clamped terms are graded by F-061-AC-2/3; the frozen vector holds (F-061-AC-6). Deviation of interface only: the override branch lives in `AgentRuntime`, not inside `decide_effort` — behaviour graded by F-062-AC-2 is green either way |
| WO-m17-b1-settings | realised | `reasoning_settings.py` (subclass `put`, `read_override`, `parse_reason`, `active_scope_ids`); invalid-effort 0-row/0-audit, the project › workspace › global ladder, DELETE-inherit, and the merged registry are graded by F-062-AC-1/3/5/6 |
| WO-m17-b2-enforce | realised | `runtime.py` (gate, ceiling on the scaled base, charge on the ceiling, budget refusal before the call, 3-record trail, kill switch), `api/reasoning_router.py` (preview + status, gated mounts), all graded by F-063-AC-1..AC-7 |
| WO-m17-f1-line | **partially realised** | `ReasoningStatus.tsx` + `SettingsDialog.tsx` render the line and it now consumes `/reasoning/status`; `node --test` is green (8 cases in the file). Its done-when also names `npm run typecheck`, which this host cannot run (§D-1), and it has no rendered frame (§deferred) |

## Defects, gaps and deferred items (each with an owner)

**D-1 · `npm run typecheck` cannot execute here — environment, not code.** The engine refused
the command after 601 s of admission wait: *"Free memory reads 0.6 GiB … the command's own charge
of 12.6 GiB"*. Consequence: no typecheck receipt for `apps/desktop-ui` in this wave. Owner:
**operator / M-007 CI lane**; the next green host run should execute `npm run typecheck` and paste
the exit code. Note: the IDE's language server reports `node:*` module errors in
`reasoning_status.test.ts` (`@types/node` not in the tests' tsconfig scope) — that diagnostic
pre-dates this wave (lines 12-17 are the file's original imports) and is a `@types/node` /
tsconfig question, not a defect in the landed case.

**D-2 · Stage gate refuses on the dev report's F-062-AC-5 wording.** `ai-kit verify --as-gate`
returns `would_pass: false` with one finding —
`acceptance_oracle / acceptance_criterion_deferred` at `dev/05-dev-w1-adaptive-reasoning.md`
("Frontend verification rung for F-062-AC-5: **mapping executed** … no rendered browser frame").
The criterion itself is now green on executed evidence (§F-062-AC-5); what the gate still reads is
the dev report's deferral sentence. I do not own `dev/**` and did not edit it. Owner:
**backend-developer (dev report owner)** — replace that sentence with the executed evidence above
(route + differential + UI slice + map rows), so the report no longer declares a deferral.
`qa/acceptance-map.json` already carries `due_stage: "utility-evidence-auditor"` on all nine
F-062-AC-5 rows for the one rung nobody in this environment can produce. Until D-2 is cleared the
stage record will be refused; the QA evidence itself is complete.

**D-3 · `test_mcp_connections.py::test_duplicate_id_is_refused_at_the_registry` is order-dependent.**
In the 8-file sweep: `assert 0 == 1` at `test_mcp_connections.py:452`
(`a duplicate must not spawn a second child: []`); alone: 1 passed in 3.70 s. Same revision, same
interpreter, same cwd; the only difference is the file set. It is an M-018 test, untouched by the
M-017 diff, and it does not touch reasoning code. Classification: **not repeatable in isolation —
cross-file interference (spawn-ledger/env), not an M-017 defect.** Owner: **M-018 QA lane**; the
next M-018 wave should run the file both ways and pin the ledger fixture.

**D-4 · `retry_escalation` is stamped even when the level does not move** (`runtime.py:318`,
`reason = ReasoningReason.RETRY_ESCALATION.value` inside the `attempt > 1` branch). BR-3 says the
reason is `retry_escalation` **iff** attempt > 1 *and* the level rose above attempt 1. Today a
retry on a prompt whose base level is already `high` reports `retry_escalation` while its level is
unchanged. No AC names that branch, so no criterion fails, but the trail can mislabel. Owner:
**backend-developer**, with an **qa-engineer** follow-up case (F-063-AC-4's trail test currently
covers only the escalating retry, so it is blind here). Recommendation: assert
`reason == "auto_complexity"` when `level == level(attempt 1)`.

**D-5 · Two `preview` shapes exist.** `AgentRuntime.preview()` emits
`factors: [{"factor", "points"}]` while the graded HTTP route emits the design's
`{"signal", "points", "capped"}`. The route is the graded seam and F-063-AC-5 is green; the
method is the unreachable twin. Owner: **backend-developer** (align the key names or delete the
method) — cosmetic while nothing calls it.

**Deferred (with owner).** Rendered browser frame for F-062-AC-5: owner
**utility-evidence-auditor** (`due_stage` in `qa/acceptance-map.json`); the product has no
bundler/browser in this sandbox, so the frame must be captured where one exists. `npm run
typecheck` receipt: owner **operator/M-007 CI** (D-1).

## Verdict

**Pass.** 19 of 19 Must criteria are green on `022b9f51a`, each from a test body I read and a run
I executed on these bytes; the two end-to-end oracles wave 1 lacked are landed and green; the
invariants hold; no secret is in the diff. The one open gate finding (D-2) is a dev-report
sentence owned by another seat, and the remaining items are environment (D-1) or follow-ups that
change no graded behaviour (D-3, D-4, D-5).
