---
feature-id: F-107
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Pass
last-updated: 2026-12-23
---

## Gates cited
- ruff (`python -m ruff check app tests`, cwd `services/agent-orchestrator`, rev ccc0f449a): pass — "All checks passed!".
- `python scripts/check_layers.py` (repo root, rev ccc0f449a): pass — 235 files, imports clean.
- Oracle + regression (`python -m pytest -q tests/test/test_generator_oracle_quota.py` + `test_generator_coverage|scenario|case_schema|script|api_test|module_gate.py`, cwd `services/agent-orchestrator`, rev ccc0f449a): **pass — 48 passed** (oracle 7/7 AC-31..AC-37 + regression 41/41).
- Rework diff 8ca7ac875..ccc0f449a: only `app/generator/oracle_gen.py` (+11/-2) — `_then_expected()` at :108-115 applied to field-rule valid/invalid Then (`:257`, `:282`); delivered files unchanged otherwise.
- Repro (`required=True` fixture via plain-Python driver): `generate_constrained` now returns docs/cases (6–7 cases per constraint) without `ValidationError`; B1 closed.

## Scope inspected
`app/generator/{coverage.py,oracle_gen.py,scenario.py,case.py,api_test.py,__init__.py}`, `app/schemas/test_artifact.py`, `tests/test/test_generator_oracle_quota.py`; rework diff and prior B1–B3 hunks re-read.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 (resolved) | high × likely | `oracle_gen.py:108-115,257,282` | Prior crash: empty invalid sample for `required` emitted bare `equals:` → `Assertion(expected="")` refused by `test_artifact.py:51-56`. Now `_then_expected("")` returns `""`, legacy `text` branch yields non-empty assertion | 48 passed on ccc0f449a; repro DOCS 2 / CASES 6–7 for `required` | none | backend-developer |
| S1 | low × possible | `coverage.py:338-346` | Dead initial `"email"` key holding a masked placeholder overwritten one line later; `input_type` provenance unpinned in oracle | code read | Clean the dead key; own `input_type` node (R6) | backend-developer / qa-engineer |
| S2 | low × possible | `tests/test/test_generator_oracle_quota.py` | Orphan-edge flow (AC-37 element_missing) and gap-reason upgrade covered only by scratch repro, no oracle node | test file read | Add oracle node for orphan-edge flow and edge gap reason (QA-owned file) | qa-engineer |

## Verdict
Pass — no blocking findings; B1 resolved on ccc0f449a, oracle 7/7 + regression 41/41, ruff and check_layers green. S1/S2 remain non-blocking recommendations (low × possible).

## Untested edges
`generate_all` end-to-end with a `required` element (unit path only); `input_type` sample path; API error statuses beyond fixture; `test_generator_module_gate.py` forbidden-token scan is static and re-checked only by the suite run.
