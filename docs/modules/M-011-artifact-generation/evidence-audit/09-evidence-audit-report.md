---
feature-id: M-011
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-09
---

## Sampling rule
Two declared gate runs (same command, same revision) re-executed all 50 nodes (30 AC + 10 controls); I read the deciding oracle of the 12 rows below and sampled the rest by name/assert scan.

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "50/50 passed, 0 failed/skipped/xfail" | qa/07-qa-report-w2.md | AC-1..AC-30 | pytest summary over the 8 declared oracle files | exit 0, 50 nodes executed | any node fails, errors or skips | reproduced |
| C2 | "AC-23/24 execute the 50 generated scripts under a stub `playwright.sync_api`" | test_generator_script.py:465,492 | AC-23, AC-24 | `returncode == 0`, then `"1 failed" in combined` after one expectation is mutated | generated tests really run, and a wrong expectation really fails | stub never runs / mutation not caught | reproduced |
| C3 | `test_page_object_output_is_byte_identical_to_golden` | test_generator_script.py:124-148 | AC-20 | `source == GOLDEN` string equality | frozen emitter bytes (also M-006's `"..."` form) | one byte drift | reproduced |
| C4 | "no case without assertions"; 10 flows → ≥50 cases | test_generator_case_schema.py:116,258 | AC-13, AC-17 | `pytest.raises(...)` on an assertion-less case; `len(cases) >= 50`, ≥5/flow | unasserted case rejected, volume met | padding accepted / volume short | reproduced |
| C5 | bound generation has asserts and zero skip | test_generator_script.py:172-186 | AC-22 | `"pytest.skip" not in source` + AST assert count ≥1 | skip-free bound script | a bound script emits a skip | reproduced |
| C6 | generated API test "never contains a raw token" | test_generator_api_test.py:316-342 | AC-30 | `raw_token not in` every file under the artifact root | zero secret leak | one artifact leaks | reproduced |
| C7 | "S1-PO CLOSED" | security/06-security-review.md | S1-PO | `modules == {"playwright"}`, forbidden-name set, hostile literal only as a Constant | hostile crawled value stays inert | pre-fix raw splice emits `__import__` (read at 1c34d7fe4) | reproduced |
| C8 | `test_generated_scripts_import_the_class_their_page_module_declares` | qa/07-qa-report-w2.md; test_generator_script.py:319 | B3 | `klass == pom_codegen.page_object_class(page_name)` | importable generated script | pre-fix slug/class mismatch | reproduced |
| C9 | path containment and mask choke point | test_generator_canonical.py:96,133 | S2, S3 | `pytest.raises(ArtifactPathError)`; every REDACTED token ∈ placeholder family | no escape, no invented mask label | traversal allowed / label drift | reproduced |
| C10 | no LLM on the generator path | test_generator_hook.py:84; test_generator_module_gate.py:147,160 | S4 | `_RaisingRuntime.calls == 0`; monkeypatched `run_step` raises; static import scan | chain completes with no runtime | one AgentRuntime call | reproduced |
| C11 | "the 48 inherited nodes were green ... 48 passed in 37.20s" | qa w2 receipt `run_call_00_Eqnu` | AC-1..30 | earlier QA receipt on the handed-over revision | — | reused receipt; app+tests unchanged since (`git diff --numstat` 0/0) | corroborated |
| C12 | "56/56" regression, check_layers exit 0, map "missing: []" | qa/07-qa-report-w2.md §2 | — | 40 map names all present among the 50 collected nodes (grepped); regression quoted | no M-006 regression from the shared emitter | stale map name / M-006 red | corroborated |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_generator_{canonical,coverage,scenario,case_schema,script,api_test,hook,module_gate}.py` — the `_gates.json` `white_box_scopes.M-011` entry (8 paths, verbatim), re-run as `ai-kit-gate --scope white_box --command <that string>` | a8c2a85d1dbd5e9727d2bbb980dd2d1d8ddc7188 (HEAD; `git status` drift is CRLF-only, `git diff --numstat` empty on app+tests) | 2026-12-09T07:30:42.815Z, then 2026-12-09T07:33:17.418Z | run 1 `<returncode>0` · "50 passed in 25.83s"; run 2 `<returncode>0` · "50 passed in 19.02s" · pass 50 fail 0 skip 0 todo 0 · `white_box: null` (filtered run cannot certify) | no | yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | "the single textual occurrence [of `pytest.skip`] is test_generator_script.py:164" | three textual occurrences: test_generator_script.py:164,186 and test_generator_module_gate.py:130 — all assertions on emitted text; 0 invocations, gate skip=0 | qa-engineer | correct that sentence in qa/07-qa-report-w2.md |
| M2 | Oracle hygiene inside passing nodes | tautologies `assert "REDACTED" not in source or True` (api_test.py:188) and `assert diacritic == diacritic` (script.py:141); dead `dangling` slice (api_test.py:245-246); weak `sum(counts.values()) >= total` (case_schema.py:270) | qa-engineer | delete/replace in a follow-up; each AC's deciding assertion is elsewhere, so no grade changes |
| M3 | "56/56" regression / "check_layers exit 0" | not re-run by me; the three-file form is not a declared manifest command and `check_layers` is absent from `_gates.json`; re-running M-006's entry would overwrite that module's recorded `white_box` | qa-engineer | cite the declared M-006 white-box entry or declare the regression command; non-deciding — the shared-emitter delta is covered by reproduced AC-20 |

Verdict basis: 12 of 12 claims reproduced or corroborated, none contradicted; M1–M3 are documentation/oracle-hygiene recommendations that change no AC outcome.
