---
stage: engineering-backend-developer-wave-1
module: M-028
wave: 1
verdict: Pass
---
## Work orders delivered
- WO-m028-remaining-agent-profiles → implemented (F-093, F-094, F-095) + review rework B1/B2 and suggestions S1–S4 applied.
## Files changed
- NEW `app/agents/prompts.py` (byte-identical `DEFAULT_PROMPTS`, `render`, `validate_override_text`, `validate_prompts_map`, `resolve_prompt` + fallback audit) and `app/agents/profiles.py` (`agents.profiles` 9-field schema, `validate_profile_map`, `default_profile`, `effective_profiles`, `read_profile`, `AGENT_SETTING_KEYS`).
- `app/agents/runtime.py`: `role` ctor param + per-step `run_step(role=..., prompt_values=...)`, profile/prompt resolution, temperature, `max_tokens_cap` (cap or alone when no wire ceiling), `budget_tokens`, `skill_allowlist`, profile `mcp_policy_role`, `StepRecord.prompt_id/version` on SUCCEEDED and every FAILED exit, `last_prompt_ref == {step_key, prompt_id, prompt_version}` (set on replay + every exit).
- `app/agents/orchestrator.py`: DONE and FAILED checkpoints carry `prompt_id`/`prompt_version` only when this step's action recorded a ref (before/after delta); `test_architect.py:96,163` `role="test_architect"`, `browser_coder.py:212` `role="optimizer"` (keeps `mcp_role="browser_coder"`); `app/llm/adapter.py`+`factory.py` optional `temperature`, direct `role=` pass; `app/settings/store.py` `record_audit`; `settings_router.py` `_validate_records` branches; `agents_router.py` `/agents/profiles`, `/agents/roles` (requires `models.bindings` + `agents.profiles`), SEC-first secret scan in both validators.
## Tests owed / receipts (rework)
- 8-file QA oracle set `run_call_01_ija9M5aLvwQMBOwp7S3p4676` (cwd `services/agent-orchestrator`): **68 passed, 68 total, exit 0**.
- Runtime/agent/settings regressions `run_call_00_5B1FreOgtGQcmRfZ17Nf2447` (8 files incl. `test_agent_runtime_contracts`, `test_orchestrator_resume`, `test_reasoning_runtime`, `test_settings_api`, `test_settings_resolve`, `test_mcp_policy`, `test_test_architect`): 121 passed, exit 0. Browser `run_call_00_ET_OWWZ1BSCCZ9UYBZjZNI18172`: 17 passed, exit 0. Prior MCP 4-file battery 68/68 (production bytes changed only in runtime/orchestrator/core files above; covered by re-run 121-file battery).
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): All checks passed, exit 0. `python scripts/check_layers.py` (cwd `.`): OK, 182 files, exit 0.
## Data and contract changes
- No schema migration (`SCHEMA_VERSION=7`), `models.bindings` 5 keys/4 fields unchanged, default prompts byte-identical, no new deps. Additive: `run_step(role, prompt_values)`, `last_prompt_ref` dict, `StepRecord.prompt_*`, checkpoint prompt keys, `agents.profiles`/`agents.prompts` keys. Rollback: drop `AGENT_SETTING_KEYS` from `SHIPPED_SETTING_KEYS`.
## Method
- Design plan seams + OD-1..OD-6; reviewer B1/B2/S1–S4 applied with no public shape breaks.
## Open risks with an owner
- QA may add an oracle covering real `TestArchitect`/`BrowserCoderAgent` role wiring end-to-end (review B1 root) → `qa-engineer`; no blocking risk.
- `docs/intel/_gates.json` needs `white_box_scopes.M-028` (4 bounded pytest command groups per the work order) so the M-028 `sdlc_stage_done` preflight stops falling back to the global list containing `tsc --noEmit -p apps/desktop-ui/tsconfig.json`. This seat's dispatch denies edits under `docs/intel/**` (edit refused: `docs/intel/_gates.json`); file left unchanged (no `M-028` key present). → owner: `engineering-project-manager` / whoever holds the `docs/intel/_gates.json` grant.
