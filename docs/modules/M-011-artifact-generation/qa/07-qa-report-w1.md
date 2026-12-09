---
module-id: M-011
module-name: Artifact Generation
stage: qa-engineer-wave-1
artifact: 07-qa-report-w1
generated: 2026-12-09
lane: L
verdict: Pass
test-files: 8
tests-authored: 48
must-ac-covered: 30/30
expected-red: "pre-development: 48 failed / 48 total, 0 passed, 0 skipped, 0 collection errors"
baseline-receipt: "run_call_00_ET_6vMvpts8iuqIt8SK6WP58127 (working dir services/agent-orchestrator)"
---
# M-011 Artifact Generation — QA wave 1 (acceptance oracle, authored before implementation)

## 1. What this wave owns
The executable acceptance oracle for AC-1..AC-30 of F-036..F-040, written **before** any
`app/generator/**` exists, plus the traceability map that binds every criterion to one exact test
node. Nothing in `app/**` was edited; the production seams were read only
(`app/explorer/store.py`, `app/explorer/site_model_store.py`, `app/schemas/sop_models.py`,
`app/repository/repository.py`, `app/storage/{db,migrations}.py`, `app/browser/pom_codegen.py`,
`app/agents/{runtime,test_architect}.py`) and `tests/test_pom_codegen.py` is untouched.

Wave-1 oracle rule enforced in every file: no `pytest.skip`, no `xfail`. A missing seam is reached
through `_module()`/`_attr()`, which raise a per-node `AssertionError`
("missing implementation seam: app.generator.canonical (ModuleNotFoundError ...)"). Result: **0
collection errors, 0 skips, 0 passed** — every node is red for a stated cause.

## 2. Files authored
| File | Nodes | Criteria |
|---|---|---|
| `tests/test/test_generator_canonical.py` | 7 | AC-18/AC-25 support, S2, S3 |
| `tests/test/test_generator_coverage.py` | 6 | AC-1..AC-6 |
| `tests/test/test_generator_scenario.py` | 6 | AC-7..AC-12 |
| `tests/test/test_generator_case_schema.py` | 7 | AC-13..AC-19 + design-D1 upsert |
| `tests/test/test_generator_script.py` | 8 | AC-20..AC-25 + S1 + S2 |
| `tests/test/test_generator_api_test.py` | 5 | AC-26..AC-30 |
| `tests/test/test_generator_hook.py` | 2 | F-039 integration seam, S4 |
| `tests/test/test_generator_module_gate.py` | 7 | P2 release conditions, S4 |
| `docs/modules/M-011-artifact-generation/qa/acceptance-map.json` | 38 rows | 30 AC + 8 control rows |

`tests/test/generator_fixtures.py` is developer-owned (WO-gen-canonical) and absent; every test
imports it lazily through `_site_model()` (which calls `build_site_model(flows=10)`) so its absence
is a per-node red, not a collection error.

## 3. AC → node
See `qa/acceptance-map.json` (machine-readable). Test names are the ones the feature briefs'
Testing Strategy tables name, verbatim:

| AC | Node |
|---|---|
| AC-1 | `test_every_edge_field_rule_and_api_op_gets_exactly_one_row` |
| AC-2 | `test_edge_with_missing_element_still_yields_a_missing_row` |
| AC-3 | `test_coverage_percentage_matches_rows_and_empty_set_is_zero` |
| AC-4 | `test_missing_rows_are_listable_and_json_serialisable` |
| AC-5 | `test_dangling_scenario_ref_demotes_a_row_to_missing` |
| AC-6 | `test_two_runs_are_byte_identical_and_duplicate_edges_collapse` |
| AC-7 | `test_generated_feature_parses_with_trace_and_data_tags` |
| AC-8 | `test_scenario_without_trace_fails_lint_and_writes_nothing` |
| AC-9 | `test_orphan_step_is_refused_and_no_file_is_written` |
| AC-10 | `test_parse_render_roundtrip_is_byte_identical_and_syntax_error_has_line` |
| AC-11 | `test_data_tag_is_none_when_absent_and_must_be_a_slug` |
| AC-12 | `test_two_renders_are_byte_identical_regardless_of_source_order` |
| AC-13 | `test_case_without_assertion_is_rejected_never_padded_with_skip` |
| AC-14 | `test_schema_refuses_missing_ref_objective_steps_and_unknown_type` |
| AC-15 | `test_duplicate_case_keys_collapse_and_different_expectations_survive` |
| AC-16 | `test_every_case_has_a_resolvable_requirement_ref` |
| AC-17 | `test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow` |
| AC-18 | `test_regenerating_unchanged_input_gives_zero_byte_diff` |
| AC-19 | `test_case_round_trips_through_repository_with_ref_and_assertions` |
| AC-20 | `test_page_object_output_is_byte_identical_to_golden` (+ `tests/test_pom_codegen.py`, unmodified) |
| AC-21 | `test_unbound_generation_still_emits_exactly_one_skip_and_no_assert` |
| AC-22 | `test_bound_generation_has_asserts_and_zero_skip` |
| AC-23 | `test_fifty_bound_scripts_run_with_zero_skips_and_zero_failures` |
| AC-24 | `test_mutated_expectation_makes_the_generated_test_fail` |
| AC-25 | `test_regenerating_the_same_case_is_byte_identical_and_not_rewritten` |
| AC-26 | `test_each_api_op_gets_an_httpx_test_asserting_status_and_schema` |
| AC-27 | `test_api_op_without_schema_asserts_status_and_is_flagged` |
| AC-28 | `test_every_case_has_a_resolvable_requirement_ref_and_dangling_is_listed` |
| AC-29 | `test_bind_ratio_meets_ninety_five_percent_and_reports_unbound` |
| AC-30 | `test_generated_api_test_never_contains_a_raw_token` |

