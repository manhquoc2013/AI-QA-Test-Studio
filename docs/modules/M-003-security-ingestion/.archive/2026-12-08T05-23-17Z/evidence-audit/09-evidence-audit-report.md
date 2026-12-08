---
feature-id: M-003-security-ingestion
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-08
---
## Sampling rule
All 3 criteria previously deferred to this stage re-graded on the current tree; both changed oracle files read whole; the other 21 entries re-checked through the three gate runs, including one full white-box run.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`collected 94 items` → **93 passed, 1 xfailed, 0 skipped**" | `qa/07-qa-report-w2.md:28` | AC-1…23 | the same declared command re-run by me | 94 executed, 93 pass, 1 xfailed, 0 fail | any assertion in the two oracle files regresses | reproduced |
| C2 | "`collected 13 items` → **12 passed, 1 xfailed**" | `qa/07-qa-report-w2.md:29` | AC-7, AC-19 | same, `test_test_architect.py` | 13 executed, 12 pass, 1 xfailed | the pre-call or retry mask stops masking | reproduced |
| C3 | ":214 now reads `assert "authenticate with" in sent["system"]` … retry-suffix clause now has a committed oracle" | `qa/07-qa-report-w2.md:54-63` | AC-7 | `test_test_architect.py:214-219,229-239` | benign text survives masking; raw key absent from the retry prompt; placeholder present | over-redaction kills `:214`/`:216`; under-masking on retry kills `:238` | reproduced |
| C4 | "Criterion recorded **Gap**, not Partial … `due_stage` re-pointed … to `"release"`" | `qa/07-qa-report-w2.md:175`; `qa/acceptance-map.json:20` | AC-19 | `test_generate_from_document_stops_at_max_batches_and_emits_progress` (xfail strict) | stops at 2 batches, 2 LLM calls, one event per batch, `batch_index` [0,1] | implemented wrongly it stays xfail; implemented right it XPASSes strict and goes red until the marker is deleted | reproduced |
| C5 | "AC-24 … `due_stage` `"release"` + strict xfail oracle" | `qa/07-qa-report-w2.md:168`; `qa/acceptance-map.json:25` | AC-24 | `test_ac24_persisted_source_type_enforces_closed_set` (xfail strict) | the DDL carries a CHECK and an out-of-set `source_type` never reaches persistence | a CHECK lands that does not cover `source_type` → `leaked == 0` fails | reproduced |
| C6 | the three commands are now declared white-box entries | `docs/intel/_gates.json` (+3) | — | the gate executed the runs instead of refusing them | the module's own suite is gated at last | an entry reverts to undeclared | reproduced |
| C7 | "13 passed / 13", "`check_layers: OK — 32 file(s) scanned`", map "**49 passed, 2 xfailed**" | `qa/07-qa-report-w2.md:30-32` | all | QA receipts | M-002 regression, import invariants, whole-map battery | the regression pair re-ran green here too; `check_layers` and the map battery were not re-run | corroborated |
| C8 | "`would_pass: true`, `blocking_findings: []`" | `qa/07-qa-report-w2.md` §1 | — | gate preview | the two `release` deferrals are machine-accepted | this seat holds no `verify` verb (`query/resolve/describe` only), so the preview stays the owner's receipt | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` (all 7 declared entries) | `bacbfa2978c7a6c86aa01be88df4600cc645bacb` | 2026-12-08T05:06:58.349Z | `white_box: true`, 7/7 commands exit 0; `13 passed`, `19 passed`, `14 passed`, `93 passed, 1 xfailed`, `12 passed, 1 xfailed`; cargo check + supervisor suite exit 0 | no | yes — this certifies the half |
| `pytest …/test_secret_masker.py …/test_ingestion.py` (declared) | `bacbfa297` | 2026-12-08T05:06:34.842Z | `collected 94 items` … `93 passed, 1 xfailed in 0.40s` — exit 0, 93 pass / 0 fail / 0 skip | no | yes |
| `pytest …/test_test_architect.py` (declared) | `bacbfa297` | 2026-12-08T05:06:38.473Z | `collected 13 items` … `12 passed, 1 xfailed, 1 warning in 0.38s` — exit 0, 12 pass / 0 fail / 0 skip | no | yes |
No `acceptance-receipts.json` written: no criterion is deferred to this stage any more — both moved to `release`. The lone warning is `PytestCollectionWarning` at `app/agents/test_architect.py:56` (`class TestArchitect:` has `__init__` at `:59`); pre-existing, not a failure.

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | previous revision of this report: ":214 and :215 assert opposite membership of the same placeholder — AC-7's oracle is red by construction" | **retracted.** The renderer collapses a raw key literal and the placeholder to one tag; `git grep -n REDACTED_API_KEY` matches only `:215` and `:239`, never `:214`, and the executed run is green. The finding was an artifact of tool-output redaction, not a defective oracle | this seat | corrected here; no owner action owed |
| M2 | `on_progress` — the parameter that carries the per-batch progress event | no spec names it; `design/00-design-plan.md:17` fixes only `max_batches` (≥ 2 for a >40-case document, which the oracle uses) | M-004 F-013 (design owner) | adopt `max_batches`/`on_progress`, or re-point the oracle when F-013 lands, so the strict xfail can turn XPASS |
Journal line: `2026-12-08  evidence(M-003) r2: prior AC-7 "red oracle" retracted — tool-output redaction collapsed the raw-key literal and the placeholder into one tag; full white-box gate green on bacbfa297 (white_box: true, 7/7); AC-19 and AC-24 recorded Gap at release with strict-xfail oracles; the three commands are now declared in _gates.json.`
