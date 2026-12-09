---
feature-id: M-012
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-09T09:04Z
---

# M-012 — evidence audit

Revision audited: `7816ffd022671b3696bc45b778c8cd05978e8cc1` (HEAD). `git status --porcelain -- services/agent-orchestrator` prints nothing, so the code and tests audited are the committed delivery; the only dirty paths are `docs/intel/**` state files and `_evidence.json`/`.bak` files the runtime rewrites. Environment: win32, Python 3.12.3, runner `pytest` as `docs/intel/_gates.json` declares it (Project shape per AGENTS.md).

Sampling rule: all seven security/data-integrity claims (F-042 AC-11/AC-12, F-043 AC-13/AC-18, F-044 AC-19..AC-24, the AC-21 write-side gate, the large-bundle defect) audited in full; F-041's six oracles and the AC-6 persona oracle read as a sample; nothing else sampled.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "ORACLE GREEN: `pytest tests/test/test_data_contract.py … tests/test_evidence_store.py -q` → exit 0, `39 passed in 2.29s`" | qa/07-qa-report-w2.md §2 | AC-1..AC-24 | 39 collected items = 6+6+6+6+4 defs in the five mapped files + 11 items of `tests/test_evidence_store.py` (one 6-case parametrize) — arithmetic matches exactly | one run turns every mapped AC green at the delivered revision | any oracle red, or a named file uncollected | unsupported |
| C2 | "`89 passed`" over the 9-file regression run | dev/05-dev-w1-account-test-data.md §5 | — | 39 (oracle) + 50 (M-011 generator suite) = 89 | the schema-version raise breaks no generator pin | a generator pin still expects ladder 2 | unsupported |
| C3 | "**R1 closed** (`app/evidence/store.py:88-99` gates before `write_bytes` … oracle `test_account_revoke.py:93-105` asserts the raise **and** `list_evidence(...) == []`)" | security/06-security-review.md | AC-21 | read: `assert_clean_text` runs before `destination.write_bytes(data)`, and the oracle asserts both the exception and an empty listing | no evidence byte reaches disk when a credential literal is present | any write path reaches `write_bytes` unscanned | corroborated |
| C4 | "`accounts.status` now carries `LOCKED` (`migrations.py:207`), `account_leases` carries `RELEASED/EXPIRED/REVOKED` (`:214`), `datasets.teardown_receipt` is persisted (`:233`)" | security/06-security-review.md | AC-18 | read of migrations.py:195-244: all five CHECK values and the column are present; SQLite enforces them | revoke/expire/leak states persist instead of being coerced | a status value or the receipt column is absent | corroborated |
| C5 | "Defect `AC21_LARGE_BUNDLE_SCAN_BYPASS` fixed … a DSN glued to filler text never [matched]" | dev/05-dev-w1-account-test-data.md §1 | AC-21 | `test_scan_chunks.py`: 5 offset probes (0, 1 MiB−9, 1 MiB, 2 MiB, 5 MiB), each requires `receipt.clean is False` with an offset `#<n>`; delimited node requires clean | a 5 MiB bundle with a glued DSN is caught | `_DB_URI_RE` keeps its left `\b` | unsupported |
| C6 | AC-23 test `test_secret_ref_errors_are_typed_and_never_echo_the_value` claimed green | qa/acceptance-map.json:24 | AC-23 | `assert "plain-text-credential" in str(invalid.value)` — the oracle asserts the offending input **is** echoed | the error text carries the caller's literals | n/a — this is the echo itself | unsupported |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_generator_canonical.py … test_generator_module_gate.py` (declared white_box entry) | 7816ffd0 | 2026-12-09T08:58:55.591Z | exit_code 0, `50 passed in 29.30s`; tool line: "the white-box half was NOT re-certified … reported null on pass" | no — executed | yes; it also clears the 07:49 `exit_code 1` red still recorded in `_evidence.json` |
| `ai-kit-gate --scope white_box --command "pytest services/agent-orchestrator/tests/test/test_data_contract.py … test_evidence_store.py -q"` | 7816ffd0 | 2026-12-09T08:57Z | returncode 1, `MCP_E_INVALID_INPUT: --command … is not a resolved white_box command; nothing was executed or written.` | no — refused | no |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | C1/C2/C5 (all M-012 oracles) | `docs/intel/_gates.json` `white_box_scopes` holds M-007/M-009/M-011 only — no M-012 entry, so no M-012 command can be re-run or recorded; M-012 `_evidence.json` carries `"gates": {}`, `"white_box": true` beside `diagnostics.white_box.pass: false` | qa-engineer (suite owner) | add the exact six-file command under `white_box_scopes["M-012"]`, then run it through `ai-kit-gate --scope white_box` |
| M2 | "`… tests/test/test_evidence_store.py …` → 39 passed" (QA §2 and dev §5) | `services/agent-orchestrator/tests/test/test_evidence_store.py` does not exist (glob finds only `tests/test_evidence_store.py`, 11 items); pytest exits 4 on a missing path, so the receipt as written cannot replay | qa-engineer; backend-developer for §5 | quote `tests/test_evidence_store.py` in both reports |
| M3 | C6, and acceptance-map AC-21 → `test_evidence_scan_reports_path_and_offset_and_writes_nothing` | the only oracle for the AC-21 write-side gate is `test_account_revoke.py` (a regression file absent from the map); the AC-23 oracle pins the echo its own name forbids (security graded it D7 Low) | qa-engineer | add the pre-write-gate oracle to AC-21 in `acceptance-map.json`; assert a raw password in the ref position is redacted in the message |
| M4 | scheme ladder 3 is M-012-only | M-010's pinned seam was re-pointed 2→3 inside M-012's candidate commits (`test_explorer_site_model_store.py:295,305`; docstring line 5 still says `== 2`) | software-project-manager (M-010 owner) | record the re-pin as an M-010/PM note; no assertion was weakened |

Notes: no acceptance criterion is deferred to this stage, so `acceptance-receipts.json` gains no entry. C3/C4 are read-verified, not executed; the receipts for C1/C2/C5 are the QA seat's own run at this revision, and the only defect in them is bookkeeping (M1, M2) — the oracle bodies I read do discriminate.
