---
module-id: M-011
module-name: Artifact Generation
stage: qa-engineer-wave-2
artifact: 07-qa-report-w2
generated: 2026-12-09
lane: L
revision: 1c34d7fe40a244cead8fb7632704132d9f99caf2
cwd: services/agent-orchestrator
verdict: Changes-requested
tests: "48 passed / 48 total, 0 failed, 0 skipped"
regression: "56 passed / 56 total"
layer-check: "exit 0 — 54 file(s) scanned, imports clean"
must-ac-covered: 30/30
map-rows: "38 (30 AC + 8 control), 0 row with a missing or uncollected node"
receipts: "run_call_00_4g34LBNvuukzaVRjgnQG5389 (acceptance, 48), run_call_01_fxVXFctp9rnqsOZgLmG65725 (M-006 regression, 56)"
blocking-defect: "D1 — AC-10 round-trip is corrupted by a literal `@ref=`/`@expect=` marker in step text"
---

# M-011 Artifact Generation — QA wave 2 verification report

## 1. Scope and method

Real verification of the delivered revision **`1c34d7fe40a244cead8fb7632704132d9f99caf2`** (HEAD; 8 work
orders, F-036..F-040) against the wave-1 oracle `qa/07-qa-report-w1.md` / `qa/acceptance-map.json`.
Environment: Windows 10, cmd.exe, CPython 3.12.3 (`python`), cwd `services/agent-orchestrator`.

`git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` → empty:
every production and test file is exactly revision `1c34d7fe4`, unchanged by this wave (other seats are
concurrently editing module docs and `docs/intel/**`; those do not affect the run). This wave changed no
production code, no oracle and no fixture; the only file it writes is this report.

Method, in order:

1. Ran the exact acceptance command (the eight `tests/test/test_generator_*.py` files) and the M-006
   regression trio; both were also re-run through `test_runner` for a typed receipt.
2. Ran `python scripts/check_layers.py`.
3. **Independent probe** of the module-level acceptance invariants (not the oracle re-read): built the
   10-flow fixture, ran `generate_all` into two roots, regenerated into the first root, and measured
   case count, per-flow count, bind ratio, assertion count, `requirement_ref` resolution, byte identity,
   skip count, and generated-file parseability (`probe_m011_v2.py`, output §2.4).
4. **Adversarial probes** of S1 (source injection), S2 (path traversal) and the dev-flagged
   `@ref=`/`@expect=` marker risk against the shipped code, beyond the oracle's own inputs.
5. **Row-by-row acceptance-map audit**: each of the 38 rows' `(file, test_name)` resolved against a
   real `pytest --collect-only` node set (`check_map.py`, output §2.4).

The oracle files, `tests/test/generator_fixtures.py`, production code, `_state.md`, `_evidence.json` and
`docs/intel/**` were read only.

## 2. Commands and verbatim output

### 2.1 Acceptance suite (success criterion 1)

```
$ python -m pytest tests/test/test_generator_canonical.py tests/test/test_generator_coverage.py \
    tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py \
    tests/test/test_generator_script.py tests/test/test_generator_api_test.py \
    tests/test/test_generator_hook.py tests/test/test_generator_module_gate.py -q
................................................                         [100%]
48 passed in 22.80s
```
exit code **0**. Typed receipt (second run, `test_runner`): `run_call_00_4g34LBNvuukzaVRjgnQG5389` —
`Results: 48 passed, 48 total`. 0 failed, 0 skipped, 0 xfail, 0 collection errors.

### 2.2 M-006 regression (success criterion 2)

```
$ python -m pytest tests/test_pom_codegen.py tests/test_browser_coder.py tests/test_test_architect.py -q
........................................................                 [100%]
============================== warnings summary ===============================
D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\schemas\sop_models.py:32
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\schemas\sop_models.py:32: PytestCollectionWarning: cannot collect test class 'TestCase' because it has a __init__ constructor (from: tests/test_browser_coder.py)
    class TestCase(BaseModel):

D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\agents\test_architect.py:51
  D:\Works\Tools\AI-QA-Test-Studio\services\agent-orchestrator\app\agents\test_architect.py:51: PytestCollectionWarning: cannot collect test class 'TestArchitect' because it has a __init__ constructor (from: tests/test_test_architect.py)
    class TestArchitect:

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
56 passed, 2 warnings in 2.21s
```
exit code **0**. Receipt `run_call_01_fxVXFctp9rnqsOZgLmG65725` — `Results: 56 passed, 56 total`.
The two warnings are pre-existing pytest collection notices (`TestCase`/`TestArchitect` are Pydantic/
plain classes, not failures). POM byte-freeze (NFR-5) and the one legitimate UNBOUND `pytest.skip` are
preserved.

