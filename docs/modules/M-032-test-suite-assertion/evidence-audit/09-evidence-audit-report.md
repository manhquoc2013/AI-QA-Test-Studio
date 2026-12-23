---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
---

# M-032 — Evidence Audit (revision 3fecb8c6c)

**Provenance.** HEAD `3fecb8c6c2a079b7eb6f89f707c60e3a724ab718` (validation revision `84e9bb3fdb` is an ancestor; `84e9bb3fdb..HEAD` = merges + a P9 docs commit). `git diff --name-only 84e9bb3fdb HEAD -- <17 M-032 app/test paths>` is empty, and `git diff --ignore-cr-at-eol --stat` over those paths in the working tree is empty (shared worktree is otherwise CRLF-dirty). Fresh re-run of the declared M-032 scope at this HEAD: `ai-kit-gate --scope white_box --module M-032` executed (not reused; `ran: true`) at `2026-12-23T10:43:48.677Z`, exit 0, 27 + 44 pass, `white_box: true`, `gateFindings: []`; `_evidence.json` now holds this record. Environment: win32, pytest via `ai-kit-gate` on `white_box_scopes.M-032` (`docs/intel/_gates.json:150-153`). No AC deferred to this stage. The requeue was `release_revision / inputs-changed` (F-124 `_gates.json` commit), not a content mismatch; the prior report was restored at this path for the current HEAD.

