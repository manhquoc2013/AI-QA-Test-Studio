# M-017 — Wave-1 acceptance oracle (QA report)

**Scope:** author the executable acceptance oracle for the 19 Must criteria of F-061/F-062/F-063 from
the approved specification (`ba/00-lean-spec.md` + the three feature briefs). Design runs in parallel
(`design/00-design-plan.md`, `design/DR-01-reasoning-policy-seam.md`); nothing here depends on it except
the one seam note in §4.
**Owner of this artifact:** qa-engineer wave 1. **Owner of the suite run from here:** the wave-1
test seat / next QA wave.

## 1. Files

| Path | New? | Grades |
|---|---|---|
| `services/agent-orchestrator/tests/test/test_reasoning_signals.py` | new | F-061-AC-1..AC-6 |
| `services/agent-orchestrator/tests/test/test_reasoning_policy.py` | new | F-062-AC-1..AC-6 |
| `services/agent-orchestrator/tests/test/test_reasoning_runtime.py` | new | F-063-AC-1..AC-7 |
| `apps/desktop-ui/tests/reasoning_settings.test.ts` | new | F-062-AC-5 (UI half) |
| `services/agent-orchestrator/tests/test/test_reasoning_complexity.py` | **frozen, not edited** | seeded coverage reused (payload shape, 3-index trail) |
| `services/agent-orchestrator/tests/test_test_architect.py` | **frozen, not edited** (line 577 `max_tokens` unchanged) | constraint on F-063-AC-3 |

No production source (`services/agent-orchestrator/app/**`, `apps/desktop-ui/src/**`), no
`docs/intel/**`, `_state.md`, `_gates.json`, `module-brief.md` or `ba/**` was edited.

## 2. Criterion → test map (19/19)

**P** = passes on the current revision; **X** = explicitly declared `xfail` (`M017-W1-XFAIL` marker,
`strict=False`, removed when the behaviour lands); **T** = declared Node `todo`, same marker.

Machine-readable map: `qa/acceptance-map.json` — **49 (criterion, test) pairs** covering all **19**
criteria: 43 pairs in the four new files plus 6 reused from the frozen seed oracle
(`test_decision_is_deterministic`, `test_larger_prompt_never_lowers_the_level`, `test_score_is_clamped`,
`test_retry_escalates_and_caps`, `test_runtime_passes_effort_without_user_input`,
`test_scripted_client_keeps_its_call_shape`). Every pair names a test that exists in that file.

**Pending for wave 2 (no green test yet, so NOT covered):** F-062-AC-1, F-062-AC-2, F-062-AC-3,
F-063-AC-5, F-063-AC-6, F-063-AC-7 — each has only declared `xfail` tests, which must pass (markers
removed) before the criterion may be called accepted. F-061-AC-1, F-062-AC-4, F-062-AC-5, F-062-AC-6,
F-063-AC-2, F-063-AC-3 and F-063-AC-4 are partly green and partly pending; their rows name which half
is which.

### F-061 Complexity Signals
| AC | Tests | State |
|---|---|---|
| F-061-AC-1 determinism / no extra client call / policy_version | `test_f061_ac1_same_signals_same_decision_1000_times`, `test_f061_ac1_decisions_add_no_client_calls` | P |
| | `test_f061_ac1_decision_carries_policy_version` | X (`policy_version` absent from `ReasoningDecision`) |
| F-061-AC-2 per-signal clamp boundary (exact point table) | `test_f061_ac2_single_signal_contribution` — 25 parametrized rows, one per BR-061-1 term (`prompt 0/400/12000/20000`, `context 0/7/20`, `tools 0/5/9`, `ambiguity 0/3/6`, `artifact ""/diff/other`, class `quick/generation/analysis/healing/unknown`, `retry 0/1/2/7`) | P |
| F-061-AC-3 band boundary 14/15/34/35/59/60 + range | `test_f061_ac3_band_boundaries` (8 boundary values), `test_f061_ac3_score_stays_in_range_over_signal_grid` (480 combinations) | P |
| F-061-AC-4 degenerate input totals | `test_f061_ac4_degenerate_input_never_raises` (negatives, empty prompt, unknown class → 0, other artifact → 5) | P |
| F-061-AC-5 purity + latency | `test_f061_ac5_pure_no_network_no_database` (socket/sqlite3 patched to raise), `test_f061_ac5_source_has_no_io_imports`, `test_f061_ac5_latency_budget` (10.000 decisions < 1 s, p50 < 0.5 ms) | P |
| F-061-AC-6 golden vector + `policy_version` | `test_f061_ac6_golden_vector_is_frozen` (6 frozen vectors incl. clamp-at-100 and 59/medium), `test_f061_ac6_golden_vectors_through_decide_effort` | P (golden), `policy_version` covered by the AC-1 X |

