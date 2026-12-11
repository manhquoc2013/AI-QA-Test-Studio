# M-017 — Wave-1 acceptance oracle (QA report)

**Scope:** the executable acceptance oracle for the 19 Must criteria of F-061/F-062/F-063, authored from
the approved specification (`ba/00-lean-spec.md` + the three feature briefs), plus its criterion → test map.
**Owner of this artifact and of the tests it names:** qa-engineer wave 1. The wave-2 seat reads it and
grades criteria; product defects it finds return to the developer, not to this file.

**State of this revision (`cff7cf7f6` working tree):** 48 mapped (criterion, test) pairs over 19/19
criteria; every mapped case executes — **46 Python tests pass, 2 Node cases run (1 pass, 1 declared skip)**;
no `xfail`, no `pytest.skip`, no `todo` anywhere. Module gate: `would_pass: true` (§4).

## 1. Files

| Path | New? | Grades |
|---|---|---|
| `services/agent-orchestrator/tests/test/test_reasoning_signals.py` | new (mine) | F-061-AC-1..AC-6 |
| `services/agent-orchestrator/tests/test/test_reasoning_policy.py` | new (mine) | F-062-AC-1..AC-6 |
| `services/agent-orchestrator/tests/test/test_reasoning_runtime.py` | new (mine) | F-063-AC-1..AC-7 |
| `apps/desktop-ui/tests/reasoning_settings.test.ts` | new (mine) | F-062-AC-5 (UI half) |
| `apps/desktop-ui/tests/reasoning_status.test.ts` | new (developer, `f1-line`) | F-062-AC-5 (component half) — read, not authored here |
| `services/agent-orchestrator/tests/test/test_reasoning_complexity.py` | **frozen, not edited** | 7 seed cases reused in the map |
| `services/agent-orchestrator/tests/test_test_architect.py` | **frozen, not edited** (line 577 `max_tokens` unchanged) | constraint on F-063-AC-3 |

Nothing outside `qa/**` and the four test files above was written by this stage: no
`services/agent-orchestrator/app/**`, no `apps/desktop-ui/src/**`, no `docs/intel/**`, `_state.md`,
`_gates.json`, `module-brief.md`, `ba/**` or `_features/**` edit.

## 2. Criterion → test map (19/19 criteria, 48 pairs)

Machine-readable: `qa/acceptance-map.json` — **48 rows, 41 in the four new files + 7 reused from the frozen
seed oracle** (`test_decision_is_deterministic`, `test_larger_prompt_never_lowers_the_level`,
`test_score_is_clamped`, `test_retry_escalates_and_caps`, `test_runtime_passes_effort_without_user_input`,
`test_scripted_client_keeps_its_call_shape`, `test_unsupported_minimal_falls_back_to_low`). Every row names
a case that exists in that file — the gate proves it (`acceptance_oracle`, §4).

**P** = executes and passes. **S** = the one declared Node `skip`, naming its owner and reason (§5.6).
A criterion whose tests are all P may still carry a *product* gap at AC level; those are named in the
third column and owned outside this stage.

### F-061 Complexity Signals
| AC | Tests | State |
|---|---|---|
| AC-1 determinism, no extra client call, `policy_version` | `ac1_same_signals_same_decision_1000_times`, `ac1_decisions_add_no_client_calls`, `ac1_decision_carries_policy_version`, seed `test_decision_is_deterministic` | P |
| AC-2 per-signal clamp boundaries, exact point table | `ac2_single_signal_contribution` — 25 rows, one per BR-061-1 term (`prompt 0/400/12000/20000`, `context 0/7/20`, `tools 0/5/9`, `ambiguity 0/3/6`, `artifact ""/diff/other`, class `quick/generation/analysis/healing/unknown`, `retry 0/1/2/7`) | P |
| AC-3 band boundaries 14/15/34/35/59/60 + range | `ac3_band_boundaries` (8 exact points), `ac3_score_stays_in_range_over_signal_grid` (480 combinations), seed `test_larger_prompt_never_lowers_the_level`, `test_score_is_clamped` | P |
| AC-4 degenerate input | `ac4_degenerate_input_never_raises` (negatives, empty prompt, unknown class → 0, other artifact → 5) | P |
| AC-5 purity + latency | `ac5_pure_no_network_no_database` (socket + sqlite3 patched to raise), `ac5_source_has_no_io_imports` (static), `ac5_latency_budget` (10 000 decisions < 1 s, p50 < 0.5 ms) | P |
| AC-6 golden vector + `policy_version` | `ac6_golden_vector_is_frozen` (6 frozen vectors: minimal 1.0, medium 1.5, high 2.0, clamp at 100), `ac6_golden_vectors_through_decide_effort` | P |

