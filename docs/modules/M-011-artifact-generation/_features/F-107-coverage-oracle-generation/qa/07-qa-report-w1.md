---
module: M-011
feature: F-107
stage: engineering-qa-engineer-wave-1
wave: 1
verdict: Pass
date: 2026-12-23
source: ba/00-lean-spec.md (reworked 2026-12-23); feature-brief.md (AC-31..AC-37, BR-1..BR-7); design/00-design-plan.md (D1-D5)
revision: 35485651187c628c0ba7651a81ae51a7d99facfa
---

# F-107 Coverage Oracle Constrained Generation — QA wave 1 (oracles + acceptance map)

Wave-1 test-first acceptance oracles for AC-31..AC-37, all offline (SiteModel fixtures + minimal
hand-built SiteModels, no network, no LLM). One node per criterion in
`services/agent-orchestrator/tests/test/test_generator_oracle_quota.py`, aligned to the landed
design seams D1-D5. No production code touched; intake edit targets (`app/agents/test_architect.py`,
`app/generator/api_test.py`, `app/schemas/test_artifact.py`) are frozen and untouched.

## Acceptance map — `qa/acceptance-map.json` (feature-scoped)

Feature map rows (23): AC-31..AC-37 → the oracle file below; AC-35/AC-36 also reuse the released M-011
suites named in the brief's Testing Strategy (`test_generator_coverage.py`,
`test_generator_scenario.py`, `test_generator_case_schema.py`, `test_generator_script.py`,
`test_generator_api_test.py`, `test_generator_module_gate.py`); module-level
`qa/acceptance-map.json` stays with module QA. No uncovered criterion, no missing test file.

- **AC-31** `test_ac31_quota_report_has_one_entry_per_target_with_thresholds_and_statuses` — one
  `QuotaEntry` per target of an independently re-derived set (equals `coverage.target_ids`, all four
  kinds **incl. `edge`**), sorted `(kind, item_id)`, no duplicates; `kind`/`required` match
  `QUOTA_RULES` (`edge {happy:1}`, `flow_rule` 1 of each group, `field_rule {happy:1,negative:1}`,
  `api_op {happy:1,negative:1}`); `observed` exposes the four groups; decision table SATISFIED /
  SHORTFALL (exact `missing_groups`) / MISSING; `shortfalls`/`missing` id lists; `satisfied_pct` 4dp;
  `coverage_pct` == `build_coverage_matrix(...).coverage_pct`; D1 classification prefers
  `test_data["group"]`, falls back to the referenced scenario's `group:` tag, and BR-3 leaves an
  unlabeled case counted for no group.
- **AC-32** `test_ac32_flow_rule_generates_all_groups_lint_clean_and_deterministic` — 10-flow
  fixture: every flow_rule gets scenarios and cases in all four groups with `requirement_ref == flow
  name`; happy scenario walks every edge (`Then` count == edge count); scenarios pass `lint()` with
  zero issues; every case has an assertion and no `pytest.skip`; second run renders byte-identical
  scenarios, `render_case_json(case_set)`, `render_gaps_json(gaps)` and report fingerprint.
- **AC-33** `test_ac33_field_rule_gets_valid_and_invalid_or_boundary_cases` — one minimal model per
  constraint (`required`, `pattern ^\d{3}$`, `maxlength 13`, `options ["beta","alpha"]`): each
  field_rule gets ≥2 cases with `requirement_ref == field_rule id`, ≥1 happy and ≥1
  negative/boundary whose payload differs from the valid payload; assertions present, no
  `pytest.skip`; maxlength boundary length (`maxlength` / `maxlength+1` = 13/14 chars) checked
  directly; options happy case carries a declared option.
- **AC-34** `test_ac34_api_op_gets_happy_and_error_cases_and_default_api_test_stays_one_per_op` —
  api_op `statuses [200,400]`: happy expected 2xx + error expected 4xx/5xx, same `requirement_ref`
  and `op_key`, source has `assert ` and no `pytest.skip`, `evaluate_quota(api_cases=...)` ⇒
  SATISFIED; request_schema-only op (`statuses [201]`) still yields a non-2xx validation-error case;
  default `generate_api_tests` stays exactly one rendered test per api_op (10/10); raw `ApiTestCase`
  list accepted by `evaluate_quota`.
