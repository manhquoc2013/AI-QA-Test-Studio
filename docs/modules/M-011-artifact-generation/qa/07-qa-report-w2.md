---
module-id: M-011
module-name: Artifact Generation
stage: qa-engineer-wave-2
artifact: 07-qa-report-w2
generated: 2026-12-09
lane: L
revision: 2cec3c13b1455659d8c002a833e4d3004e3cd511
validated-code-revision: 9086b9a988bc95b67491359d2b39b00e9993188b
cwd: services/agent-orchestrator
verdict: Pass
tests: "50 passed / 50 total, 0 failed, 0 skipped (48 pre-existing nodes + 2 added in this wave)"
regression: "56 passed / 56 total"
layer-check: "exit 0 - 54 file(s) scanned, imports clean"
must-ac-covered: 30/30
map-rows: "40 (30 AC + 10 control), 0 row with a missing or uncollected node"
receipts: "acceptance run_call_00_rjUr3FFXtCI5SS8IGD5l6049 (50), pre-extension run_call_00_Eqnu3u0uwiXTOldTKnbR7956 (48), M-006 regression run_call_00_Lq4QTsCSttxAgqyZIDlg2396 (56)"
oracle-change: "tests/test/test_generator_script.py +113 lines (2 nodes: S1-PO, B3); qa/acceptance-map.json 38 -> 40 rows"
resolved-defects: "S1-PO (page-object source injection), B3 (imported class vs declared class drift); D1, B1, B2, S3, S6-R re-verified"
---

# M-011 Artifact Generation — QA wave 2 verification report (final, revision `9086b9a9`)

## 0. Delta since the previous wave-2 report

The previous report certified `6420cb63f`. Two commits land on top:

| Commit | Content | Effect on this report |
|---|---|---|
| `9086b9a98` | `fix(M-011)`: `pom_codegen.generate_page_object` escapes every emitted value (`string_literal`/`_docstring_literal`, AST self-check `assert_no_injected_nodes`); `generate_all` derives `page_class_for(flow_id)` through the emitter's own `page_object_class(f"{flow_id} page")` | closes **S1-PO** and **B3**; both get a load-bearing oracle node in this wave |
| `2cec3c13b` | docs only (round-2 security + review reports, journal) | no code delta; `git diff 9086b9a98..HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests` is empty |

`git status --porcelain -- services/agent-orchestrator/app services/agent-orchestrator/tests` was empty when the
receipts below were taken; the only code change is QA's own oracle extension (§7), which is part of this
delivery.

## 1. Commands and verbatim output

All runs from `services/agent-orchestrator` unless stated; CPython 3.12.3, pytest as shipped.

### 1.1 Acceptance suite — handed-over revision, before the oracle extension

```
python -m pytest tests/test/test_generator_canonical.py tests/test/test_generator_coverage.py \
  tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py \
  tests/test/test_generator_script.py tests/test/test_generator_api_test.py \
  tests/test/test_generator_hook.py tests/test/test_generator_module_gate.py -q
```

```
................................................                         [100%]
48 passed in 37.20s
```

Receipt `run_call_00_Eqnu3u0uwiXTOldTKnbR7956` — `Results: 48 passed, 48 total`, exit 0. 0 failed,
0 skipped, 0 xfail, 0 collection errors.

### 1.2 Acceptance suite — final, with the two added nodes

```
python -m pytest tests/test/test_generator_canonical.py tests/test/test_generator_coverage.py \
  tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py \
  tests/test/test_generator_script.py tests/test/test_generator_api_test.py \
  tests/test/test_generator_hook.py tests/test/test_generator_module_gate.py -q
```

```
..................................................                       [100%]
50 passed in 45.97s
```

Receipt `run_call_00_rjUr3FFXtCI5SS8IGD5l6049` — `Results: 50 passed, 50 total`, exit 0. 0 failed,
0 skipped, 0 xfail. The ticket's "48 nodes" is satisfied as a subset: the 48 inherited nodes are unchanged
and all pass; the total is 50 because this wave adds the two nodes the dispatch asked for.

### 1.3 M-006 regression (POM byte-freeze + UNBOUND skip)

```
python -m pytest tests/test_pom_codegen.py tests/test_browser_coder.py tests/test_test_architect.py -q
```

