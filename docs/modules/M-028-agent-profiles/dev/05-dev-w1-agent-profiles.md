---
stage: engineering-backend-developer-wave-1
module: M-028
wave: 1
verdict: Pass
---
## Work orders delivered
- WO-m028-remaining-agent-profiles → implemented: F-095 prompt registry (AC-13..AC-18), F-093 profile registry (AC-1..AC-6), remaining F-094 slices (AC-7/8/10/11/12); AC-9 tests unchanged and green.
## Files changed
- NEW `app/agents/prompts.py`: `PromptTemplate`, byte-identical `DEFAULT_PROMPTS`, `get_template`/`versions`/`default_version`, single-pass `render`, `validate_override_text` (type/size/allowlisted placeholders/secret shapes), `validate_prompts_map`, ladder `resolve_prompt` + one-row fallback audit (`event=prompt_fallback`), `PROMPTS_SETTING_KEY`; stdlib+app only.
- NEW `app/agents/profiles.py`: `agents.profiles` key, closed 9-field schema, `validate_profile_map`/`validate_role_profile`, `default_profile`, `effective_profiles`, `read_profile`, `AGENT_SETTING_KEYS`.
- `app/agents/runtime.py`: `role` param (catalog-normalised), per-step profile read (LLM roles only), prompt resolution replaces caller system, temperature (non-zero only), `max_tokens_cap` cap-only, `budget_tokens`, `skill_allowlist` pre-filter, profile `mcp_policy_role`, `StepRecord.prompt_id/version`, `last_prompt_ref`, unwraps `LLMReply` from `complete()`, derives workspace from project for the ladder.
- `app/agents/orchestrator.py`: additive checkpoint keys `prompt_id`/`prompt_version`; `test_architect.py` + `browser_coder.py`: default prompts from registry; `app/llm/adapter.py` + `factory.py`: optional `temperature` (wire default 0.0); `app/settings/store.py`: `record_audit`; `app/api/settings_router.py`: `_validate_records` branches for both keys; `app/api/agents_router.py`: `GET/PUT /agents/profiles`, `/agents/roles` prompt/policy refs; `app/api/server.py`: `+ AGENT_SETTING_KEYS`.
## Tests owed / receipts
- Oracle run `run_call_00_BNEBJ1qb2fXDPafGyquB9836` (8 QA oracle files, cwd `services/agent-orchestrator`): **68 passed, 68 total, exit 0** after QA's oracle corrections (the five previously reported test-side defects are fixed in QA's tests; no production change needed).
- MCP regression `run_call_01_PZoL3rqTnWEW86Vtf7os2696` (`test_mcp_policy.py`, `test_mcp_lifecycle.py`, `test_mcp_connections.py`, `test_mcp_binding.py`): 68 passed, exit 0; production bytes unchanged since.
- `python -m ruff check app tests` (cwd `services/agent-orchestrator`): All checks passed, exit 0. `python scripts/check_layers.py` (cwd `.`): OK, 182 files, exit 0.
## Data and contract changes
- No schema migration (`SCHEMA_VERSION=7`), `models.bindings` 5 keys / 4 fields unchanged, default prompts byte-identical, no new deps. New keys `agents.profiles`/`agents.prompts` (object, `{}`); additive `StepRecord` fields and checkpoint JSON keys. Rollback: drop `AGENT_SETTING_KEYS` from `SHIPPED_SETTING_KEYS` (or delete their rows) restores defaults.
## Method
- Design plan seams and OD-1..OD-6 followed; pure inert rendering; minimal-code ladder.
## Open risks with an owner
- None blocking. Note: `/agents/roles` prompt/policy refs reflect `agents.profiles` only when the key is registered (defaults otherwise) — owner `qa-engineer` for release verification.
