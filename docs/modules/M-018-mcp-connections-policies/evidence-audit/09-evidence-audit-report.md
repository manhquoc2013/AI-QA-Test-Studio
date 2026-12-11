---
feature-id: M-018
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-11
---
# M-018 — Evidence audit at the release revision `9efbd860e`

**Sampling rule** — every claim that rests on a command was re-run (all three declared M-018 white-box commands); each deciding assertion was read; 10 of 56 map rows name-verified; lint/typecheck/check_layers reused from QA's receipt because this seat holds no runner grant.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "**62 passed, 62 total** in 114.82 s" | qa/07-qa-report-w2.md:19 | F-064/F-065/F-066 suites | pytest count line | every oracle in the three files green | any oracle red | reproduced (25 + 37, two declared commands) |
| C2 | "**4 passed, 4 total** (`tests 4 · pass 4 · fail 0`)" | qa/07-qa-report-w2.md:20 | F-064-AC-7 | four named `node --test` cases ✔ | panel carries routes, seven row fields, per-row `Switch` | a field/route/primitive missing | reproduced |
| C3 | "F-064-AC-5 … **verified** (both halves)" | qa:38; test_mcp_connections.py:430 | F-064-AC-5 | `rejected == ["duplicate_id"]`, `len(list_servers()) == 1`, `len(_spawns(ledger)) == 1` | repeat spec refused before any spawn | merge/leak: pre-fix `registry.rejected == []` | reproduced |
| C4 | "F-064-AC-6 … **verified**" | qa:39; test_mcp_connections.py:455 | F-064-AC-6 | 10 cycles: `restarts == 0` on row **and** `audit_after == audit_before` | a probe restarts nothing, audits nothing | any restart or new `plugin_audit` row | reproduced |
| C5 | "F-064-AC-7 … verified — desktop **source-contract rung** (tab id `tools` wired to the panel …)" | qa:40; apps/desktop-ui/tests/mcp_connections.test.ts:26-58 | F-064-AC-7 | `/id:\s*["']tools["']/`, `/McpConnections/`, `/\/mcp\/connections/`, `/if_revision/`, `row.<7 fields>`, `/<Switch[\s\S]{0,200}ariaLabel=/`, `src/ui` only | opening the tools tab mounts the panel (source: SettingsDialog.tsx:343); rows show name/level/state/tools_count/restarts/reason/last_error + start/stop `Switch` | tab id renamed; a field or the `Switch` dropped | reproduced at the rung (M1: the tab assertion alone is not anchored) |
| C6 | "F-1 … realised: `connection_keys.py:85-91` + `mcp_connections_router.py:210-216` + `runtime.py:195-198`" | security/06-security-review.md; test_mcp_lifecycle.py:192 | F-064-AC-2 | changed digest ⇒ spawn count unchanged, `reason` in the opt-in vocabulary | a caller cannot move the pin by re-sending a manifest | digest read from the body instead of the record | reproduced |
| C7 | "F-4 … `policy.py:238`, `gateway.py:30-39`" (deny-wins, zero-leak) | security/06; test_mcp_policy.py:169,264 | F-065-AC-2/AC-1 | `decision == deny` + rule id; secret absent from body **and** log, maskable precondition asserted | deny wins; literal env value never leaves | allow-wins; placeholder missing or literal leaked | reproduced |
| C8 | "`ruff check app tests` → `All checks passed!`; `npm run typecheck` exit 0; `check_layers: OK — 121 file(s)`" | reviewer/08-review-report.md; qa:24 | process | exit 0 each | lint/type clean | non-zero | corroborated (QA-owned receipt, same revision; not executable in this seat) |
| C9 | "Red then green on the exact oracle: `-k duplicate_id` → 1 failed with `AssertionError: []`" | dev/05-dev-w1-spine.md | F-064-AC-5 | owner counterfactual + `registry.py:158-177` `declared` set checked against the diff | duplicate now refused inside the call | fix reverted | corroborated |
| C10 | "all **56 rows** of `qa/acceptance-map.json` resolve to a test function/name that exists" | qa:30 | map integrity | 10 sampled names exist in their named files (`test_restart_cap_ordinals_and_backoff`, `test_healthz_connections_block`, `test_project_scope_cannot_resurrect_a_revoked_global_opt_in`, `test_persisted_opt_in_resumes_on_boot`, `test_put_manifest_is_not_a_declaration_source`, `test_ten_probe_cycles_keep_restarts_zero`, `test_duplicate_id_is_refused_at_the_registry`, `test_over_capacity_refusal_names_the_third_id`, `test_changed_manifest_requires_new_opt_in`, `test_role_and_run_id_bound_server_side`) | 56 rows resolve | a dangling name | corroborated (sample) |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_mcp_connections.py` | `9efbd860e` (product tree content-identical to HEAD; only `docs/**` dirty) | 2026-12-11T01:51:32Z | `25 passed in 32.19s`, exit 0, runner `pytest` 9.2.0 / Python 3.12.3 | no | yes |
| `pytest services/agent-orchestrator/tests/test/test_mcp_lifecycle.py services/agent-orchestrator/tests/test/test_mcp_policy.py` | `9efbd860e` | 2026-12-11T01:53:00Z | `37 passed in 84.75s (0:01:24)`, exit 0 | no | yes — 25 + 37 = 62 |
| `node --test apps/desktop-ui/tests/mcp_connections.test.ts` | `9efbd860e` | 2026-12-11T01:50:55Z | `tests 4 · suites 0 · pass 4 · fail 0 · skipped 0 · todo 0` (217 ms), exit 0 | no | yes |
| `python -m ruff check app tests`; `npm run typecheck --prefix apps/desktop-ui`; `python scripts/check_layers.py` | `9efbd860e` | QA wave-2 receipt (2026-12-11) | `All checks passed!`; `tsc --noEmit` exit 0; `check_layers: OK — 121 file(s) scanned` | yes (QA owns) | yes |

All three gate runs reported `filtered: true, white_box: null` — a filtered run cannot certify the half, and the module `_evidence.json` still carries `white_box: false` from the 2026-12-10 full run (global half red at M-015/M-012, other lanes' debt).

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | "tab id `tools` **wired to** the panel" (qa:40, brief:43) | `assert.match(dialog, /McpConnections/)` (test:29) is green on an unused import; the wiring exists only in the source (`SettingsDialog.tsx:343`), which this audit read | qa-engineer | next revision: pin `/\{tab === "tools" && <McpConnections \/>\}/`; no product change, so nothing a client observes moves |
| M2 | (integrity watch, no claim) | between `5f57142` and HEAD the lifecycle wait budget rose 30 s → 45 s and gained a failure message; the assertion itself is unchanged | backend-developer | state why the budget rose (load, not correctness) — otherwise keep 30 s |

`assumption:` F-064-AC-7 is accepted at the desktop source-contract rung (`app_shell.test.ts:3-11`), the only rung measurable here (no JSX transform, no browser grant in this seat); a rendered capture needs a seeded orchestrator and a Settings → Tools walk. `risk:` security M18-5/M18-7 (Medium/Low) stay must-fix owed, owner + oracle pending. **Closing at `9efbd860e`:** the four F-064-AC-7 receipts are now written at `evidence-audit/acceptance-receipts.json` (command `node --test apps/desktop-ui/tests/mcp_connections.test.ts`, `pass 4, fail 0, skip 0, todo 0`), which closes the `due_stage` deferral; the audit's own results stand as re-run (25 + 37 = 62 backend passed, 4 desktop passed). Accepted debt with owners: **M1** qa-engineer (tab-wiring assertion, next revision), **M2** backend-developer (state the 30 s → 45 s wait-budget reason); security M18-5/M18-7 stay owed with their owners. Tree identity re-measured at settle: `git status` lists ~180 product files as `M`, yet `git diff --ignore-cr-at-eol --shortstat HEAD -- apps services` is empty — EOL noise only, so content is identical to HEAD `9efbd860e`.
