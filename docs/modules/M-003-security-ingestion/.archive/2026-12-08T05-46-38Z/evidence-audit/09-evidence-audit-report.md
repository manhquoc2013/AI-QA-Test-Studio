---
feature-id: M-003-security-ingestion
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-08
---
## Sampling rule
Every release-critical and security-path claim re-run or read in full (AC-1…AC-7, AC-19, AC-24, the manifest claim); the remaining ACs sampled through the two deciding gate runs plus a name-existence check of 10 mapped oracles.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "`collected 94` → **93 passed, 1 xfailed, 0 skipped**" | `qa/07-qa-report-w2.md:30` | AC-1…AC-23 | the declared command, re-executed by me | 94 executed, 93 pass, 1 xfail, 0 skip, exit 0 | any masker/ingestion assertion regresses | reproduced |
| C2 | "`collected 13` → **12 passed, 1 xfailed**" | `qa/07-qa-report-w2.md:31` | AC-7, AC-19 | `test_test_architect.py` re-executed | 13 executed, 12 pass, 1 xfail | pre-call or retry masking, or replay, breaks | reproduced |
| C3 | ":214 replaced with a holdable benign assertion; `:215` kept" | `qa/07-qa-report-w2.md:59-61,189` | AC-7 | `test_test_architect.py:214` raw-literal `not in`, `:215` placeholder `in`, `:216` "authenticate with" `in` | raw key absent, placeholder present, benign text survives | over-redaction kills `:216`; under-masking kills `:214`/`:215` | reproduced |
| C4 | "AC-7's retry-suffix clause now has a committed oracle" | `qa/07-qa-report-w2.md:64-66` | AC-7 | `:222-239`: `[RETRY]` in, `raw_key not in llm.calls[1]["user"]`, placeholder in | no secret in the retry prompt | the retry suffix stops being masked | reproduced |
| C5 | "retry oracle added, replay test existing — all green" | `qa/07-qa-report-w2.md:106` | AC-7 | `test_runtime_step_key_replays_stored_result:328-329` | `first is second`, `len(llm.calls) == 1` | a replay re-invokes the adapter | reproduced |
| C6 | "`due_stage` re-pointed to `"release"` … discriminating oracle that fails today" (AC-19) | `qa/acceptance-map.json:20`; `qa/07-qa-report-w2.md:71-79` | AC-19 | `:242-247` `xfail(strict=True)` with `:267-270` | xfailed today; XPASS turns the suite red | implemented wrongly it stays xfail (see M2) | reproduced |
| C7 | same treatment for AC-24 | `qa/acceptance-map.json:25`; `qa/07-qa-report-w2.md:177` | AC-24 | `test_ingestion.py:186-225`: `CHECK` in the DDL, out-of-set value never persisted | xfailed today | a CHECK lands covering other columns only | reproduced |
| C8 | "three white_box commands appended by `ai-kit-gate --declare` (tool-written)" | `docs/intel/_gates.json:7-9`; `qa/07-qa-report-w2.md:81-92` | — | the gate executed all three instead of refusing them | manifest gap M4 closed | an entry reverts to undeclared | reproduced |
| C9 | "13 passed / 13", "`check_layers: OK — 32 file(s) scanned`", map "**49 passed, 2 xfailed**" | `qa/07-qa-report-w2.md:30-34` | all | QA receipts; `check_layers.py` is in no manifest and outside my command grant | M-002 regression, import invariants, whole-map battery | a storage regression lands in M-002 | corroborated |
| C10 | "`secret_scan` … exit 0, **failed 0**, 1 medium `gitleaks-unavailable`" | `dev/05-dev-w1-security-ingestion.md:17`; `security/06-security-review.md:12` | F-008 | two seats' `ai-kit verify --scopes secret_scan` runs; my `ai-kit` grant holds query/resolve/describe only | zero credential-assignment findings | a literal credential returns to the sanitizer | corroborated |
| C11 | QA revision `bacbfa297` vs the `_state` receipt `aa37443cc` | `qa/07-qa-report-w2.md:7`; `_state.md:73` | — | `git diff bacbfa297 aa37443cc --stat` → no `services/**` path | identical code bytes on both revisions | a service file changed between them | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` (7 declared entries) | `aa37443cc`, tree dirty (29 doc/ledger paths, no `services/**`) | 2026-12-08T05:31:07.282Z | `white_box: true`, `white_box_reused: true`, `white_box_memo_age_ms: 1448935`; 7/7 exit 0 | yes — memo of the 05:06:58Z run at `bacbfa297`, over a services-identical tree | yes |
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py` (declared `:8`) | `aa37443cc` | 05:31:00.216Z | `collected 94 items` … `93 passed, 1 xfailed in 0.39s` — exit 0, `skip: 0` | no (executed) | yes |
| `pytest services/agent-orchestrator/tests/test_test_architect.py` (declared `:9`) | `aa37443cc` | 05:31:04.445Z | `collected 13 items` … `12 passed, 1 xfailed, 1 warning in 0.36s` — exit 0 | no (executed) | yes |
No `acceptance-receipts.json` written: no criterion is deferred to this stage — AC-19/AC-24 carry `due_stage: "release"`. The warning is the pre-existing `PytestCollectionWarning` on `app/agents/test_architect.py:56`.

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | "`:214` now reads `assert "authenticate with" in sent["system"]`" / ":214 replaced" | `:214` is unchanged (raw-literal `not in`, a trailing comment added); the benign assertion is `:216`. `git diff 139fa9c06 aa37443cc` shows it as an addition, and `git grep -n REDACTED_API_KEY` matches only `:215,:239` | qa-engineer | correct the two line references. Documentation only — no criterion and no observable behaviour changes |
| M2 | AC-19 oracle "when it lands, this test must pass" | the oracle asserts the cap, 2 LLM calls, 2 events and `batch_index [0,1]`; AC-19 also requires `UNBOUND` persistence and exactly-once per case, which no assertion covers, so an XPASS would not prove the whole criterion | M-004 F-013 | widen the oracle when F-013 lands |
| M3 | the AC-19 oracle's `on_progress` parameter | no live spec or design names it (`grep on_progress` over the module = archive hits only; `ba:60` names the event `sop.updated`); `grep max_batches` over `app/` = 0 | M-004 F-013 | fix the parameter name in the design, else the strict xfail can never XPASS |

Journal line: `2026-12-08  evidence(M-003): white-box half green on aa37443cc (7/7, memo reuse from bacbfa297 over a services-identical tree) and both deciding commands re-executed green (93 passed/1 xfailed; 12 passed/1 xfailed); AC-7 oracle is coherent — the placeholder literal occurs only at :215/:239, so :214/:215 do not negate; QA's ":214 replaced" citation is really an addition at :216; AC-19/AC-24 remain Gap at release with strict xfail oracles, AC-19's oracle still under-covers persistence and uses an unspecified on_progress name.`
