---
feature-id: M-023/F-080
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-19
---
## Sampling rule
All 7 AC Pass claims, both security-fix closures, both declared M-023 gate commands and the forbidden-path/no-migration claim were audited in full; lint/invariant claims were sampled (reviewer receipt + source read; not declared in `_gates.json`).

## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "F-080-AC-1 \| Pass" — off/absent/empty-catalog = zero delta | qa/07-qa-report-w2.md:96; acceptance-map.json rows 1-6 | AC-1 | `call["system"] == masked_system and call["user"] == masked_user`; `_assert_off_trace` (`mode` off, `before==after==baseline`, `saved==0`); `tokens_used == baseline`; `read_mode` bogus/raising == "off" | adapter payload, trace, charge all unchanged | compression active under off, or delta != 0 | reproduced |
| C2 | "F-080-AC-2 \| Pass" — repeated log fixture >=10k tokens, >=20% saving, 3 metric numbers | qa/07-qa-report-w2.md:97 | AC-2 | `baseline>=10_000`; `after <= 0.80*before`; `saved == before-after > 0`; `estimate_tokens(call payload) == after`; `len(call["user"]) < len(masked_user)` | real token reduction on adapter payload + trace fields | ratio <20%, metrics missing/mismatched, prompt inflated | reproduced |
| C3 | "F-080-AC-3 \| Pass" — lossless, deterministic, marker-safe | qa/07-qa-report-w2.md:98 | AC-3 | `compressed != masked`; `restore(compressed) == masked`; two runs equal; literal `[[CTX:...]]`/escape/adjacent repeats round-trip | byte-exact restoration | any byte lost or non-determinism | reproduced |
| C4 | "F-080-AC-4 \| Pass" — 5 placeholder types preserved, leak-scan 0 raw secret | qa/07-qa-report-w2.md:99 | AC-4 | exact per-type counts and ordered `_TAG_RE.findall`; `_leak_findings == []` (no raw literal, `mask(text)==text`); outbound call + trace blob free of raw/placeholder/prompt excerpt | zero-leak outbound payload and trace | placeholder altered/deduped, raw secret or prompt in payload/trace | reproduced |
| C5 | "F-080-AC-5 \| Pass" + "B1/SR-2 closed: verify() ... rejects unless ... `mask(out)==out` ... ordered tag lists match" | qa/07-qa-report-w2.md:100,151; security/06-security-review.md:16 | AC-5 / SR-2 | precondition `restore(candidate)==orig`, `mask(candidate)!=candidate`, `verify(...) is False`; runtime sends masked originals, trace `event=="compression.failed"`, `outcome=="fallback"`, `tokens_saved==0`, `tokens_charged==baseline` | fail-open fallback + baseline billing | mask-unstable output reaches adapter or billed post-compression | reproduced |
| C6 | "B2/SR-4 closed ... restore(\"a[[CTX:B:0:999999999]]\") and (\"ab[[CTX:B:0:50]]\") raise ValueError" | qa/07-qa-report-w2.md:100; reviewer/08-review-report.md:18 | AC-5 / SR-4 | `pytest.raises(ValueError)` on both hostile markers; `verify(...) is False`; runtime fallback trace + baseline charge | bounded restore, no expansion/hang | hostile marker accepted or crash escapes | reproduced |
| C7 | "F-080-AC-6 \| Pass" — order mask -> compress -> budget; charge on post-compression; M-017 unchanged | qa/07-qa-report-w2.md:101; runtime.py:680-681,751-787,809-832 | AC-6 | spy sees only masked pair; budget test: off raises `budget_exceeded`, lossless passes, `charge == attempt_charge(call payload) == after`; off M-017 fields equal baseline | ordering and charging observable at adapter/records | raw secret to compressor, pre-compression charge, M-017 drift | reproduced |
| C8 | "F-080-AC-7 \| Pass" — enum off\|lossless default off, 422 enum_violation 0 rows, shipped keys, bare app off | qa/07-qa-report-w2.md:102; server.py:112-121 | AC-7 | schema enum/default/secret/restart asserts; 5 invalid PUTs 422 `enum_violation` with `_rows` unchanged; `DEFAULT_SETTING_KEYS == ()`; HTTP PUT lossless shortens next step | settings surface + next-step effect | wrong enum/422/no-op, key dropped from shipped tuple | reproduced |
| C9 | "Oracle suite ... 33 passed"; "Regression ... 76 passed" | qa/07-qa-report-w2.md:36-39 | AC-1..7 | gate runs below, exit 0, skip 0; 26+5 `def test_` (2 parametrized x2 = 33) | green oracle and regression | any failure/skip or absent test | reproduced |
| C10 | "Forbidden paths untouched ... SCHEMA_VERSION = 6 ... no storage module touched" | qa/07-qa-report-w2.md:126-132 | BR-080-5 | `git diff --name-only 03b07b0f5 62d321342 -- <forbidden>` empty; changed product files = 3 | scope invariant | migration/M-017/events edit | reproduced |
| C11 | "`python -m ruff check app tests` -> All checks passed"; "`check_layers: OK — 138 file(s) scanned`" | dev/05-dev-w1-context-memory.md:16; reviewer/08-review-report.md:10 | BR-080-5 | reviewer re-ran on 62d321342 (exit 0); source imports = `re, typing, secret_masker, settings.registry` | lint/layer clean | lint error or layer violation | corroborated |
| C12 | "32 rows ... every row `status: \"pass\"`" | qa/07-qa-report-w2.md:47-49; acceptance-map.json | AC-1..7 | 32 `"ac_id"` rows, 32 `"status": "pass"`; all mapped test names exist and ran in 33-passed gate | full AC coverage | failing/missing map row | reproduced |

## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_context_compression.py services/agent-orchestrator/tests/test/test_compression_zero_leak.py` | 62d321342 (product+tests clean; only docs dirty/untracked) | 2026-12-19T04:07:24.273Z and 04:11:33.071Z | `33 passed in 20.65s`; re-run `33 passed in 24.97s`; exit 0 both; pass 33, fail 0, skip 0, todo 0 | No | Yes |
| `pytest services/agent-orchestrator/tests/test/test_reasoning_runtime.py services/agent-orchestrator/tests/test/test_reasoning_policy.py services/agent-orchestrator/tests/test/test_settings_api.py services/agent-orchestrator/tests/test/test_settings_registry.py services/agent-orchestrator/tests/test/test_gap_runtime_skill_mask.py services/agent-orchestrator/tests/test/test_agent_runtime_contracts.py services/agent-orchestrator/tests/test/test_settings_ui_theme.py` | 62d321342 | 2026-12-19T04:07:41.998Z | `76 passed in 4.08s`; exit 0; pass 76, fail 0, skip 0, todo 0 | No | Yes |
| `git diff --name-only 03b07b0f5 62d321342 -- <forbidden paths>` | 62d321342 | 2026-12-19 | empty output, exit 0 | No | Yes |

## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| — | none | — | — | — |

Notes: filtered `ai-kit-gate --scope white_box --command ...` runs report `white_box: null` / `white_box_certified: false` by design (single-command merge, no reuse); full-half certification is the QA seat's recorded validation receipt at 62d321342 in `_state.md`. A full `ai-kit-gate --scope white_box` sweep at 62d321342 (2026-12-19T04:10:15.307Z) recorded `white_box: false` for environment causes only: `tsc --noEmit -p apps/desktop-ui/tsconfig.json` could not start (`spawn_error: runner not found on PATH: tsc`; fix_hint: environment fault, no code change owed) and the sweep was cut off at command 33 inside unrelated `test_model_providers.py`/`test_model_connection_test.py` (`timed_out: true`, `failed_tests: []`); the M-023 commands lie past that cutoff and were neither run nor contradicted by it. That sweep overwrote the untracked M-023 `_evidence.json` `white_box` to false; re-certification needs the gate owner (QA seat) to put `tsc` on the ai-kit PATH and re-run the full half. No criterion is deferred to this stage. Non-blocking product risks R1 (LLM answer quality on back-references), R3 (no ms-latency target), security L-1 (corrupt deeper-layer row skipped) remain owned by design/backend and do not contradict any claim.
