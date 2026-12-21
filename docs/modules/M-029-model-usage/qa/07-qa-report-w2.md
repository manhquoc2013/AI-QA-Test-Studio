---
module: M-029
feature-name: Model Usage & Cost Control
stage: engineering-qa-engineer-wave-2
verdict: Changes-requested
date: 2026-12-21
revision: 897af933fb80f3e7124d666a7c2306f1710261bd
source-revision: 897af933fb80f3e7124d666a7c2306f1710261bd
criteria: 18
passed: 18
failed: 0
security_closure_passed: 2
security_closure_failed: 1
---

# QA Wave 2 Validation Report — M-029 "Model Usage & Cost Control"

## Verdict

**Changes-requested.** One security closure gate assigned to QA wave 2 is red on
revision `897af933fb80f3e7124d666a7c2306f1710261bd` (HEAD, "chore(candidate): M-029
validation candidate"):

- **SEC-M029-C1 (design control, threat model line 30/40) — RED.** The runtime run-level
  budget gate (`_check_usage_budget` for `usage.budget.max_tokens_per_run` /
  `usage.budget.max_cost_usd_per_run`) runs only once, before the prompt attempt
  (`app/agents/runtime.py:1107`). Inside `AgentRuntime._complete_with_tools`, tool rounds
  only call `_charge_tool_round` (`runtime.py:814-836`), which checks only the profile
  token budget (`self._budget`) and **not** `usage.budget.*`. A tool-loop step therefore
  bypasses the frozen F-097 AC-9/AC-10 run cap on round 2 and on the final chat
  (`runtime.py:809-811`), and round 1's `tool_defs` charge (`runtime.py:750-753`) is also
  outside the gate. This contradicts design line 30 ("before every adapter call (prompt
  attempt and each tool round...)").

Cross-reference: the parallel security review (`security/06-security-review.md`) reaches
the same verdict and records SEC-M029-C1 as a Medium blocker, plus SEC-M029-C2 (two
`INT64_MAX`-clamped rows make `SUM()` overflow in `spent_totals`/`summary` → 500 and
fail-open `_usage_spent` fallback; my SEC-M029-01 oracle covers the single-row case) and
SEC-M029-C3 (cap read at global scope only); the code review
(`reviewer/08-review-report.md`) records the same tool-round bypass as B2 and B1/B3/B4.

Everything else is green: all **18 acceptance-map rows** executed and passed on this
revision; **SEC-M029-01** and **SEC-M029-02** closure oracles pass (clamp remediation);
the 11 pin-updated regression files pass (108/108); ruff and `check_layers` pass; no new
runtime dependency; opt-in back-compat/golden behaviour unchanged. QA did not edit
production source; the only changes are the 4 new SEC closure oracles in the three
QA-owned oracle files, `qa/acceptance-map.json` evidence and this report.

## Environment and commands

- Validation revision: `897af933fb80f3e7124d666a7c2306f1710261bd` (HEAD; working tree diff
  on `services/agent-orchestrator/app` empty — `git status --porcelain -- services/agent-orchestrator/app`
  produced no output).
- Python 3.12.3, pytest, cwd `services/agent-orchestrator` for pytest/ruff; cwd repo root
  for `check_layers.py`. No network/model calls (scripted `urllib.request.urlopen`).

| # | Command | Receipt | Result |
|---|---|---|---|
| 1 | `python -m pytest tests/test/test_usage_migration_v8.py tests/test/test_usage_ledger.py tests/test/test_pricing_catalog.py tests/test/test_budget_guard.py tests/test/test_provider_circuit.py -q` (pre-edit baseline, cwd `services/agent-orchestrator`) | reused from dev session `ses_86ff81e1...` (3 min earlier, no writes since); 5.35s | **74 passed / 74**, exit 0 |
| 2 | Same 5 oracle files after adding the 4 SEC-M029 closure oracles | `run_call_00_Ng5SCsPh5JHZYCI5k91i6350` | **76 passed, 2 failed / 78**, exit 1 — the 2 failures are the new SEC-M029-C1 tool-loop oracles |
| 3 | `pytest tests/test/test_budget_guard.py -k sec_m029_c1 -q` (subset of #2) | included in #2 | 2 failed: `test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop`, `test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds` — `Failed: DID NOT RAISE BudgetExceeded` |
| 4 | `pytest tests/test/test_usage_ledger.py tests/test/test_provider_circuit.py tests/test/test_budget_guard.py -k sec_m029 -q` (first SEC run; SEC-02 had a state-string typo in QA's own test) | `run_call_00_5233Efn8osVHh70wQkHR2985` | 1 passed, 3 failed / 4 |
| 5 | `pytest tests/test/test_provider_circuit.py -k sec_m029_02 -q` (after fixing `"OPEN"`→`"open"` in QA's test) | `run_call_00_4DFlm9JbyJ8KL74HhBvR4597` | **1 passed**, exit 0 |
| 6 | `python -m pytest tests/test/test_migration_ladder_projects.py tests/test/test_agent_profiles.py tests/test/test_active_scan_adapter.py tests/test/test_mcp_policy.py tests/test/test_prompt_templates.py tests/test/test_scan_scope_opt_in.py tests/test/test_target_adapter_core.py tests/test/test_target_mobile_evidence.py tests/test/test_vision_grounding_guard.py tests/test/test_vision_policy_budget.py tests/test/test_context_compression.py -q` (cwd `services/agent-orchestrator`) | `run_call_00_DhPdSNFeMROPACpVCGWm4901` | **108 passed / 108**, 59.31s, exit 0 |
| 7 | `python -m ruff check app tests` (cwd `services/agent-orchestrator`) | shell exit 0 | `All checks passed!` |
| 8 | `python scripts/check_layers.py` (cwd repo root) | shell exit 0 | `check_layers: OK — 186 file(s) scanned, imports clean` |

Command #2 detail: the 74 original acceptance oracle tests, SEC-M029-01 closure oracle and
SEC-M029-02 closure oracle all pass; the 2 failures are the two new SEC-M029-C1 closure
oracles in `tests/test/test_budget_guard.py`.

## Acceptance map (18 rows)

`qa/acceptance-map.json`: all 18 rows (`F-096-AC-1`..`F-098-AC-18`) verified against real
run evidence on revision `897af933f`. Every mapped `test_name` passed in receipt
`run_call_00_Ng5SCsPh5JHZYCI5k91i6350` (the two failures in that receipt are the new
SEC-M029-C1 closure oracles, not any mapped oracle). All 18 rows keep `status: pass` with
the wave-2 receipt added to `evidence` (prior wave-1 receipt retained as history).
Mapped oracle tests by feature: F-096 AC-1..AC-6 (`test_usage_migration_v8.py`,
`test_usage_ledger.py`), F-097 AC-7..AC-12 (`test_pricing_catalog.py`,
`test_budget_guard.py`), F-098 AC-13..AC-18 (`test_provider_circuit.py`).

## Opt-in back-compat / golden / dependencies

- **AC-6** (`test_ac6_default_contract_surface_unchanged_and_golden_payload_zero_diff`,
  `test_ac6_legacy_runtime_without_settings_never_touches_the_ledger`) and **AC-12**
  (`test_ac12_null_budget_defaults_keep_baseline_behaviour_and_add_no_schema`) passed in
  `run_call_00_Ng5...`: golden payload diff 0 (`temperature 0.0`, `model`, `messages`),
  no budget rows ⇒ 1 provider call / 1 ledger row, legacy runtime without settings never
  touches the ledger, no `usage`/breaker schema or object added.
- **No new runtime dependency:** candidate commit `897af933f` does not touch
  `services/agent-orchestrator/pyproject.toml`; AC-18's dependency pin (only
  `pydantic`, `fastapi`, `uvicorn`) passes in `run_call_00_Ng5...`.

## Security closure checks

### SEC-M029-01 (B4→B3, oversized provider usage ints) — PASS

Closure oracle `test_sec_m029_01_oversized_provider_usage_is_clamped_and_cap_does_not_fail_open`
in `tests/test/test_usage_ledger.py` passes (`run_call_00_Ng5...`).
`UsageLedger.record` clamps `tokens_in`/`tokens_out`/`latency_ms` to `[0, INT64_MAX]` via
`_bound_int` (`app/llm/usage.py:48-56,112-124`). Direct record with `10**30` stores 1 row
with `INT64_MAX` (no `OverflowError`, no lost row); end-to-end, a provider reporting
`10**30` keeps the row and the `usage.budget.max_tokens_per_run` cap blocks the next call
(0 provider requests, 0 new rows) — the cap does not fail open. Remediation chosen is
"clamp at record" (allowed by the threat model's "and/or"; `parse_usage` upper bound not
added — no residual risk beyond the clamp bound).

### SEC-M029-02 (B2→B4, unbounded `models.cooldown_seconds`) — PASS

Closure oracle `test_sec_m029_02_huge_cooldown_is_clamped_and_never_overflows` in
`tests/test/test_provider_circuit.py` passes (`run_call_00_4DFlm9JbyJ8KL74HhBvR4597`,
included in `run_call_00_Ng5...`).
`clamp_cooldown` (`app/llm/circuit_breaker.py:45-54`) caps any accepted value at
`MAX_COOLDOWN_SECONDS = 86400`; `ProviderBreaker.allow`/`record_failure` call it, so
`record_failure(p, 10**400)` never raises `OverflowError`, the breaker opens for at most
1 day (still skipped at 86399s, half-open at 86401s after injected clock), and the
factory-level end-to-end path with the huge setting written via `PUT /settings/...` still
falls back to the secondary provider. Remediation chosen is "clamp at use" (allowed by
"and/or"): the key's write-time upper domain remains unbounded (`10**400` is accepted
with 200); recorded as residual note for the product owner, non-blocking.

### SEC-M029-C1 (budget gate at every adapter call) — FAIL (blocker)

Closure oracles added to `tests/test/test_budget_guard.py`:

- `test_sec_m029_c1_token_cap_blocks_round_two_of_a_tool_loop` — tool-loop step
  (`mcp_servers=("MCP-T",)`, one `ping` tool call, then a final reply) with
  `usage.budget.max_tokens_per_run` = attempt charge + 1. Expected: round 2 raises
  `BudgetExceeded` with only 1 provider call and 1 ledger row for the run.
  Observed (receipt `run_call_00_Ng5...`): `DID NOT RAISE BudgetExceeded` — rounds 2 and
  the final reply both reach the provider and write rows.
- `test_sec_m029_c1_cost_cap_blocks_final_chat_after_tool_rounds` — `max_tool_rounds=1`,
  priced model, `usage.budget.max_cost_usd_per_run` = half of the round-1 usage cost
  (above the attempt-1 estimate, below round-1 actual cost). Expected: the final chat at
  `runtime.py:809-811` raises `BudgetExceeded` with 1 provider call and 1 ledger row.
  Observed: `DID NOT RAISE BudgetExceeded`.

Root cause: `_check_usage_budget` is called only at `runtime.py:1107` (prompt attempt);
`_complete_with_tools` calls `_charge_tool_round` for tool defs (`runtime.py:751`), each
round (`runtime.py:756`) and the final chat (`runtime.py:803`), and `_charge_tool_round`
(`runtime.py:814-836`) only tests `self._budget` (profile `budget_tokens`), never
`read_usage_settings(...)` / `spent_totals`. Frozen F-097 AC-9/AC-10 require the guard
before each LLM call in a run with 0 request / 0 new row when exceeded; design line 30
requires it "before every adapter call (prompt attempt and each tool round)"; threat
model line 30/40 names this control SEC-M029-C1.

Fix direction (developer, `engineering-backend-developer`): call `_check_usage_budget`
before every adapter call inside `_complete_with_tools` — round 1 with a charge that
includes `tool_defs_text` (and the attempt prompt), each subsequent round with the
pending messages + `tool_defs_text`, and the final chat with pending messages + the
`max_tokens` ceiling — raising `BudgetExceeded` (step FAILED, 0 request, 0 new row)
before the adapter call. `_charge_tool_round` can keep enforcing `self._budget`.

## Files changed by QA wave 2

- `services/agent-orchestrator/tests/test/test_usage_ledger.py` — +1 test (SEC-M029-01 closure oracle).
- `services/agent-orchestrator/tests/test/test_provider_circuit.py` — +1 test (SEC-M029-02 closure oracle).
- `services/agent-orchestrator/tests/test/test_budget_guard.py` — +2 tests + stubs (SEC-M029-C1 closure oracles).
- `docs/modules/M-029-model-usage/qa/acceptance-map.json` — evidence updated (18 rows, statuses unchanged: all 18 mapped oracles pass).
- `docs/modules/M-029-model-usage/qa/07-qa-report-w2.md` — this report.

No production source, no `docs/intel/_gates.json`, no `docs/JOURNAL.md`, no other module edited.

## Next step

Return to `engineering-backend-developer` for the SEC-M029-C1 fix; then QA wave 2 re-runs
the 5 oracle files (expect 78 passed / 78) and refreshes the receipts.