```
........................................................                 [100%]
============================== warnings summary ===============================
app\schemas\sop_models.py:32
  ...: PytestCollectionWarning: cannot collect test class 'TestCase' because it has a __init__ constructor (from: tests/test_browser_coder.py)
app\agents\test_architect.py:51
  ...: PytestCollectionWarning: cannot collect test class 'TestArchitect' because it has a __init__ constructor (from: tests/test_test_architect.py)

56 passed, 2 warnings in 2.64s
```

Receipt `run_call_00_Lq4QTsCSttxAgqyZIDlg2396` — `Results: 56 passed, 56 total`. The two warnings are the
pre-existing `PytestCollectionWarning`s, not skips. NFR-5 holds: `tests/test_pom_codegen.py` still pins the
frozen page-object bytes, and the one legitimate UNBOUND `pytest.skip` is preserved (AC-21).

### 1.4 Layer invariant (repo root — the script is root-scoped)

```
python scripts/check_layers.py
```

```
check_layers: OK — 54 file(s) scanned, imports clean
```

exit **0**. (The console codepage rendered the em dash as a replacement glyph; the line is otherwise
verbatim.) No cross-layer import was introduced by `app/generator/**` or by the `pom_codegen` change.

## 2. Module-level acceptance — measured independently of the oracle

Measured by a read-only probe that calls `generate_all(build_site_model(flows=10), …)` on a fresh root and
inspects the returned objects and the files on disk — not by re-reading what the tests assert.

| Invariant | Required | Measured | Result |
|---|---|---|---|
| flows → cases (AC-17) | 10 flows → ≥50 cases | 10 → **50** | pass |
| cases per flow (AC-17) | ≥5 each | min **5**, `shortfalls=[]` (5 per flow × 10) | pass |
| bind ratio (AC-29) | ≥95 % | **50/50 = 1.0000**, `unbound_reasons={}`, dangling 0 | pass |
| case without assertion (AC-13) | 0 | **0** | pass |
| `requirement_ref` coverage (AC-16/28) | 100 % resolvable | **50/50**, 0 empty, 0 dangling | pass |
| `pytest.skip` / `xfail` in generated scripts | 0 / 0 | **0 / 0** across **50** scripts | pass |
| regeneration diff (AC-18/25) | 0 byte | second run `written=[]`; 83 artifacts byte-identical; an independent root is also byte-identical | pass |
| coverage matrix (AC-3) | rows ↔ covered consistent | 140 rows, 50 covered, `coverage_pct=35.7143` (= 50/140) | pass¹ |

¹ R-3 sets no minimum coverage percentage; the gate blocks only on bind, volume, assertions, trace and
determinism. Carried as residual **R2**, not a blocker.

`pytest.skip` in the eight gate files: 0 invocations. The single textual occurrence is
`test_generator_script.py:164` — `assert source.count("pytest.skip(") == 1`, i.e. an assertion *about* the
UNBOUND output, not a skip. `xfail` appears nowhere.

## 3. Per-AC results (every mapped node passed in §1.2)

| AC | Node (file: test name) | Result |
|---|---|---|
| AC-1 | coverage: `test_every_edge_field_rule_and_api_op_gets_exactly_one_row` | pass |
| AC-2 | coverage: `test_edge_with_missing_element_still_yields_a_missing_row` | pass |
| AC-3 | coverage: `test_coverage_percentage_matches_rows_and_empty_set_is_zero` | pass |
| AC-4 | coverage: `test_missing_rows_are_listable_and_json_serialisable` | pass |
| AC-5 | coverage: `test_dangling_scenario_ref_demotes_a_row_to_missing` | pass |
| AC-6 | coverage: `test_two_runs_are_byte_identical_and_duplicate_edges_collapse` | pass |
| AC-7 | scenario: `test_generated_feature_parses_with_trace_and_data_tags` | pass |
| AC-8 | scenario: `test_scenario_without_trace_fails_lint_and_writes_nothing` | pass |
| AC-9 | scenario: `test_orphan_step_is_refused_and_no_file_is_written` | pass |
| AC-10 | scenario: `test_parse_render_roundtrip_is_byte_identical_and_syntax_error_has_line` | pass |
| AC-11 | scenario: `test_data_tag_is_none_when_absent_and_must_be_a_slug` | pass |
| AC-12 | scenario: `test_two_renders_are_byte_identical_regardless_of_source_order` | pass |
| AC-13 | case_schema: `test_case_without_assertion_is_rejected_never_padded_with_skip` | pass |
| AC-14 | case_schema: `test_schema_refuses_missing_ref_objective_steps_and_unknown_type` | pass |
| AC-15 | case_schema: `test_duplicate_case_keys_collapse_and_different_expectations_survive` | pass |
| AC-16 | case_schema: `test_every_case_has_a_resolvable_requirement_ref` | pass |
| AC-17 | case_schema: `test_ten_flows_yield_at_least_fifty_cases_and_five_per_flow` | pass |
| AC-18 | case_schema: `test_regenerating_unchanged_input_gives_zero_byte_diff` | pass |
| AC-19 | case_schema: `test_case_round_trips_through_repository_with_ref_and_assertions` | pass |
| AC-20 | script: `test_page_object_output_is_byte_identical_to_golden` (+ `tests/test_pom_codegen.py`) | pass |
| AC-21 | script: `test_unbound_generation_still_emits_exactly_one_skip_and_no_assert` | pass |
| AC-22 | script: `test_bound_generation_has_asserts_and_zero_skip` | pass |
| AC-23 | script: `test_fifty_bound_scripts_run_with_zero_skips_and_zero_failures` | pass |
| AC-24 | script: `test_mutated_expectation_makes_the_generated_test_fail` | pass |
| AC-25 | script: `test_regenerating_the_same_case_is_byte_identical_and_not_rewritten` | pass |
| AC-26 | api_test: `test_each_api_op_gets_an_httpx_test_asserting_status_and_schema` | pass |
| AC-27 | api_test: `test_api_op_without_schema_asserts_status_and_is_flagged` | pass |
| AC-28 | api_test: `test_every_case_has_a_resolvable_requirement_ref_and_dangling_is_listed` | pass |
| AC-29 | api_test: `test_bind_ratio_meets_ninety_five_percent_and_reports_unbound` | pass |
| AC-30 | api_test: `test_generated_api_test_never_contains_a_raw_token` | pass |