Every Must AC has ≥1 node; 20 of 30 sit in a negative-control node pair with their own control.

## 4. Executed red baseline (verbatim)
Working directory `services/agent-orchestrator`, HEAD `900b17b9e`:

```
python -m pytest tests/test/test_generator_canonical.py tests/test/test_generator_coverage.py \
  tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py \
  tests/test/test_generator_script.py tests/test/test_generator_api_test.py \
  tests/test/test_generator_hook.py tests/test/test_generator_module_gate.py -q
```

```
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF                         [100%]
...
48 failed in 1.80s
```

`Results: 48 failed, 48 total` (test_runner receipt `run_call_00_ET_6vMvpts8iuqIt8SK6WP58127`).
0 passed, 0 skipped, 0 errors, 0 collection errors.

Per-file red cause (all confirmed from the failure bodies):

| File | Nodes | Red cause |
|---|---|---|
| `test_generator_canonical.py` | 7 | `ModuleNotFoundError: No module named 'app.generator'` from `_module("app.generator.canonical")` |
| `test_generator_coverage.py` | 6 | `tests.test.generator_fixtures` absent (4 nodes) / `app.generator.coverage` and `app.generator.scenario` absent (2 nodes) |
| `test_generator_scenario.py` | 6 | `app.generator.scenario` absent |
| `test_generator_case_schema.py` | 7 | fixture absent (4) / `app.schemas.test_artifact` absent (1) / `app.generator`, `app.generator.case` absent (2) |
| `test_generator_script.py` | 8 | AC-20: `generate_test_file` signature has no `assertions`; AC-21: `TypeError: generate_test_file() got an unexpected keyword argument 'assertions'`; other 6: `app.schemas.test_artifact` / `app.generator.*` absent |
| `test_generator_api_test.py` | 5 | `app.generator.api_test` / `app.generator.case` absent |
| `test_generator_hook.py` | 2 | fixture absent |
| `test_generator_module_gate.py` | 7 | fixture absent (3) / `app.generator`, `app.generator.api_test`, `app.generator.script` absent (4) |

One intermediate finding, already fixed in this revision: on the first baseline run AC-20 and AC-21
were green (they touch only the existing `pom_codegen`). AC-21 now exercises the design contract
"`assertions=None` keeps UNBOUND semantics" and AC-20 asserts its premise (the extended emitter
exists before the frozen POM bytes are compared), so both are red for a stated reason instead of
passing pre-development. AC-20's literal golden was validated against the shipped emitter before
that premise check was added.

## 5. Contract pins (design R-2, verified against the merged M-010 source)
R-2 asked: does `edge["trigger"]` really carry `element_id`/`ref`? **No.** Verified on
`services/agent-orchestrator/app/explorer/store.py` @ `900b17b9e`:

- `_load_flow_edges` builds `"trigger"` as `{"page_url", "role", "name"}` only —
  `store.py:356-361` (dict comprehension over `SELECT id, page_id, role, name`) and
  `store.py:378-388` (`"trigger": elements.get(str(row[4]))`).
