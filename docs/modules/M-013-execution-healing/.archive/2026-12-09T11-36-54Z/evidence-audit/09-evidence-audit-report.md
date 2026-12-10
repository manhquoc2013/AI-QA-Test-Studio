---
feature-id: M-013
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09
revision: b00b5f6fa6a712597f986880065ba03535f326ec (tracked tree clean; only untracked docs/intel/_intake and M-010 *.bak)
---

## Sampling rule
Every M-013-declared white-box command re-run by this seat (4/4); oracles read in full for the disputed AC-34 and sampled for AC-36/AC-44; the other 12 manifest commands are the project-wide suite quoted from QA's receipt, not re-run.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "every recorded `white_box: true` … is now backed by commands that name its acceptance files" | `_evidence.json` M-013 + F-045/046/047/052/053 @ b00b5f6fa | all | manifest receipt lists 16 commands incl. the 7 M-013 files, `checks_http_response`, `tools_contract`, `test_f052…` alone | `_evidence.json` cites M-013 test files | a module receipt listed only other modules' tests | reproduced |
| C2 | "83 passed in 10.36s" (7 M-013 files) | `qa/07-qa-report-w2.md` §R9 | AC-29..54 | suite counts from gate summary | 83 passed, 0 failed, 0 skip | any of the 83 red/skipped | reproduced |
| C3 | "21 passed" (`test_f052_campaign_lifecycle.py`) | `qa/07-qa-report-w2.md` §9.3 | AC-29..35 | collected count 21 = 20 tests at `17bcbde` + the added stale test | 21 passed in 1.77s | file red or the added test absent; the 11:30:51Z receipt also records 21 | reproduced |
| C4 | "asserts `set(counts) == {…seven keys…}` **and** the exact dict … `stale` included" | `test_f052…py:325-338` | AC-34 | exact set + exact dict equality on `status()["counts"]` | any missing/extra counter raises | `status()` (service.py:385-393) dropped `stale` or returned a different value | reproduced |
| C5 | "`test_ac34_pass_on_a_non_git_build_increments_the_stale_counter`" | `test_f052…py:349-366`; service.py:402-406 | AC-34 | `counts["stale"] == 1` on a non-git build | counter observed, not merely emitted | the increment at service.py:406 removed (oracle is inspection-verified, not mutation-run) | reproduced |
| C6 | "`test result: ok. 7 passed; 0 failed`" (`checks_http_response`) | `qa/07-qa-report-w2.md` §R10 | AC-38..40 | cargo target exit status | exit 0, `ok: true` (gate summary `unparsed`) | any of the 7 checks red | reproduced |
| C7 | "`9 passed; 0 failed`" (`tools_contract`) | `qa/07-qa-report-w2.md` §R11 | AC-41 | cargo target exit status | exit 0 in 2.9 s, stale-target defect gone | schema path unresolved or contract oracle rewritten | reproduced |
| C8 | "`white_box: true`, 16/16 commands, `failed: []`" | full gate run by this seat @ 11:36:14Z, and `_evidence.json` @ 11:30:51Z | release | gate diagnostics | 16 commands, none failed, f052-alone 21 passed recorded | any declared command red at that run | reproduced |
| C9 | "No assertion was weakened" | diff `17bcbde..18eb2c61f` on the f052 file | AC-34 | only six per-key asserts replaced by the stronger set+dict checks; no skip marker in the 7 files; suite skip=0 | `git grep skip` empty; gate skip 0 | an assertion loosened or a test marked skip | reproduced |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest …test_f045… test_f046… test_f047_optimizer… test_f047_evidence_v2… test_f052… test_f053_verdict_rules… test_f053_frozen_oracle…` | b00b5f6fa | 11:33:46Z | `83 passed in 9.84s` — pass 83, fail 0, skip 0, exit 0 | no (executed) | yes |
| `pytest services/agent-orchestrator/tests/test/test_f052_campaign_lifecycle.py` | b00b5f6fa | 11:33:25Z | `collected 21 items` … `21 passed in 1.77s`, exit 0 | no (executed) | yes |
| `cargo test -p qa-runner-mcp --test checks_http_response` | b00b5f6fa | 11:34:19Z | exit 0, `"ok": true`, runner `unparsed` (no count line parsed) | no (executed) | yes (green; count from QA receipt) |
| `cargo test -p qa-runner-mcp --test tools_contract` | b00b5f6fa | 11:33:32Z | exit 0, `"ok": true`, runner `unparsed` | no (executed) | yes (green; count from QA receipt) |
| `ai-kit-gate --scope white_box` (all 16 declared commands) | b00b5f6fa | 11:36:14Z | `white_box: true`, `commands: 16`, `failed: []`, exit 0 | no (executed) | yes |

All four commands were accepted as declared manifest entries; merged entries share `input_revision inputs-git:e2ec5d1f…`, and `git diff b00b5f6fa -- services crates apps` is empty, so they ran on the reviewed bytes.

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none blocking | attempt-1 M1 (unrecorded evidence) and M2 (six-key AC-34 oracle) are both closed at b00b5f6fa | — | — |

Notes (non-blocking, for QA): `qa/acceptance-map.json:8` still lists only `test_ac34_status_reports_counts_and_aggregate_verdict` for AC-34 — add `test_ac34_pass_on_a_non_git_build_increments_the_stale_counter`. My full `--scope white_box` run at 11:36:14Z re-certified `white_box: true` (16/16, `failed: []`) after the filtered merges, so the module receipt stands on a full run at this revision.

Verdict rationale: every claim this stage re-ran executed the named test with an oracle that reads the effect (stored rows, exact verdict tables, exact counters), and all four M-013 commands are green at the reviewed revision. M1 and M2 are repaired; nothing remains unsupported or contradicted.
