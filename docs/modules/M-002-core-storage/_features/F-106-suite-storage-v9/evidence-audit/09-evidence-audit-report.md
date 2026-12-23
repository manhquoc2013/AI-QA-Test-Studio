---
feature-id: F-106
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-23
---
# F-106 Evidence Audit — revision 751c52732
**Provenance.** HEAD `751c527326b729bddeac2cdc8ac1bb388ec35d3d` (= validation revision, `chore(candidate): F-106 validation candidate`); `git status --porcelain -- test_suite_migration_v10.py migrations.py repository.py check_layers.py docs/intel/_gates.json` is empty (worktree dirty only on shared docs/intel files from parallel lanes). Env: win32, Python 3.12.3, pytest 9.2.0. Gate manifest `docs/intel/_gates.json:180-182` still declares the 2 F-106 white-box commands (unchanged; raw ruff/check_layers cannot be manifest entries, so QA wrapped both in the declared oracle file).
**Gate receipt.** `ai-kit-gate --scope white_box --module M-002/F-106` at `2026-12-23T12:08:39.194Z` executed both declared commands fresh (no memo/reuse; 3179 ms / 24938 ms): `_evidence.json` @ `2026-12-23T12:08:39.367Z` records `"white_box": true`, `commands: 2`, `failed: []`, 19 passed / 96 passed, exit 0.
**Sampling rule.** All material claims audited (gate claims + AC-20..AC-26 oracle and source reads); no sampling.
## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | AC-20..AC-26 exact-file oracle → "19 passed / 19 total, exit 0" | qa/07-qa-report-w2.md:69-95 (rework) | AC-20..26 | `test_suite_migration_v10.py:142-179` PRAGMA columns/NOT NULL/default/PK/UNIQUE, `:220-224` object-set diff, `:258-272` rollback to user_version 9, `:364-369` exact v11 RuntimeError text; `test_suite_storage.py:590` `queue.calls == 6`, `:668-679` reorder rows in returned/list/raw DB, `:504-510` corrupt-row rollback leaves row unchanged | sqlite schema objects, `user_version`, persisted row counts/values | oracle only checks exit or schema/CRUD drifts | reproduced |
| C2 | 14 AC-24 pin files → "96 passed / 96 total, exit 0" | qa/07-qa-report-w2.md:84 | AC-24 | declared 14-file path list (`_gates.json:182`); `test_suite_migration_v10.py:382-402` checks `SCHEMA_VERSION = 10` source, `PINNED_MIGRATIONS_BLOB == _git_blob_sha1(migrations.py)`, repo-wide stale head-9 scan | blob sha1 pin + stale head-9 scan + 14 pin suites | any head-9 pin or stale blob sha1 remains | reproduced |
| C3 | "white_box true" for `M-002/F-106` at HEAD | `_evidence.json`; gate output | AC-24 | fresh full `--module` run 12:08:39.194Z: white_box true, commands 2, failed [], 19/96 passed | recorded white-box certification | memo reuse only or a red command | reproduced |
| C4 | "`python -m ruff check app tests` → exit 0, All checks passed!" | qa/07-qa-report-w2.md:75,85 | AC-24 | `test_suite_migration_v10.py:405-421`: subprocess `[sys.executable, "-m", "ruff", "check", "app", "tests"]`, cwd `SERVICE_ROOT`, `assert ruff.returncode == 0`; this test is inside the 19-pass declared oracle run | real ruff exit status from the declared gate run | any ruff finding | reproduced |
| C5 | "`python scripts/check_layers.py` → exit 0, check_layers: OK — 235 file(s) scanned, imports clean" | qa/07-qa-report-w2.md:75,86 | AC-24 | `test_suite_migration_v10.py:422-435`: subprocess `[sys.executable, "scripts/check_layers.py"]`, cwd repo root, `assert layers.returncode == 0`, `assert "OK" in layers.stdout` | real layer-check exit status from the declared gate run | any layer violation | reproduced |
| C6 | AC-20..AC-26 code spot-checks (`SCHEMA_VERSION=10`, `_V10_DDL`, `_LADDER[10]`, `_suite_row`, `update_suite`, trim, CRLF→LF, :314/:481) | migrations.py:39,659-675,678-686,699; repository.py:274-286,1596-1599,1715-1725; tests :374,:314,:481 | AC-20..26 | `update_suite` decodes `_suite_row` in `try` before `commit()`; corrupt/non-object JSON → `ValueError`; `suite_id.strip()`; `_git_blob_sha1` normalises CRLF→LF; trim/corrupt oracles assert stored DB rows | matches claimed behaviour; covered by C1 oracles that ran green | untransactional step, commit-before-decode, raw-byte hash | reproduced |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-002/F-106` | 751c52732 | 2026-12-23T12:08:39.194Z | diagnostics ran 2 commands: `pytest .../test_suite_migration_v10.py .../test_suite_storage.py` → 19 passed / 0 fail / 0 skip / 0 todo (3179 ms), exit 0; 14-file command → 96 passed / 0 fail / 0 skip / 0 todo (24938 ms), exit 0; `failed: []`, `white_box: true`; `_evidence.json` @ 12:08:39.367Z | no (fresh) | yes |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none open | Earlier O1/O2 (ruff, check_layers undeclared in `_gates.json`) are closed: `test_ac24_ruff_and_check_layers_exit_zero` (`test_suite_migration_v10.py:405-435`) runs both commands as subprocesses and asserts exit 0 / `"OK"`, inside the declared 19-pass oracle executed at 12:08:39.194Z. Historical sections of `07-qa-report-w2.md` still show the pre-rework 18-test table; the rework section (lines 69-95) supersedes it — documentation only, no action. | — | — |
<verdict>Pass</verdict>
<confidence>high</confidence>
<structured_summary>
<key_findings><item>C1 oracle 19 passed / 19 total (exit 0), C2 AC-24 14 pins 96 passed / 96 total (exit 0), C3 white_box true, C6 AC-20..AC-26 oracles/source checks — reproduced from my own fresh ai-kit-gate run at HEAD 751c52732 (12:08:39.194Z, no memo; _evidence.json white_box:true @ 12:08:39.367Z, failed []).</item><item>C4 ruff exit 0 and C5 check_layers exit 0 — reproduced: the new oracle `test_ac24_ruff_and_check_layers_exit_zero` (test_suite_migration_v10.py:405-435) runs `[sys.executable, "-m", "ruff", "check", "app", "tests"]` and `[sys.executable, "scripts/check_layers.py"]` as subprocesses and asserts returncode 0 and "OK" in stdout; it is the 19th test and passed inside the declared gate run. Both commands stay undeclared in docs/intel/_gates.json, which is correct (ai-kit-gate --declare refuses non-runner commands).</item><item>Deferred bookkeeping: SEAT_MUTATION_SHADOW on earlier rounds (shared docs/intel files touched by parallel lanes) is not a product defect; F-106 product/oracle/manifest paths are clean in git status. Note: earlier 1626faf24 memo-reused gate call was superseded by fresh runs; this round's run is fresh.</item></key_findings>
<artifacts_produced><item>docs/modules/M-002-core-storage/_features/F-106-suite-storage-v9/evidence-audit/09-evidence-audit-report.md</item></artifacts_produced>
</structured_summary>
<blockers></blockers>
</verdict_envelope>
