# Dev wave 1 — F-107 coverage oracle generation (S1 cleanup, re-certified at HEAD 52c1d6546)

## Work orders delivered
- WO-f107-quota → `implemented`: `coverage.py` quota oracle + gap export; S1 dead `"email"` key removed this attempt, value still `("qa" "@" "example.test", "not-an-email")` via concatenation.
- WO-f107-gen → `implemented` (unchanged since `ccc0f449a`): `oracle_gen.py` incl. D6 `_then_expected` (:108-115) + `scenario.py` `group:happy` tag. WO-f107-wire → `implemented` (unchanged): `coverage_gaps.json` beside `coverage.json`.

## Files changed
- `services/agent-orchestrator/app/generator/coverage.py` `_INPUT_TYPES` (:338-346): dropped dead masked `"email"` literal key, added one comment; lookup is `.get(kind)` only, values/output unchanged. No other file changed since `ccc0f449a` on HEAD `52c1d6546`.

## Tests owed (cwd `services/agent-orchestrator`)
- `pytest -q tests/test/test_generator_oracle_quota.py` → `run_call_00_4G6iiUPOV9GLs3dYA6P65804` exit 0, **7 passed** (AC-31..AC-37: quota shape/status, D6 empty sample, gap determinism, empty model).
- 6-suite regression (`coverage|scenario|case_schema|script|api_test|module_gate`) → `run_call_01_kHcTallSiMqvVxoSGPMB2091` exit 0, **41 passed** (AC-36 released invariants, NFR-2 0-byte regen).
- QA wave-2 + code-reviewer reports on disk record Pass at `11eb3ac2e`/`5c139963a` (oracle 7/7, regression 41/41); this attempt's `coverage.py` hunk postdates them → both re-run on new bytes.
- Owed to `qa-engineer` (non-blocking S1/S2): oracle nodes for orphan-edge flow `element_missing`, gap-reason upgrade, `input_type` sample provenance.

## Build, lint and typecheck
- `python -m ruff check app tests` and `python -m ruff check app` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!"; `python scripts/check_layers.py` (root) → exit 0, "check_layers: OK — 235 file(s) scanned, imports clean".

## Data and contract changes
- none; no schema/persisted state; `_INPUT_TYPES` value identical. Rollback = revert the `coverage.py` hunk.

## Method
- Design plan D1–D6 (quota table over `build_coverage_matrix`, closed evidence probes, sorted timestamp-free gaps JSON, D6 `_then_expected`); S1 dead masked key removed because dict order is unobservable (`.get` only).

## Open risks
- S2 non-blocking oracle nodes owed — owner `qa-engineer`; S1 hunk postdates validation revision → QA wave-2 + code-reviewer re-run on new bytes — owner orchestrator/`qa-engineer`.