### F-062 Effort Policy
| AC | Tests | State |
|---|---|---|
| AC-1 enum write 422, 0 row, 0 audit, prior value kept | `ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` (two-sided, `app_settings` + `app_settings_audit` counted) | P |
| AC-2 override beats auto, pinned on every retry | `ac2_override_beats_auto_decision` (+ auto counterfactual), `ac2_override_pins_every_retry` | P |
| AC-3 ladder, delete-inherit, explain | `ac3_project_beats_workspace_beats_global` (global low / workspace medium / project high, `explain` winner, DELETE → workspace), `ac3_deleting_every_layer_returns_to_auto` | P |
| AC-4 escalation at most one band | `ac4_second_attempt_escalates_one_band`, `ac4_third_attempt_is_clamped_to_low` (attempt-1 14/minimal → attempt-3 raw 44/medium clamps to low), seed `test_retry_escalates_and_caps` | P (test green; `reason` on non-escalating retries is a product defect, wave-2 D3) |
| AC-5 no user mode + read-only Settings line | `ac5_no_user_mode_key_is_registered` (no `reasoning.mode` in `/settings/schema`); UI `F-062-AC-5 no interactive reasoning control in the settings surface` (P), `F-062-AC-5 the dialog renders the read-only line with the automatic copy` (P) | P; **override half owed** — `F-062-AC-5 the dialog passes the winning override row to the line` is an explicit `skip` (§5.6) |
| AC-6 registry merge + bare-app boot | `ac6_registry_merge_keeps_every_key`, `ac6_default_registry_stays_empty_and_bare_app_boots`, `ac6_bare_app_decision_falls_back_to_auto` | P |

### F-063 Enforcement & Explainability
| AC | Tests | State |
|---|---|---|
| AC-1 provider-gated field | `ac1_unsupported_provider_payload_has_no_effort_field` (payload keys exactly `system/user/max_tokens`), `ac1_supporting_provider_receives_the_decided_effort`, seed `test_runtime_passes_effort_without_user_input`, `test_scripted_client_keeps_its_call_shape` | P |
| AC-2 declared-set remap | `ac2_remap_picks_highest_supported_at_or_below_level`, `ac2_runtime_sends_the_remapped_effort`, `ac2_ladder_below_and_above_the_declared_set`, seed `test_unsupported_minimal_falls_back_to_low` | P; **"trần token theo level vẫn áp" not realised** — no explicit base ⇒ wire `None` (product, wave-2 D2) |
| AC-3 ceiling + charge + budget refusal | `ac3_budget_refusal_precedes_the_provider_call`, `ac3_minimal_level_keeps_the_base_ceiling`, `ac3_explicit_base_is_never_inflated_on_the_wire` | P; **scaled half open** — `low` multiplier 1.0 vs 1.25 (D1), binding base never reaches the wire, charge = `estimate + raw max_tokens` (D2). §5.5 explains why the charge case cannot be tightened before D2 lands |
| AC-4 trail per attempt | `ac4_trail_has_one_record_per_attempt` (index 0/1/2 = `step_key`/`level`/`score`), `ac4_replay_appends_no_record`, `ac4_trail_carries_the_explanation_fields` (10 fields) | P (`token_ceiling` is default-derived while the wire is `None` — D2) |
| AC-5 preview contract | `ac5_preview_contract_is_pure_and_gated` (401 without bearer, 200 with, parity with `decide_effort`, no `task_steps` row) | P ("0 model call" / "no secret" hold structurally: the route holds no client and echoes scalars) |
| AC-6 closed reason set | `ac6_reason_set_is_closed_at_six`, `ac6_out_of_set_reason_is_rejected` | P; the refusal half passes on the native `Enum` `ValueError` — `UnknownReasonError` is defined and never raised (D10, analyst + dev) |
| AC-7 kill switch | `ac7_kill_switch_suppresses_effort` (no effort on the wire, level still computed, `reason = kill_switch`, reversible) | P |

