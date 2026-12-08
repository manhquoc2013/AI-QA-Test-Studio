---
feature-id: M-003
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-08
---

# Evidence audit — M-003 Security & Document Ingestion

**Sampling rule:** every claim a Pass or release decision rests on was re-run or read at its assertion; carried AC-1…AC-5 rows were sampled by file-green only (their test bytes are unchanged since the accepted revision).

## Claim trace

| ID | Claim (verbatim) | Source | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "105 passed, 0 skipped" — `python -m pytest tests/test/test_secret_masker.py tests/test/test_ingestion.py -q` | qa/07-qa-report-w2.md:47 | AC-1…6, 8…18, 20…24 | pytest summary, exit 0 | 105 passed, 0 skipped, 0 todo | any oracle red or a new skip | reproduced |
| C2 | "13 passed" — `pytest tests/test_test_architect.py` | w2:51 | AC-7, AC-19 | same | 13 passed, 0 skipped | red/skip | reproduced |
| C3 | "All 24 selectors in `qa/acceptance-map.json` resolve and executed green" | w2:80 | 24/24 | each mapped `test_name` exists in the three green files (`acceptance-map.json:2-25`) | 24 selectors, none skipped | a mapped name absent or skipped | reproduced |
| C4 | "AC-17 …AC-18 … varies `doc_id` and `step_name` and recomputes the sha256" | w2 §1/§3 | AC-17, AC-18 | `test_ingestion.py:186` doc_id→different digest; `:188-189` recompute over `sha256("{doc_id}\|batch\|0\|ab")`; `:200-202` step_name + recompute | digest changes with each component | an oracle accepting a constant/echoed digest | reproduced |
| C5 | "AC-6, AC-10, AC-12, AC-16, AC-20 … committed assertions" | w2 §1 | AC-6,10,12,16,20 | `test_secret_masker.py:145-158`; `test_ingestion.py:43, 65-66, 162-175, 211-225` | assertions fail if the effect regresses | a probe with no assert | reproduced |
| C6 | "no earlier assertion weakened; the only removed lines are the old single-parameter parametrize arguments" | reviewer 08 | all | `git diff 8e76a3809 255eac4a0 -- tests/` = additions + two decorator lines | no `-assert` line in the diff | a softened/removed assert | reproduced |
| C7 | "AC-24 `:265` CHECK in DDL, `:278-287` out-of-set row refused; eight §4.1 values" | w2:108 | AC-24 | `db.py:27-28` values == `MASTER_SPECIFICATION.md:169` (8, incl. no `csv`); `'yaml'` insert must raise `IntegrityError` (`queue.py:30-33` re-raises synchronously) or leave 0 rows | out-of-set row refused | CHECK dropped → `leaked==1` | reproduced |
| C8 | "R-4 fix: `max_batches < 1` raises `ValueError` (:109); cap `min(max_batches, MAX_BATCHES)` (:113)" | w2 §2a | AC-19 | source read only — no oracle exercises clamp-above-ceiling or `<1` | lowerable, not raisable | reverting `:113` to `max_batches` | corroborated |
| C9 | "`git diff --stat 255eac4a0 HEAD -- services/agent-orchestrator` → `test_architect.py \| 12 +++++++-----`" | w2:68 | — | my `git diff --stat` | 1 file, +7/−5; service tree clean at HEAD | any second changed file | corroborated |
| C10 | "`check_layers: OK — 32 file(s) scanned`"; storage "13 passed" | w2:58-60 | — | not declared in `docs/intel/_gates.json`; outside my command grant | QA receipt only | — | corroborated |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py` (`_gates.json:8`) | 29726fa7a, `git status` clean under `services/` | 06:26:31Z | `exit_code: 0`, `passed: 105`, `skipped: 0`, `todo: 0` | no (fresh) | yes |
| `pytest services/agent-orchestrator/tests/test_test_architect.py` (`_gates.json:9`) | same | 06:26:35Z | `exit_code: 0`, `passed: 13`, `skipped: 0`, `todo: 0`, 1 warning | no (fresh) | yes |
| `ai-kit-gate --scope white_box` (all 7 declared commands) | 29726fa7a | 06:28:07Z | `white_box: true`, `commands: 7`, `failed: []`; cargo check + supervisor 0; pytest 13 / 19 / 14 / 105 / 13, all `skip: 0`, `fail: 0` | no (fresh; supersedes the 06:07:20Z 255eac4a0 receipt) | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | "AC-19's oracle passes `max_batches=2`, so it still observes the cap/stop/progress clauses on the clamped implementation" | true, but the oracle cannot tell clamp from replace — `max_batches=2` yields cap 2 under both; R-4 has no counterfactual and no `ValueError` case | M-004 F-013 (test file owner, backend-developer) | add `max_batches=99` → 5 calls/`MAX_BATCHES` and `max_batches=0` → `ValueError` |
| M2 | "the current 13/80 split" (w2:47) | `test_ingestion.py` executes 91 items; the split is 13/91 (105 total) | qa-engineer | correct the arithmetic on the next re-emission; no behaviour claim changes |

No criterion is deferred to this stage (`acceptance-map.json` carries no `due_stage`), so no acceptance receipt was written.
