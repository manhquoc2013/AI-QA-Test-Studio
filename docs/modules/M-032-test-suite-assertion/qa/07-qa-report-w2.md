---
module: M-032
module-name: "Test Suite & Assertion Library"
stage: engineering-qa-engineer-wave-2
agent: engineering-qa-engineer
verdict: Pass
confidence: high
features: [F-108, F-109]
ac-covered: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
validation-revision: 8ca7ac875676b26899940df65fb98adb3e04862b
revision-tested: ccc0f449a32f6a0c348a66c44644fb8a09272015
last-updated: 2026-12-23
---
# M-032 — QA wave-2: WO-verify-gates (gates + regression battery)

## Summary — Pass (high)
All 12 acceptance cases have fresh green receipts; the three gates and the M-002/M-011/M-020 regression suites exit 0.
- AC-1..AC-12 oracles (`test_m032_suite_entity_api.py` AC-1..AC-6, `test_m032_assertion_library.py` AC-7..AC-12): **12 passed, 12 total** (receipt `run_call_00_E7RhwdUXHVNat9gIeAiS0822`).
- 23-file exact battery (M-032 oracle+slice, M-002 storage/suite/migration, M-011 generator pins, M-011/F-107 oracle): **138 passed, 138 total**, exit 0 (receipt `run_call_01_5g58sE1Zc3urhYQmCSHW5137`, 23.60 s).
- `python -m ruff check app tests` → `All checks passed!`, exit 0; `python scripts/check_layers.py` → `OK — 235 file(s) scanned, imports clean`, exit 0.
- M-020/F-121 UI consumers (`node --test tests/suite_workbench.test.ts tests/assertion_badge.test.ts`, workdir `apps/desktop-ui`): **15 passed, 15 total**, exit 0 (receipt `run_call_02_5LDxq2YjuSUMp4LWMwUY1357`).
- AC-6 green (schema stays v10, table set unchanged, no raw SQL in `app/suites`); AC-12 green (generator purity; M-011 F-038/F-039/F-040 pins `test_generator_case_schema.py`, `test_generator_script.py`, `test_generator_api_test.py`, `tests/test_pom_codegen.py` green).
- `qa/acceptance-map.json` unchanged (12 AC → test ids correct); no source/test file edited by this seat.

## Receipts
| Command (cwd `services/agent-orchestrator` unless noted) | Exit | Result |
|---|---|---|
| `pytest test_m032_suite_entity_api.py test_m032_assertion_library.py -q` | 0 | 12/12 (AC-1..AC-12) `run_call_00_E7RhwdUXHVNat9gIeAiS0822` |
| `pytest` 10 files (2 oracle + slice + M-002 suite/storage + M-011 pins) | 0 | 71/71 `run_call_00_XSNwj8I0PMoFIMHEBoiC9247` |
| `pytest` 13 M-002/M-011 regression files on `8ca7ac875` | 1 | 63 passed, 4 failed (all F-107) `run_call_00_Gg5NFbsggicsnk4KjxZO4266` |
| `test_runner op=baseline base=dd628afed~1` on `test_generator_oracle_quota.py` | — | base passed, current failed → introduced by `dd628afed` |
| `pytest` 23-file battery on `ccc0f449a` | 0 | 138/138 `run_call_01_5g58sE1Zc3urhYQmCSHW5137` |
| `python -m ruff check app tests` / `python scripts/check_layers.py` | 0 / 0 | All checks passed! / OK 235 files |

## Cross-module red found and resolved (not M-032)
On `8ca7ac875`, 4 tests in `tests/test/test_generator_oracle_quota.py` (M-011/F-107 AC-32/33/35/37) failed: `oracle_gen.py` emitted bare `"equals:"` for a `required` rule (`invalid_sample == ""`), while M-032 `dd628afed` (`case.py:104-109`) refuses empty `Assertion.expected` per AC-11. Baseline `dd628afed~1` passed → introduced by `dd628afed`, but the M-032 change is contract-conformant (F-109 AC-11). M-011/F-107's own code-reviewer filed blocker `AC-33-REQUIRED-SAMPLE-EMPTY-EQUALS`; F-107 candidate `ccc0f449a` adds `_then_expected()` in `oracle_gen.py` (empty sample → `""`, legacy `text` branch). Re-run: 7/7 (`run_call_00_bz9IBiSQxtb7tm2RvM5f5068`) and merged 138/138.

## Reviewer untested edges closed by scratch probe
- SEC-M032-05 on the 3 membership routes (`POST`/`PUT /suites/{id}/cases`, `DELETE /suites/{id}/cases/{case_id}`): 9 probes → all 401 with `WWW-Authenticate: Bearer`, **0 SQL**, `suite_cases` rows 2→2.
- NFR-5 `GET /projects/{id}/suites` at 50 suites / 500 memberships, 40 samples → min 4.91, median 5.11, **p95 5.81 ms**, max 6.12 ms (threshold 200 ms). Observed only (test files outside write scope); optional pin for owner.

## Assumptions
- `assumption:` `8ca7ac875` and `ccc0f449a` are byte-identical for all M-032 app/schema/repository/suites/generator-assertion/test files (diff only `app/explorer/crawler.py`, `app/generator/oracle_gen.py`); receipts on `ccc0f449a` cover the M-032 candidate. Overturnable by the orchestrator.