## 3. Runs (evidence, this revision)

| # | Command (cwd) | Result |
|---|---|---|
| 1 | `pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` — `services/agent-orchestrator` | exit 0 · **46 passed / 46 collected, 0 failed, 0 xfail, 0 skip** (receipt `run_call_00_mVapw26nKvUsLchUMoPh9379`) |
| 2 | `node --test tests/reasoning_settings.test.ts tests/reasoning_status.test.ts` — `apps/desktop-ui` | exit 0 · **9 tests = 8 pass, 1 skip, 0 fail, 0 todo** (receipt `run_call_01_9TnIFOvvs8D05ixpzljK0991`) |
| 3 | `python -m ruff check tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py` — `services/agent-orchestrator` | exit 0 · All checks passed |
| 4 | `ai-kit verify --as-gate --module M-017` | **`would_pass: true`**, `blocking_findings: []`; `acceptance_oracle` 0, `no_tautological_acceptance` 0, `report_counts_match_map` 0, `required_artifacts` 0. The 6 `tests_call_production` rows are **advisory**, one per acceptance file, by design |

## 4. Gaps, risks, decisions for the next seat

1. **Gate command scope.** The lean-spec gate (line 27) names three Python files; the module now has four
   (`test_reasoning_signals.py` carries F-061, since `test_reasoning_complexity.py` is frozen).
   `_gates.json` has no M-017 entry. **Owner: project-manager.** I quote the four-file command above.
2. **AC-6 spelling.** F-062-AC-6 lists `mcp.policies`; released M-018 registers `mcp.policy`
   (`app/mcp/connection_keys.py:16`). The test asserts every `MCP_SETTING_KEYS` + `MODEL_SETTING_KEYS` key
   survives — spelling-proof. **Owner: business-analyst** if the text matters.
3. **UI half has no rendered receipt.** `.tsx` cannot run under Node type-stripping here and this lane has
   no bundler/browser, so F-062-AC-5's UI half is graded on the shipped source contract, the level
   `app_shell.test.ts` already uses. A rendered capture of the Settings line is owed by the release wave.
4. **Latency oracle is environment-sensitive** (10 000 decisions < 1 s, p50 < 0.5 ms). It passed with
   margin; re-measure before calling a red run a product defect.
5. **F-063-AC-3's charge case is bounded, not exact — deliberately.** `ac3_charge_stays_between_base_and_double_base`
   proves `base - 1` refused and `2 × base` admitted. A sharper form (refuse at `estimate + base` for a
   step whose multiplier > 1) is only meaningful once the charge is `estimate + ceiling`: today it is
   `estimate + raw max_tokens` (D2), so that assertion would be red for the wrong reason and pin a formula
   the product does not implement. **Order: D2 lands → qa tightens this one case.** Named owner: next QA
   wave; recorded rather than silently left.
6. **The one non-executing case is declared, not silent.** `F-062-AC-5 the dialog passes the winning
   override row to the line` is a Node `skip` whose message names `owner: settings-screen wave` and why
   (`SettingsDialog` has no store access yet). It is not in the map: the map lists executable evidence only.
