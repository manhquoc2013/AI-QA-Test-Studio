# Dev wave 1 — F-107 coverage oracle generation (D6 rework; QA wave-2 Pass confirmed)

## Work orders delivered
- WO-f107-gen → `implemented`: D6 `_then_expected(sample)` (`oracle_gen.py:108-115`) = `("equals:" + sample) if sample else ""`, applied at both field-rule Then branches (happy `:257`, invalid `:282`); empty invalid sample (`required`) yields `expected=""` → legacy `text` assertion, never bare `"equals:"`.
- WO-f107-quota → `implemented` (unchanged; review round 2 + round 3 Pass). WO-f107-wire → `implemented` (unchanged: `coverage_gaps.json` via `write_gaps_json`, tracked in `written`).

## Files changed
- `services/agent-orchestrator/app/generator/oracle_gen.py`: `_then_expected` helper + two call sites in `_field_group_scenarios` (shipped in commit `ccc0f449a`; unchanged on current HEAD `a0e46b0d9`).
- `git diff --stat ccc0f449a..HEAD -- app tests apps/desktop-ui` shows no change under `app/generator/` or its tests (only unrelated `explorer/crawler.py`, `suites/*`).
- No other source file touched this or the prior attempt (`case.py`, `scenario.py`, `coverage.py`, `__init__.py`, oracle test untouched).

## Tests owed (cwd `services/agent-orchestrator`, HEAD `a0e46b0d9`)
- `pytest -q tests/test/test_generator_oracle_quota.py` — fresh this attempt, run_call_00_5y7sOpR0wEEX17Sjgf6C5810 → exit 0, **7 passed** (AC-31..AC-37; red before D6 was 3 passed / 4 failed `ValidationError: expected must not be empty`, run_call_00_RgjX9QLhJUmEAsAs5Gt76692 on `83f7563c1`).
- 6-suite regression (`coverage|scenario|case_schema|script|api_test|module_gate`) — **41 passed**, harness reused QA wave-2's fresh run `run_call_02_Ahl1tqYTtSBxloYUnApG6852` (same tree, no writes since); own dev run `run_call_01_SN8TrOjB62MpiqorF5OO0081` was 41 passed on `83f7563c1`.
- Owed to `qa-engineer` (non-blocking S2/R6): oracle nodes pinning orphan-edge flow `element_missing`, `no_case`→`element_missing` gap-reason upgrade, `input_type` samples, direct D6 empty-sample `text` assertion.

## Build, lint and typecheck
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`) → exit 0, "All checks passed!".
- `python scripts/check_layers.py` (repo root) → exit 0, "check_layers: OK — 235 file(s) scanned, imports clean".

## Data and contract changes
- none: D6 keeps the `scenario`/`case`/`test_artifact` contract; rollback = restore `"equals:" + sample` at the two lines and drop `_then_expected`.

## Method
- D6 (design plan rev 2): `Then.expected = "equals:"+sample` only when `sample` non-empty; empty sample ⇒ `expected=""` so `classify_then_assertion` takes the legacy `text` branch with non-empty prose; `Then.element_id == rule_id` ⇒ `requirement_ref == rule_id`. Rejected: sentinel value (fabricates a hint), editing `case.py`/`test_artifact.py` (M-032/F-109), catching `ValidationError`.

## Open risks
- S1 (non-blocking): `coverage.py:339` dead initial `"email"` value overwritten at `:346`; cleanup blocked by the write-channel mask — owner `engineering-backend-developer-wave-1`.
- S2 (non-blocking): orphan-edge / gap-reason-upgrade oracle nodes still owed — owner `qa-engineer`; QA wave-2 report (`qa/07-qa-report-w2.md`) records Pass on tree `c02b79908`.
