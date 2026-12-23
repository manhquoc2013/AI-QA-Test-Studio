---
feature-id: F-107
stage: engineering-code-reviewer
agent: engineering-code-reviewer
verdict: Changes-requested
last-updated: 2026-12-23
---

## Gates cited
- ruff (`python -m ruff check app tests`, cwd `services/agent-orchestrator`, rev 5ebe8645a/HEAD 8ca7ac875): pass.
- `python scripts/check_layers.py` (repo root): pass, 235 files, imports clean.
- Oracle (`python -m pytest -q tests/test/test_generator_oracle_quota.py`, cwd `services/agent-orchestrator`, HEAD 8ca7ac875 = validation rev for delivered paths): **FAIL — 4 failed, 3 passed** (AC-32, AC-33, AC-35, AC-37 nodes).
- Regression 6 files (`test_generator_coverage|scenario|case_schema|script|api_test|module_gate.py`): pass (41 passed).
- Round-1 B1–B3 rework present and code-read fixed: `oracle_gen.py:119,443,465` (edge filter, OrphanStepError-only catch), `coverage.py:758-771` (`_probe_for` edge branch), `export_gaps` reason upgrade (`coverage.py:894+`). Delivered F-107 files byte-identical between lane rev 4017fc6b5 and main rev 5ebe8645a.

## Scope inspected
`app/generator/{coverage.py,oracle_gen.py,scenario.py,case.py,api_test.py,__init__.py}`, `app/schemas/test_artifact.py`, `tests/test/test_generator_oracle_quota.py`; full diff and rework diff read.

## Findings
| label | impact × likelihood | path:line | failure scenario | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 | high × likely | `app/generator/coverage.py:456` → `app/generator/oracle_gen.py:273` → `app/generator/case.py:109` | Any SiteModel with a `required` field rule (the 10-flow fixture and required-only fixture) makes `generate_constrained` emit Then `expected="equals:"` because the invalid sample is `""`; main's `classify_then_assertion` (`case.py:104-109`, F-109 "never legacy fallback") builds `Assertion(kind="equals", target=…, expected="")`, rejected by `app/schemas/test_artifact.py:51-56` (`expected must not be empty`) → `pydantic.ValidationError` crash; AC-32/33/35/37 fail | pytest run above: 4 failed (`test_ac32…`, `test_ac33…`, `test_ac35…`, `test_ac37…`), stack `oracle_gen.py:418 → case.py:246 → case.py:149 → case.py:109` | In `_field_group_scenarios` (`oracle_gen.py:261-273`), do not emit an empty `equals:` hint for an empty invalid sample: leave `expected=""` so the legacy `text` classification applies (or use a non-empty reserved hint), and re-run the oracle node | backend-developer (F-107) |
| S1 | low × possible | `app/generator/coverage.py:338-346` | Dead initial `"email"` key holding a masked placeholder is overwritten one line later; `input_type` provenance remains unpinned in the oracle | code read | Remove the dead key / note `input_type` coverage owed to qa-engineer (R6) | backend-developer / qa-engineer |
| S2 | low × possible | `tests/test/test_generator_oracle_quota.py` | Orphan-edge flow (AC-37 element_missing) and gap-reason upgrade have no oracle node; only scratch repro covers them | test file read | Add oracle node for orphan-edge flow and edge gap reason when QA wave-2 owns the file | qa-engineer |

## Verdict
Changes-requested — B1 blocks: the delivered F-107 generator crashes on the current main revision's `case.py` contract for every `required` field rule; 4/7 AC-31..AC-37 oracle nodes are red on revision 5ebe8645a.

## Untested edges
`generate_all` with a `required` field element under the new `case.py` (crashes by the same path); `input_type` sample path; concurrent API-error statuses beyond the fixture; `test_generator_module_gate.py` tokens re-checked by ruff only.