- **AC-35** `test_ac35_gap_export_is_deterministic_negative_control_and_matrix_intact` — satisfied
  evidence model: all entries SATISFIED, `export_gaps` ⇒ `()`, `render_gaps_json(())` ⇒
  `{schema:"coverage_gaps/1",schema_version:1,entries:[]}`, `generate_constrained(artifact_root=...)`
  writes `coverage_gaps.json`, `write_gaps_json` writes once then False; negative control (drop the
  flow's boundary cases) ⇒ one SHORTFALL `("boundary",)` and exactly one gap entry (`flow_rule`, flow
  id, missing_groups `["boundary"]`, reason ∈ `GAP_REASONS`), indent=2/sorted, timestamp-free,
  deterministic; `generate_all` writes `coverage_gaps.json` beside `coverage.json` whose schema stays
  `coverage_matrix/1` and round-trips through `parse_coverage_json`/`render_coverage_json`.
- **AC-36** `test_ac36_released_invariants_hold_with_f107_wired_in` — default `generate_scenarios`
  keeps one Then per edge and gains exactly one `group:<g>` tag; `generate_api_tests` stays 1
  test/api_op; `generate_all` regeneration is 0-byte diff across the tree; 10 flows ⇒ ≥50 cases,
  ≥5/flow, 0 assertion-less, 100% `requirement_ref` resolves (0 dangling), bind ratio ≥0.95 and
  `passes`, 0 skip / ≥1 assert per script; `coverage.json` schema + round-trip; `coverage_gaps.json`
  present with schema and entries; S4 scan of every `app.generator.*` module for `app.agents`,
  `AgentRuntime`, `exec(`, `eval(`, `subprocess`.
- **AC-37** `test_ac37_missing_evidence_reports_shortfall_or_missing_and_empty_model_is_zero` —
  empty SiteModel ⇒ empty entries, `satisfied_pct`/`coverage_pct` `"0.0000"`, 0 gaps; required-only
  element ⇒ flow SHORTFALL `("boundary",)` / `no_boundary_evidence`, no fabricated boundary case, gap
  exported with same reason; constraint-free flow ⇒ SHORTFALL with `negative` and `boundary` missing,
  no fabricated negative/boundary; fixture api_op (`statuses [200]`, no request schema) ⇒ SHORTFALL
  `("negative",)` / `no_error_evidence`, no 4xx+ case fabricated, happy 200 case still present;
  probes (`probe_flow`, `probe_field_rule`, `probe_api_op`) are pure over the SiteModel and raise no
  untyped error.

## Pinned seams (design D1-D5; re-checked against the reworked brief/lean spec)

`coverage`: `GROUPS`, `QUOTA_RULES` (`QuotaRule.required`), `NEGATIVE_QUOTA=1`, `GAP_FILE="coverage_gaps.json"`,
`GAP_SCHEMA="coverage_gaps/1"`, `GAP_REASONS`, `evaluate_quota(site_model, *, scenarios=, cases=,
api_cases=) -> QuotaReport` (`entries`, `satisfied_pct`, `coverage_pct`, `shortfalls`, `missing`),
`export_gaps`, `render_gaps_json` (`indent=2, sort_keys=True`, `\n`, timestamp-free), `write_gaps_json(root,
gaps) -> bool`, probes. `oracle_gen`: `generate_constrained(site_model, *, project_id=, site_hash=,
artifact_root=) -> ConstrainedResult(scenarios, case_set, api_set, api_cases, report, gaps)`,
`generate_api_cases(site_model) -> ApiGroupCase(op_key, requirement_ref, method, path,
expected_status, group, has_schema, source)`. `scenario`: `generate_scenarios` adds `group:happy`.
`__init__`: `generate_all` also writes `coverage_gaps.json`. `evaluate_quota` accepts raw
`api_test.ApiTestCase` (`op_key`, `expected_status`, `source`) too.

## RE: BA rework (feature-brief + lean spec re-read)

