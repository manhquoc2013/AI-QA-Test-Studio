# Wave 2 — verification battery, M-017 candidate `1fcf35bda`

Validation revision `1fcf35bda0add8470c790e929be9ca171afe33d0` ("fix(M-017): scale the binding base onto
wire, trail and charge; unskip the override-line line oracle"). Content of every M-017 path equals that
commit: `git diff --ignore-all-space --stat -- services/agent-orchestrator apps/desktop-ui` is **empty**.
The worktree reports ~180 modified files, but that delta is EOL/stat noise only (no content line differs);
the receipts below were run against those bytes.

**Result: Changes-requested — 18 of 19 Must criteria green, 1 pending (`F-062-AC-5`).**
The pending criterion is not a code-style objection: with a **project** override set and the runtime
pinning `high`, the Settings line still renders the automatic copy, because the dialog's own query reads
the global layer only. Executable proof in §4. The defect that blocked the previous attempt
(`F-063-AC-2`/`F-063-AC-3` scaled ceiling) is **closed** — verified independently in §2.

## 1. Battery — every command executed on this revision

| Command | cwd | Result |
|---|---|---|
| `pytest test_reasoning_{complexity,signals,policy,runtime}.py -q` | `services/agent-orchestrator` | **exit 0 · 51 passed, 51 total** in 1.81 s (run `run_call_01_tPK1F6QQb9ysTOWZ6QqL6487`) |
| Regression: `test_agent_runtime_contracts.py`, `test_settings_resolve.py`, `test_model_bindings.py` | idem | **exit 0 · 20 passed, 20 total** in 6.17 s, 1 pre-existing `PytestCollectionWarning` (`TestArchitect` in `test_architect.py:51`), unrelated (run `run_call_00_smPKUzGUZTuemVHUTHOT5673`) |
| `python -m ruff check app tests` | idem | **exit 0 · All checks passed!** |
| `python scripts/check_layers.py` | root | **exit 0 · 123 file(s) scanned, imports clean** |
| `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` | `apps/desktop-ui` | **exit 0 · 10 tests, 10 pass, 0 fail, 0 skipped, 0 todo** in 237 ms (run `run_call_02_CYmnIEAlCoMjKdLHejcV4586`) |
| `npm run typecheck` (`tsc --noEmit`) | `apps/desktop-ui` | **exit 0**, 214 s — executed in the engine's verifier-isolation copy of this workspace (`…/verifier-isolation/…/apps/desktop-ui`), not the live tree; byte-identical source, so recorded as a pass with that caveat instead of an environment gap |
| `ai-kit verify --as-gate --module M-017` | root | **`would_pass: true`**, `blocking_findings: []`; `acceptance_oracle 0`, `no_tautological_acceptance 0`, `secret_scan 0`, `report_counts_match_map 0`, `qa_validation_evidence 0`; 6 **advisory** `test-no-production-import` findings (expected: the acceptance oracles call production), `white_box_suite` deferred to `sdlc_stage_done` |

Which `test_reasoning_*.py` files I added to the run: none — the four named files are the whole M-017
surface (`test_reasoning_complexity.py` also holds the frozen M-011-era oracles).

## 2. Independent invariant probe (my own, not the tests)

A scratch script (`…/sessions/…/probe.py`, outside the workspace) drove production code directly:
18 checks, **17 PASS, 1 FAIL**.

```
PASS schema_version_is_6 :: 6
PASS ws_event_names_is_8 :: ['session.started','agent.status','sop.updated','test.progress','healing.diff_ready','session.completed','session.error','settings.changed']
PASS 1000_run_single_decision_no_io :: ('high', 74, 'high', 'm017.1')      # socket + sqlite3 patched to raise
PASS declaring_client_payload_has_effort :: ['max_tokens','reasoning_effort','system','user']
PASS nondeclaring_payload_keys :: ['max_tokens','system','user']
PASS binding_1024_medium_scaled_True/False :: 1536          # binding base × 1.5, both provider branches
PASS trail_ceiling_matches_wire_True/False :: (1536, 1536)  # trail token_ceiling == wire max_tokens
PASS effort_gated_on_declaration_True/False                 # reasoning_effort present iff client declares support
PASS explicit_max_tokens_unchanged :: 4000                  # caller ceiling forwarded, never inflated
PASS out_of_set_reason_rejected :: 'unknown_reason'
PASS auto_levels_monotone :: ['minimal','low','low','low','low','low','low','low']
PASS runtime_escalation_at_most_one_band :: ['minimal','low','low','low','low','low','low']
PASS project_override_row_exists / runtime_pins_project_level :: 'override_project', 'high'
FAIL desktop_dialog_query_sees_project_override :: is_set=False, source='none'   <-- §4
```

Secret scan: `git grep -nE "sk-…|ghp_…|AKIA…|-----BEGIN|password='…'"` over the M-017 source and test
trees at `1fcf35bda` returns only the masker's own pattern (`app/security/secret_masker.py:46`) and a
`test_secret_masker.py` fixture built by concatenation — **no plaintext secret in any new file**.

## 3. Grading — 19 Must criteria against these bytes

**G** = an executing assertion on this revision; **P** = pending, gap named. Grades come from reading the
test bodies, not from the wave-1 report.

| AC | St | Proving test(s) — and what I checked in the body |
|---|---|---|
| F-061-AC-1 | G | `ac1_same_signals_same_decision_1000_times`, `ac1_decisions_add_no_client_calls`, `ac1_decision_carries_policy_version`; my probe repeats 1000 runs with I/O blocked → 1 distinct `(level,score,effort,policy_version)`. *Narrowing:* the test's 1000-run tuple omits `policy_version`; it pins it separately as non-empty (constant `m017.1`). |
| F-061-AC-2 | G | `ac2_single_signal_contribution` — the full 25-row point table (prompt 0/400/12000/20000 → 0/1/30/30; context 0/7/20 → 0/20/20; tools 0/5/9 → 0/20/20; ambiguity 0/3/6 → 0/12/12; artifact ""/"diff"/other → 0/10/5; task_class quick/generation/analysis/healing/unknown → 0/8/10/14/0; retry 0/1/2/7 → 0/15/30/30). Any weight change reddens it. |
| F-061-AC-3 | G | `ac3_band_boundaries` (14/15/34/35/59/60), `ac3_score_stays_in_range_over_signal_grid` (asserts the 240-cell loop actually ran). |
| F-061-AC-4 | G | `ac4_degenerate_input_never_raises` — asserts the exact total 5, not merely "no raise". |
| F-061-AC-5 | G | `ac5_pure_no_network_no_database` (100 decisions, socket/sqlite patched), `ac5_source_has_no_io_imports`, `ac5_latency_budget`. *Narrowing:* the timed loop measures `score()`, not `decide_effort()`; `score` is the whole cost, so the 1 s target still binds. |
| F-061-AC-6 | G | `ac6_golden_vector_is_frozen` (6 rows: minimal 1.0 ×2, medium 1.5 ×2, high 2.0 ×2 — no `low` row, so it cannot pin a wrong `low` multiplier), `ac6_golden_vectors_through_decide_effort`; `policy_version` on every decision and on the preview body. |
| F-062-AC-1 | G | `ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` — 422 `invalid_effort_value`, `SELECT COUNT(*)` on `app_settings` **and** `app_settings_audit` both 0, prior value still effective. Two oracles (HTTP + persisted state). |
| F-062-AC-2 | G | `ac2_override_beats_auto_decision` (counterfactual: auto would say `minimal`), `ac2_override_pins_every_retry` (3 attempts, trail all `high`, `reason=override_project`). |
| F-062-AC-3 | G | `ac3_project_beats_workspace_beats_global`, `ac3_deleting_every_layer_returns_to_auto` (`is_set False` after cascade delete). |
| F-062-AC-4 | G | `ac4_second_attempt_escalates_one_band` (`low` exactly), `ac4_third_attempt_is_clamped_to_low` (`reason=retry_escalation`), frozen `retry_escalates_and_caps`; my probe: 7 attempts stay within one band and never decrease. |
| F-062-AC-5 | **P** | `ac5_no_user_mode_key_is_registered` + the three UI source-contract cases all execute, but the override clause is not observable — §4. |
| F-062-AC-6 | G | `ac6_registry_merge_keeps_every_key`, `ac6_default_registry_stays_empty_and_bare_app_boots` (`DEFAULT_SETTING_KEYS == ()`), `ac6_bare_app_decision_falls_back_to_auto`. |
| F-063-AC-1 | G | `ac1_unsupported_provider_payload_has_no_effort_field` (key set exactly `{system,user,max_tokens}`), `ac1_supporting_provider_receives_the_decided_effort`, frozen `test_scripted_client_keeps_its_call_shape` (`{system,user,model,max_tokens}` — `model` is added by that client's own record; the runtime passes 3 kwargs, so both assertions are consistent). |
| F-063-AC-2 | G | `ac2_remap_picks_highest_supported_at_or_below_level`, `ac2_runtime_sends_the_remapped_effort`, `ac2_ladder_below_and_above_the_declared_set`, `ac2_present_but_empty_declaration_sends_no_effort`, **`ac2_unsupported_provider_keeps_the_level_ceiling`** — now green: `healing.plan`, base 1024 → `max_tokens=1536` with no `reasoning_effort` (my probe reproduces both branches). |
| F-063-AC-3 | G | `ac3_multiplier_table_is_the_spec_table` (1.0/1.25/1.5/2.0), **`ac3_binding_base_is_scaled_onto_the_wire_and_trail`** (1024 → 1536 on wire and trail), **`ac3_charge_is_estimate_plus_the_level_ceiling`** (budget `estimate+1535` now refused — sensitive to base-vs-ceiling), `ac3_budget_refusal_precedes_the_provider_call`, `ac3_minimal_level_keeps_the_base_ceiling`, `ac3_explicit_base_is_never_inflated_on_the_wire`, `ac3_charge_stays_between_base_and_double_base`. |
| F-063-AC-4 | G | `ac4_trail_has_one_record_per_attempt` (3 attempts → 3 records, indices 0/1/2 intact), `ac4_replay_appends_no_record`, `ac4_trail_carries_the_explanation_fields` (all ten fields, enumerated). |
| F-063-AC-5 | G | `ac5_preview_contract_is_pure_and_gated` — exactly the 8 BR-7 keys, `factors[]` = 7 × `{signal,points,capped}`, `policy_version == "m017.1"`, 0 `task_steps` row, 401 without token, and the response equals a direct `decide_effort` call (independent oracle). |
| F-063-AC-6 | G | `ac6_reason_set_is_closed_at_six`, `ac6_out_of_set_reason_is_rejected` — `parse_reason("because")` raises `UnknownReasonError` with `code == "unknown_reason"`, and `POST /reasoning/preview` with a bogus `reason` → 422 `unknown_reason` while `auto_complexity` → 200. |
| F-063-AC-7 | G | `ac7_kill_switch_suppresses_effort` — `QA_REASONING_DISABLED=1` sends nothing, level still scored; `delenv` restores the effort on the next runtime (both directions executed). |

No graded criterion rests on a skip, an xfail, a comment grep, or a non-executing assertion inside the
Python suite (0 skipped in the run). The **UI** cases are source-contract regexes over `.tsx` text, not
rendered DOM — acceptable for the "no control exists" clause, insufficient for the "line names the
winning level and scope" clause, which is exactly where §4 lands.

## 4. The one pending criterion — F-062-AC-5, second clause

Text: *"Given mở Settings … khi có override **project**, when xem dòng 'Mức suy nghĩ', then … trường hợp
sau nêu mức + phạm vi đang thắng."*

The dialog resolves the row like this (`apps/desktop-ui/src/components/settings/SettingsDialog.tsx:40`):

```
const query = "/settings?key=reasoning.override&scope=global&scope_id=";
```

and `app/settings/resolve.py:296-300` resolves a request at `scope=global` against the **global layer
only**. So a workspace/project row is invisible to the dialog. Executed proof (my probe, `:memory:` DB,
project row `P1`, `PUT /settings/reasoning.override {scope: project, scope_id: P1, value: high}` → 200):

| Observation | Value |
|---|---|
| `GET /settings?key=reasoning.override&scope=global&scope_id=` (**the dialog's query**) | `is_set: false`, `source: 'none'` → the line renders the automatic sentence |
| `GET …&scope=project&scope_id=P1` | `is_set: true`, `source: {scope: 'project', scope_id: 'P1'}`, `value: 'high'` |
| `POST /reasoning/preview` | `reason: 'override_project'`, `level: 'high'` — **the runtime really is pinned high** |

So the screen says "Tự động theo độ phức tạp…" while the agent is pinned to `high`: the explainability
promise of the feature is broken on precisely the scope the criterion names. The three UI cases cannot
catch it — `…passes the winning override row to the line` only matches the literal `override={` in the
JSX, which stays true even if the hook returns `null` forever.

**Owner:** `engineering-backend-developer-wave-1` (holds `WO-m17-f1-line`; the design plan allows the
orchestrator to re-route it to a frontend seat — files and contract unchanged).
**Recovery options** (cheapest first): (a) resolve the row at the session's active scope — the server
already exposes `active_scope_ids()` (`app/agents/reasoning_settings.py:148`), used by
`reasoning_router.py:65` and `runtime.py:190-197`; have the dialog read the same resolved value instead of
a hard-coded `scope=global`; (b) add a tiny read-only status route returning `{level, scope}` for the
line — a new surface, so it needs `solution-designer` sign-off (BR-7 forbids widening `/reasoning/preview`).
Either way the proving test must exercise a **project** row end to end, not just the mapper.
I produced no browser receipt for this: the failure is at the data source and is decided by the HTTP
observation above; rendering it would show the same wrong sentence.

## 5. Work-order realisation (design/00-design-plan.md)

| WO | Status | Evidence |
|---|---|---|
| `WO-m17-b1-score` | **realised** | `complexity.py` holds the 7 clamped terms, bands 15/35/60, closed effort/reason sets, `remap_effort`, `declared_efforts`, `ceiling_for`; lines 80-97 of the frozen oracle untouched and green. |
| `WO-m17-b1-settings` | **realised** | `reasoning_settings.py`: key, `validate_override` before any transaction (0 row/0 audit proven), `read_override` over the ladder, store subclass delegating to `SettingsStore.put`; merged-registry and bare-boot cases green. |
| `WO-m17-b2-enforce` | **realised** | `runtime.py` builds the decision before `attempt_charge` on the ceiling, trail is a `NamedTuple` with index 0/1/2 intact, gating on declared support, `reasoning_router.py` (8-key body, token-gated), `factory.py:143-145` passes `binding.max_tokens` as `base_max_tokens` — the scaled path is production-reachable, not test-only. |
| `WO-m17-f1-line` | **partial** | Read-only line, automatic copy, no control, no `reasoning.mode` ✓. Its own done-when — *"renders … 'high · project' when an override wins"* — is not met: the hook reads `scope=global` (§4). |

## 6. Other findings (recommendations, not blockers)

1. **Stale docstring** — `tests/test/test_reasoning_runtime.py`, `test_f063_ac3_explicit_base_is_never_inflated_on_the_wire`: "that path is reported as a named gap in the wave-1 report because the test seam here has no provider-binding base to scale". The seam now takes `base_max_tokens` and the gap is closed. Misleading for the next reader; owner `qa-engineer`/test author.
2. **AC-1 key list wording** — the AC says the non-declaring payload is `{system, user, model, max_tokens}`; the runtime sends `{system, user, max_tokens}` and the frozen oracle's `ScriptedLLM` adds `model` itself. Both assertions pass, so the AC's list describes a client's record, not the runtime's kwargs. Worth one clarifying word from the BA; no code change.
3. **`FallbackClient.supports_reasoning_effort`** — now conditioned on the primary with an intersected declared set (`factory.py:36-48`), which closes the earlier caveat; the secondary branch alone is not independently exercised by a test with a *non-declaring primary + declaring secondary*.
4. `tests_call_production` advisory (6 findings) is the expected shape for acceptance oracles; not a defect.

## 7. Deferred, with an owner

| Item | Owner | Why deferred |
|---|---|---|
| TM-2 (`ReasoningSettingsStore` is a second write path) | `utility-security-auditor-design` | accepted as Low; the subclass validates then delegates to `SettingsStore.put`, so the audit/CAS path is preserved unless someone overrides the transaction. |
| OD-1: a provider record cannot declare an effort set | `M-016` + product owner | `models.providers` released at M-016; revisit with ADR-017 v7. |
| Per-step history for the Reasoning section | M-020 / F-072 | needs persistence M-017 deliberately does not add (`SCHEMA_VERSION` stays 6, no table, no WS event — both re-verified). |
| `white_box_suite` gate | orchestrator (`sdlc_stage_done`) | `--as-gate` defers it by design; the four-file run above is the receipt for this revision. |

## 8. Scope I did not take

No production or test edit, no `_gates.json`, no `_state.md`; this file is my only write.