7. **assumption:** the trail's explanation fields are read through an attribute-or-dict adapter so the
   designer may keep the 3-index tuple shape (frozen oracle `test_reasoning_complexity.py:90`) and add
   fields. Names asserted are the ones F-063-AC-4 spells out. Overturnable by the designer.

## 5. Rework round — wave-2 review answered

**5.1 The blocker (`ACCEPTANCE_ORACLE_NAME_MISMATCH`) — fixed, map edit only.** Two F-062-AC-5 rows named
cases that did not exist under those names. Corrected to the names the file really defines
(`apps/desktop-ui/tests/reasoning_settings.test.ts`):

| Row | Was | Now |
|---|---|---|
| 1 | `F-062-AC-5 no interactive reasoning control in the settings dialog` | `F-062-AC-5 no interactive reasoning control in the settings surface` |
| 2 | `F-062-AC-5 read-only line shows the automatic copy` | `F-062-AC-5 the dialog renders the read-only line with the automatic copy` |

Before: `--as-gate` → `would_pass: false` with **2** × `acceptance_case_test_missing` on F-062-AC-5.
After: `would_pass: true`, `acceptance_oracle` 0 findings. No test body, no criterion, no coverage changed;
still 48 pairs over 19/19 criteria.

**5.2 D1b ("the golden rows pin `low → 1.0`") — not reproducible; no change made.** The frozen table
`_GOLDEN` (`test_reasoning_signals.py:249-296`) contains six rows at levels **minimal (1.0) ×2, medium
(1.5) ×2, high (2.0) ×2** — there is no `low` row, so it cannot pin `low` and cannot red on the correct
`1.25` fix. The `low` value is pinned nowhere in this file; the only `low` reference is
`ac6_golden_vectors_through_decide_effort`, which asserts the *effort name* (`(18, "low", "low")`), not a
multiplier. The real defect D1 stands where wave-2 put it — `complexity.py:35` (product, developer).
Evidence: `grep '"low"'` over the `_GOLDEN` block returns nothing; the six rows are readable at the cited
lines.

**5.3 D11 ("the charge case cannot tell base from ceiling") — accepted as a limitation, not fixed now.**
Strengthening it today reds for the wrong reason (see §4.5): the discriminating assertion needs
charge = `estimate + ceiling`, which D2 says is not implemented. Recorded with its trigger and owner.

**5.4 The stale report was the review's other complaint — resolved by this rewrite.** The previous bytes of
this file still described the `xfail` era (**66 collected = 50 passed + 16 xfailed**, 49 pairs, states
P/X/T, a marker checklist). None of that is true now: there are no markers, 46 tests pass, 48 pairs. §2,
§3 and §5 of this revision are re-derived from the runs above, not carried over.

**5.5 Boundary check.** This round wrote only `qa/acceptance-map.json` (two `test_name` values) and this
report. No production source, frozen oracle, `_state.md`, `_gates.json`, brief or `ba/**` file was touched.

## 6. Record — the earlier `acceptance-no-assertion` finding (closed, kept as the reason for a guard)

`ai-kit verify --scopes no_tautological_acceptance` had reported one medium finding at
`test_reasoning_signals.py`, case `"(unnamed)"`, no line. Cause: that scope's case extractor is
language-blind JS (`ai-kit-bundled.mjs`, `Bee` → `gKt`): it strips only `//` and `/* */` comments, then
matches `/(^|[^.\w])(it|test)\s*\(/g` over the files the acceptance map names. The docstring phrase
`around it (` therefore parsed as the start of an `it(...)` case whose "body" is plain words — hence an
unnamed, assertion-free case. Rewording that prose to `around it —` cleared it; restoring the parenthesis
brought the finding back on the same revision (one string apart), which is the observation that fixes the
cause rather than a correlation. **Guard for any module whose map names a Python file:** write `it —` or
`it:`, never `it (` or `test (` in a docstring; `#` comments are not stripped at all.