### 2.3 Layer invariant (success criterion 3)

```
$ python scripts/check_layers.py
check_layers: OK — 54 file(s) scanned, imports clean
```
exit code **0**, run from the **repository root** — the script lives at `scripts/check_layers.py`
(root-scoped) and the same relative path does not resolve from `services/agent-orchestrator`; the
criterion is satisfied at the root. 54 files includes the new `app/generator/**`.

### 2.4 Independent probes

```
$ python <scratch>\probe_m011_v2.py     # cwd services/agent-orchestrator
flows = 10
artifact_files = 73
two_roots_byte_identical = True
regen_second_run_written = []
regen_bytes_identical = True
regen_mtimes_unchanged = True
cases = 50
per_flow_min = 5
shortfalls = []
cases_without_assertions = 0
min_assertions_per_case = 1
cases_without_requirement_ref = 0
cases_with_unresolvable_requirement_ref = 0
bind_total = 50
bind_bound = 50
bind_ratio = '1.0000'
bind_passes = True
coverage_rows = 140
coverage_covered = 50
coverage_missing = 80
coverage_pct = '35.7143'
coverage_missing_breakdown = {'api_op:MISSING:no_case': 10, 'field_rule:MISSING:no_case': 70}
generated_py_files = 60
generated_py_files_with_pytest_skip = []
generated_py_parse_failures = []
api_test_files = 10
feature_files = 10
benign_feature_roundtrip_failures = []
s1_all_clean = True
hostile_flow_all_inside = True
marker_parse_equals_doc = False
marker_model_parse_equals_doc = False
marker_lint_codes = []
```

```
$ python <scratch>\check_map.py        # cwd services/agent-orchestrator
rows_total = 38
collected_nodes = 48 (collect exit 0)
rows_with_missing_or_uncollected_node = 0
ac_rows = 30
control_rows = 8
ac_numbers = [1, 2, 3, ..., 30]
missing_acs = []
acs_with_multiple_rows = {}
distinct_mapped_nodes = 37
ac_rows_missing_node = []
```

## 3. Module-level acceptance proven from the run (success criterion 4)

| Invariant | Required | Measured (independent probe + suite) | Result |
|---|---|---|---|
| 10 flows → cases | ≥50 cases | **50** | PASS |
| Cases per flow | ≥5 | min **5**, `per_flow_counts` 5×10, `shortfalls=[]` | PASS |
| Bind ratio | ≥95% | **50/50 = 1.0000**, `bind_passes=True`, `unbound=[]` | PASS |
| Regeneration diff | 0 byte | second run `written=[]`, `regen_bytes_identical=True`, `mtimes_unchanged=True`, two roots across the board byte-identical (73 files) | PASS |
| Case without assertion | 0 | **0**; min assertions/case = 1 | PASS |
| `pytest.skip`/`xfail` in gate files | 0 | only two *assertions about* generated source (`test_generator_script.py:164,186`, `test_generator_module_gate.py:130`); no skip/xfail invocation | PASS |
| `requirement_ref` coverage | 100% | 0 empty, 0 unresolvable against `target_ids(model)` | PASS |
| Generated artifacts | — | 73 files: 10 `.feature`, 10 API tests, 60 `.py`, `cases/case_set.json`, `coverage.json`, `bind_report.json`; every `.py` parses | PASS |
| Generated scripts with skip | 0 | **0** | PASS |
| Benign feature round-trip | byte-identical | 10/10 features `render(parse(text)) == text` | PASS |

These are observed on the shipped code, not asserted from the oracle's names.

## 4. Per-AC results (success criteria 1 and 5)

Node = the exact `test_name` the acceptance map binds to the AC (all collected and passed in the 48-node
run). The map's `ac_id` is `F-0xx-AC-n`; the short form is used here.

