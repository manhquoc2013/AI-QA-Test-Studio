---
feature-id: M-010
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09
---

# M-010 Page Analysis & SiteModel — Evidence Audit (re-audit, revision d1ed1fc2b)

Audited revision `d1ed1fc2b840d8ae17af1b19c5d935913806c463` (HEAD = the brief's validation revision); `git status --porcelain -- docs/intel/_gates.json docs/modules/M-010-page-analysis/_evidence.json docs/modules/M-010-page-analysis/_features services/agent-orchestrator/tests` is empty (only untracked `docs/intel/_intake/**` ledger files and two `_state.md` backups sit outside delivery paths). **UNRECORDED_EVIDENCE is closed**: `docs/intel/_gates.json:11` (commit `fb9305849`) declares the seven-file M-010 command and `_evidence.json:124-134` carries the gate's own `pass 41 / fail 0 / skip 0 / todo 0`, `exit_code 0`, `at 2026-12-09T03:51:25.326Z`, `input_revision inputs-git:9fa372b0…`, committed in `30f75c82e` — the same receipt the merge added at `03:51:04.709Z`. I re-ran the deciding suite myself through the gate's filtered `--command` merge (the brief names it acceptable): `2026-12-09T03:55:39.721Z`, `41 passed in 4.90s`, `"pass": 41, "fail": 0, "skip": 0`, exit 0, `filtered: true, white_box: null` — an execution independent of the test seat's `03:51:04.709Z` receipt. That merge refreshed only `at`/`duration_ms`/`input_revision` (now `inputs-git:897302d6…`) in the seven M-010 `_evidence.json` files; `white_box` stays `false`.

**Sampling rule** — every gate-recorded M-010 command receipt plus both reworked oracles (F-030 AC-2, F-032 AC-4) audited; the remaining AC rows cross-checked statically by node count and name resolution.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | gate entry `"pass": 41, "fail": 0, "skip": 0`, `exit_code 0` for the seven-file command | `_evidence.json:124-134`; qa w2:11 | F-030..F-035 AC-1..5 + adapter | 41 nodes executed green | 41 = 7+6+5+5+5+5 file nodes + 8 adapter nodes (my static count) | a node uncollected/red — count ≠ 41 | corroborated |
| C2 | `"pass": 27` fixtures entry, exit 0, `03:51:18Z` | `_evidence.json:206-210`; qa w2:12 | F-031..F-035 fixture level | five fixture files green | all M-010 pytest entries `ok: true` | a fixture suite dropped | corroborated |
| C3 | `5` passed, exit 0, `03:51:25Z` (F-027) | `_evidence.json`; qa w2:13 | F-027 (M-009) | 5 nodes in `test_f027_project_lifecycle.py` | entry present and ok | file absent → 0 collected | corroborated |
| C4 | "`white_box` is `false` for M-010 without any M-010 test failing" | qa w2:25 | all | failed list holds one command only: `cargo test -p qa-supervisor --test supervisor_lifecycle`, exit 101, 4 passed/2 failed | 11 commands, 1 red, owner M-007 | a pytest entry in `failed` | corroborated |
| C5 | "No `pytest.skip/xfail`" in the six files | qa w2:14 | all | grep finds only docstring statements, no marker | `skip: 0` in both runs | a real skip marker | reproduced |
| C6 | "the stub raises `TimeoutError` deterministically … 3 attempts, `McpCallTimeout.attempts==3`" + no respawn | qa w1:211; `test_mcp_binding.py:262-278` | F-030-AC-2 | `len(calls)==3`, `attempts==3`, `runner.restarts==0`; stub raises per call | deterministic, no wall-clock edge | retry loop removed → `calls==1`; respawn on timeout → `restarts==1` | reproduced |
| C7 | "`stable` is earned by re-resolution, not granted when no reload snapshot is supplied" | qa w2:17; `test_explorer_element_model.py` AC-4 | F-032-AC-4 | positive: reload snapshot resolves → stable+unique; negative control: field absent from reload snapshot ⇒ `not any(stable)` | `resolves()` gates stability (`element_model.py:219-226,246-252`) | impl ignoring `reload_nodes` → `stable=True` (line 224) → negative assertion red | reproduced |
| C8 | "33 rows are 30 AC ids with three doubled: F-030-AC-4, F-030-AC-5, F-033-AC-1" | qa w2:19 | map integrity | `acceptance-map.json` 33 rows, 30 distinct `ac_id`, those three twice | 30/30 Must criteria mapped | a fourth duplicate or an unmapped AC | corroborated |
| C9 | "`git diff --stat 1a02fd60 67aec2cd -- …/app` is empty" | reviewer 08 | all | my run: only the two oracle test files differ across `1a02fd603..d1ed1fc2b` under `app`+`tests` → app empty | delivered app bytes unchanged | any app edit in the delta | corroborated |
| C10 | attr rungs keyed on the accessible name | reviewer 08 | F-032 | `_by_attr.get((attr_key, name), [])` at `element_model.py:251` | no false-positive stable on label/testid/id | lookup keyed on locator value | corroborated |
| C11 | T1: crawl accepts any http(s) host and never re-validates the post-redirect URL | security 06 | F-031 | scheme+netloc check only; `navigate` returns `data['url']` unvalidated | SSRF reachable (Medium, open) | host allowlist + post-redirect check | corroborated |
| C12 | no production caller composes crawl→model→capture→graph→store | reviewer 08 | — | `build_element_model` has no caller under `app/` | seam unexercised | a caller appears | corroborated |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --command "pytest …/test_mcp_binding.py …/test_explorer_site_model_store.py …/browser/test_mcp_binding_adapter.py"` | d1ed1fc2b + this report edit (`inputs-git:897302d6…`) | `2026-12-09T03:55:39.721Z`, 5871 ms | `============================= 41 passed in 4.90s ==============================`; `"pass": 41, "fail": 0, "skip": 0`, exit 0 | no | yes |
| same command, test-seat receipt | d1ed1fc2b (`inputs-git:9fa372b0…`) | `2026-12-09T03:51:04.709Z` | `"pass": 41, "fail": 0, "skip": 0` (`_evidence.json:124-134`) | yes | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none open | every material M-010 claim resolves to a gate receipt or to code read at HEAD; UNRECORDED_EVIDENCE, C7 and C8 are closed | — | — |

Recommendation (non-blocking): qa w2:15 still says "`_gates.json` is modified in the working tree" — it is committed at `fb9305849`, owner qa-engineer for the wording. Risk carried out of scope: `_evidence.json` records `black_box: false` with `"gates": {}` — no acceptance-scope command is declared for M-010, so release certification will need one; a filtered run cannot certify the white-box half by design, so validation still needs the unfiltered `--scope white_box`, whose only red is M-007's `supervisor_lifecycle`; T1 SSRF (C11) stays open with owner engineering-backend-developer-wave-1.
