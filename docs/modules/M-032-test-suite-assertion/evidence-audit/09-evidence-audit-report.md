---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
revision-audited: 4370f99ecfa2ecfb0159feb27a179fe70824d4ca
---

# M-032 — Evidence Audit (re-certification on current HEAD)

**Revision.** `4370f99ecfa2ecfb0159feb27a179fe70824d4ca` (HEAD). Working tree: M-032 app/test files, `docs/intel/_gates.json`, M-032 `_evidence.json` clean; only engine-owned `_state.md` modified. `git diff ab2e19006 HEAD -- services apps scripts docs/intel/_gates.json` is empty (reviewed/validated bytes = HEAD bytes); `git diff 27d8c999e HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests` shows only 3 non-M-032 files (`explorer/crawler.py`, `generator/coverage.py`, `tests/explorer/test_context_aware_crawler.py`). Environment: win32, Python pytest via the declared M-032 white-box scope in `docs/intel/_gates.json` (committed `652619fa0`).

**Sampling rule.** All release-deciding claims re-run (module white-box gate, 2 declared commands, 71 tests total); all 12 AC oracle test functions and the deciding security source lines inspected; non-scope regression/lint receipts (24-file battery, node UI, ruff, check_layers) sampled as owner receipts only.

## Claim trace
| ID | Claim (verbatim, abbreviated) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`ai-kit-gate --scope white_box --module M-032` … `white_box: true`, `measured: true`, `gateFindings: []`, subjects 3; command 1 **27 pass**, command 2 **44 pass**" | `qa/07-qa-report-w2.md:30` | AC-1..12 | gate exit 0 + pass counts (0 fail/skip) | fresh gate run 08:04:37Z: 27 pass / 44 pass | scope undeclared, any test red/skipped | reproduced |
| C2 | "pytest …`test_suites_api.py` `test_assertion_library.py` `test_m032_suite_entity_api.py` `test_m032_assertion_library.py` → **27 passed**"; 12/12 AC | `qa/07-qa-report-w2.md:26-27,42-53`; `qa/acceptance-map.json` | AC-1..12 | HTTP status + typed detail `{code,message[,field]}`, persisted-row counts, AST node/import checks, 11-kind matrix | cmd1 executed fresh, 27 pass | status/row/detail/AST assertion fails | reproduced |
| C3 | "pytest …suite_storage, suite_migration_v10, generator_case_schema/script/api_test, pom_codegen → **44 pass**" | `qa/07-qa-report-w2.md:30`; `_gates.json:150-153` | AC-6/8/9/10/12 regression | pytest execution of 6 declared files | cmd2 executed fresh, 44 pass | any regression red | reproduced |
| C4 | "24-file regression battery … **140 passed**"; "`node --test …` **15 passed**" | `qa/07-qa-report-w2.md:28-29` | cross-module | QA owner receipts (`run_call_00_PvFhxac…`, `run_call_02_5jusEx…`) | test-seat receipt; outside M-032 declared scope, not re-run | QA receipt wrong | corroborated |
| C5 | "ruff … `All checks passed!`"; "`check_layers: OK — 235 file(s)`" | `qa/07-qa-report-w2.md:24-25`; `reviewer/08-review-report.md:11` | NFR-4 | exit 0 receipts (reviewer scoped ruff at HEAD) | owner receipts, not re-run (not in manifest) | lint failure | corroborated |
| C6 | "Every reviewed M-032 path is byte-identical to `27d8c999e`" at current HEAD | `reviewer/08-review-report.md:9` | all | `git diff 27d8c999e HEAD -- <M-032 paths>` empty | empty diff; 3 non-M-032 files only | any M-032 byte change | reproduced |
| C7 | "All seven SEC-M032 items closed" (401-before-SQL single gated mount, 413 bounded body, in-tx ownership, AST node check, static error details, regex ≤1024) | `security/06-security-review.md:35-41` | AC-1/2/3/5/8/9/10 | AC-5/AC-9/AC-10 oracles + source lines | source verified: `server.py:88,541` single mount; `api_test.py:22,37,151` `API_ALLOWED_IMPORTS={os,httpx,re}` + node check; `pom_codegen.py:22-34,274-299` `getattr` forbidden; oracles green | any SEC item open/reopened | reproduced |
| C8 | Closed findings: `422-FIELD-ABSENT-ON-SERVICE-REFUSALS`, `401-MEMBERSHIP-ROUTES-UNTESTED`, `API-NODE-CHECK-MISSING`, `MALFORMED-EMPTY-HINT-FALLBACK` | `reviewer/08-review-report.md:17-20` | AC-2/3/5/8/10/11 | oracle pins in both M-032 test files; fresh 27-pass run | claims match tests/source read | regression in any closure oracle | reproduced |
| C9 | "diff vs `27d8c999e` contains only 3 non-M-032 files from M-010/F-105" | `reviewer/08-review-report.md:9` | — | `git diff`/`git log` | 3 files confirmed; `coverage.py` is M-011/F-107 (`004981d21`) | attribution | corroborated (attribution nit, MI-1) |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-032` (via gate tool) | 4370f99ec | 2026-12-23T08:01:56.930Z | exit 0, `"white_box": true`, `"measured": true`, `"gateFindings": []`, `"subjects": 3`; 27 pass / 44 pass; `"white_box_reused": true`, `"white_box_memo_age_ms": 646520` | yes (memo from 07:51:10Z) | yes |
| `ai-kit-gate --scope white_box --module M-032` (via gate tool) | 4370f99ec | 2026-12-23T08:04:37.358Z | exit 0, `"white_box": true`, `"measured": true`, `"gateFindings": []`, `"subjects": 3`; cmd1 `pass: 27, fail: 0, skip: 0` (4703 ms); cmd2 `pass: 44, fail: 0, skip: 0` (16270 ms); no reuse flag | no (executed fresh) | yes |
| `ai-kit-gate --scope white_box --module M-032` (via gate tool, re-confirm) | 4370f99ec | 2026-12-23T08:07:15.592Z | exit 0, `"white_box": true`, `"measured": true`, `"gateFindings": []`, `"subjects": 3`; cmd1 `pass: 27, fail: 0, skip: 0` (3823 ms); cmd2 `pass: 44, fail: 0, skip: 0` (16089 ms); no reuse flag | no (executed fresh) | yes |
| `git diff --stat 27d8c999e HEAD -- <M-032 app/test paths>` and `git diff --stat ab2e19006 4370f99ec -- services apps scripts docs/intel/_gates.json` | 4370f99ec | 2026-12-23 | empty output, exit 0 | no | yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| MI-1 | Reviewer attributes the 3-file non-M-032 diff to "M-010/F-105" | `app/generator/coverage.py` was changed by `004981d21 fix(M-011/F-107)`; the other two files are M-010/F-105 | code-reviewer | Correct the module attribution on the next review touch (doc-only, non-blocking; no AC or release effect) |

Notes: (1) the module/F-108/F-109 `_evidence.json` files on disk keep the 07:54:34Z record (same values: 27/44 pass); the 08:04:37Z fresh gate run returned identical outcomes and the release gate re-executes. (2) No acceptance criterion is deferred to this stage; no acceptance-receipts entry is owed. (3) Reviewer/security residual items (`MALFORMED-HINT-ABORTS-CASE-SET` suggestion, `JSON-PATH-EXPECTED-IS-STRING` design question, regex-backtracking needs M-013 timeout, NFR-5 p95 unpinned) are non-blocking and outside the graded acceptance claims.
