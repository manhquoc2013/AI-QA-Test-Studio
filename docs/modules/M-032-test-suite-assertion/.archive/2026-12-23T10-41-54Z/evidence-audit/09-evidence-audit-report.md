---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
---

# M-032 — Evidence Audit (revision 4dcbd0bdf)

**Provenance.** Validation revision `4dcbd0bdff3f0e3981c1332f62cc820ea3c7c018`; the two declared commands ran fresh twice through `ai-kit-gate` (first at HEAD `43134f31c`: 27 passed in 7.77s, 44 passed in 27.26s; again after this report was written, at HEAD `b7e8a163d`: 27 passed in 3.94s, 44 passed in 15.50s). `git diff --name-only 4dcbd0bdf HEAD -- <17 M-032 app/test/_gates.json paths>` and `git status --porcelain` / `git diff --ignore-cr-at-eol --name-only` over them are empty (shared worktree otherwise CRLF-only dirty). The module-scoped `--scope white_box --module M-032` call returned `white_box: true` from a memo receipt (`white_box_reused: true`, memo age 423388 ms) — cited as reused, not as execution. Environment: win32, pytest via `ai-kit-gate` on declared `white_box_scopes.M-032` (`docs/intel/_gates.json:150-153`); this seat's bash grant is read-only git. No AC deferred to this stage (`deferred-defects` hold only `SEAT_MUTATION_SHARED_TREE` infrastructure records; no receipt owed).

