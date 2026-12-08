---
feature-id: M-003-security-ingestion
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-08
---
## Sampling rule
Both former blockers' fixes and every changed assertion re-read line by line and re-executed; the security path (AC-1…AC-7) and the committed oracle additions (AC-6, AC-10, AC-12, AC-16, AC-17, AC-18, AC-20) audited in full; unchanged ACs (AC-13/14/15/21/22/23) sampled through the green runs.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "**`105 passed`** in 0.30s — 0 failed, 0 xfailed, 0 skipped (was 94 before the 11 added items)" | `qa/07-qa-report-w2.md:55` | AC-1…AC-24 | declared entry `_gates.json:8`, re-executed by me | `collected 105 items` … `105 passed`, `todo: 0` | any masker/ingestion assertion regresses | reproduced |
| C2 | "`13 passed`, 1 pre-existing `PytestCollectionWarning`" | `qa/07-qa-report-w2.md:57` | AC-7, AC-19 | declared entry `_gates.json:9`, re-executed by me | 13 pass, warning at `app/agents/test_architect.py:56` | mask/replay/AC-19 cap breaks | reproduced |
| C3 | "`:186` `batch_key("doc-2",…) != k1` … `:189` recomputes `sha256("doc-1|batch|0|nội dung A")`" | `qa/07-qa-report-w2.md:17-19` | AC-17 | `test_ingestion.py:186-189` — doc_id sensitivity + exact documented payload | the criterion's payload, not just stability | doc_id leaves the payload and stays green | reproduced |
| C4 | "`:199-202` … `step_key(bk,0,"validate_cases") != …` and recomputes `sha256(f"{bk}|step|0|generate_cases")`" | `qa/07-qa-report-w2.md:20-22` | AC-18 | `test_ingestion.py:199-202` | step_name sensitivity + exact payload | step_name leaves the payload | reproduced |
| C5 | "every one of the seven now has an in-repo committed assertion; the scratch probe is no longer cited" | `qa/07-qa-report-w2.md:24-43` | AC-6, AC-10, AC-12, AC-16, AC-20 | AC-6 `test_secret_masker.py:137-158` (7 keys, case/space, scalars, containers); AC-10 `:55-67` (phase + `.mode is mode`); AC-12 `:36-43` (`accepted == {CHAT_QUICK_CASE, DOC_INGEST_AND_GENERATE}`); AC-16 `:145-175` (10-case table + 1…300 invariants); AC-20 `:211-225` (byte-for-byte markdown) | each previously probe-only clause is asserted in-repo | any of the seven loses its clause | reproduced |
| C6 | "**Tally: 24 Covered / 0 Partial / 0 Gap**, every row on a committed oracle" | `qa/07-qa-report-w2.md:98`; `qa/acceptance-map.json` | all | 24 map selectors resolve to committed tests (`test_plan_batches_boundary_values` at `:150`) | no criterion rests on an undelivered artifact | a selector names a missing test | reproduced |
| C7 | "AC-19 and AC-24 remain green from the previous round" | `qa/07-qa-report-w2.md:98-99` | AC-19, AC-24 | `test_test_architect.py:261-264` + `:158-170`; `test_ingestion.py:265,278-287`; `db.py:27-28` eight §4.1 values | cap/events/persistence; closed set enforced | either criterion regresses | reproduced |
| C8 | rework edits are additive — no earlier assertion weakened | diff `8e76a3809..255eac4a0` | AC-1…AC-7 | `git diff` on both oracle files: insertions only, no deleted assertion | prior oracles unchanged in force | an earlier expectation is loosened | reproduced |
| C9 | "`check_layers: OK — 32 file(s)`", M-002 "`13 passed`" | `qa/07-qa-report-w2.md:58-60` | — | QA receipts; `check_layers.py` is in no manifest and outside my command grant | import invariants, storage regression | a layer violation or storage regression lands | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` (7 declared) | `255eac4a0`; `git status --porcelain -- services` empty | 2026-12-08T06:07:20.114Z | `white_box: true`, `ran: true`, 7/7 exit 0 — 13, 19, 14, **105**, 13; `failed: []`; half-certification memo 329581 ms | memo (330 s); both deciding commands executed 06:06:37/06:06:41 and re-confirmed 06:07:15Z | yes |
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py` | `255eac4a0` | 06:06:37.313Z | `collected 105 items` … `105 passed in 0.33s` — exit 0, `skip: 0`, `todo: 0` | no (executed) | yes |
| `pytest services/agent-orchestrator/tests/test_test_architect.py` | `255eac4a0` | 06:06:41.621Z | `collected 13 items` … `13 passed, 1 warning in 0.29s` — exit 0 | no (executed) | yes |
No criterion is deferred to this stage, so no `acceptance-receipts.json` entry is owed.

## Mismatches
No open blocker: both `Changes-requested` findings are closed (C3/C4/C5). Residual items, none of them a criterion failure, routed to their owners:
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| R1 | dev "`2 passed, 93 deselected`" | the pair holds 93 tests (80 ingestion + 13 architect), so at most 91 can be deselected; both oracles are green | backend-developer | restate the receipt with the real count |
| R2 | `MAX_BATCHES` is a "hard ceiling so a stuck model can never loop forever" (`app/agents/test_architect.py:28`) | `:108` `cap = MAX_BATCHES if max_batches is None else max_batches` — a caller cap bypasses it; `0`/negative silently return `[]` (security R-4, Low) | backend-developer (M-004 F-013) | clamp to `MAX_BATCHES`, reject `max_batches < 1` |
| R3 | design `:17/:49/:54` describe `max_batches`/`on_progress`/the CHECK as absent | the tree carries all three | engineering-solution-designer | refresh the three design lines |
| R4 | AC-10 "no pipeline work started"; AC-19 event `cases` | the first is asserted by argument only (QA discloses, `:32-33`); the second is not asserted (QA F-2) | qa-engineer (F-2 → M-004 F-013) | pin `cases` in the M-004 oracle; keep the no-work clause source-verified |

Journal line: `2026-12-08  evidence(M-003): re-audit on 255eac4a0 closes both prior blockers — AC-17/AC-18 now vary doc_id/step_name and recompute the documented sha256 payloads, and all seven probe-only criteria have committed in-repo assertions with the scratch probe retired; white-box 7/7 exit 0 (105 + 13 passed, 0 skipped/xfailed) re-executed at 06:06Z over a clean services tree; edits additive, no assertion weakened; "24 Covered / 0 Partial / 0 Gap" supported. Open advisories: dev receipt arithmetic, max_batches vs MAX_BATCHES (Low), stale design rows.`