Control rows also pass: `test_hostile_title_and_step_text_cannot_inject_an_import` (S1-hostile-text),
`test_hostile_flow_id_writes_nothing_outside_the_artifact_root` (S2-path-traversal),
`test_redact_masks_every_secret_named_key_with_a_frozen_placeholder` (S2-S3),
`test_artifact_root_and_write_refuse_to_escape_the_artifact_root` (S2-artifact-root),
`test_generate_artifacts_never_touches_agent_runtime` (S4-hook), `test_chain_completes_with_a_raising_agent_runtime_stub`
(S4-module-gate), `test_generator_package_never_imports_agents_or_eval` (S4-import-guard),
`test_case_round_trips_through_repository_with_ref_and_assertions` (D1), plus the two added in §7.

## 4. Acceptance-map audit (row by row)

`pytest --collect-only -q` over the eight gate files collects **50** nodes. Checked mechanically against
`qa/acceptance-map.json`:

| Check | Result |
|---|---|
| rows | **40** = 30 AC rows (AC-1..AC-30, exactly one each) + 10 control rows |
| rows whose `(file, test_name)` is not collected | **0** — `missing: []` |
| AC numbers covered | **1..30**, none missing, none duplicated |
| rows per feature | F-036 6, F-037 6, F-038 7, F-039 6, F-040 5, controls 10 |
| renamed / missing nodes | none |

No row names a stale node; no AC is bound twice.

## 5. Security probes against the shipped code

| Probe | Attack input | Observed on `9086b9a9` | Result |
|---|---|---|---|
| **S1-PO** (page object) | crawled name `x") ; __import__("os").system("calc") ; ("`; page name `Đăng nhập"""␨import os` (U+2028); URL `https://…/"; __import__("os").system("calc"); #` | emitted AST: imports `{playwright}` only; forbidden Name set empty; calls `{page.get_by_role, page.locator, self.page.goto}` only; every payload carried as one inert `Constant`; no raw U+2028 | **refused / inert** |
| **S1** (script body) | hostile title + step (`x"""\nimport os`) | newline folded by `comment_safe`; no Import/`os` Name in the script body (AC S1-hostile-text node) | **refused** |
| **S2** (path traversal) | `project_id="../../evil"`, flow name `../../passwd`, write of `../../escaped.py` | root confined under tmp (`artifacts/evil_0fbfd372`); `ArtifactPathError: artifact path '../../escaped.py' escapes the artifact root`; **0 files outside root** | **refused** |
| **S1 end-to-end** | hostile flow name **and** hostile crawled element name through `generate_all` | 12 generated Python files compile with no forbidden Name/Call in page objects or scripts; regeneration byte-identical; 10 cases | **inert** |
| **marker risk** (dev-flagged) | real `SiteModel` element name `@ref=AC-30 @expect=admin`, rendered then re-parsed | `parse_feature(render(doc)) == doc`; **0** forged `ref`/`expect`; raw marker absent from the text, escaped form present; step text round-trips verbatim | **closed** |

