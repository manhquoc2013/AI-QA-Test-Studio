---
feature-id: M-010
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09
---

# M-010 Page Analysis & SiteModel — Evidence Audit (revision 3e1b47044)

Audited revision `3e1b4704481dffff4dd15f60d529052ce36b3232` (HEAD; the brief's validation revision). `git diff --stat 1a02fd603 3e1b47044 -- services/agent-orchestrator/app` is empty and no code/test file is dirty, so committed bytes are delivered bytes; the doc tree carries peers' in-flight edits (`qa/07-qa-report-w2.md`, `reviewer/08-review-report.md`, `security/06-security-review.md`, `_state.md`), read as current. **UNRECORDED_EVIDENCE stays closed**: `docs/intel/_gates.json:11` declares the seven-file command and `_evidence.json:124-137` records it (41/0/0, exit 0, `2026-12-09T03:58:23.264Z`). I executed the half myself: filtered at `04:03:08.445Z` (41/0/0) and unfiltered `--scope white_box` at `04:03:43.419Z` → `white_box: true`, 12 commands, `"failed": []`.

**Sampling rule** — all gate-recorded M-010 receipts, the one code delta of this revision (F-030 AC-3 oracle) and both reworked oracles (F-030 AC-2, F-032 AC-4) audited; the remaining AC rows cross-checked statically.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | gate command for 7 files → `"pass": 41, "fail": 0, "skip": 0`, exit 0 | `_evidence.json:124-137`; qa w2:3 | F-030..F-035 AC-1..5 + adapter | 41 nodes executed green | 7+6+5+5+5+5=33 in-file + 8 adapter = 41 (my count) | a node red/uncollected | reproduced |
| C2 | "`white_box: true`", 12-command full run, `"failed": []`, `full_run: true` | `_evidence.json:2,182-186` (03:56:32.858Z) | all | whole half green, incl. `cargo test -p qa-supervisor --test supervisor_lifecycle` (M-007) | M-007's red is gone; my unfiltered run reproduced it | any entry `ok:false` | reproduced |
| C3 | "33 passed / 33", "35 passed / 35", "5 passed / 5", "5 passed, 16 deselected / 21" | qa w2:9-12 (`run_call_00_R5zB1j…`, `_fJhOav…`, `_1OFpY6…`, `_GwcIiZ…`) | all | test seat's fresh runs at 3e1b47044, zero skips | four receipts, all green | a red or a skip line | corroborated |
| C4 | AC-3 repaired: "`runner.calls == 3` → `<= 3`"; "`attempts == 3` kept … `elapsed < 5.0` kept" | qa w2:16-20; `test_mcp_binding_adapter.py:105-120` | F-030-AC-3 | `attempts==3`, `elapsed<5.0`, `calls<=3`; green in my run | criterion still pinned by attempts + wall-clock | attempts≠3 or elapsed≥5 s | reproduced (oracle weakened) |
| C5 | zero skips in every M-010 run | qa w2:14 | all | `skip: 0` in every summary | no skipped/todo node | a skipped node | reproduced |
| C6 | AC-2: stub raises `TimeoutError`, "3 attempts, `attempts==3`", no respawn | `test_mcp_binding.py:256-278` | F-030-AC-2 | `len(calls)==3`, `attempts==3`, `restarts==0` | deterministic, no wall-clock edge | retry removed → `calls==1`; respawn → `restarts==1` | reproduced |
| C7 | AC-4: "`stable` is earned by re-resolution, not granted when no reload snapshot is supplied" | `test_explorer_element_model.py` AC-4 | F-032-AC-4 | positive resolves → stable; negative: field absent from reload ⇒ `not any(stable)` | `_ReloadIndex.resolves` gates stability (`element_model.py:219-226,246-252`) | impl ignoring `reload_nodes` → `stable=True` (line 224) → red | reproduced |
| C8 | "33 rows over those 30 (F-030 AC-4/AC-5 and F-033 AC-1 have two nodes)" | qa w2:24; `acceptance-map.json` | map integrity | 33 rows, 30 distinct `ac_id`, those three doubled | 30/30 Must ACs mapped to executed nodes | a fourth duplicate or unmapped AC | corroborated |
| C9 | "`git diff --stat … -- services/agent-orchestrator/app` produced no output" | reviewer 08 | all | my run over `1a02fd603..3e1b47044` — empty | delivered app bytes unchanged since first review | any app edit | corroborated |
| C10 | attr rung keyed on the accessible name | reviewer 08 | F-032 | `_by_attr.get((attr_key, name), [])`, `element_model.py:251` | no false stable on label/testid/id | keyed on locator value | corroborated |
| C11 | T1 SSRF crawl (CWE-918); T5 deadline blocks (CWE-833); T6 uncapped volume (CWE-770) | security 06 | F-031/F-030 | scheme+netloc only; `_lock` acquired in close/restart; frontier uncapped | all three still open, Medium | allowlist + post-redirect, timeout-guarded lock, frontier cap | corroborated |
| C12 | no production caller composes crawl→model→capture→graph→store | reviewer 08 | — | `build_element_model` has no caller under `app/` | seam unexercised | a caller appears | corroborated |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box` (unfiltered, certifying) | 3e1b47044 (+ this report's edit) | `2026-12-09T04:03:43.419Z` | `white_box: true`, 12 commands, `"failed": []`; M-010 entry `"pass": 41, "fail": 0`, 4903 ms; `cargo test -p qa-supervisor --test supervisor_lifecycle` exit 0 | no | yes |
| `ai-kit-gate --scope white_box --command "pytest …test_mcp_binding.py …/browser/test_mcp_binding_adapter.py"` | 3e1b47044 | `2026-12-09T04:03:08.445Z`, 5368 ms | `============================= 41 passed in 4.65s ==============================`; `"pass": 41, "fail": 0, "skip": 0`, exit 0, `filtered: true` | no | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| A1 | AC-3 "three attempts" proven by `calls == 3` | The bound is now `calls <= 3`; per-attempt delivery is no longer proven (a run with 3 attempts and 2 delivered calls passes). `attempts == 3` and `elapsed < 5 s` still make the node red for a non-retrying or unbounded adapter, so the AC holds; the report states the loss openly (w2:20). | qa-engineer | Optional strengthening: count the call before the stub takes its lock → strict `calls == 3` without wall-clock margin |

Recommendation (non-blocking): `_evidence.json` keeps `black_box: false` with `"gates": {}` — no acceptance-scope command exists for M-010, so release certification needs one; my filtered run cannot certify the half by design, but the unfiltered run I executed at this revision does (`white_box: true`); T1/T5/T6 stay open with owner engineering-backend-developer-wave-1.
