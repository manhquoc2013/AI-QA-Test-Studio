---
feature-id: M-016-model-connections
stage: evidence-audit
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-10T10:52Z
---
# M-016 — Evidence audit @0cbd5d6945e69a29e50d3357033f807cbe88d80f
**Sampling rule:** every security/data-integrity claim (TM-1..TM-5, both review blockers) audited in full; ruff/check_layers not runnable in this seat (no python grant) → corroborated only.
Workspace: `git diff --numstat --ignore-all-space` empty (CRLF noise only); `git diff 1101cab97..0cbd5d694 -- …/app` empty — product code at QA-w2's receipt equals the audited revision, tests only +234/−1.
## Claim trace
| ID | Claim (verbatim) | Source | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "69 passed / 45.88 s after 8 new cases landed" | qa/07-qa-report-w2.md | F-056/57/59/60 | my gate run of the declared 5-file command | 69 passed, 0 fail, 0 skip | any of the 69 reds | reproduced |
| C2 | "Frozen `tests/test/api/` suite: 18 passed" | qa/07-qa-report-w2.md | F-026 regression | per-file declared M-009 commands | 10+5+3 = 18 passed | any api oracle reds | reproduced |
| C3 | "401 with zero SQL statements across the subtree" | 06-security-review.md | TM-1 | `test_model_providers.py:331-359` — `set_trace_callback`, then `assert statements == []` + `www-authenticate: Bearer` | zero SQL on 6 `/models` routes × 2 bad-header shapes | any statement runs pre-auth | reproduced |
| C4 | "TM-2 … 422 … 0 rows and 0 audit" | 06-security-review.md | TM-2 | `test_model_providers.py:365-402` — 3 credential shapes → 422, `rows()==0`, `audit_rows()==0`, `scan_db().clean` | no row, no audit, no echo | a shape slips through or is stored | reproduced |
| C5 | "no bearer across a redirect" — probe, factory client, injected opener | 06-security-review.md | TM-3 | `test_model_connection_test.py:440-459`, `:462-491`, `:494-512` — `target.hits == 0`, `hop.hits == 1`, raise 302 | one hop only, key never replayed | second hop receives the key | reproduced |
| C6 | "/healthz never resolves a secret" | 06-security-review.md | TM-4 | `test_llm_factory.py:346-366` — spy raises if called, `assert calls == []` | zero resolution on read | any `resolve_secret` call | reproduced |
| C7 | "keyring ImportError → ModelNotConfigured" | 06-security-review.md | TM-5 | `:280-310` — `_backend` raises ImportError, `pytest.raises(ModelNotConfigured)`, role/provider/scheme named | typed config answer, no secret | raw ImportError escapes | reproduced |
| C8 | "scoped ETag CAS" (blocker 1) | 08-review-report.md | F-059-AC-7 | `test_model_bindings.py:416-447` — GET rev `0`/etag `"0"` → PUT `if_revision=0` → 200 rev 1 | no 409 on the published cursor | GET publishes the global revision | reproduced |
| C9 | "ladder reads" (blocker 2) | 08-review-report.md | F-057-AC-7 | `test_model_providers.py:408-435` — global provider listed at project scope, `revision == 0`, probe 200 `code != not_found` | inherited row visible and probeable | 404/not_found at project scope | reproduced |
| C10 | "no weakened oracle" | 08-review-report.md | — | `git diff c1aed5285..0cbd5d694` on the 4 files | +234/−1; sole deletion is `_Endpoint.__init__` gaining `delay` | an assertion relaxed or removed | corroborated |
| C11 | "Both M-004 files are green again" (N-1) | 05-dev-w1 | TM3 seam | declared `test_test_architect.py` + 8-file batch incl. `test_agent_runtime_contracts.py` | 41 passed; 69 passed | seam regression | reproduced |
| C12 | "`ruff check app tests` → All checks passed"; "check_layers → exit 0" | 05-dev-w1 / 08-review-report | lint | two seats, same revision (app dir byte-identical) | exit 0 both | lint/invariant violation | corroborated |
## Re-runs
| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| gate `--scope white_box --command '<5-file pytest>'` (M-016) | 0cbd5d694 | 10:48:59Z | `69 passed in 45.33s`, exit 0, `collected 69 items` | no | yes |
| gate `--module M-016 --scope white_box` (full, re-certify) | 0cbd5d694 | 10:49:13Z | pass 69/0/0 (memo 128 s) | yes | yes |
| gate `--module M-009 --scope white_box` (3 api files) | 0cbd5d694 | 10:50:12Z | `10 passed in 0.99s`; `5 passed in 0.82s`; `3 passed in 0.83s` | no | yes (18) |
| gate `--module M-004 --scope white_box` | 0cbd5d694 | 10:50:48Z | `41 passed`; `69 passed`; + 3 reds outside M-016 — M3 | no | partial |
## Mismatches
| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | 18-case suite as one command | not declared; each file is declared under `white_box_scopes.M-009` (I ran those → 18 passed) | qa-engineer | add to `white_box_scopes.M-016`: `pytest …/tests/test/api/test_ws_bridge.py …/test_f026_oracle_gaps.py …/test_f026_hardening.py` |
| M2 | N-1 command `tests/test/test_test_architect.py` | no such path; file is `tests/test_test_architect.py` (manifest line 9) | backend-developer | quote the manifest path in the receipt |
| M3 | side effect of my M-004 run | 3 global commands red — `sqlite3.OperationalError: no such table: main.projects` at `app/storage/migrations.py:366` (`_APP_SETTINGS_V6`), `1 failed, 40 passed in 5.78s`; M-004 `_evidence.json` now `white_box: false` | owner of `app/storage/migrations.py` | fix the v0/v1/v2→v6 ladder ordering, then re-run `--module M-004 --scope white_box` |
## Release notes (not failures)
- `Low` TM-2 residual: refused-code is a two-value tolerance (`code in ("secret_literal","invalid_secret_ref")`), so a mask-clean header string can reach `secret_ref → 422` rather than being refused on shape; bounded because `Provider.headers` is validated-but-unsent.
- `Low` TM-3 residual: an in-process `urllib.request.urlopen` replacement routes to the redirect-following adapter; only the injected `opener=` seam (C5) is guarded.
- Recommendation (non-blocking): add a scoped-DELETE case to the CAS oracle family; today only PUT proves the scoped cursor.
