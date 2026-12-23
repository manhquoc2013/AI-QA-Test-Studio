---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
---

# M-032 — Evidence Audit (validation revision 5d83030ee)

**Revision / provenance.** Validation revision `5d83030ee2bee74c837350bdc3ee2ef88faa09ae` (HEAD, branch `main`). Working tree carries CRLF-only noise: `git diff --ignore-cr-at-eol --stat HEAD -- services/agent-orchestrator/app services/agent-orchestrator/tests apps/desktop-ui/src apps/desktop-ui/tests scripts` is empty, and `git diff --ignore-cr-at-eol --stat 8161a8907 HEAD -- <same paths> docs/intel/_gates.json` is empty (no commit since QA wave-2's validated revision touches `_gates.json` or M-032 bytes; `git log 8161a8907..HEAD -- docs/intel/_gates.json` empty). Verifier executed only through `ai-kit-gate` (this seat's bash grant is read-only git); environment win32, declared scope `white_box_scopes.M-032` (`docs/intel/_gates.json:150-153`, 2 bounded commands). No AC was deferred to this stage; no acceptance receipt owed; no product/test code written by this seat.

**Sampling rule.** Every release-deciding claim (white-box gate, both declared commands, byte identity, SEC-M032 closures, dev fixed claims) re-run or re-measured; owner receipts outside the declared scope (ruff, check_layers, node UI) cited, not re-run.

