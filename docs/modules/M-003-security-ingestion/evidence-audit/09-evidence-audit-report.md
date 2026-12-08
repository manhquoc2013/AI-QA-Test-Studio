---
feature-id: M-003-security-ingestion
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-08
---
## Sampling rule
All 3 criteria the map defers to this stage audited in full; every security/data-path claim re-read at its deciding assertion; the other 21 entries sampled at one per feature.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "23 unique file::test selectors (24 entries; AC-8 and AC-12 share one test) … exit 0 — 51 passed in 0.38s" | `qa/07-qa-report-w2.md:44-45` | AC-1…24 | `tests/test_test_architect.py:214-215` | the map battery executes green | `x not in s` and `x in s` asserted on the same `s` — one must fail | contradicted |
| C2 | "AC-7 … **Build-verified** (oracle covers pre-call only)" | `qa/07-qa-report-w2.md:105` | AC-7 | `test_runtime_pre_call_masks_secrets_before_llm` | pre-call mask **and** retry-suffix mask | `:214`/`:215` are exact negations, so the oracle is red; retry-suffix has no committed assertion | contradicted |
| C3 | "AC-19 … **Partial — M-004 F-013**" plus `"due_stage": "utility-evidence-auditor"` | `qa/07-qa-report-w2.md:117`; `qa/acceptance-map.json:20` | AC-19 | `test_generate_from_document_batches_over_40_cases_with_unique_codes:141-173` | loop stops at `max_batches`; one progress event per batch | neither token exists under `app/agents` (grep 0 hits); the test asserts `len(batches)==3` and UNBOUND rows only | unsupported |
| C4 | "AC-24 … **Partial — M-002 F-006**" plus `"due_stage": "utility-evidence-auditor"` | `qa/07-qa-report-w2.md:122`; `qa/acceptance-map.json:25` | AC-24 | `test_ac12_column_defaults_unbound_verified_pending_playwright_and_zero:158-179` | an out-of-set `source_type` is refused at write time | the test inserts only `'markdown'`; `app/storage/db.py:27` is `TEXT NOT NULL` (no CHECK) and `app/repository/repository.py:161-163` forwards the caller's value | unsupported |
| C5 | "93 passed, 0 skipped" | `qa/07-qa-report-w1.md:24`; `qa/07-qa-report-w2.md:31` | AC-1…6, 8…23 | pytest summary line | 93 items executed, none skipped | the command is undeclared in `docs/intel/_gates.json`, so the gate refuses to run or record it (R1) | unsupported |
| C6 | "constants keep runtime values … fail-closed dispatch" | `security/06-security-review.md:17-20` | AC-1…4, AC-22 | `app/security/secret_masker.py:34,37-43`; `app/ingestion/parsers/__init__.py:44-48` | `[REDACTED_<token>]` values and order kept; every non-GĐ1 value raises | re-read: values and `PLACEHOLDERS` order identical; dispatch is plain `==` with a final `raise` | corroborated |
| C7 | "compileall … exit 0; ruff … exit 1, 'not recognized'" | `reviewer/08-review-report.md:12` | — | exit codes | reviewed files compile; style unchecked | not re-runnable with this seat's grant; consistent with `pyproject.toml:12` dev extra | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py` via `--scope white_box --command` | `a231d87aabed6d60dcc090ddd8da782ab0910867` (clean for these paths) | 2026-12-08T04:48Z | `MCP_E_INVALID_INPUT: --command "pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py" is not a resolved white_box command; nothing was executed or written.` | no | no — undeclared |
| `pytest services/agent-orchestrator/tests/test/acceptance/test_f005_single_writer_queue.py services/…/test_f006_sqlite_schema.py services/…/test_f007_repository_sop.py` (declared white_box entry) | `a231d87aabed` | 2026-12-08T04:48:23.805Z | `19 passed, 1 warning in 0.44s` — exit 0, 19 pass / 0 fail / 0 skip | no | yes for AC-24's mapped test; it never exercises the rejection clause |
| `pytest services/agent-orchestrator/tests/test_test_architect.py` (carries AC-7 and AC-19) | `a231d87aabed` | — | not run: the file appears in no `white_box` entry, so no gate can execute it | — | no |
No `acceptance-receipts.json` was written: none of AC-7, AC-19, AC-24 passes, and a closing receipt would falsify the ledger.

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | C1, C2 | AC-7's oracle is red by construction, unchanged since `7f3e79038` (2026-11-30), so the 51-passed map battery cannot have run as described | qa-engineer (oracle file is M-004-owned) | replace `test_test_architect.py:214` with an assertion that can hold (e.g. benign text untouched), keep `:215`, re-run the map battery |
| M2 | C3 | the `max_batches` stop and the per-batch progress event do not exist; deferring this Must to this stage closes nothing | software-project-manager → M-004 F-013 | re-point `due_stage` to the M-004 wave that implements it, or record the Must unmet in the release note |
| M3 | C4 | no closed-set constraint on persisted `source_type`; only the parser-side dispatch refuses | software-project-manager → M-002 F-006 | re-point `due_stage`; add the CHECK or repository validation, then a rejecting oracle |
| M4 | C5 | the module's own acceptance suite sits in no gate manifest (white_box lists M-002 and the Rust targets only) | qa-engineer | `ai-kit-gate --declare white_box "pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py"`, then run it |
Journal line: `2026-12-08  evidence(M-003): AC-7 oracle red by construction (test_test_architect.py:214/215 contradictory, since 7f3e79038); AC-19 max_batches/progress and AC-24 persisted closed set absent though both deferred to this stage; M-003 suite undeclared in _gates.json (gate refused the rerun); 19 passed on the declared M-002 entry.`