**Sampling rule.** Every release-deciding claim (both declared commands, byte identity, SEC-M032 closures, AC oracle discrimination) re-run or read; owner receipts outside the declared M-032 scope (ruff, check_layers) cited, not re-run.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | `_evidence.json` white-box "27 + 44 pass, 0 fail/skip (`white_box: true`)" | `_evidence.json`; `reviewer/08-review-report.md:12` | AC-1..12 | gate exit 0 + pass counts, 0 skip/todo | fresh runs: 27 pass, 44 pass; gate `white_box: true` from reused receipt | scope undeclared or any red/skip | reproduced |
| C2 | 4-file M-032 command "**27 passed, 27 total**"; 12/12 AC oracle | `qa/07-qa-report-w2.md:41,45-60`; `qa/acceptance-map.json` | AC-1..12 | TestClient HTTP status + exact `{code,message[,field]}` detail, persisted `test_suites`/`suite_cases` row counts, `set_trace_callback` `traced == []`, AST `assert_no_injected_nodes` with allow-list, 11-kind matrix, classifier outputs | oracles read in full: 6 tests each file, assertions check persisted state/output; fresh run "27 passed in 3.94s" | any status/row/detail/AST/kind assertion fails | reproduced |
| C3 | 6-file storage/migration/generator command "44 passed" | `qa/07-qa-report-w2.md:42`; `_gates.json:152` | AC-6/8/9/10/12 regression | pytest execution of the 6 declared files | fresh run "44 passed in 15.50s", 0 fail/skip | any regression red | reproduced |
| C4 | ruff "`All checks passed!`" | `qa/07-qa-report-w2.md:40`; `dev/05-dev-w1-...md:21` | NFR-4 | owner exit-0 receipts (QA + dev + reviewer) | not re-run: not in declared M-032 scope, no ruff in this seat's grant | lint failure | corroborated |
| C5 | "`check_layers: OK — 235 file(s) scanned, imports clean`" | `qa/07-qa-report-w2.md:42`; `reviewer/08-review-report.md:11` | NFR-4 | owner exit-0 receipts (QA + reviewer) | not re-run (same reason) | layer violation | corroborated |
| C6 | M-032 bytes unchanged since QA-tested `76f52048f` / `27d8c999e` | `qa/07-qa-report-w2.md:17-29`; `security/06-security-review.md:11` | all | `git diff --name-only` over the 17 M-032 paths | empty between `4dcbd0bdf` and HEAD; working tree clean on them | any M-032 product/test byte differs | reproduced |
| C7 | `API_NODE_CHECK_MISSING` closed: API renderer runs family node check, `getattr` forbidden | `dev/05-dev-w1-...md:11`; `reviewer/08-review-report.md:18` | AC-10 | `test_m032_assertion_library.py:404-405` forbids `eval(/exec(/getattr(/__import__(`; `test_assertion_library.py:163` producer check | `api_test.py:22,37,151` calls `assert_no_injected_nodes(tree, allowed_imports=API_ALLOWED_IMPORTS)`; `pom_codegen.py:22,29,274` has `"getattr"` in `_FORBIDDEN_NAMES` | node check or forbidden name absent | reproduced |
| C8 | "All seven SEC-M032 items closed"; single gated `/suites*` mount; schema v10 unchanged | `security/06-security-review.md` | AC-1/2/3/5/6 | oracles AC-2/AC-5/AC-6 + source anchors | `server.py:541` sole `include_router(suites_router, dependencies=[Depends(_require_settings_token)])`; `migrations.py:39` `SCHEMA_VERSION = 10`; 27-pass run | anchor missing or schema bumped | reproduced |
| C9 | 401-before-SQL probed on all `/suites*` routes incl. membership | `security/06-security-review.md:35`; `test_suites_api.py:324-360` | AC-5 | `conn.set_trace_callback(traced.append)` unconditional + `assert traced == []` on 8 routes, 2 auth variants; AC-5 adds 5 routes | oracle discriminates (`open_connection` returns sqlite3 Connection subclass exposing `set_trace_callback`) | SQL issued before auth | reproduced |
| C10 | 12 `acceptance-map.json` test ids exist and pass | `qa/acceptance-map.json`; `qa/07-qa-report-w2.md:62` | AC-1..12 | named `def test_acN_*` functions in the two oracle files | 6 + 6 functions present; all in the 27-pass run | any id absent/skipped | reproduced |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-032` | HEAD `43134f31c`; M-032 paths = `4dcbd0bdf` | 2026-12-23T10:34:51.762Z | exit 0; cmd1 `pass: 27, fail: 0, skip: 0, todo: 0`; cmd2 `pass: 44, fail: 0, skip: 0, todo: 0`; `white_box: true`, `gateFindings: []` | yes — `white_box_reused: true`, memo age 118921 ms | yes |
| `ai-kit-gate --scope white_box --command 'pytest …/test_suites_api.py …/test_assertion_library.py …/test_m032_suite_entity_api.py …/test_m032_assertion_library.py'` | HEAD `b7e8a163d` (post-report) | 2026-12-23T10:40:26.476Z | exit 0; `collected 27 items` … `27 passed in 3.94s`; summary `pass: 27, fail: 0, skip: 0, todo: 0`, 5075 ms | no (fresh) | yes |
| `ai-kit-gate --scope white_box --command 'pytest …/test_suite_storage.py …/test_suite_migration_v10.py …/test_generator_case_schema.py …/test_generator_script.py …/test_generator_api_test.py …/test_pom_codegen.py'` | HEAD `b7e8a163d` (post-report) | 2026-12-23T10:41:11.483Z | exit 0; `collected 44 items` … `44 passed in 15.50s`; summary `pass: 44, fail: 0, skip: 0, todo: 0`, 16171 ms | no (fresh) | yes |
| same two `--command` calls (earlier pass, same declared strings) | HEAD `43134f31c` | 2026-12-23T10:35:42.482Z / 10:36:16.688Z | `27 passed in 7.77s` (11923 ms) / `44 passed in 27.26s` (29462 ms), exit 0 | no (fresh) | yes |
| `git diff --name-only 4dcbd0bdf HEAD -- <17 M-032 app/test/_gates.json paths>` | HEAD `43134f31c` | 2026-12-23 | empty stdout, exit 0 | no | yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none | QA report cites tested revision `76f52048f` and security/review cite `830a25c0d`/`9204e7f0e`; all are ancestors and M-032 bytes are identical to validation revision `4dcbd0bdf` (empty diff over 17 paths), reproduced by fresh 27 + 44 pass runs. | qa-engineer | none |

Operational note: during the post-report re-run, a parallel `--command` call was refused `not a resolved white_box command` while another lane committed `_gates.json` (`b7e8a163d`, F-124 entries); retried alone it resolved and executed — M-032 declarations at `_gates.json:150-153` were intact. Residuals remain non-blocking and outside graded claims: `MALFORMED-HINT-ABORTS-CASE-SET` suggestion, `JSON-PATH-EXPECTED-IS-STRING` design question, NFR-5 p95 unpinned, `regex` backtracking bound left to M-013 timeout, 401 oracle covers 8 of 9 routes (the ninth shares the router-level gate), full whole-suite pytest outside declared exact-file scope.