## Claim trace
| ID | Claim (verbatim, abbreviated) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | `ai-kit-gate --scope white_box --module M-032` → `white_box: true`, `measured: true`, `gateFindings: []`, subjects 3; cmd1 **27 pass**, cmd2 **44 pass** | `qa/07-qa-report-w2.md:31` | AC-1..12 | gate exit 0 + pass counts, 0 fail/skip | full gate run exit 0, reused memo (`white_box_reused: true`, `memo_age_ms: 663730`), 27/44 | scope undeclared; any test red/skipped | corroborated (reused receipt; fresh execution below) |
| C2 | 4-file M-032 command "**27 passed, 27 total**"; 12/12 AC oracle | `qa/07-qa-report-w2.md:28,35-52`; `qa/acceptance-map.json` | AC-1..12 | HTTP status + exact `{code,message[,field]}` detail, persisted row counts, AST node/import allow-lists, 11-kind matrix, hint classifier outputs | fresh run 2026-12-23T08:21:48Z: `27 passed in 3.70s`, exit 0, 0 skip | status/row/detail/AST assertion fails | reproduced |
| C3 | 6-file storage/migration/generator command "**44 passed, 44 total**" | `qa/07-qa-report-w2.md:29`; `_gates.json:152` | AC-6/8/9/10/12 regression | pytest execution of the 6 declared files | fresh run 08:22:39Z: `44 passed in 17.66s`, exit 0, 0 skip | any regression red | reproduced |
| C4 | `node --test ...suite_workbench.test.ts ...assertion_badge.test.ts` → "**15 passed, 0 failed, 0 skipped**" | `qa/07-qa-report-w2.md:30` | cross-module (M-020/F-121) | QA test-seat receipt (`run_call_01_99wwbb0hmJPKuBEv6mK56756`) | not re-run: outside declared M-032 white-box scope, no node runner in this seat's grant | receipt wrong | corroborated |
| C5 | ruff "`All checks passed!`"; "`check_layers: OK — 235 file(s) scanned, imports clean`" | `qa/07-qa-report-w2.md:26-27`; `reviewer/08-review-report.md:10` | NFR-4 | owner exit-0 receipts (QA + reviewer) | not re-run (not in declared scope) | lint/layer failure | corroborated |
| C6 | "No product or test byte changed since candidate `b3f85fdd`" / code identical to `8161a8907` and `1159ff4fd` | `qa/07-qa-report-w2.md:18,60`; `reviewer/08-review-report.md:9`; `security/06-security-review.md:11` | all | `git diff --ignore-cr-at-eol 8161a8907 HEAD` over app/tests/UI/scripts/`_gates.json` | empty, exit 0 | any M-032 byte change | reproduced |
| C7 | "All seven SEC-M032 items closed"; single gated `/suites*` mount; API node check `{os,httpx,re}`; `getattr` forbidden | `security/06-security-review.md:35-41` | AC-1/2/3/5/8/9/10 | AC-5/9/10 oracles + source anchors | confirmed `server.py:88,541` single `include_router(suites_router, dependencies=[Depends(_require_settings_token)])`; `api_test.py:22,37,151`; `pom_codegen.py:21-34,282` (`getattr` in `_FORBIDDEN_NAMES`) | any SEC item open | reproduced |
| C8 | `API_NODE_CHECK_MISSING` closed: `render_api_test_file` calls `assert_no_injected_nodes(..., allowed_imports=API_ALLOWED_IMPORTS)` | dev summary; `reviewer/08-review-report.md:17` | AC-10 | AC-10 oracle `test_m032_assertion_library.py:402-405` parses output, checks allow-list and forbids `eval(/exec(/getattr(/__import__(` | source grep + fresh 27-pass run | node check absent | reproduced |
| C9 | MI-1 corrected: `coverage.py` from `004981d21` (M-011/F-107); crawler + test from `f193d4c7d` (M-010/F-105) | `reviewer/08-review-report.md:10` | — | `git log -1` per path group | `004981d21 fix(M-011/F-107)` for coverage.py; `f193d4c7d fix(M-010/F-105)` for crawler+test | wrong attribution | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim, abbreviated) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-032` | 5d83030ee | 08:21:21.596Z; re-run 08:24:10.643Z | exit 0; `white_box: true`, `measured: true`, `gateFindings: []`, `subjects: 3`; cmd1 27 pass, cmd2 44 pass; `white_box_reused: true`, `memo_age_ms: 663730` then `832752` | yes (bounded memo) | yes |
| `ai-kit-gate --scope white_box --module M-032 --command "pytest ...test_suites_api.py ...test_assertion_library.py ...test_m032_suite_entity_api.py ...test_m032_assertion_library.py"` | 5d83030ee | 2026-12-23T08:21:48.508Z | exit 0; `27 passed in 3.70s`; `"pass": 27, "fail": 0, "skip": 0`; filtered (`white_box: null`) | no (fresh) | yes |
| `ai-kit-gate --scope white_box --module M-032 --command "pytest ...test_suite_storage.py ...test_suite_migration_v10.py ...test_generator_case_schema.py ...test_generator_script.py ...test_generator_api_test.py ...test_pom_codegen.py"` | 5d83030ee | 2026-12-23T08:22:39.389Z | exit 0; `44 passed in 17.66s`; `"pass": 44, "fail": 0, "skip": 0`; filtered (`white_box: null`) | no (fresh) | yes |
| `git diff --ignore-cr-at-eol --stat 8161a8907 HEAD -- services/... apps/... scripts docs/intel/_gates.json`; `git log -1 -- <paths>` | 5d83030ee | 2026-12-23 | empty output, exit 0; `004981d21`, `f193d4c7d` | no | yes |

Notes: (1) the two filtered fresh runs re-executed the exact declared commands but cannot certify the white-box half; the final full `--scope white_box --module M-032` gate run at 08:24:10.643Z recorded `white_box: true`, `commands: 2`, `failed: []`, 27/44 pass in module/F-108/F-109 `_evidence.json` (superseding the filtered merge). (2) The fresh runs covered every oracle listed in `qa/acceptance-map.json` (6 `test_ac1..ac6` + 6 `test_ac7..ac12` present in the two oracle files).

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none blocking | QA wave-2 line 18 says "candidate `b3f85fdd`"; current validated revisions are `8161a8907`/`5d83030ee` — wording only, bytes identical | qa-engineer | none (cosmetic on next touch) |

Residuals remain non-blocking and outside graded claims: `MALFORMED-HINT-ABORTS-CASE-SET` suggestion, `JSON-PATH-EXPECTED-IS-STRING` design question, regex backtracking bounded by 1024-char cap deferred to M-013 timeout, NFR-5 p95 unpinned.
