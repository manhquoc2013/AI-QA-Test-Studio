---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
---
# M-032 — Evidence Audit (Test Suite & Assertion Library)

Sampling rule: all 12 AC oracles, the security-critical oracles (SEC-M032-01/02/05) and both declared M-032 white-box commands re-run at HEAD `8091d8e34`; QA's 24-file battery, UI run (#6) and `ai-kit verify` (#8) cited only, not re-run.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| CT-1 | `**27 passed, 27 total** (3.64 s)` | `qa/07-qa-report-w2.md` receipt #3 | AC-1..AC-12 | `test_m032_suite_entity_api.py:144-712`, `test_m032_assertion_library.py:133-590`, `test_suites_api.py`, `test_assertion_library.py` | 4-file M-032 oracle run green | any AC oracle assertion fails | reproduced |
| CT-2 | `AC-1..AC-6 ... Pass` | `qa/07-qa-report-w2.md` acceptance map | AC-1..AC-6 | status codes (201/200/404/409/413/422/401), persisted `test_suites`/`suite_cases` rows, in-tx rollback (`before` rows unchanged), `migrations.SCHEMA_VERSION == 10`, AST scan no `sqlite3`/`execute` | CRUD, membership, run-design, token gate, no-new-schema hold | wrong status, 0-row write on rejected body, new table | reproduced |
| CT-3 | `AC-7..AC-12 ... Pass` | `qa/07-qa-report-w2.md` acceptance map | AC-7..AC-12 | 11 `AssertionKind` values, `ASSERTION_RENDERERS[(family,kind)]` keys, typed `AssertionValueError`/`AssertionUnsupportedError` `.code`, rendered lines (`inner_text() == '100'`, `status_code == 201`, `len(_json_path(payload,'items')) == 2`), `classify_then_assertion` hints, import AST purity | kind matrices render, refusals raise typed, bytes deterministic | kind missing, wrong rendered line, non-determinism | reproduced |
| CT-4 | `**44 passed** (15.23 s)` | `_evidence.json` diagnostics cmd 2 | AC-12 regression | 6-file M-002/M-011 battery (`test_suite_storage`, `test_suite_migration_v10`, `test_generator_*`, `test_pom_codegen`) | 44 passed on fresh audit run | legacy golden / migration regression | reproduced |
| CT-5 | `oracle probes all 8 /suites* routes with empty/wrong token → 401, traced == [], 0 rows (test_suites_api.py:324-360)` | `security/06-security-review.md` SEC-M032-01 | SEC-M032-01 | `test_suites_api.py:331-360` loops 8 routes × 2 headers, asserts 401 and `traced == []`, row count unchanged | 401 before any SQL on all 8 routes | one route un-gated or SQL before auth | reproduced |
| CT-6 | `256 KiB cap declared + streamed → 413 payload_too_large before parse; case_ids ≤ 1000; ...` | `security/06-security-review.md` SEC-M032-02 | SEC-M032-02 | `test_m032_suite_entity_api.py:635-657` (declared + streamed 413, 1001 ids 422, 0 rows), `test_suites_api.py:362-374` (300 KiB 413, value not echoed); caps 200/2000/16384 accepted at boundary `:600-613` | body and field bounds enforced | off-by-one cap, parsed-oversize accepted | reproduced |
| CT-7 | `render_api_test_file runs assert_no_injected_nodes(ast.parse(source), allowed_imports=API_ALLOWED_IMPORTS) on every output` | `security/06-security-review.md` SEC-M032-05 | SEC-M032-05 | `test_assertion_library.py:166-195` (`getattr` in `_FORBIDDEN_NAMES`; `SourceInjectionError` on monkeypatched `getattr`/`eval`/`import subprocess`); `test_m032_assertion_library.py:396-406` (node check + no `eval(`/`exec(`/`getattr(`/`__import__(`) | injected node refused at render, not only in test | renderer emits forbidden AST node | reproduced |
| CT-8 | `white_box: true, measured: true, gateFindings: [], subjects 3; command 1 **27 pass**, command 2 **44 pass**` | `qa/07-qa-report-w2.md` receipt #7 | AC-6, AC-12 | `docs/intel/_gates.json:150-153` declares `white_box_scopes.M-032` (2 commands); scoped gate exit 0, `white_box: true` | bounded M-032 white-box scope declared and green | manifest lacks M-032 scope | corroborated |
| CT-9 | `**140 passed, 140 total** (23.77 s)` / `**15 passed, 0 failed, 0 skipped**` | `qa/07-qa-report-w2.md` receipts #5, #6 | regression, M-020/F-121 UI | not re-run; 44-test subset reproduced (CT-4) | M-002/M-011/M-020 consumers green | broad regression | corroborated |
| CT-10 | `WO-suite-api: Pass ... WO-assertion-lib: Pass` | `reviewer/08-review-report.md` | all | `git status --porcelain` clean on M-032 app/test paths at `8091d8e34`; only gate-written `_evidence.json` dirty | no M-032 code change after validation | post-validation edit untested | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_suites_api.py services/agent-orchestrator/tests/test/test_assertion_library.py services/agent-orchestrator/tests/test/test_m032_suite_entity_api.py services/agent-orchestrator/tests/test/test_m032_assertion_library.py` (root cwd, `ai-kit-gate --scope white_box --module M-032 --command …`) | `8091d8e34` (M-032 app/test paths clean) | 2026-12-23T07:52:45Z | `27 passed in 10.55s`, exit 0 | no (fresh `--command`) | yes |
| `pytest services/agent-orchestrator/tests/test/test_suite_storage.py services/agent-orchestrator/tests/test/test_suite_migration_v10.py services/agent-orchestrator/tests/test/test_generator_case_schema.py services/agent-orchestrator/tests/test/test_generator_script.py services/agent-orchestrator/tests/test/test_generator_api_test.py services/agent-orchestrator/tests/test_pom_codegen.py` (same gate) | `8091d8e34` | 2026-12-23T07:53:33Z | `44 passed in 21.37s`, exit 0 | no (fresh `--command`) | yes |
| `ai-kit-gate --scope white_box --module M-032` | `8091d8e34` | 2026-12-23T07:52:14Z (diagnostics 07:16:58Z) | `white_box: true`, `gateFindings: []`, subjects 3 | yes (`white_box_reused: true`, memo 64.5 s, QA w2) | yes |
| `python -m ruff check app tests` / `python scripts/check_layers.py` | — | — | not re-run (outside evidence-auditor shell grant; QA w2 and reviewer receipts cited) | yes | cited only |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none | Every audited claim matched the re-run or the read oracle; no `unsupported` or `contradicted` grade | — | — |

## Residuals (non-blocking, carried)
- NFR-5 p95 5.81 ms exists only as a scratch probe, no pinned test (owner qa-engineer); `MALFORMED-HINT-ABORTS-CASE-SET` suggestion (owner backend-developer); `JSON-PATH-EXPECTED-IS-STRING` design question (owner engineering-solution-designer).
- `test_ac5_token_gate_and_payload_bounds` probes 5 routes itself; the all-8-route 401 oracle lives in `test_suites_api.py:324-360` — both executed in the 27-pass re-run.
- No AC was deferred to `utility-evidence-auditor`; `acceptance-receipts.json` not written (wave-1 deferral closed by QA wave-2).
