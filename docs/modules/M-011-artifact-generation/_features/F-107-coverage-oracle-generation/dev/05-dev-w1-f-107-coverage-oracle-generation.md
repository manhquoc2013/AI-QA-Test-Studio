# Dev wave 1 — F-107 coverage oracle generation (D6 rework: empty-sample Then payload)

## Work orders delivered
- WO-f107-gen → `implemented` (D6 rework): `_then_expected(sample)` helper (`oracle_gen.py:108-115`) returns `("equals:" + sample) if sample else ""`, used for BOTH field-rule Then branches (happy `:257`, invalid `:279-282`); a `required` rule's empty invalid sample now yields `expected=""` → legacy `text` assertion (`case.py:125-126`), never a bare `"equals:"`.
- WO-f107-quota → `implemented` (unchanged; review round 2 passed). WO-f107-wire → `implemented` (unchanged).

## Files changed
- `services/agent-orchestrator/app/generator/oracle_gen.py`: `_then_expected` helper + two call sites in `_field_group_scenarios` (D6; the only source change this attempt).
- No other source file touched (`case.py`, `scenario.py`, `coverage.py`, `__init__.py`, oracle test untouched).

## Tests owed (cwd `services/agent-orchestrator`, HEAD `83f7563c1` + this edit)
- `pytest -q tests/test/test_generator_oracle_quota.py`:
  - red before fix (HEAD `83f7563c1`): run_call_00_RgjX9QLhJUmEAsAs5Gt76692 → exit 1, **3 passed / 4 failed** (`ValidationError: expected must not be empty` from `expected='equals:'` at `case.py:109`; AC-32, AC-33, AC-35, AC-37 nodes).
  - green after fix: run_call_00_zYIaUqL9XaPTNu6v2ks99405 → exit 0, **7 passed** (AC-31..AC-37).
- Regression 6 files (`test_generator_coverage|scenario|case_schema|script|api_test|module_gate.py`): run_call_01_SN8TrOjB62MpiqorF5OO0081 → exit 0, **41 passed** (AC-35, AC-36).
- Owed to `qa-engineer` (S2/R6): oracle nodes pinning orphan-edge flow `element_missing`, `no_case`→`element_missing` gap-reason upgrade, `input_type` samples, and a direct assertion on the D6 empty-sample `text` assertion (AC-33).

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!".
- `python scripts/check_layers.py` (repo root) → exit 0, "check_layers: OK — 235 file(s) scanned, imports clean".

## Data and contract changes
- none: D6 keeps the existing `scenario`/`case`/`test_artifact` contract; rollback = restore `"equals:" + sample` at the two lines and drop `_then_expected`.

## Method
- D6 (design plan revision 2, line 12): `Then.expected = "equals:"+sample` only when `sample` is non-empty; empty sample ⇒ `expected=""` so `classify_then_assertion` takes the legacy `text` branch with non-empty prose; `Then.element_id` stays `<rule_id>` ⇒ `requirement_ref == rule_id`. Rejected: non-empty sentinel hint (fabricates a value), editing `case.py`/`test_artifact.py` (M-032/F-109), catching `ValidationError`.

## Open risks
- S1 (`coverage.py:338-346` dead `"email"` key) and R4/R5 (cross-kind `item_id` keying; `_resolvable_default_doc` duplicates `generate_scenarios`) remain accepted non-blocking items — owners `engineering-backend-developer-wave-1` / `qa-engineer`.
- QA wave-2 acceptance receipt on the combined handoff is still due at release — owner `qa-engineer`.