### F-062 Effort Policy
| AC | Tests | State |
|---|---|---|
| F-062-AC-1 enum write 422 / 0 row / 0 audit / prior value kept | `test_f062_ac1_out_of_set_effort_is_refused_with_no_row_and_no_audit` (two-sided: rejected first write, rejected write after a valid one, `app_settings` + `app_settings_audit` counted) | X (key + `invalid_effort_value` not implemented) |
| F-062-AC-2 override beats auto, every retry stays pinned | `test_f062_ac2_override_beats_auto_decision` (preview, with an auto counterfactual), `test_f062_ac2_override_pins_every_retry` | X |
| F-062-AC-3 ladder + delete inherit + explain | `test_f062_ac3_project_beats_workspace_beats_global` (global low / workspace medium / project high, `explain` winner, delete → workspace), `test_f062_ac3_deleting_every_layer_returns_to_auto` | X |
| F-062-AC-4 escalation at most one band | `test_f062_ac4_second_attempt_escalates_one_band` | P |
| | `test_f062_ac4_third_attempt_is_clamped_to_low` (healing step: attempt-1 14/minimal, attempt-3 raw 44/medium must clamp to low + `reason = retry_escalation`) | X |
| F-062-AC-5 no user mode + read-only settings line | `test_f062_ac5_no_user_mode_key_is_registered` (no `reasoning.mode` in `/settings/schema`) | P |
| | UI `reasoning_settings.test.ts`: no select/radio/toggle/number for reasoning; the `Mức suy nghĩ` line renders the automatic copy | P |
| | UI: the override branch (level + scope) of that line | T |
| F-062-AC-6 registry merge + bare-app boot | `test_f062_ac6_default_registry_stays_empty_and_bare_app_boots` (`DEFAULT_SETTING_KEYS == ()`, default app serves an empty schema) | P |
| | `test_f062_ac6_registry_merge_keeps_every_key` (keeps every `MODEL_SETTING_KEYS` + `MCP_SETTING_KEYS` key, adds enum `reasoning.override` with three scopes), `test_f062_ac6_bare_app_decision_falls_back_to_auto` | X |

### F-063 Enforcement & Explainability
| AC | Tests | State |
|---|---|---|
| F-063-AC-1 provider-gated field | `test_f063_ac1_unsupported_provider_payload_has_no_effort_field` (payload keys exactly `system/user/max_tokens`), `test_f063_ac1_supporting_provider_receives_the_decided_effort` | P |
| F-063-AC-2 declared-set remap | `test_f063_ac2_remap_picks_highest_supported_at_or_below_level` (level high + `{low, medium}` → `medium`) | P |
| | `test_f063_ac2_runtime_sends_the_remapped_effort` (level medium + `{minimal, low}` → `low`), `test_f063_ac2_ladder_below_and_above_the_declared_set` (no level ≤ level → lowest supported) | X |
| F-063-AC-3 ceiling + charge + budget refusal | `test_f063_ac3_budget_refusal_precedes_the_provider_call` (0 provider calls, `FAILED` record), `test_f063_ac3_minimal_level_keeps_the_base_ceiling` (multiplier 1.0 → caller `max_tokens` unchanged) | P |
| | `test_f063_ac3_explicit_base_is_never_inflated_on_the_wire` (medium and high steps, explicit 4000 stays 4000 — two oracles per level), `test_f063_ac3_charge_stays_between_base_and_double_base` (budget 2x base passes, base-1 is refused) | P (see gap 7 for the scaled half) |
| F-063-AC-4 trail per attempt | `test_f063_ac4_trail_has_one_record_per_attempt` (3 attempts, index 0/1/2 = step_key/level/score), `test_f063_ac4_replay_appends_no_record` | P |
| | `test_f063_ac4_trail_carries_the_explanation_fields` (attempt, level, score, effort, effort_sent, token_ceiling, reason, override_scope, policy_version) | X |
| F-063-AC-5 preview contract | `test_f063_ac5_preview_contract_is_pure_and_gated` (401 without bearer, 200 with, parity with `decide_effort`, no `task_steps` row) | X |
| F-063-AC-6 closed reason set | `test_f063_ac6_reason_set_is_closed_at_six`, `test_f063_ac6_out_of_set_reason_is_rejected` | X |
| F-063-AC-7 kill switch | `test_f063_ac7_kill_switch_suppresses_effort` (no effort on the wire, level still computed, `reason = kill_switch`, reversible) | X |

Green now: **43** passing tests across the three new Python files (**50** with the 7 frozen seed
tests); declared pending: **16** `xfail` + **1**
`todo`. Nothing is silently skipped.

Against `qa/acceptance-map.json`: **49 mapped pairs**, **13** criteria carry at least one green test,
**6** are pending-only (named in the block above).

## 3. Runs (evidence)