| AC | Node | Result |
|---|---|---|
| AC-1 | `test_every_edge_field_rule_and_api_op_gets_exactly_one_row` | PASS |
| AC-2 | `test_edge_with_missing_element_still_yields_a_missing_row` | PASS |
| AC-3 | `test_coverage_percentage_matches_rows_and_empty_set_is_zero` | PASS |
| AC-4 | `test_missing_rows_are_listable_and_json_serialisable` | PASS |
| AC-5 | `test_dangling_scenario_ref_demotes_a_row_to_missing` | PASS |
| AC-6 | `test_two_runs_are_byte_identical_and_duplicate_edges_collapse` | PASS |
| AC-7 | `test_generated_feature_parses_with_trace_and_data_tags` | PASS |
| AC-8 | `test_scenario_without_trace_fails_lint_and_writes_nothing` | PASS |
| AC-9 | `test_orphan_step_is_refused_and_no_file_is_written` | PASS (node) — see R1 for the unreachable `orphan_step` lint code |
| AC-10 | `test_parse_render_roundtrip_is_byte_identical_and_syntax_error_has_line` | **PASS (node) / FAIL (universal contract) → D1** |
| AC-11 | `test_data_tag_is_none_when_absent_and_must_be_a_slug` | PASS |
| AC-12 | `test_two_renders_are_byte_identical_regardless_of_source_order` | PASS |
| AC-13 | `test_case_without_assertion_is_rejected_never_padded_with_skip` | PASS |
| AC-14 | `test_schema_refuses_missing_ref_objective_steps_and_unknown_type` | PASS |
| AC-15 | `test_duplicate_case_keys_collapse_and_different_expectations_survive` | PASS |
| AC-16 | `test_every_case_has_a_resolvable_requirement_ref` | PASS |
| AC-17 | `test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow` | PASS |
| AC-18 | `test_regenerating_unchanged_input_gives_zero_byte_diff` | PASS |
| AC-19 | `test_case_round_trips_through_repository_with_ref_and_assertions` | PASS |
| AC-20 | `test_page_object_output_is_byte_identical_to_golden` (+ unmodified `tests/test_pom_codegen.py`) | PASS |
| AC-21 | `test_unbound_generation_still_emits_exactly_one_skip_and_no_assert` | PASS |
| AC-22 | `test_bound_generation_has_asserts_and_zero_skip` | PASS |
| AC-23 | `test_fifty_bound_scripts_run_with_zero_skips_and_zero_failures` | PASS |
| AC-24 | `test_mutated_expectation_makes_the_generated_test_fail` | PASS |
| AC-25 | `test_regenerating_the_same_case_is_byte_identical_and_not_rewritten` | PASS |
| AC-26 | `test_each_api_op_gets_an_httpx_test_asserting_status_and_schema` | PASS |
| AC-27 | `test_api_op_without_schema_asserts_status_and_is_flagged` | PASS |
| AC-28 | `test_every_case_has_a_resolvable_requirement_ref_and_dangling_is_listed` | PASS |
| AC-29 | `test_bind_ratio_meets_ninety_five_percent_and_reports_unbound` | PASS |
| AC-30 | `test_generated_api_test_never_contains_a_raw_token` | PASS |

Control rows (all PASS): `S1-hostile-text` (`test_hostile_title_and_step_text_cannot_inject_an_import`),
`S2-path-traversal` (`test_hostile_flow_id_writes_nothing_outside_the_artifact_root`),
`S2-S3-canonical-choke-point`, `S2-artifact-root`, `S4-hook-no-llm`,
`S4-module-gate-no-llm`, `S4-static-import-guard`, `D1-upsert`
(`test_case_round_trips_through_repository_with_ref_and_assertions`, shared with AC-19).

## 5. Acceptance-map audit

- 38 rows: 30 AC rows (AC-1..AC-30, exactly one each — `acs_with_multiple_rows={}`) + 8 control rows.
- Every row's `(file, test_name)` is defined in the named file and present in `pytest --collect-only`
  (48 nodes, exit 0): **0 rows missing or renamed**, 0 duplicate ACs.
- 37 distinct mapped nodes for 38 rows (AC-19 and `D1-upsert` intentionally share
  `test_case_round_trips_through_repository_with_ref_and_assertions`).
- All 48 collected nodes ran and passed in §2.1; no row points at a file outside the 8 gate files.

## 6. Adversarial probes (success criterion 6)

### 6.1 S1 — hostile title/step/assertion text in generated source

8 payloads covering `"""` break-out, `\r\n` / lone `\n`, U+2028, U+2029, NUL, a trailing backslash line
continuation, `eval`/`exec` text, and a quote-escape concatenation, each fed to `generate_test_file` as
`case_id`, `title`, `page_class`, `page_module`, step text, assertion `target` and `expected`:

```
s1_all_clean = True
```

