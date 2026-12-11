---
feature-id: M-018
stage: utility-evidence-auditor
agent: evidence-auditor
verdict: Pass
last-updated: 2026-12-11
---
# M-018 — Evidence audit at `7caab3035`

**Sampling rule** — all three declared M-018 white-box commands re-run by this seat; every deciding assertion for the five judged criteria read; 15 of 55 map rows name-checked (all 15 resolve); lint/typecheck/check_layers reused from the QA/reviewer receipts because this seat holds no runner grant.

## Claim trace

| ID | Claim (verbatim) | Source artifact | AC | Deciding assertion | Observable effect | Would fail if | Grade |
|---|---|---|---|---|---|---|---|
| C1 | "**62 passed in 115.26s (0:01:55)**" | qa/07-qa-report-w2.md:28 | F-064/F-065/F-066 suites | pytest count line, no skips in the file set | every oracle in the three files green | any oracle red or skipped | reproduced (25 + 37, two declared commands) |
| C2 | "`tests 4 · pass 4 · fail 0 · skipped 0 · todo 0`" | qa:29 | F-064-AC-7 | four named `node --test` cases ✔ | panel carries routes, seven row fields, per-row `Switch` | a field/route/primitive missing | reproduced |
| C3 | "F-064-AC-5 … **verified — both halves**" | qa:53; test_mcp_connections.py:430 | F-064-AC-5 | `rejected == [{"id":"MCP-X","decision":"duplicate_id"}]`, `len(list_servers()) == 1`, `len(_spawns(ledger)) == 1`; cap row names `MCP-C` | a repeat spec is refused before any spawn; the third enabled id stays `declared` | merge/leak — pre-fix `registry.rejected == []` | reproduced |
| C4 | "F-064-AC-6 … **verified — both halves**" | qa:54; test_mcp_connections.py:455 | F-064-AC-6 | 10 cycles: `restarts == 0` on the row **and** `/healthz`; `audit_after == audit_before`, 0 `restart` rows | a probe restarts nothing and writes no audit row | any restart or new `plugin_audit` row | reproduced |
| C5 | "F-064-AC-7 … verified at the **desktop source-contract rung**" | qa:55; mcp_connections.test.ts:26-58 | F-064-AC-7 | `/id:\s*["']tools["']/`, `/McpConnections/`, `/\/mcp\/connections/`, `/if_revision/`, `row.<7 fields>`, `/<Switch[\s\S]{0,200}ariaLabel=/` | opening `tools` mounts the panel (source: `SettingsDialog.tsx:343`, read here) with every named field + control | tab id renamed; a field or `Switch` dropped | reproduced at the rung (M1) |
| C6 | "F-1 … F-5 realised: `runtime.py:188-201` gate `enabled ∧ digest == record`" | security/06-security-review.md:16-21 | F-064-AC-2, F-065-AC-2/AC-7 | `test_changed_manifest_requires_new_opt_in:192` (`reason == "opt_in_required"`, `manifest_changed` in `rejected`, 0 new spawns); `test_deny_wins_and_names_the_rule:169`; `test_simulate_preview_masked:264`; `test_role_and_run_id_bound_server_side:146` | caller cannot move the pin; deny beats allow; literal key absent from body **and** log | digest read from the body; allow-wins; raw key echoed | reproduced |
| C7 | "Product code is byte-identical to that revision: `git diff --numstat 9efbd860e..HEAD …` → empty" | reviewer/08-review-report.md:15 | revision identity | my `git diff --name-only 9efbd860e 7caab3035 -- services apps` → empty; worktree vs HEAD → EOL-only `M` noise | the 9efbd860e receipts describe these bytes | any content delta | corroborated |
| C8 | "All **55 rows** resolve" | qa:76 | map integrity | 15/55 names sampled, each found as `def test_…` in the file the row names | every sampled row resolves | a dangling test name | corroborated (sample) |
| C9 | "Red then green on the exact oracle: `-k duplicate_id` → 1 failed with `AssertionError: []`" | dev/05-dev-w1-spine.md:16 | F-064-AC-5 | owner receipt + `registry.py:161-174` call-local `declared` guard read at HEAD (inside the `6b1f1218e..7caab3035` diff, +10/−4; `9efbd860e..HEAD` empty) | the fix is the cause named by the review | fix reverted | corroborated (owner counterfactual, not re-run by me) |
| C10 | "`All checks passed!`; `tsc --noEmit` exit 0; `check_layers: OK — 121 file(s)`" | reviewer:12-14; qa:32-33 | process | exit 0 each on `7caab3035` | lint/type clean | non-zero | corroborated (QA/reviewer receipts; no runner grant here) |

