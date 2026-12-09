---
feature-id: M-012
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09T09:10Z
---

# M-012 — evidence audit (re-audit at 428532f80)

Revision audited: `428532f80db92eaf845de20e0e9165894aa81bb8` (HEAD); `git status --porcelain -- services/agent-orchestrator` prints nothing. App code is byte-identical to `7816ffd0`; `bcbd24dd7` added 8 lines to `test_secret_ref_scan.py` (the AC-23 assertion) and `428532f80` declares the M-012 gate command. Environment: win32, Python 3.12.3, `pytest` as `docs/intel/_gates.json` declares it. Sampling rule: every security/data-integrity claim (F-042 AC-11/12, F-043 AC-13/18, F-044 AC-19..24, the AC-21 write-side gate, the large-bundle defect) re-audited; F-041's oracles read as a sample.
## Earlier findings
| ID | Earlier finding | Status at 428532f80 |
|---|---|---|
| M1 `EVIDENCE_UNRECORDED` | no M-012 command in the gate manifest | **closed** — `white_box_scopes["M-012"]` declares the 7-file command (`_gates.json:37-39`), and I executed it (R1) |
| M2 `RECEIPT_NOT_REPLAYABLE` | receipt named the absent `tests/test/test_evidence_store.py` | **closed in QA** §2 (correct path, 11 items); residual in `dev/05` §5 (M5) |
| M3 AC-21 map / AC-23 echo | map missed the write-side gate; AC-23 pinned the echo | **closed for credentials** — map now carries three AC-21 nodes (`acceptance-map.json:23-24`); the oracle asserts `TopSecret-Pw-77 not in str(err)`. Shape-less literal still echoed (D7, routed) |
| C2 "89 passed" | no command of its own | **closed** as an aggregate: 39 oracle items (R1) + 50 generator items (R3) |
## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`39 passed in 2.64s`" over the six oracle files | qa/07-qa-report-w2.md §2 | AC-1..AC-24 | my run's per-file progress: 6 / 6 / 6 / 6 / 4 / 11 items, all green | every mapped AC green at 428532f80 | one oracle red or a file uncollected | reproduced |
| C3 | "**R1 closed** … `test_account_revoke.py:93-105` asserts the raise **and** `list_evidence(...) == []`" | security/06-security-review.md R1 | AC-21 | read: `assert_clean_text` precedes `write_bytes` (store.py:88-99); oracle asserts raise + empty listing, and it ran green (R1) | no evidence byte written for a credential-bearing payload | any write path bypasses the gate | reproduced |
| C4 | "`accounts.status` … `LOCKED` (`:207`), `account_leases` … `RELEASED/EXPIRED/REVOKED` (`:214`), `datasets.teardown_receipt` (`:233`)" | security/06 (CR row) | AC-18 | read of migrations.py:202-237: all five CHECK values and the column present, enforced by SQLite | revoke/expire/leak states persist | a value or the column is absent | corroborated |
| C5 | "`AC21_LARGE_BUNDLE_SCAN_BYPASS` … fixed"; "5 passed" chunk oracle | dev/05 §1, qa §2 | AC-21 | test_scan_chunks.py: glued DSN at 2 MiB and 5 MiB must be found at an offset, delimited bundle must stay clean; 5 nodes green | a 5 MiB bundle with a glued DSN is caught | left `\b` returns, or the 512 B carry is lost | reproduced |
| C6 | AC-23 oracle now redacts a credential pasted into the ref position | qa §0 (M3 row) | AC-23 | `assert "TopSecret-Pw-77" not in str(dsn_ref.value)` — green in my run | the message carries no credential value | `_echo` skips DSN shapes | reproduced |
| C7 | "REGRESSION: 12 files … `81 passed in 21.20s`" | qa §2 | — | 8 of the 12 files are the declared M-011 entry, green in R3; the sweep itself names no declared entry | no cross-module pin regressed | an M-010/M-009 pin still expects ladder 2 | unsupported |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --command "pytest services/agent-orchestrator/tests/test/test_data_contract.py … test_scan_chunks.py"` (declared entry) | 428532f80 | restamp run 2026-12-09T09:10:15.474Z (earlier 09:09:56.589Z, 09:07:17.952Z, 09:05:42.731Z) | exit 0 each time: `collected 44 items` … `44 passed in 4.28s` / `4.34s` / `5.54s` / `7.46s` | no — executed | yes (44 = 39 oracle + 5 chunk) |
| `ai-kit-gate --scope white_box --module M-012` | 428532f80 | 2026-12-09T09:05:16.679Z | exit 0, `white_box: true`, `"white_box_reused": true`, `"white_box_memo_age_ms": 74240` | yes — bounded memo, reported | yes, but not a fresh run |
| `ai-kit-gate --scope white_box --command "pytest … test_generator_module_gate.py"` (8-file M-011 entry) | 7816ffd0 | 2026-12-09T08:58:55.591Z | exit 0, `50 passed in 29.30s` | no — executed | yes; clears the stale 07:49 red |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M5 | dev §5 quotes `tests/test/test_evidence_store.py` → 89 passed | that path does not exist; QA's identical run now uses `tests/test_evidence_store.py` (11 items) | backend-developer | correct the path in `dev/05` §5 |
| M6 | C7 81-pass sweep (12 files) | only 8 of the 12 files belong to a declared entry; the sweep cannot be replayed through the gate | qa-engineer | declare the sweep, or state the claim as the declared M-011 entry's green re-run |
| M7 | the tree proof reads "only the committed gate declaration changed" | `bcbd24dd7` also added 8 lines to `test_secret_ref_scan.py`, so the 39-pass receipt predates the strengthened AC-23 oracle | qa-engineer | name the oracle change in the tree proof (as §0 already does) |
| M8 | M-010 seam re-pointed 2→3 inside M-012 commits | mechanical, no assertion weakened; the docstring at `test_explorer_site_model_store.py:5` still says `== 2` | software-project-manager (M-010) | record the M-010/PM note; fix the stale docstring line |

Notes: residual D1-D7 stand as the security review graded them (D2 Medium, rest Low, each with owner and closure oracle); D7's oracle line still asserts the bare-literal echo. No AC is deferred to this stage, so `acceptance-receipts.json` gains no entry, and it is outside this dispatch's write scope.
