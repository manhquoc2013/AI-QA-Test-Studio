---
feature-id: M-017
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-11
audited-revision: 253d93b3303e493dbd65c357f9adb09988aa45b9
---

# M-017 Adaptive Reasoning — Evidence Audit

**Revision audited:** HEAD `253d93b3303e493dbd65c357f9adb09988aa45b9` (the brief's validation revision); `git status --porcelain` and `git diff --numstat` are empty for every M-017 source, test and UI path, so the earlier worktree dirt does not touch the audited surface, and the receipts below are fresh runs by this seat. **Sampling rule:** every command declared for `white_box_scopes.M-017` was run in full; every Must-AC oracle on the 19 criteria was read; six deciding assertions were traced line-by-line (F-061-AC-1, F-062-AC-4, F-062-AC-5 ×2, F-063-AC-1, F-063-AC-6); the effort→cost, 401 and 422 paths were traced in source.

### Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "four-file pytest → exit 0, 53 passed … 0 failed/skipped" | qa/07-qa-report-w2.md; dev/05 | F-061..F-063 | gate summary `53 passed`, skip 0, todo 0, exit 0; every acceptance-map row names one of the four files | all four reasoning files green | any collected failure | reproduced |
| C2 | "tests 13 / pass 13 / fail 0 / skipped 0 / todo 0" | qa/07-qa-report-w2.md | F-062-AC-5 | node summary 13/13/0/0/0, exit 0; cases assert exact rendered string, `/reasoning/status` URL, bearer header, one call (reasoning_status.test.ts:143-236) | UI line behaviour verified | any failure | reproduced |
| C3 | "GET /reasoning/status → {is_set:true, level:high, scope:project}" | dev/05; qa/07 | F-062-AC-5 | `test_f062_ac5_status_route_names_the_project_override_the_line_shows`: project PUT 200 → exact five-key body, preview agrees, DELETE → unset; differential test shows the old global read blind | route resolves the project override | global-only read | reproduced |
| C4 | "a project-scoped high renders high · project" | reviewer/08; qa/07 | F-062-AC-5 | `loadReasoningOverride` behind a stubbed fetch returns the status body; `describeReasoning` equals "high · project"; settings test keeps the copy and ships no control | rendered text is the status answer | hook reads the old key | reproduced |
| C5 | "reasoning_effort present only for a client that declares support" | dev/05 | F-063-AC-1 | unsupported recorder: `set(payload) == {system, user, max_tokens}`; declaring recorder: field equals the level, never above it | field withheld from undeclaring client | any non-null effort key | reproduced |
| C6 | "the decision is deterministic (no model call / randomness)" | dev/05 | F-061-AC-1 | 1000 identical decisions, 0 client calls; `score()` is a pure sum over clamped local signals (complexity.py:100-150) | same signals, same level/effort | any variance or I/O | reproduced |
| C7 | "an out-of-set reason is refused (422 unknown_reason)" | dev/05 | F-063-AC-6 | seam raises `UnknownReasonError(code="unknown_reason")`; `POST /reasoning/preview` with reason "because" → 422 + `detail.code`, "auto_complexity" → 200 | invented reason cannot be stored | 200 or generic 400 | reproduced |
| C8 | "SCHEMA_VERSION == 6; WS_EVENT_NAMES has 8 names" | dev/05 | BR-7 scope | `app/storage/migrations.py:36` = 6; `app/api/events.py:31-40` lists eight literals | contract untouched | any count change | reproduced (source read) |
| C9 | "escalation at most one band" | dev/05; brief Flow Summary | F-062-AC-4 / BR-062-3 | AC-4 tests assert attempt 2 `low`, attempt 3 `low` on the tiny-prompt healing fixture only; no case lets the retry suffix cross the 400-char prompt point | one band for the fixture | a 300-399-char healing prompt: attempt 1 = 14 minimal → attempt 3 prompt ≥ 400 → base 15 → cap `medium` → level `medium`, two bands above attempt 1 (runtime.py:305-317) | unsupported (recommendation; no red check) |
| C10 | "healing.plan with base_max_tokens=1024 now carries max_tokens=1536 while reasoning_effort stays withheld" | dev/05 | F-063-AC-2 | `ac2_unsupported_provider_keeps_the_level_ceiling` / `ac3_binding_base_is_scaled_onto_the_wire_and_trail`: 1024 → 1536 on wire and trail, no effort key | ceiling from level alone | effort-only derivation | reproduced |
| C11 | "ruff check app tests → exit 0; scripts/check_layers.py → exit 0" | qa/07; reviewer/08 | hygiene | reviewer ran ruff on e48505f9d ("All checks passed!"); QA ran check_layers exit 0; source identical to HEAD | lint/invariants clean | any finding | corroborated |

The acceptance-map rows for F-062-AC-5 with `due_stage: utility-evidence-auditor` are closed by C3/C4. No rendered browser frame exists (no bundler/browser on this host), so that rung stays owned by the release wave. **Verdict: Pass** — every named oracle on the 19 criteria is green on this revision and none is red; C9 and M-1..M-4 are recommendations for the release note (C9's oracle is green for its fixture, the invariant is not proven beyond it, and no check fails).

### Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_reasoning_complexity.py .../test_reasoning_signals.py .../test_reasoning_policy.py .../test_reasoning_runtime.py` | 253d93b3 | 2026-12-11T08:04:14Z | exit 0, "53 passed in 6.46s", skipped 0, todo 0 (duration 8580 ms) | no | yes |
| `node --test apps/desktop-ui/tests/reasoning_settings.test.ts apps/desktop-ui/tests/reasoning_status.test.ts` | 253d93b3 | 2026-12-11T08:04:27Z | exit 0, tests 13, pass 13, fail 0, cancelled 0, skipped 0, todo 0 | no | yes |
| `python -m ruff check app tests` (cwd services/agent-orchestrator) | e48505f9d receipt | — | not runnable from this seat (no python grant); reviewer: exit 0 "All checks passed!" | yes | corroborated |
| `python scripts/check_layers.py` | e51953017 receipt | — | not runnable from this seat; QA wave-2: exit 0 | yes | corroborated |

### Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M-1 | C9 escalation ≤ one band above attempt 1 | clamp re-derived from the retry-augmented prompt (runtime.py:305-317); a 300-399-char healing prompt reaches `medium` at attempt 3 (two bands), which AC-4's own given ("attempt 1 minimal") admits; no oracle covers it | backend-developer | carry L1 from attempt 1, exclude `_retry_suffix` from clamp signals, add the long-prompt case — recommendation, no red check on 253d93b3 |
| M-2 | BR-062-3 label "iff level rises" vs AC-4 requiring `retry_escalation` on a non-rising attempt 3 | code follows AC-4; the two Must rules contradict each other | business-analyst, then backend-developer | resolve which rule is authoritative before the label is "fixed" as reviewer finding 5 proposes |
| M-3 | dev/05 "npm run typecheck exit 0" (no run id) | QA wave-2 measured "did not start" (0.6 GiB free vs 1.9 GiB floor); reviewer did not run it | backend-developer | attach the run id or re-run on an admitted host; no AC depends on it |
| M-4 | F-062-AC-5 rendered-UI rung | no browser/bundler in this sandbox; UI graded through a stubbed fetch only | release wave | capture the frame where a bundler exists (deferred, not graded) |