For every payload the emitted module parsed (`ast.parse`), its imports were exactly
`{pytest, playwright.sync_api, pages.<module>}`, and it contained no `os`/`sys`/`subprocess`/`eval`/
`exec`/`__import__`/`system` Name or call. The sample output (`s1_sample_generated.py`, 563 chars) has no
`import os` line. **Refused by the shipped code.**

### 6.2 S2 — path traversal

```
artifact_root('../../etc/passwd')      -> ...\ws\artifacts\etc_passwd_3754d6cb      inside_workspace=True
artifact_root('..\..\windows\system32')-> ...\ws\artifacts\windows_system32_7f02ac46 inside_workspace=True
artifact_root('C:\Windows')            -> ...\ws\artifacts\c_windows_4c754b6d          inside_workspace=True
artifact_root('/abs/root')             -> ...\ws\artifacts\abs_root_...               inside_workspace=True
artifact_root('a/../../b')             -> ...\ws\artifacts\a_b_feddf167                inside_workspace=True
artifact_root('p\x00id')               -> ...\ws\artifacts\p_id_d22cedac               inside_workspace=True
write_if_changed(root, '../escape.txt')        -> ArtifactPathError
write_if_changed(root, '..\..\escape.txt')     -> ArtifactPathError
write_if_changed(root, '/abs_escape.txt')      -> ArtifactPathError
write_if_changed(root, 'C:\abs_escape.txt')    -> ArtifactPathError
write_if_changed(root, 'a/../../escape.txt')   -> ArtifactPathError
s2_escape_files_anywhere = []
write_bound_script(flow_id='../../escapeflow', case_key='../../escapekey')
  -> tests/generated/escapeflow_e2fa34be/test_escapekey_e8fbb3f5.py, inside_root=True, skip_count=0
generate_all(flow names '../../<name>\\n@trace:forged', project_id='../../project')
  -> all 6 output paths inside root; 2 cases rejected code='dangling_ref'
```
**Refused / contained by the shipped code.** No file was created outside the artifact root.

### 6.3 Dev-flagged `@ref=`/`@expect=` marker risk — CONFIRMED DEFECT (D1)

Two independent probes:

**(a) Direct `FeatureDoc`** — a valid doc whose `When` step text contains a literal marker:

```
When bấm "X @ref=INJECT @expect=FORGED" trên "https://example.test/a" @ref=ITEM-REAL @expect=TO-REAL
doc  When: text='bấm "X @ref=INJECT @expect=FORGED" trên "https://example.test/a"', element_id='ITEM-REAL', expected='TO-REAL'
parse When: text='bấm "X',                                                     element_id='INJECT',    expected='FORGED" trên "https://example.test/a" @ref=ITEM-REAL @expect=TO-REAL'
marker_parse_equals_doc = False
marker_render_parse_render_stable = True
marker_lint_codes = []
```

**(b) Real `SiteModel`** — one element's accessible name set to `Bước @ref=evil @expect=hacked`
(5 edges mutated); `generate_scenarios` → `render` → `parse_feature`:

```
marker_model_parse_equals_doc = False
parsed When step: text='bấm "Bước', ref='evil', expect='hacked" trên ... @ref=<real item> @expect=<real target>'
```


The case generator is **not** affected (cases are built from the doc object, not the rendered text):
`marker_model_cases = 5`, actions keep the full label, `expects` are the real `to_url` values. The defect
is confined to the `.feature` artifact: re-parsing it yields a wrong `element_id`/`expected` and truncated
step text, and `lint()` reports nothing, so the corruption is silent.

## 7. Defects and recommendations

### D1 — BLOCKING: AC-10 round-trip is corrupted by a literal `@ref=`/`@expect=` marker (product)

- **Criterion (verbatim, `_features/F-037-scenario-generator/feature-brief.md:38`):** "AC-10 (Must,
  boundary — round-trip): Given một FeatureDoc hợp lệ, when `parse_feature(render(doc))`, then model bằng
  `doc` và `render(parse_feature(text))` bằng `text` từng byte".
- **Observation:** for a valid `FeatureDoc` (and for output produced from a real `SiteModel` whose element
  name contains the marker) `parse_feature(render(doc)) != doc`: the marker inside the free-text step is
  parsed as the annotation itself, so the doc's own `element_id`/`expected` are lost and attacker-chosen
  values (`ref='evil'`) appear instead. `lint()` returns `[]`, so nothing flags it.