| # | Command (cwd) | Result |
|---|---|---|
| 1 | `pytest tests/test/test_reasoning_complexity.py tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py -q` — cwd `services/agent-orchestrator` | exit 0 · **66 collected = 50 passed, 16 xfailed, 0 failed, 0 xpassed** (receipt `run_call_00_ET_4f5w3VwJ9k3sbJs1bNAT2775`); the 3 new files alone: **59 = 43 passed, 16 xfailed** (receipt `run_call_00_83ZHVxCdmM80TqplsIgv5980`); the frozen seed oracle stays green |
| 2 | `python -m ruff check tests/test/test_reasoning_signals.py tests/test/test_reasoning_policy.py tests/test/test_reasoning_runtime.py` — cwd `services/agent-orchestrator` | exit 0 · All checks passed |
| 3 | `node --test apps/desktop-ui/tests/reasoning_settings.test.ts` — cwd repo root | exit 0 · **3 tests = 2 pass, 1 todo, 0 fail** |

Earlier red runs during authoring were my own defects (three wrong expectations, a bare-app auth
assumption, an unbudgeted charge); each was fixed and re-run — none of them is a product finding.

## 4. Gaps, risks, decisions for the next seat

1. **Gate command needs one more file.** The lean-spec gate (§ line 27) names
   `test_reasoning_complexity.py`, `test_reasoning_policy.py`, `test_reasoning_runtime.py`. F-061's
   tests cannot extend `test_reasoning_complexity.py` (frozen oracle), so they live in
   `tests/test/test_reasoning_signals.py`. **Owner: project manager / next QA wave** — add that file to
   the declared gate command (I may not edit `_gates.json`). Until then the F-061 oracle runs outside
   the gate.
2. **AC-6 spelling.** F-062-AC-6 lists `mcp.policies`; the released M-018 code registers `mcp.policy`
   (`app/mcp/connection_keys.py:16`). The test asserts that every key of `MCP_SETTING_KEYS` +
   `MODEL_SETTING_KEYS` survives, which is the criterion's intent ("no key is lost") and is
   spelling-proof. **Owner: business-analyst** to correct the AC text if it matters.
3. **One seam is named by convention, not by the spec.** F-062-AC-2's "every retry keeps the pinned
   level" needs the runtime to read the store; `_runtime_with_store` accepts
   `settings`/`settings_store`/`store`/`override_resolver`/`overrides` and fails loudly otherwise.
   If DR-01/the developer picks another mechanism, adjust that one test (it is `xfail`, not silently
   green). The declared-effort recorder exposes `supported_efforts`,
   `supported_reasoning_efforts` and `reasoning_efforts` so DR-01 OD-1's name works either way.
4. **UI half has no rendered receipt.** `.tsx` cannot run under Node type-stripping and this
   environment has no bundler/browser; F-062-AC-5's UI half is graded on the source contract, the same
   level `apps/desktop-ui/tests/app_shell.test.ts` uses. A rendered receipt (Settings → General,
   default and override states) is still owed once a runtime exists.
5. **Latency oracle is environment-sensitive** by nature (10.000 decisions < 1 s, p50 < 0.5 ms). It
   passed with large margin; if a loaded CI ever reds it, re-measure before calling it a product defect.
6. **`assumption:`** the extended trail fields are read by name through an attribute-or-dict adapter,
   so the designer may keep the 3-index tuple shape (frozen oracle at
   `test_reasoning_complexity.py:90`) and add the explanation fields; the names asserted are the ones
   F-063-AC-4 spells out. **Overturnable by:** the designer / next QA wave.
7. **Named gap — the scaled half of F-063-AC-3.** AC-3 asks for `ceiling = floor(base x level
   multiplier)`, while the recorded module decision (`reasoning-effort-ceiling`) says the multiplier
   fires only when the caller passes no explicit `max_tokens`, with an absolute 2x ceiling. The two
   readings agree only on the bounds (`base <= wire <= 2 x base`), which is what the tests now assert;
   the exact scaled value needs a provider binding (`models.bindings`) as the base, and the permitted
   test seam has none. **Owner: business-analyst** to fix the reading, then qa adds the exact-value
   case with a seeded binding.

## 5. What the developer must turn green (marker checklist)

Every `M017-W1-XFAIL` marker in the three Python files and the one `todo` in
`reasoning_settings.test.ts` is a Must behaviour still missing: `policy_version` on decisions,
`REASONING_SETTING_KEYS` + `reasoning.override` + `invalid_effort_value`, the override ladder and its
`reason`, the one-band escalation clamp, the level-scaled ceiling + charge, the explanation fields on
the trail, `POST /reasoning/preview`, `ReasoningReason`/`UnknownReasonError`, `QA_REASONING_DISABLED`,
and the override branch of the Settings line. Remove the marker as each lands; a marker left in place
after implementation is the only way these tests can go quietly green.
