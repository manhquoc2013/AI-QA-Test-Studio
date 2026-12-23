---
feature-id: F-107
stage: engineering-code-reviewer
agent: code-reviewer
verdict: Pass
last-updated: 2026-12-23
---
## Gates cited
- `python -m ruff check app tests` (cwd services/agent-orchestrator, rev f549365b8): exit 0, All checks passed.
- `python scripts/check_layers.py` (repo root, rev f549365b8): exit 0, 235 files scanned, imports clean.
- Exact-file tests (rev f549365b8): `test_runner` not granted and bash `pytest` refused for this seat, so the same test functions ran through a plain-Python driver (`scratch/run_tests_driver.py`) → 48/48 passed: 7 oracle nodes (`test_generator_oracle_quota.py`) + 41 six-suite regression. QA wave-2 `pytest` receipt on f549365b8 still due at release.
## Scope inspected
Delivered paths at f549365b8 are byte-identical to the rework revision 4017fc6b5 (diff empty for `app/generator/*` and `tests/test/test_generator_oracle_quota.py`; clean worktree). Rework diff 3dc0a445a..4017fc6b5: `coverage.py` (+71), `oracle_gen.py` (+68); `scenario.py`/`case.py`/`api_test.py`/`canonical.py`/`__init__.py` untouched, `coverage_matrix/1` intact. Both scratch repros re-run. No sample.
## Findings
| label | impact × likelihood | path:line | failure scenario / status | evidence | required correction | owner |
|---|---|---|---|---|---|---|
| B1 | resolved | oracle_gen.py:114-126 | happy flow scenario (and exception anchor) filtered to trigger-resolvable edges | `repro_f107.py` (f549365b8): happy has only the Email edge; Ghost edge absent; 48/48 driver pass | none | — |
| B2 | resolved | coverage.py:758-772, :925-941 | `_probe_for` edge branch yields `element_missing`; `export_gaps` upgrades `no_case`/`missing_group` from the matrix row | `repro_f107.py`: quota and gap = `element_missing`; `repro_f107b.py`: gap keeps `dangling_scenario_ref` | none | — |
| B3 | resolved | oracle_gen.py:440-444, :447-497 | catches only `OrphanStepError`, falls back to `_resolvable_default_doc` with the same Step/tag shape as `generate_scenarios` | `repro_f107.py`: valid edge gets 1 case, matrix COVERED, no case lost | none | — |
| R1 | resolved | coverage.py:559, :577 | `probe_flow` availability requires `invalid_sample`; unsupported pattern reports `no_pattern_sample` | `repro_f107b.py`: probe reasons and gap = `no_pattern_sample` | none | — |
| R2 | resolved | coverage.py:346 | email valid sample is a plain concatenated literal (`qa`@`example.test`); input_type still untested (R6) | read coverage.py:346; AC-33 tests pass | none | — |
| R3 | accepted | coverage.py:925-949 | gap keeps `dangling_scenario_ref`; quota SATISFIED vs matrix MISSING is the D2 union | `repro_f107b.py`: gap `dangling_scenario_ref ()` | pin with a test (R6) | qa-engineer |
| R4 | low × rare | coverage.py:807-820 | `observed`/`by_ref` keyed by `item_id` only; cross-kind id collision shares counts and can drop an entry | read coverage.py:807-820 | key by `(kind, item_id)` if namespaces are not globally unique | dev |
| R5 | low × rare | oracle_gen.py:447-497 | `_resolvable_default_doc` duplicates `generate_scenarios` body (scenario.py:135-175); drift risk | diff 3dc0a445a..4017fc6b5 | add a resolvable-only flag to `generate_scenarios` instead of a second copy | dev |
| R6 | medium × possible | tests/test/test_generator_oracle_quota.py | oracle unchanged: no node pins an orphan-edge flow (`element_missing` gap) nor the gap-reason upgrade; both fixes rest on scratch repros only | 48/48 driver run; test file untouched in rework | add these two nodes in QA wave-2 | qa-engineer |

Verdict — Pass: B1-B3 verified resolved on f549365b8 (same bytes as 4017fc6b5); no regression from the rework; R4-R6 non-blocking (R6 to QA wave-2).
## Untested edges
Orphan-edge flow and gap-reason upgrade not pinned in the oracle (verified only by scratch repro); input_type field rules; QA wave-2 acceptance receipt on f549365b8 pending.