**Sampling rule.** Every release-deciding claim (both declared commands, byte identity, SEC-M032 closures, AC oracle discrimination) re-run or read; owner receipts outside the declared M-032 scope (ruff, check_layers) cited, not re-run.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | `_evidence.json` white-box "27 + 44 pass, 0 fail/skip (`white_box: true`)" | `_evidence.json`; `reviewer/08-review-report.md:12` | AC-1..12 | gate exit 0 + pass counts, 0 skip/todo | fresh run: 27 pass, 44 pass; `white_box: true`; `gateFindings: []` | scope undeclared or any red/skip | reproduced |
| C2 | 4-file M-032 command "**27 passed, 27 total**"; 12/12 AC oracle | `qa/07-qa-report-w2.md:41,45-60`; `qa/acceptance-map.json` | AC-1..12 | TestClient HTTP status + exact `{code,message[,field]}` detail, persisted `test_suites`/`suite_cases` row counts, `set_trace_callback` `traced == []`, AST `assert_no_injected_nodes` with allow-list, 11-kind matrix, classifier outputs | oracles read in full earlier: 6 tests each file, assertions check persisted state/output; fresh run `pass: 27, fail: 0, skip: 0, todo: 0` | any status/row/detail/AST/kind assertion fails | reproduced |
| C3 | 6-file storage/migration/generator command "44 passed" | `qa/07-qa-report-w2.md:42`; `_gates.json:152` | AC-6/8/9/10/12 regression | pytest execution of the 6 declared files | fresh run `pass: 44, fail: 0, skip: 0, todo: 0` | any regression red | reproduced |
| C4 | ruff "`All checks passed!`" | `qa/07-qa-report-w2.md:40`; `dev/05-dev-w1-...md:21` | NFR-4 | owner exit-0 receipts (QA + dev + reviewer) | not re-run: not in declared M-032 scope, no ruff in this seat's grant | lint failure | corroborated |
| C5 | "`check_layers: OK — 235 file(s) scanned, imports clean`" | `qa/07-qa-report-w2.md:42`; `reviewer/08-review-report.md:11` | NFR-4 | owner exit-0 receipts (QA + reviewer) | not re-run (same reason) | layer violation | corroborated |
| C6 | M-032 bytes unchanged since QA-tested `76f52048f` / `27d8c999e` | `qa/07-qa-report-w2.md:17-29`; `security/06-security-review.md:11` | all | `git diff --name-only` over the 17 M-032 paths | empty between `84e9bb3fdb` and HEAD; working tree empty ignoring CR-at-EOL | any M-032 product/test byte differs | reproduced |
| C7 | `API_NODE_CHECK_MISSING` closed: API renderer runs family node check, `getattr` forbidden | `dev/05-dev-w1-...md:11`; `reviewer/08-review-report.md:18` | AC-10 | `test_m032_assertion_library.py:404-405` forbids `eval(/exec(/getattr(/__import__(`; `test_assertion_library.py:163` producer check | bytes unchanged: `api_test.py:22,37,151` calls `assert_no_injected_nodes(tree, allowed_imports=API_ALLOWED_IMPORTS)`; `pom_codegen.py:22,29,274` has `"getattr"` in `_FORBIDDEN_NAMES`; fresh 27-pass run | node check or forbidden name absent | reproduced |
| C8 | "All seven SEC-M032 items closed"; single gated `/suites*` mount; schema v10 unchanged | `security/06-security-review.md` | AC-1/2/3/5/6 | oracles AC-2/AC-5/AC-6 + source anchors | unchanged bytes: `server.py:541` sole gated `include_router(suites_router, ...)`; `migrations.py:39` `SCHEMA_VERSION = 10`; fresh 27-pass run | anchor missing or schema bumped | reproduced |
| C9 | 401-before-SQL probed on all `/suites*` routes incl. membership | `security/06-security-review.md:35`; `test_suites_api.py:324-360` | AC-5 | `conn.set_trace_callback(traced.append)` unconditional + `assert traced == []` on 8 routes, 2 auth variants; AC-5 adds 5 routes | oracle discriminates (`open_connection` returns sqlite3 Connection subclass exposing `set_trace_callback`); unchanged bytes, fresh pass | SQL issued before auth | reproduced |
| C10 | 12 `acceptance-map.json` test ids exist and pass | `qa/acceptance-map.json`; `qa/07-qa-report-w2.md:62` | AC-1..12 | named `def test_acN_*` functions in the two oracle files | 6 + 6 functions present; all in the fresh 27-pass run | any id absent/skipped | reproduced |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-032` | HEAD `3fecb8c6c`; M-032 paths = `84e9bb3fdb` = `4dcbd0bdf` | 2026-12-23T10:43:48.677Z | exit 0; cmd1 `pass: 27, fail: 0, skip: 0, todo: 0` (5223 ms); cmd2 `pass: 44, fail: 0, skip: 0, todo: 0` (20531 ms); `white_box: true`, `gateFindings: []` | no (fresh, `ran: true`) | yes |
| `ai-kit-gate --scope white_box --command 'pytest …/test_suites_api.py …/test_assertion_library.py …/test_m032_suite_entity_api.py …/test_m032_assertion_library.py'` | HEAD `b7e8a163d` (prior round, recorded receipt) | 2026-12-23T10:40:26.476Z | exit 0; `27 passed in 3.94s`; summary `pass: 27, fail: 0, skip: 0, todo: 0`, 5075 ms | no (fresh, prior round) | yes |
| `ai-kit-gate --scope white_box --command 'pytest …/test_suite_storage.py …/test_suite_migration_v10.py …/test_generator_case_schema.py …/test_generator_script.py …/test_generator_api_test.py …/test_pom_codegen.py'` | HEAD `b7e8a163d` (prior round, recorded receipt) | 2026-12-23T10:41:11.483Z | exit 0; `44 passed in 15.50s`; summary `pass: 44, fail: 0, skip: 0, todo: 0`, 16171 ms | no (fresh, prior round) | yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none | QA report cites tested revision `76f52048f` and security/review cite `830a25c0d`/`9204e7f0e`; all are ancestors and M-032 bytes are identical to `84e9bb3fdb`/`4dcbd0bdf` (empty diff over 17 paths, working tree CRLF-only), confirmed by the fresh 27 + 44 pass run at HEAD `3fecb8c6c`. | qa-engineer | none |

Operational note: the recorded M-032 declarations at `_gates.json:150-153` are intact (F-124 entries appended separately), and the module-scoped call executed fresh rather than reusing a memo receipt. Residuals remain non-blocking and outside graded claims: `MALFORMED-HINT-ABORTS-CASE-SET` suggestion, `JSON-PATH-EXPECTED-IS-STRING` design question, NFR-5 p95 unpinned, `regex` backtracking bound left to M-013 timeout, 401 oracle covers 8 of 9 routes (the ninth shares the router-level gate), full whole-suite pytest outside declared exact-file scope.
