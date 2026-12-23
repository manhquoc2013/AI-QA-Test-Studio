---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
---

# M-032 — Evidence Audit (revision 9926a6087)

**Revision / provenance.** Validation revision `9926a60870b97b07f3c1ef61c5bc81cfde4b29f0` = current HEAD. Working tree is CRLF-only dirty across the repo: `git diff --ignore-cr-at-eol --name-only` over `services/agent-orchestrator/{app,tests}`, `scripts`, `apps/desktop-ui/{src,tests}`, `docs/intel/_gates.json` is empty, so no M-032 product/test byte differs from HEAD. Delta `8024663d8..9926a6087` (QA's tested revision to HEAD) touches no M-032 source/test file — only `docs/intel/_gates.json` (F-118 entry; M-032 entries at lines 150-153 unchanged) and M-020/M-013 docs. Environment win32, pytest via `ai-kit-gate`; this seat's bash grant is read-only git. No AC deferred to this stage; `_state.md` deferred-defects holds only the `SEAT_MUTATION_SHARED_TREE` infrastructure record, no receipt owed.

**Sampling rule.** Every release-deciding claim (white-box gate, both declared commands, byte identity, SEC-M032 closures, AC oracle discrimination) re-run or re-read; owner receipts outside the declared M-032 white-box scope (ruff, check_layers, node UI, security prose) cited, not re-run.

## Claim trace
| ID | Claim (verbatim, abbreviated) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | `white_box: true`, 27 + 44 pass, `gateFindings: []` | `qa/07-qa-report-w2.md:16`; `_evidence.json` | AC-1..12 | gate exit 0 + pass counts, 0 fail/skip | fresh gate 2026-12-23T09:27:48.342Z, re-confirmed 2026-12-23T09:29:22.904Z: `white_box: true`, `measured: true`, `gateFindings: []`, `failed: []`, 27 pass / 44 pass | scope undeclared or any red/skip | reproduced |
| C2 | 4-file M-032 command "**27 passed, 27 total**"; 12/12 AC oracle | `qa/07-qa-report-w2.md:23,28-52`; `qa/acceptance-map.json` | AC-1..12 | HTTP status + exact `{code,message[,field]}` detail, persisted `test_suites`/`suite_cases` row counts, SQL trace `traced == []` for 401-before-SQL, AST node/import allow-list, 11-kind matrix, hint classifier outputs | `test_m032_suite_entity_api.py` and `test_m032_assertion_library.py` read in full: 6 named tests each, all assert observable effect or persisted state; run 27 pass, exit 0, 5424 ms | any status/row/detail/AST/kind assertion fails | reproduced |
| C3 | 6-file storage/migration/generator command "**44 passed, 44 total**" | `qa/07-qa-report-w2.md:25`; `_gates.json:152` | AC-6/8/9/10/12 regression | pytest execution of the 6 declared files | 44 pass, exit 0, 35415 ms, 0 fail/skip | any regression red | reproduced |
| C4 | `node --test ...suite_workbench.test.ts ...assertion_badge.test.ts` → "**15 passed, 0 failed, 0 skipped**" | `qa/07-qa-report-w2.md:26` | cross-module (M-020/F-121) | QA test-seat receipt | not re-run: outside declared M-032 white-box scope, no node runner in this seat's grant | receipt wrong | corroborated |
| C5 | ruff "`All checks passed!`"; "`check_layers: OK — 235 file(s) scanned, imports clean`" | `qa/07-qa-report-w2.md:22,24`; `reviewer/08-review-report.md:11` | NFR-4 | owner exit-0 receipts (QA + reviewer) | not re-run (not in declared M-032 scope) | lint/layer failure | corroborated |
| C6 | M-032 bytes unchanged since QA run (`8024663d8`, `27d8c999e`, `c90af6b57e`) | `qa/07-qa-report-w2.md:16`; `security/06-security-review.md:11` | all | `git diff --ignore-cr-at-eol --name-only` over M-032 app/tests paths | empty; `git diff --name-only 8024663d8 9926a6087 -- services apps scripts _gates.json` = `docs/intel/_gates.json` only, and its M-032 block is byte-identical | any M-032 product/test change | reproduced |
| C7 | "All seven SEC-M032 items closed"; single gated `/suites*` mount; API node check `{os,httpx,re}`; `getattr` forbidden | `security/06-security-review.md`; dev summary | AC-1/2/3/5/8/9/10 | AC-5/9/10 oracles + source anchors | `server.py:541` single `include_router(suites_router, dependencies=[Depends(_require_settings_token)])`; `api_test.py:22,37,150-151` calls `assert_no_injected_nodes(tree, allowed_imports=API_ALLOWED_IMPORTS)`; `pom_codegen.py:22-29,274-281` has `getattr` in `_FORBIDDEN_NAMES`; `migrations.py:39` `SCHEMA_VERSION = 10` | any anchor missing | reproduced |
| C8 | `API_NODE_CHECK_MISSING` closed: API renderer runs family node check and refuses `getattr` | dev summary; `reviewer/08-review-report.md:18` | AC-10 | `test_m032_assertion_library.py:390-406` parses output, checks allow-list, forbids `eval(`/`exec(`/`getattr(`/`__import__(` | anchors above + fresh 27-pass run | node check absent | reproduced |

## Re-runs
| Command | Revision | Time | Result summary (verbatim, abbreviated) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-032` (run 1) | 9926a6087 (HEAD; CRLF-only dirty) | 2026-12-23T09:27:48.342Z | exit 0; cmd1 summary `pass: 27, fail: 0, skip: 0, todo: 0` (5392 ms); cmd2 summary `pass: 44, fail: 0, skip: 0, todo: 0` (21880 ms); `white_box: true`, `measured: true`, `gateFindings: []` | no (fresh) | yes |
| `ai-kit-gate --scope white_box --module M-032` (run 2, verification gate) | 9926a6087 (HEAD; CRLF-only dirty) | 2026-12-23T09:29:22.904Z | exit 0; cmd1 `pass: 27, fail: 0, skip: 0, todo: 0` (5424 ms); cmd2 `pass: 44, fail: 0, skip: 0, todo: 0` (35415 ms); `white_box: true`, `measured: true`, `gateFindings: []` | no (fresh) | yes |
| `git diff --ignore-cr-at-eol --name-only -- services/agent-orchestrator/app services/agent-orchestrator/tests scripts apps/desktop-ui/src apps/desktop-ui/tests docs/intel/_gates.json` | 9926a6087 | 2026-12-23 | empty stdout, exit 0 | no | yes |
| `git diff --name-only 8024663d8 9926a6087 -- services/agent-orchestrator apps/desktop-ui scripts docs/intel/_gates.json` | 9926a6087 | 2026-12-23 | `docs/intel/_gates.json` (F-118 entry added; M-032 block unchanged) | no | yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none | QA report cites tested revision `8024663d8` / dispatch candidate `555e82505`, both ancestors of current HEAD `9926a6087`; delta is docs-only plus one non-M-032 `_gates.json` entry, and this audit's fresh gates on `9926a6087` reproduce 27 + 44 pass. | qa-engineer | none |

Residuals remain non-blocking and outside graded claims: `MALFORMED-HINT-ABORTS-CASE-SET` suggestion, `JSON-PATH-EXPECTED-IS-STRING` design question, NFR-5 p95 unpinned, core-suite pytest full run outside declared exact-file scope.