## Re-runs

| Command | Revision | Time | Result summary (verbatim) | Reused? | Matches claim? |
|---|---|---|---|---|---|
| `pytest services/agent-orchestrator/tests/test/test_mcp_connections.py` | `7caab3035` (product tree content-identical; HEAD `git rev-parse`) | 2026-12-11T02:17:27Z | `============================= 25 passed in 30.56s =============================` (summary: pass 25, fail 0, skip 0), exit 0 | no | yes |
| `node --test apps/desktop-ui/tests/mcp_connections.test.ts` | `7caab3035` | 2026-12-11T02:17:31Z | `ℹ tests 4 · pass 4 · fail 0 · skipped 0 · todo 0 · duration_ms 176.863`, exit 0 | no | yes |
| `pytest services/agent-orchestrator/tests/test/test_mcp_lifecycle.py services/agent-orchestrator/tests/test/test_mcp_policy.py` | `7caab3035` | 2026-12-11T02:18:58Z | `======================== 37 passed in 83.60s (0:01:23) ========================`, exit 0 | no | yes — 25 + 37 = 62 |
| ruff / typecheck / check_layers | `7caab3035` | QA w2 + reviewer receipts (2026-12-11) | `All checks passed!`; `No violations found.`; `check_layers: OK — 121 file(s) scanned` | yes | yes |

## Mismatches

| ID | Claim | Reality | Owner | Required fix |
|---|---|---|---|---|
| M1 | "tab id `tools` **wired to** the panel" (qa:55) | `assert.match(dialog, /McpConnections/)` (test:29) is green on an unused import; the wiring exists only in the source (`SettingsDialog.tsx:343`), which I read | qa-engineer | next revision: pin `/\{tab === "tools" && <McpConnections \/>\}/`; no product change, so no client-observable effect moves |
| M2 | (integrity watch) lifecycle wait `timeout=45.0` at `test_mcp_lifecycle.py:393` | no stated reason for the 30 s → 45 s budget; the assertion is unchanged | backend-developer | state why the budget rose (load, not correctness) or restore 30 s |
| M3 | reviewer cites "frontend receipt … (`node --test` **3/3**, exit 0)" (reviewer:15) | the mapped file holds 4 cases; QA's receipt and my run both record 4/4 | code-reviewer | cite the 4/4 receipt; no product change |
`note:` **No criterion is deferred to this stage** at `7caab3035` — the map carries no `due_stage` and QA grades 21 verified / 0 deferred — so no acceptance receipt is owed; the prior receipts are archived under `.archive/2026-12-11T01-55-09Z/evidence-audit/`. `note:` the module `_evidence.json` still records `white_box: false` from the 2026-12-10 full run (global half red at other lanes' R1/R2); my three filtered runs report `white_box: null` and cannot certify the half.
`assumption:` F-064-AC-7 is accepted at the desktop source-contract rung (no JSX transform, no browser grant in this seat); a rendered capture needs a seeded orchestrator and a Settings → Tools walk. `risk:` security N-1/N-2/N-3 must-fix items stay open and their three closure oracles are **absent** from the tree (owner backend-wave-2; N-4 qa-wave-2), reviewer F1 `tool` alias stays open (backend-dev w2 + BA), and `test_health_transition_emits_nothing` flaked at `6b1f1218e` — green in my single run does not retire the flag (owner qa-engineer, repeat run).
`note:` tree identity at settle: `git status` lists most product files as `M` yet `git diff --ignore-space-at-eol --numstat HEAD -- apps services` printed no rows — EOL noise only, so content is identical to HEAD `7caab3035be7d894d5442b2193dfb26e1d10ba45`; only `docs/` (this module plus other lanes) and the `_evidence.json` merge writes are dirty.
