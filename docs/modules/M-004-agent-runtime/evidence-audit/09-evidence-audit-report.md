---
feature-id: M-004
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-08
---
# Evidence audit — M-004 Agent Runtime & TestArchitect
Revision `a97f59f88` (= delivery `5b9147493`); dirty only in docs. `git diff --stat 5b9147493..HEAD` over `services/agent-orchestrator/{app,tests}` and `docs/intel/_gates.json` → **empty**; `git diff --stat 54427daf0..HEAD` over `test_secret_masker.py`/`test_ingestion.py` → **empty**. Python 3.12.3 / pytest 9.2.0, cwd = workspace root; all runs went through `ai-kit-gate --scope white_box --command` (filtered: `white_box` records null on pass, never true).
**Sampling rule:** re-ran every claim a release decision rests on (24 AC oracles, D-04 replay, masking, DD-1…DD-4/BR-4, no-framework shape); sampled the supplemental battery by manifest-declaration status only.
## Claim trace
| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "AC-1…AC-24 met (24/24)" | 08-review:47-49; qa/acceptance-map.json | AC-1…24 | each named case asserts its effect (`:410-419` calls==1; `:694-710` failed step → 3 calls; `:628-651` recomputes sha256 and re-derives in a `subprocess` restart) | 41/41 green, 0 skipped, 0 failed | any named case absent, red or tautological | reproduced |
| C2 | "146 passed / 146 total, exit 0" (§1.3) | qa/07-qa-report-w2.md:29,55-68 | AC-1…24 | the union's two declared halves carry the same 146 items | 41 + 105 = 146 green | item count drifts | reproduced (effect); named command undeclared → R1 |
| C3 | "13 passed / 13 total, exit 0" (§1.1) | 07-qa-report-w2.md:28,37-42 | — | declared storage/sop pair | 13/13 green | — | reproduced |
| C4 | "69 passed / 69 total, exit 0" (§1.4 blast radius) | 07-qa-report-w2.md:30,80-86 | changed-behaviour regression | none — command absent from `_gates.json` | not re-runnable by me or a later seat | — | unsupported (no red check exists; recorded as R1, not a blocker) |
| C5 | "both prompt sides reach the adapter masked" (§1 AC-1) | 07-qa-report-w2.md | AC-1 | `:257-296` placeholders present in system+user, raw key/password/JWT/conn-string absent | green | a raw literal reaches `complete()` | reproduced (partial-JWT gap → X3) |
| C6 | "a redelivered step never re-calls the LLM" | dev/05-dev-w1:13; AC-8 | AC-8,11,12 | `:417-419` calls==1, tokens unchanged, one `StepRecord` | green | replay miss, or a failed step cached | reproduced |
| C7 | "T5 Medium CLOSED — `keys.py:87` derives `document:{project_id}:{doc_id}`" | security/06-security-review.md | DD-2 | `:726-744` two projects/same `doc_id` ⇒ distinct keys; same tenant 1 call, 0 extra tokens | green | `project_id` dropped from the supplied-`doc_id` branch | reproduced |
| C8 | "DD-1 refuses `|`, NUL, LF, CR in `doc_id`/`project_id`" | 06-security-review.md | DD-1 | `:712-723` `pytest.raises` per frame char, both builders | green | any frame char accepted | reproduced |
| C9 | "no echoed secret and no 64-hex digest in `StepFailed`" | dev/05-dev-w1 | DD-3,DD-4 | `:747` placeholder in + raw absent; `:764` 64-hex absent, 12 key chars present | green | unmasked collection | reproduced |
| C10 | "retry tail bounded at 500 (measured 504)" | dev/05-dev-w1 | BR-4 | `:778-798` asserts concat > 500 then added ≤ 700 | green | unbounded tail | reproduced |
| C11 | "`check_layers: OK — 33 file(s) scanned`"; "no lint receipt (`ruff` not on PATH)" | 07-qa-report-w2.md:49; 08-review | — | exit 0 + 33 files, two independent seats; both saw `ruff` missing | consistent | — | corroborated (script not in manifest; my shell is read-only-git) |
No criterion is deferred here: `acceptance-map.json` has no `due_stage` row and the module has no `acceptance-receipts.json`.
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test_test_architect.py` | a97f59f88 (docs-only dirty) | 2026-12-08T08:04:29.638Z | "41 passed, 1 warning in 1.83s"; gate `pass:41 fail:0`, exit 0 | no | yes (C1, C5–C10) |
| `pytest services/agent-orchestrator/tests/test/test_secret_masker.py services/agent-orchestrator/tests/test/test_ingestion.py` | a97f59f88 | 2026-12-08T08:04:34.007Z | "105 passed in 0.29s", exit 0 | no | yes (C2 half) |
| `pytest services/agent-orchestrator/tests/test/test_storage.py services/agent-orchestrator/tests/test/test_sop_models.py` | a97f59f88 | 2026-12-08T08:04:39.809Z | gate `pass:13 fail:0`, exit 0 | no | yes (C3) |
| `pytest services/agent-orchestrator/tests/test_test_architect.py` | a97f59f88 | 2026-12-08T08:07:29.291Z | "41 passed, 1 warning in 1.05s"; gate `pass:41 fail:0 skip:0 todo:0`, exit 0 | no | yes — confirmation re-run, green twice |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| R1 | "clears all three **declared** commands" (qa/07-qa-report-w2.md:295-296) | `_gates.json` declares the architect file and the masker+ingestion pair separately; the §1.3 union and the eight-file §1.4 set are declared nowhere. Recommendation for the release note: no test is red and no behaviour is at stake | qa-engineer | `ai-kit-gate --declare white_box "<the eight-file pytest command quoted at qa/07-qa-report-w2.md:82>"`; quote the two declared entries in §1.3, not the union |
| R2 | "69 passed / 69 total" (§1.4) | 69 of the 228 battery items have no manifest entry, so a later seat cannot re-run them (recommendation, not a blocker: nothing is red) | qa-engineer | same declaration as R1, then re-run and re-quote |
| X3 | AC-1 "every raw literal must be gone" (tests/test_test_architect.py:260) | the repaired body dropped the broad `assert "eyJ" not in sent["user"]`; a JWT only partly consumed by `mask()` still passes (the only `eyJ` strings are the fixture, `:269-270`) | qa-engineer | restore a fragment assertion beside the placeholder check |
| X4 | "The excluded AC-1 case (`:214`)" (docs/modules/M-004-agent-runtime/design/00-design-plan.md:42,52; docs/modules/M-004-agent-runtime/dev/05-dev-w1-agent-runtime.md:13) | AC-1 is at `:257`; `:214` is inside the AC-18 batch test | backend-developer | refresh the pointer |
| X5 | T5 "**Medium** … owner …backend-developer-wave-1" (docs/modules/M-004-agent-runtime/security/03-threat-model.md:19,39) | closed by docs/modules/M-004-agent-runtime/security/06-security-review.md; oracle green on this revision | security-auditor | mark T5 closed with a pointer to 06 |
Residual risk: lint unverified (no `ruff` receipt in this environment; gates no AC); the `:`-in-`doc_id` refusal is untested against real M-002 ids, which do not exist here.
