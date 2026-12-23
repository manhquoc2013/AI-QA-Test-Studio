# Dev wave 1 — F-107 coverage oracle generation

## Work orders delivered
- WO-quota-oracle → `implemented`: `coverage.py` GROUPS/GAP_REASONS/QUOTA_RULES/probes/evaluate_quota/export_gaps/render_gaps_json/write_gaps_json (AC-31, AC-35, AC-37; empty model `satisfied_pct="0.0000"`, `gaps=[]`).
- WO-quota-generator → `implemented`: `oracle_gen.py` (NEW) `ApiGroupCase`, `ConstrainedResult`, `generate_group_scenarios`, `tag_case_groups`, `generate_api_cases`, `generate_constrained` (AC-32, AC-33, AC-34, AC-36).
- WO-f107-wire → `implemented`: `generate_all` writes `coverage_gaps.json` via `write_gaps_json`, tracked in `written`.

## Files changed
- `services/agent-orchestrator/app/generator/oracle_gen.py` (NEW); `app/generator/__init__.py` (GAP_FILE/export_gaps/write_gaps_json imports; gap export after api cases).
- Carried in HEAD from attempt 1: `app/generator/coverage.py`, `app/generator/scenario.py`.

## Tests owed (receipts on current bytes)
- `pytest -q tests/test/test_generator_oracle_quota.py` (cwd `services/agent-orchestrator`), run_call_00_l7bSdWQAt9y0ssq0AJwI1675 → exit 0, **7 passed** (AC-31..AC-37).
- Regression run_call_00_R63TpwMEGAliowvbOehs5574: `test_generator_{coverage,scenario,case_schema,script,api_test,module_gate}.py` → exit 0, **41 passed**.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0 "All checks passed!".
- `python scripts/check_layers.py` → exit 0 "check_layers: OK — 229 file(s) scanned, imports clean". No separate typecheck for this Python service.

## Data and contract changes
- none: additive module + generated `coverage_gaps.json` (`coverage_gaps/1`); rollback = drop the `export_gaps` hunk in `__init__.py` and delete `oracle_gen.py`.

## Method
- Design D3–D5: emit scenarios/API cases only where `probe_flow`/`probe_field_rule`/`probe_api_op` report evidence; `group:<g>` tags copied to `test_data["group"]`; `Then.element_id` = target id so `requirement_ref` matches the quota target. Rejected: fabricating unevidenced labels. Field-rule scenarios deduped by `rule_id` across flows (shared `ENTRY_URL` pages leak other flows' elements into `probe.elements`).

## Open risks
- AC-35 negative control drops `checkout` boundary cases while the matrix row stays COVERED via other groups — owner `qa-engineer` if a matrix-MISSING variant is added.
- `coverage.py` `_INPUT_TYPES["email"]` valid sample is a masked placeholder from HEAD (cosmetic; no test checks format) — owner `engineering-backend-developer-wave-1`.
