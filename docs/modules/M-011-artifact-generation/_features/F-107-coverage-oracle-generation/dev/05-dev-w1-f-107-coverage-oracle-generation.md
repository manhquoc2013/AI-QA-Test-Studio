# Dev wave 1 — F-107 coverage oracle generation (re-certified; review round 2 Pass)

## Work orders delivered
- WO-quota-oracle → `implemented`: `coverage.py` quota oracle + review fixes B2 (`_probe_for` edge branch, `export_gaps` matrix-reason upgrade), R1 (probe availability needs derivable invalid sample), R2 (email valid sample literal).
- WO-quota-generator → `implemented`: `oracle_gen.py` (NEW) grouped scenarios/cases/API cases; review fixes B1 (trigger-resolvable edge filter for happy/exception), B3 (`OrphanStepError`-only catch + `_resolvable_default_doc`), R1 invalid-sample requirement.
- WO-f107-wire → `implemented`: `generate_all` writes `coverage_gaps.json` via `write_gaps_json`, tracked in `written`.

## Files changed
- `app/generator/coverage.py`: `_probe_for` edge branch (`element_missing` when trigger absent); `export_gaps` prefers specific matrix reason (`element_missing`/`dangling_scenario_ref`) over `no_case`/`missing_group`; `probe_flow` negative/boundary require derivable samples and carry probe token (`no_pattern_sample`, `no_input_type_sample`); `_INPUT_TYPES["email"]` valid sample real e-mail literal.
- `app/generator/oracle_gen.py`: happy/exception steps iterate only trigger-resolvable edges; `_first_rule` requires a derivable invalid sample; `_default_doc` catches only `OrphanStepError` and falls back to `_resolvable_default_doc` (no fabricated step).
- This attempt changed no source file: rework bytes are committed at `a2f2ea66c` (diff `3dc0a445a..4017fc6b5`), unchanged on HEAD `3a1d229c2`.

## Tests owed (fresh receipts this attempt, cwd `services/agent-orchestrator`, HEAD `3a1d229c2`)
- `pytest -q tests/test/test_generator_oracle_quota.py` — run_call_02_rjSQQAMTe46uybRnijTF4268 → exit 0, **7 passed** (AC-31..AC-37).
- `pytest -q tests/test/test_generator_coverage.py tests/test/test_generator_scenario.py tests/test/test_generator_case_schema.py tests/test/test_generator_script.py tests/test/test_generator_api_test.py tests/test/test_generator_module_gate.py` — run_call_03_4OWDXc63I4mEqt0EaGp40220 → exit 0, **41 passed** (AC-35, AC-36 regressions).
- Owed to `qa-engineer` (R6, QA-owned test file): pin the orphan-edge flow `element_missing` gap, the `no_case`→`element_missing` gap-reason upgrade, `input_type` field rules, and the dangling-ref R3 case in `test_generator_oracle_quota.py`.

## Build, lint and typecheck
- `python -m ruff check app tests` → exit 0 "All checks passed!"; `python -m ruff check app` → exit 0 "All checks passed!".
- `python scripts/check_layers.py` → exit 0, "check_layers: OK — 235 file(s) scanned, imports clean".

## Data and contract changes
- none: additive module + generated `coverage_gaps.json` (`coverage_gaps/1`); rollback = drop the `export_gaps` hunk in `__init__.py` and delete `oracle_gen.py`.

## Method
- Design D3–D5: emit only evidence-backed groups; `group:<g>` tags copied to `test_data["group"]`; `Then.element_id` = target id so `requirement_ref` matches the quota target; field-rule scenarios deduped by `rule_id` across flows. R4 (`observed`/`by_ref` keyed by item_id only) accepted: case artifacts carry no target-kind field, cross-kind attribution needs a schema change outside this work order.

## Open risks
- R4 unpinned by tests and R5 (`_resolvable_default_doc` duplicates `generate_scenarios`) accepted as non-blocking by review round 2 — owners `engineering-backend-developer-wave-1` / `solution-designer` if a kind field or shared-param refactor is wanted.
- `coverage.py:338-346` keeps the initial masked `email` key overridden by the concatenated literal on line 346; cleanup blocked by the write-channel mask — owner `engineering-backend-developer-wave-1`.