- It also emits `"trigger_element_id"` = the element **uuid** (`store.py:383`), while
  `_load_elements` projects only `page_url, ref, ordinal, role, name, ...` — **no `id`**
  (`store.py:311-338`). So the uuid can never join back to a loaded element; the usable key is the
  `(page_url, role, name)` triple (the same key the save path indexes elements by).
- `_load_flows` selects `id, name, entry_url` but projects only `{"name", "entry_url"}`
  (`store.py:340-352`, `store.py:458`) — **`flows[].id` does not exist in `load()`**, so design
  D4b's "`flow_rule` item_id = `flow["id"]`" is unimplementable as written.

Because of that, the oracle pins the item ids the released payload can actually carry, and states
the substitution once (developer must implement this spelling; item ids are the generator's
public artifact surface):

- element key `E = "<page_url>#<role>:<name>"`
- `field_rule` item_id = `E + "#" + constraint` for each of `required|pattern|maxlength|input_type|options` actually present
- `flow_rule` item_id = `flow["name"]` (flow name stands in for the absent `flow["id"]`)
- `edge` item_id = `"<from_url>><to_url>|E_trigger"` (`E_trigger=""` when `trigger` is null)
- `api_op` item_id = `"<METHOD> <path_template or path>"`
- `requirement_ref == item_id` (design D4b), `duplicate_targets_dropped` = raw-minus-unique per kind

**Action for the designer (recommendation, not a blocker):** amend D4b one line — trigger keys
`page_url/role/name`, flow identity by `name`, element identity by the triple; the current text names
fields the released contract does not carry. Tests are pinned to the real contract, so no rework of
the oracle is needed if the designer accepts this pin.

Other pins where the brief and the design differ (oracle-visible):
- AC-3 `coverage_pct`: brief says `round(...,2)`/`0.0`; design D4 says a 4-dp decimal string. The
  oracle compares numerically (`float(matrix.coverage_pct)`) so either representation satisfies the
  brief, and determinism of the bytes is graded separately by AC-6/AC-18.
- AC-5 scenario linkage: a case links to a scenario through `test_data["scenario_id"]` (the only
  field `TestCase` offers), because `TestCaseArtifact` has no scenario field; the positive and
  negative controls use the same case object, so only the scenario-set membership changes.
- AC-17 per-flow counts are checked per flow name plus the sum; the oracle does not re-derive a
  case→flow mapping (not in the schema).
- AC-23/AC-24: `playwright` is **not installed** (pytest 9.2.0, httpx 0.28.1 are). The oracle runs
  the 50 generated files under a stub `playwright.sync_api` + stub `pages` app in `tmp_path`, which
  is the brief's "fixture app"; the mutated-expectation control flips exactly one test because the
  stub's truth rejects only the sentinel literal.
- AC-26/AC-27 execute the emitted file against a `ThreadingHTTPServer` on `127.0.0.1:0` (records
  method+path, answers 200 `{"ok": true}`); the negative control swaps the expected status to 201.
- AC-7 calls `generate_scenarios(flow, site_model)` — design D4b's two-argument form (brief's
  one-arg shorthand, `note:` in the design).

## 6. Assumptions and risks
- `assumption:` the 10-flow fixture (`build_site_model(flows=10)`) carries ≥3 resolvable edges per
  flow and ≥5 cases' worth of data per flow; the oracle asserts its own preconditions, so a thin
  fixture fails loudly instead of silently weakening AC-7/AC-17.
- `assumption:` `generate_all(site_model, project_id=..., artifact_root=Path)` exists on
  `app.generator` (design D5 / WO-gen-case); AC-18 and the gate use it as the chain entry point.
- `risk:` the item-id spelling above is QA-pinned from the real payload; if the designer chooses a
  different derivation the oracle must be re-pinned before the developer spends time on it (see §5).
- `risk:` R-3 (no minimum `coverage_pct` release floor) is unchanged; the gate blocks on bind,
  volume, assertions, trace and determinism only.
- Not in this wave: the design's own `S5`/`S6` residuals stay with M-010/M-013 as the threat model
  records; only M-011's ceilings and the typed refusals are exercised here.

## 7. Verdict
`Pass` — the oracle is complete (30/30 Must ACs mapped, 48 nodes, 0 skips, 0 collection errors) and
red is proven on the pre-development revision with a recorded receipt. Next seat: the wave-1
developer (WO-gen-canonical first, it unblocks the fixture). Run the same command after the WOs and
expect 48 passed.
