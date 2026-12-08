---
feature-id: M-003-security-ingestion
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Changes-requested
last-updated: 2026-12-08
---
## Sampling rule
All changed behaviour and every security/money path re-run and read in full (AC-1…AC-7, AC-19, AC-24, the two retired xfails); the 7 criteria whose status rests on QA's scratch probe read at their committed oracle; the rest sampled through the three gate runs.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`94 passed` in 0.27s" (masker + ingestion) | `qa/07-qa-report-w2.md:22` | AC-1…AC-24 | declared entry `_gates.json:8`, re-executed by me | 94 executed, 94 pass, 0 skip, 0 xfail, exit 0 | any masker/ingestion assertion regresses | reproduced |
| C2 | "`13 passed` in 0.27s" (`test_test_architect.py`) | `qa/07-qa-report-w2.md:26` | AC-7, AC-19 | declared entry `_gates.json:9`, re-executed by me | 13 executed, 13 pass, exit 0 | pre-call/retry mask, replay or the AC-19 cap breaks | reproduced |
| C3 | "`93 passed` … 0 failed, 0 xfailed" (architect + ingestion) | `qa/07-qa-report-w2.md:21` | all | constituents measured: 13 architect + 80 ingestion | 93 total | a pair-level error hides a skipped item | corroborated |
| C4 | AC-19 "**Covered (new)**" — cap, events, persistence, exactly-once | `qa/07-qa-report-w2.md:94`; `acceptance-map.json:20` | AC-19 | `:261-264` cap/2 calls/2 events; `:158-170` 48 rows UNBOUND, codes unique, `batch_index 0/1/2` in prompts | the full Then, across two oracles in one file | any clause of AC-19 regresses | reproduced |
| C5 | AC-24 "**Covered (new)**" — persisted closed set | `qa/07-qa-report-w2.md:99`; `acceptance-map.json:25` | AC-24 | `test_ingestion.py:199` CHECK in DDL, `:208-217` `'yaml'` refused with 0 rows; `db.py:27-28` holds exactly the eight §4.1 values | out-of-set row cannot persist | a CHECK lands on another column only | reproduced |
| C6 | "No `xfail` marker survives … `grep xfail` → 0 matches" | `qa/07-qa-report-w2.md:31-33` | AC-19, AC-24 | `grep xfail\|pytest.mark.skip tests/` = 0 matches | nothing is masked by a marker | a marker hides a criterion | reproduced |
| C7 | "**24 Covered / 0 Partial / 0 Gap**" | `qa/07-qa-report-w2.md:103-107` | all | AC-17 oracle varies content/index but holds `doc_id` fixed; AC-18 holds `step_name` fixed (`test_ingestion.py:127-143`, every call `"doc-1"`/`"generate_cases"`) | Must-level payload components unasserted | the key payload loses `doc_id`/`step_name` and stays green | unsupported |
| C8 | AC-12 Partial (wave 1) → "Covered" | `qa/07-qa-report-w2.md:87`; `qa/07-qa-report-w1.md:72` | AC-12 | committed oracle pins the 4-member enum; "executable set is exactly two" lives only in probe `ac12_gd1_executable_set_is_exactly_two` | Should-level claim rests on a scratch script | the probe never existed | unsupported |
| C9 | probe reuse "on unchanged bytes" | `qa/07-qa-report-w2.md:143-146` | AC-6, AC-10, AC-16, AC-17, AC-18, AC-20 | `git diff --stat a231d87aa HEAD -- app` = only `test_architect.py`, `db.py` | probe subjects (masker/router/chunker/parsers) byte-identical | a probe subject changed | corroborated |
| C10 | "`2 passed, 93 deselected`" (`-k "max_batches or ac24"`) | dev stage result | AC-19, AC-24 | the pair holds 93 tests total (13 + 80) | 2 selected ⇒ 91 deselected | — | contradicted (M3) |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` (7 declared) | `8e76a3809`, tree dirty (engine/ledger paths only, no `services/**`) | 2026-12-08T05:56:02.739Z | `white_box: true`, `ran: true`, 7/7 exit 0 — 13, 19, 14, **94**, 13 passed; `failed: []` | no (executed) | yes |
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py` | `8e76a3809` | 05:54:55.695Z | `collected 94 items` … `94 passed in 0.27s` — exit 0, `skip: 0`, `todo: 0` | no (executed) | yes |
| `pytest services/agent-orchestrator/tests/test_test_architect.py` | `8e76a3809` | 05:54:50.295Z | `collected 13 items` … `13 passed, 1 warning in 0.27s` — exit 0, no xfail | no (executed) | yes |
No criteria are deferred to this stage, so no `acceptance-receipts.json` entry is owed. QA's `check_layers` (32 files) and the 34-check probe are in no manifest and outside my grant: not re-run, not graded.

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | AC-17/AC-18 Covered | committed oracles hold `doc_id` and `step_name` constant (`test_ingestion.py:128-143`), so the criterion's "any component changes it" is unproven in-repo; the only cover is an undelivered scratch probe | qa-engineer | add `doc_id`- and `step_name`-sensitivity assertions to the two oracles |
| M2 | "24 Covered / 0 Partial / 0 Gap" | for AC-6, AC-10, AC-12, AC-16, AC-17, AC-18, AC-20 the committed oracle is partial; §3's own basis column says so, and the probe (`<scratch>/probe_run.py`) is outside the workspace, so no other seat can reproduce it | qa-engineer | promote the 7 probe checks into `tests/test/`, or restate the tally as 17 Covered + 7 Partial |
| M3 | dev "2 passed, 93 deselected" | the pair holds 93 tests, so at most 91 can be deselected; the two oracles are green (I measured both), the receipt arithmetic cannot come from this tree | backend-developer | restate the receipt with the real deselection count |
| M4 | `MAX_BATCHES` is a "hard ceiling so a stuck model can never loop forever" (`:28`) | `cap = MAX_BATCHES if max_batches is None else max_batches` (`:108`) — a caller cap bypasses it, and `0`/negative silently return `[]`; security R-4, CWE-770, Low | backend-developer | clamp to `MAX_BATCHES` and reject `max_batches < 1` |
| M5 | design `:49`/`:54` "`db.py:25-28` … no CHECK", "AC-24 cannot close inside M-003" | `db.py:27-28` carries the CHECK and AC-24 is green; `:17` likewise says `max_batches` exists nowhere | engineering-solution-designer | refresh the three stale design lines |

Journal line: `2026-12-08  evidence(M-003): white-box half green on 8e76a3809 (7/7 fresh, 94+13 passed, 0 xfailed after the AC-19/AC-24 implementation); AC-19 fully covered across two oracles, AC-24 CHECK holds the eight §4.1 values; refused the "24 Covered" tally — AC-17/AC-18 never vary doc_id/step_name and seven criteria rest on an undelivered scratch probe; max_batches bypasses MAX_BATCHES (Low, CWE-770).`