Note on an apparent hit: the generated **API test** files do contain `import os`, but that is the API template's
own import (`app/generator/api_test.py:143`, for the base-URL env var), identical before and after the fix —
not data-derived. The S1 assertions are therefore scoped to the page-object module and to script bodies, where
the forbidden set is empty.

## 6. Load-bearing proof for the two added nodes

Each node's assertion set was executed against the **pre-fix** emitter (`pom_codegen.py` from `1c34d7fe4`,
loaded as a scratch module) and against the **pre-fix** class derivation (`page_class_for(module)`); production
code was not modified to produce this evidence.

- **S1-PO, hostile name alone.** Pre-fix emit line, verbatim:
  `self.x = page.get_by_role("button", name="x") ; __import__("os").system("calc") ; ("")`
  → the node's AST check fails 5 ways (`names ['__import__']`, injected calls, payload not carried as data).
  With the triple payload the pre-fix emitter raises `SyntaxError: invalid non-printable character U+2028`.
- **B3, `Đăng nhập` / `login page`.** Pre-fix import vs declared class:

  | flow | pre-fix imported | declared in `pages/*.py` | binds |
  |---|---|---|---|
  | `Đăng nhập` | `AngNhap9a402bdfPage` | `NgNhPPage` | **false** (ImportError) |
  | `login page` | `LoginPage99819993Page` | `LoginPagePage` | **false** (ImportError) |

  Post-fix both resolve: `ang_nhap_9a402bdf_page.NgNhPPage` and `login_page_99819993_page.LoginPagePage`, and
  all **10/10** scripts in the probe's chain import a class their page module declares. The node therefore
  fails on `1c34d7fe4` and passes on `9086b9a9`.

## 7. Oracle delta in this wave (QA-owned files only)

| File | Change | Node count |
|---|---|---|
| `tests/test/test_generator_script.py` | +2 nodes: `test_page_object_emission_stays_inert_for_hostile_crawled_values` (S1-PO), `test_generated_scripts_import_the_class_their_page_module_declares` (B3) | 48 → 50 |
| `qa/acceptance-map.json` | +2 rows (`S1-page-object-injection`, `B3-page-class-bind`) | 38 → 40 |

No production file, no other test file, and no `_state.md` was edited. Neither node contains
`pytest.skip`/`xfail`; both raise a stated `AssertionError` on failure.

## 8. Defects

**None.** No blocking defect, no acceptance defect, no oracle defect found on `9086b9a9`. The two defects
that were open at attempt 1 (D1 marker round-trip, B1 persist upsert) and the ones found in the round-1
review (B2 lint set, B3 page modules, S3 payload redaction, S6-R volume check, S1-PO, B3 class drift) are all
closed and re-verified here.

## 9. Residuals (non-blocking, carried)

### R1 — `render` blocks four lint codes; `orphan_step` is refused upstream
`BLOCKING_CODES = missing_trace, bad_data_tag, empty_then, syntax`; `orphan_step` is refused by the
generator (`test_orphan_step_is_refused_and_no_file_is_written`) but is not a render gate. A caller must not
mistake `orphan_step` for a render refusal. Owner: designer.

### R2 — coverage is 35.71 % and the executed-script path is oracle-stubbed
140 matrix rows / 50 covered / 90 missing (`field_rule` 70, `api_op` 10); R-3 sets no coverage floor. AC-23/24
execute the 50 generated scripts under a stub `playwright.sync_api` + stub `pages` app, not a real browser.
A coverage floor or a real-runner integration case belongs to a later module. Owner: analyst (floor) /
M-013 (real runner).

## 10. Verdict

**Pass.** Revision `2cec3c13b` (code at `9086b9a98`) executes green: acceptance **50/50**, M-006 regression
**56/56**, `check_layers` exit 0; 30/30 Must ACs mapped to collected, passing nodes; module invariants
re-measured directly (10 flows → 50 cases, ≥5/flow, bind 1.0000, 0 assertion-less, 100 % `requirement_ref`,
0 skip/xfail, byte-identical regeneration); S1-PO, S1, S2 and the dev-flagged `@ref=`/`@expect=` marker risk
are refused or inert in the shipped code; the two added nodes are load-bearing against `1c34d7fe4`.

Residuals R1/R2 are recommendations for the analyst/designer, not release blockers.
