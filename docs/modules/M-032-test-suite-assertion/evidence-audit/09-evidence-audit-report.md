---
feature-id: M-032 (F-108, F-109)
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
revision-audited: 722fbdc87661da06d87499f7736a382c43f9b7c0
---

# M-032 — Evidence Audit (rework re-certification on current HEAD)

**Revision.** `722fbdc87661da06d87499f7736a382c43f9b7c0` (HEAD after rework; previous audit `4370f99ec`). Working tree: M-032 app/test files, `_gates.json`, `_evidence.json` clean; only `_state.md` and peer-owned `security/06-security-review.md` modified. Byte identity re-measured: `git diff 27d8c999e 722fbdc87 -- <M-032 app/test paths>` empty; `git diff 4370f99ec 722fbdc87 -- services apps scripts docs/intel/_gates.json` = 3 non-M-032 files (`app/learning/guidance.py`, `hooks.py`, `tests/test/test_learning_recurrent_slice.py`); `9ec371158..722fbdc87` and `bf0390887..722fbdc87` empty on app/tests. Verifier runs via the sanctioned `ai-kit-gate` tool (bash pytest is outside this seat's grant: read-only git shell); environment win32, declared scope `white_box_scopes.M-032` (`_gates.json`, committed `652619fa0`).

**Sampling rule.** Every release-deciding claim re-run or re-measured (white-box gate 2 declared commands, 71 tests; byte-identity diffs; reviewer/security rework anchors read in full); non-scope owner receipts (QA regression battery, node UI, ruff, check_layers) cited, not re-run.

## Claim trace
| ID | Claim (verbatim, abbreviated) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`ai-kit-gate --scope white_box --module M-032` … `white_box: true`, `measured: true`, `gateFindings: []`, subjects 3; command 1 **27 pass**, command 2 **44 pass**" | `qa/07-qa-report-w2.md:30` | AC-1..12 | gate exit 0 + pass counts (0 fail/skip) | fresh run at HEAD 722fbdc87 (08:10:17Z): 27 pass / 44 pass; same at 4370f99ec (08:04:37Z, 08:07:15Z) | scope undeclared; any test red/skipped | reproduced |
| C2 | 4-file M-032 command → "**27 passed**"; 12/12 AC oracle | `qa/07-qa-report-w2.md:26-27,42-53`; `qa/acceptance-map.json` | AC-1..12 | HTTP status + static typed detail, persisted-row counts, AST node/import allow-list, 11-kind matrix | cmd1 fresh executions 27 pass | status/row/detail/AST assertion fails | reproduced |
| C3 | 6-file storage/migration/generator command → "**44 pass**" | `qa/07-qa-report-w2.md:30`; `_gates.json:150-153` | AC-6/8/9/10/12 regression | pytest execution of 6 declared files | cmd2 fresh executions 44 pass | any regression red | reproduced |
| C4 | 24-file regression battery "**140 passed**"; node UI "**15 passed**" | `qa/07-qa-report-w2.md:28-29` | cross-module | QA receipts (`run_call_00_…`, `run_call_02_…`) | test-seat receipt; outside declared M-032 scope | QA receipt wrong | corroborated |
| C5 | ruff "`All checks passed!`"; "`check_layers: OK — 235 file(s)`" | `qa/07-qa-report-w2.md:24-25`; `reviewer/08-review-report.md:12` | NFR-4 | exit 0 receipts (reviewer scoped ruff re-run at candidate) | owner receipts, not re-run | lint failure | corroborated |
| C6 | Reviewed M-032 paths "byte-identical to `27d8c999e`"; `9ec371158` / `bf0390887` "identical app/tests" | `reviewer/08-review-report.md:9`; `security/06:11` | all | git diff 27d8c999e/9ec371158/bf0390887 → 722fbdc87 | empty on M-032 paths and on app/tests; 3 learning files only 4370f99ec→HEAD | any M-032 byte change | reproduced |
| C7 | "All seven SEC-M032 items closed"; single gated mount | `security/06-security-review.md:35-41` | AC-1/2/3/5/8/9/10 | AC-5/9/10 oracles + source anchors | re-checked: `server.py:88,541` one mount; `api_test.py:22,37,151` `{os,httpx,re}`; `pom_codegen.py:21,29,274-297`; oracles green | any SEC item open/reopened | reproduced |
| C8 | Closed findings `422-FIELD`, `401-MEMBERSHIP`, `API-NODE-CHECK`, `MALFORMED-EMPTY-HINT` | `reviewer/08-review-report.md:19-22` | AC-2/3/5/8/10/11 | oracle pins + fresh 27-pass run | claims match tests/source read | closure regression | reproduced |
| C9 | "MI-1 corrected — … `coverage.py` from `004981d21` (M-011/F-107); crawler + test from `f193d4c7d` (M-010/F-105)" | `reviewer/08-review-report.md:10,18` | — | `git log` on both paths | confirmed: `004981d21 fix(M-011/F-107)`, `f193d4c7d fix(M-010/F-105)` | wrong attribution | reproduced (MI-1 closed) |
| C10 | "walkthrough of `4370f99ec..HEAD` touches only `app/learning/{guidance,hooks}.py` and `test_learning_recurrent_slice.py` (… after `bf0390887`, docs/ only)" | `security/06-security-review.md:11` | — | `git diff --stat 4370f99ec 722fbdc87` / `bf0390887 722fbdc87` | exactly those 3 files; docs-only after bf0390887 | any M-032 path in range | reproduced |

## Re-runs
| Command | Revision | Time | Result summary (verbatim, abbreviated) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-032` (gate tool) | 4370f99ec | 2026-12-23T08:01:56.930Z | exit 0, `white_box: true`, `measured: true`, `gateFindings: []`, `subjects: 3`; 27 pass / 44 pass; `white_box_reused: true`, `memo_age_ms: 646520` | yes (07:51:10Z memo) | yes |
| `ai-kit-gate --scope white_box --module M-032` (gate tool) | 4370f99ec | 2026-12-23T08:04:37.358Z | exit 0, `white_box: true`, `measured: true`, `gateFindings: []`; cmd1 27 pass / 0 fail / 0 skip (4703 ms); cmd2 44 pass / 0 fail / 0 skip (16270 ms) | no (fresh) | yes |
| `ai-kit-gate --scope white_box --module M-032` (gate tool) | 4370f99ec | 2026-12-23T08:07:15.592Z | exit 0, `white_box: true`, `measured: true`, `gateFindings: []`; cmd1 27 pass (3823 ms); cmd2 44 pass (16089 ms) | no (fresh) | yes |
| `ai-kit-gate --scope white_box --module M-032` (gate tool) | **722fbdc87** | 2026-12-23T08:10:17.853Z | exit 0, `white_box: true`, `measured: true`, `gateFindings: []`, `subjects: 3`; cmd1 27 pass / 0 fail / 0 skip (4844 ms); cmd2 44 pass / 0 fail / 0 skip (17262 ms) | no (fresh) | yes |
| `git diff 27d8c999e/9ec371158/bf0390887 722fbdc87 -- <M-032 paths|app|tests>`; `git log` crawler/coverage | 722fbdc87 | 2026-12-23 | empty output, exit 0; `f193d4c7d`, `004981d21` | no | yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| MI-1 | Reviewer attributed 3-file non-M-032 diff to M-010/F-105 | **Resolved in rework** (`reviewer/08-review-report.md:10`): coverage.py = M-011/F-107 `004981d21`; crawler + test = M-010/F-105 `f193d4c7d`; confirmed by `git log` | code-reviewer | none — closed |
| MI-2 | Security report Findings header and table say "candidate `bf0390887`" while Scope/frontmatter name HEAD `722fbdc87` | Label is stale; bytes identical (`bf0390887..722fbdc87` docs-only, empty diff on services/apps/scripts/_gates.json), so no claim changes | security-auditor | Wording only on next touch (non-blocking) |

Notes: (1) verifier executed in-session via the `ai-kit-gate` tool — three fresh runs, latest on current HEAD 722fbdc87 — because direct bash pytest is refused by this seat's grant; receipts recorded above. (2) Module/F-108/F-109 `_evidence.json` on disk keeps the 07:54:34Z record (27/44 pass); fresh gate runs returned identical outcomes and the release gate re-executes. (3) No AC deferred to this stage; no acceptance-receipts entry owed; no product/test code changed by this seat. (4) Reviewer/security residuals (`MALFORMED-HINT-ABORTS-CASE-SET`, `JSON-PATH-EXPECTED-IS-STRING`, regex backtracking to M-013 timeout, NFR-5 p95 unpinned) remain non-blocking and outside graded claims.
