---
feature-id: M-013
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09T11:44:00Z
---

# 09 — Evidence Audit: M-013 Execution & Healing

**Revision:** `b00b5f6fa6a712597f986880065ba03535f326ec` = HEAD. `git diff --stat HEAD -- services crates apps` is empty; only docs/`_evidence.json` are uncommitted, so every run below executed the reviewed bytes. Re-audit after the rollback of the archived 11:36:54Z copy; nothing is carried from it.

**Sampling rule:** every AC-29..AC-54 claim on a changed, security or money-free integrity path re-read at its deciding assertion (10 oracle bodies read in full, rest sampled against QA's AC map); 2 verifier commands executed by this seat (83 and 21 passed); the full-scope gate run is reported as reused.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "every recorded `white_box: true` … backed by commands that name its acceptance files" | `_evidence.json` M-013 + F-045/046/047/052/053 | all | `_gates.json:15` declares the 7 M-013 files, `:16-17` both cargo targets, `:18` f052 alone; each receipt lists 16 commands incl. these, `failed: []` | receipts cite M-013 tests, not other modules' | any receipt omitted the module's files or listed another module's | reproduced |
| C2 | "83 passed" for the 7 M-013 files | `qa/07-qa-report-w2.md` §R1 | AC-29..54 | this seat's executed run: `83 passed in 9.43s`, pass 83, fail 0, skip 0 | all 83 collected and green | any red/skipped, or a collected 0 | reproduced |
| C3 | "21 passed" for `test_f052_campaign_lifecycle.py` | `qa/07-qa-report-w2.md` §3 | AC-29..35 | this seat's own filtered run: pass 21, fail 0, skip 0 | file green including the new stale test | file red or the new test absent | reproduced |
| C4 | AC-34 "seven counters … `{pass,fail,blocked,indeterminate,unknown,stale,missing}`" | `test_f052_campaign_lifecycle.py:326-337` | AC-34 | exact `set(counts)` then exact dict with `stale` | a sixth-key regression fails the set assert | `status()` dropped or renamed a counter | reproduced |
| C5 | "`test_ac34_pass_on_a_non_git_build_increments_the_stale_counter`" | `test_f052…py:349-364` | AC-34 | `counts["stale"] == 1` observed, verdict PASS | counter is observed, not merely emitted | the increment removed from `service.status` | reproduced |
| C6 | cargo "7 passed; 0 failed" / "9 passed; 0 failed" | `qa/07-qa-report-w2.md` §R10-R11 | AC-38..41 | gate exit 0, runner `unparsed`; source has exactly 7 `#[test]` (checks_http_response.rs) and 9 (tools_contract.rs) | targets compile and all tests pass | any test red, or 0 collected | corroborated |
| C7 | "No assertion was weakened" | `git diff 17bcbde02 HEAD -- …test_f052…py` | AC-34 | six per-key asserts replaced by 7-key set + exact dict, plus a new test; no `skip` added, suite skip 0 | oracle strengthened, not relaxed | an assert loosened or test skipped | corroborated |
| C8 | "`white_box: true`, 16/16 commands, `failed: []`" | gate diagnostics @ 11:43:18Z and `_evidence.json` @ 11:36:14Z | release | 16 commands, none failed, exit 0 | full declared half green on this revision | any declared command red at that run | corroborated |
| C9 | AC-42 "cả 50 case chạy thật"; AC-46 product failure never healed; AC-53 "20 of 50" | `test_f045…py:138,340`; `test_f047_optimizer.py:140` | AC-42,46,53 | rows asserted with `exit_code`/hashed manifest and FAIL=5,UNKNOWN=45,PASS=0; heal provider `calls == []` and 0 patches; every non-PASS selected, union covers 50 | real child processes and stored rows | a fixture answered for the product, or a product FAIL healed | reproduced |
| C10 | AC-51 bundle has 4 kinds with hash+size; AC-52 report opens offline; AC-54 tamper ⇒ incomplete | `test_f047_evidence_v2.py:57,87,131` | AC-51,52,54 | recomputed `sha256(data)`; no `http(s)://`/`//` and every relative asset exists; tampered trace ⇒ `incomplete` | byte-level checks on files on disk | a remote URL, a stale hash, or tamper accepted | reproduced |
| C11 | AC-41 "tools contract oracle was not rewritten" | `test_f053_frozen_oracle.py:40-48` | AC-41 | 7 tools unchanged, `run_tests.required == [command, timeout_sec]`, pinned names count 1 | additive surface only | `checks` made required or `tools_contract.rs` edited | reproduced |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `ai-kit-gate --scope white_box --module M-013` | b00b5f6fa | 11:43:18Z | `✅ OK`, `white_box: true`, `commands: 16`, `failed: []`, exit 0, `white_box_reused: true`, memo 96964 ms | reused (tool-reported; memo from a run this seat did not start, 27.7 s old at first call) | yes |
| `ai-kit-gate --scope white_box --command "pytest …test_f052_campaign_lifecycle.py"` | b00b5f6fa | 11:42:18Z | `✅ OK`, pass 21, fail 0, skip 0, todo 0, duration 2282 ms, exit 0; `white_box: null` (filtered run cannot certify) | no (executed by this seat) | yes |
| `ai-kit-gate --scope white_box --command "pytest …test_f045… test_f046… test_f047_optimizer… test_f047_evidence_v2… test_f052… test_f053_verdict_rules… test_f053_frozen_oracle…"` | b00b5f6fa | 11:44:08Z | `83 passed in 9.43s`, exit 0, skip 0; `white_box: null` (filtered) | no (executed by this seat) | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none blocking | attempt-1 M1 (undeclared evidence) is closed by `_gates.json:15-18`; M2 (six-key AC-34 oracle) is closed by the 7-key set+dict and the observed `stale` test | — | — |

Notes (non-blocking): (a) the cargo runner is `unparsed`, so 7/9 pass counts rest on QA's receipt — exit 0 plus exact `#[test]` counts reconcile; owner `qa-engineer` may add a parseable target if counts must be gate-read. (b) `qa/acceptance-map.json` still names only `test_ac34_status_…` for AC-34; QA already flags this in §3, same green file, so no criterion is exposed. (c) `qa/07-qa-report-w2.md` was being rewritten by a parallel qa-engineer session (WO-11) during this audit; quoted text is the 11:40Z version, substance unchanged.