- The earlier AC-31 assumption is **resolved by the spec**: AC-31 now reads "(không thừa, không
  thiếu, gồm cả `edge` …)" with `edge = {happy: 1}`, and `ba/00-lean-spec.md` Open Decisions records
  "Đã chốt ở rework QA wave 1 (assumption AC-31): AC-31 giữ nghĩa rộng … gồm cả `edge`". The oracle's
  exact `target_ids` set and edge slot match; no oracle change needed.
- AC-32's two open placeholders (`N` negative cases, boundary when a flow has no numeric/length
  constraint) are covered by the lean spec's stated defaults: N ≥ 1 (oracle asserts ≥1 negative and
  ≥1 boundary) and no evidence ⇒ `SHORTFALL` with `no_boundary_evidence` (oracle AC-37).
- AC-33..AC-37 wording is unchanged; gap filename/schema default stays `coverage_gaps.json` /
  `coverage_gaps/1`.
- Added the two released suites named by the brief's Testing Strategy to the AC-36 map rows
  (`case_schema`, `script`) and ran them.
- Re-read after each rework trigger (including at HEAD `354856511`): `feature-brief.md` (94 lines)
  and `ba/00-lean-spec.md` (59 lines) remain content-identical to the reviewed candidate; no
  oracle/map change needed.

## Partial oracle (named)

**AC-33** — maxlength boundary length is checked directly (13-char valid / 13-or-14-char non-happy
string); invalid semantics of `required` (empty/missing), `pattern` (non-matching) and `options`
(outside list) are checked as group label + payload distinctness from the valid case, not a
per-constraint validator re-implementation. Narrow the probe contract with the solution-designer if an
exact-token oracle is wanted later.

## Receipts (this attempt, HEAD `35485651187c628c0ba7651a81ae51a7d99facfa`)

- **New oracle** — `test_runner` `pytest -q tests/test/test_generator_oracle_quota.py`, cwd
  `services/agent-orchestrator`, fresh run `run_call_00_ccKQJeZDkWilUh0MZ3lS5814` on main `354856511`:
  exit 1, **7 failed / 7 total**, 0 skipped, 0 collection errors — expected red before F-107
  development and reasons unchanged: AC-31 `seam app.generator.coverage.evaluate_quota is not
  implemented yet`; AC-32/33/34/35/37 `missing implementation seam: app.generator.oracle_gen
  (ModuleNotFoundError)`; AC-36 `D1: default scenario needs exactly one group tag, got
  ['trace:flow_00_checkout', 'data:site_model']`.
- **Regression reuse** — `test_runner` `pytest -q` over `test_generator_coverage.py`,
  `test_generator_scenario.py`, `test_generator_case_schema.py`, `test_generator_script.py`,
  `test_generator_api_test.py`, `test_generator_module_gate.py`, cwd `services/agent-orchestrator`,
  fresh run `run_call_01_cJsKiFfxy266rpy6vJ6U8219` on main `354856511`: exit 0, **41 passed / 41
  total**.
- **Ruff** — `python -m ruff check app tests`, cwd `services/agent-orchestrator`, exit 0, `All checks
  passed!` (this attempt, on main `354856511`).
- **Layering** — `python scripts/check_layers.py`, cwd workspace root, exit 0, `check_layers: OK —
  227 file(s) scanned, imports clean` (this attempt, on main `354856511`).
- **Working tree** — `git status --porcelain` is empty for the oracle test, acceptance map and this
  report on main `35485651187c628c0ba7651a81ae51a7d99facfa`. Shared-tree changes present from other
  seats (`docs/intel/_run-claim.json`, M-010 F-105 wave-1 report, two `docs/intel/_intake/outcomes`
  files) touch no F-107 path and no frozen boundary.

Frozen boundaries untouched (`app/agents/test_architect.py`, `app/generator/api_test.py`,
`app/schemas/test_artifact.py`, existing generator tests and `generator_fixtures`). Product-coverage
gap: none.

## Verdict — Pass (7 oracles + map; 7/7 red for expected pre-dev reason on main `354856511`;
41/41 regression passed; ruff + check_layers green; BA rework reconciled)