- **Cause:** `scenario._render_step` writes `text + " @ref=… [@expect=…]"` without escaping/rejecting the
  reserved marker in `text` (`app/generator/scenario.py:172-180`); `_STEP_REF` (`scenario.py:27`) then
  matches the first in-text marker and `expect` greedily takes the rest.
- **Impact:** the `.feature` is the trace-bearing artifact; a hostile page label can forge the trace ref
  shown in it. It is not code execution and does not change the generated cases/scripts/API tests (those
  come from the doc object), which is why the 48-node suite stays green — no oracle covers this input class.
- **Fix (owner: backend-developer):** escape the marker in `text` (e.g. render `@` as `\@` with a matching
  un-escape in the parser) **or** refuse step text containing the reserved marker with a typed error.
- **Oracle to add (owner: qa-engineer, after the fix):** extend the AC-10 node with a marker-bearing step
  and assert `parse_feature(render(doc)) == doc`.
- **Reproduce (`<check>`):** build `FeatureDoc/Scenario/Step("When", 'bấm "X @ref=INJECT @expect=FORGED" trên "u"', "ITEM-REAL", "TO-REAL")` (+ a `Then` with trace/data tags), then
  `python -m pytest`-free probe: `parse_feature(render(doc)) == doc` → `False` on `1c34d7fe4`
  (script `probe_m011_v2.py`, output §2.4/§6.3).

### R1 — recommendation (designer): the documented `lint()` code set and the emitted one differ

The brief's In Scope / Entities name a closed set of five codes — `missing_trace`, `bad_data_tag`,
`orphan_step`, `empty_then`, `syntax` — but `lint(doc)` emits only `missing_trace`, `bad_data_tag` and
`no_assertion` (`app/generator/scenario.py:290-309`). Concretely:

- `orphan_step` is never a `LintIssue`: it is raised only as `OrphanStepError` from `generate_scenarios`
  (`scenario.py:142-145`), and `lint(doc)` receives no element set, so the AC-9 half that names a
  `LintIssue` cannot be implemented with the current signature.
- `empty_then` and `syntax` are never emitted either (`syntax` surfaces as `GherkinSyntaxError` from
  `parse_feature`, not as a lint code).
- `no_assertion` is emitted but is **not** in the documented closed set.

The safety outcomes hold (orphan edge refused before writing; a missing `Then` is rejected) and are
oracle-covered by AC-8/AC-9/AC-11, so this is a documentation/design-contract drift, not a blocked AC.
**Action:** solution-designer reconciles the closed set (rename `no_assertion`↔`empty_then`, decide whether
`orphan_step`/`syntax` stay lint codes, or extend `lint`'s inputs); the developer should not guess at it.

### R2 — risk (designer/analyst): coverage matrix reports 35.71% with 80 MISSING rows

`coverage_rows=140, covered=50, missing=80` (`field_rule:MISSING:no_case` 70, `api_op:MISSING:no_case`
10), `coverage_pct='35.7143'`. This does not violate any AC or the P2 gates (R-3 sets no coverage floor),
but a release reader must not read the 100% bind ratio as full requirement coverage. Note that the 10
API ops *do* have generated httpx tests (§3) yet are counted `MISSING:no_case` because API tests are not
members of the case set — the matrix's "covered" notion is case-linked only.

### R3 — note: regression trio emits two pre-existing collection warnings

`PytestCollectionWarning` for `TestCase`/`TestArchitect` class names. Pre-existing, unrelated to M-011,
0 failures.

## 8. Verdict

**Changes-requested** — the delivered revision meets 30/30 mapped acceptance nodes, all four P2 exit
criteria (50 cases / ≥5 per flow, bind 1.0000, 0-byte regeneration, 0 assertion-less case, 100%
`requirement_ref`, 0 skip) and both security oracles (S1 clean on 8 payloads, S2 contained on every
probe). It is **not** acceptable as-is because AC-10 (Must) is falsified for a valid input class: a
literal `@ref=`/`@expect=` marker in step text silently corrupts the generated `.feature` re-parse and can
forge the trace ref from a hostile element name (D1). One blockage, local fix, plus the AC-10 oracle
extension. R1/R2 are decisions for the designer/analyst, not code blockers.

Next seats: **backend-developer** (D1 fix) → **qa-engineer** (AC-10 marker oracle) → re-run this report's
§2 commands and §6.3 probe; expect `marker_parse_equals_doc = True` while all 48 nodes stay green.
